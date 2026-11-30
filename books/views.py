from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BookForm, BorrowRequestForm
from .models import Book, BorrowRequest

PAGE_SIZE = 6


def home(request):
    shelf = Book.objects.filter(status=Book.AVAILABLE).select_related("owner")[:9]
    stats = {
        "books": Book.objects.count(),
        "available": Book.objects.filter(status=Book.AVAILABLE).count(),
        "members": get_user_model().objects.count(),
        "shared": BorrowRequest.objects.filter(status__in=["accepted", "completed"]).count(),
    }
    return render(request, "books/home.html", {"shelf": shelf, "stats": stats})


def book_list(request):
    qs = Book.objects.select_related("owner", "owner__profile")
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    kind = request.GET.get("type", "")
    sort = request.GET.get("sort", "new")

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(author__icontains=q) | Q(isbn__icontains=q.replace("-", "")))
    if category in dict(Book.CATEGORY_CHOICES):
        qs = qs.filter(category=category)
    if status in dict(Book.STATUS_CHOICES):
        qs = qs.filter(status=status)
    if kind in dict(Book.TYPE_CHOICES):
        qs = qs.filter(listing_type=kind)
    qs = qs.order_by({"title": "title", "author": "author"}.get(sort, "-created_at"), "pk")

    paginator = Paginator(qs, PAGE_SIZE)
    raw = request.GET.get("page", "1")
    try:
        page_obj = paginator.page(raw)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
        messages.info(request, f"'{raw}' is not a page number, so here is page 1.")
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
        messages.info(request, f"Page {raw} does not exist, so here is the last page.")

    params = request.GET.copy()
    params.pop("page", None)
    query = params.urlencode()
    ctx = {
        "page_obj": page_obj,
        "page_range": paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1),
        "query": f"{query}&" if query else "",
        "total": paginator.count,
        "filters": {"q": q, "category": category, "status": status, "type": kind, "sort": sort},
        "has_filters": any([q, category, status, kind]),
        "categories": Book.CATEGORY_CHOICES,
        "statuses": Book.STATUS_CHOICES,
        "types": Book.TYPE_CHOICES,
    }
    return render(request, "books/book_list.html", ctx)


def book_detail(request, pk):
    book = get_object_or_404(Book.objects.select_related("owner", "owner__profile"), pk=pk)
    user = request.user
    is_owner = user.is_authenticated and book.owner_id == user.id
    form = my_request = incoming = None

    if is_owner:
        incoming = book.requests.select_related("requester", "requester__profile")
    elif user.is_authenticated:
        my_request = book.requests.filter(requester=user, status=BorrowRequest.PENDING).first()
        if book.is_available and not my_request:
            if request.method == "POST":
                form = BorrowRequestForm(request.POST, book=book, requester=user)
                if form.is_valid():
                    form.save()
                    messages.success(request, "Request sent. The owner will see it on their shelf.")
                    return redirect(book)
            else:
                form = BorrowRequestForm(book=book, requester=user)

    return render(request, "books/book_detail.html", {
        "book": book, "is_owner": is_owner, "form": form,
        "my_request": my_request, "incoming": incoming,
    })


@login_required
def book_create(request):
    form = BookForm(request.POST or None, owner=request.user)
    if request.method == "POST" and form.is_valid():
        book = form.save(commit=False)
        book.owner = request.user
        book.save()
        messages.success(request, f"'{book.title}' is on the shelf.")
        return redirect(book)
    return render(request, "books/book_form.html", {"form": form, "mode": "create"})


def _owned_or_403(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if book.owner_id != request.user.id:
        raise PermissionDenied("Only the owner can change this listing.")
    return book


@login_required
def book_update(request, pk):
    book = _owned_or_403(request, pk)
    form = BookForm(request.POST or None, instance=book, owner=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Listing updated.")
        return redirect(book)
    return render(request, "books/book_form.html", {"form": form, "mode": "update", "book": book})


@login_required
def book_delete(request, pk):
    book = _owned_or_403(request, pk)
    if request.method == "POST":
        title = book.title
        book.delete()
        messages.success(request, f"'{title}' was removed.")
        return redirect("books:dashboard")
    return render(request, "books/book_confirm_delete.html", {"book": book})


@login_required
@require_POST
def book_set_status(request, pk):
    """Quick owner action: mark lent out / returned / reserved."""
    book = _owned_or_403(request, pk)
    new = request.POST.get("status")
    if new not in dict(Book.STATUS_CHOICES):
        messages.error(request, "Unknown status.")
        return redirect(book)
    with transaction.atomic():
        book.status = new
        book.save(update_fields=["status", "updated_at"])
        if new == Book.AVAILABLE:  # returned: close the accepted requests
            book.requests.filter(status=BorrowRequest.ACCEPTED).update(status=BorrowRequest.COMPLETED)
    messages.success(request, f"Marked as {book.get_status_display().lower()}.")
    return redirect(book)


@login_required
def dashboard(request):
    mine = Book.objects.filter(owner=request.user).annotate(
        pending=Count("requests", filter=Q(requests__status=BorrowRequest.PENDING))
    )
    incoming = BorrowRequest.objects.filter(
        book__owner=request.user, status=BorrowRequest.PENDING
    ).select_related("book", "requester", "requester__profile")
    outgoing = BorrowRequest.objects.filter(requester=request.user).select_related("book", "book__owner")
    return render(request, "books/dashboard.html", {"mine": mine, "incoming": incoming, "outgoing": outgoing})


@login_required
@require_POST
def request_respond(request, pk):
    req = get_object_or_404(BorrowRequest.objects.select_related("book"), pk=pk)
    if req.book.owner_id != request.user.id:
        raise PermissionDenied("Only the book's owner can answer this request.")
    action = request.POST.get("action")
    if req.status != BorrowRequest.PENDING:
        messages.error(request, "This request was already answered.")
    elif action == "accept":
        if not req.book.is_available:
            messages.error(request, "The book is no longer available.")
        else:
            with transaction.atomic():
                req.status = BorrowRequest.ACCEPTED
                req.save(update_fields=["status"])
                req.book.status = Book.RESERVED
                req.book.save(update_fields=["status", "updated_at"])
            messages.success(request, f"Reserved for {req.requester.username}.")
    elif action == "decline":
        req.status = BorrowRequest.DECLINED
        req.save(update_fields=["status"])
        messages.success(request, "Request declined.")
    return redirect(request.POST.get("next") or "books:dashboard")


@login_required
@require_POST
def request_cancel(request, pk):
    req = get_object_or_404(BorrowRequest, pk=pk, requester=request.user)
    if req.status == BorrowRequest.PENDING:
        req.status = BorrowRequest.CANCELLED
        req.save(update_fields=["status"])
        messages.success(request, "Request cancelled.")
    return redirect("books:dashboard")
