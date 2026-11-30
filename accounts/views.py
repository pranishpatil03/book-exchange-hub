from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from books.models import Book

from .forms import ProfileForm, SignupForm, UserUpdateForm

User = get_user_model()


def signup(request):
    if request.user.is_authenticated:
        return redirect("books:dashboard")
    form = SignupForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Welcome to Shelfshare, {user.username}! Add your first book.")
        return redirect("books:dashboard")
    return render(request, "registration/signup.html", {"form": form})


def profile_detail(request, username):
    owner = get_object_or_404(User.objects.select_related("profile"), username=username)
    listings = owner.books.annotate(
        pending=Count("requests", filter=Q(requests__status="pending"))
    )
    return render(
        request,
        "accounts/profile_detail.html",
        {"owner": owner, "listings": listings, "is_me": request.user == owner},
    )


@login_required
def profile_edit(request):
    user_form = UserUpdateForm(request.POST or None, instance=request.user)
    profile_form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user.profile)
    if request.method == "POST" and user_form.is_valid() and profile_form.is_valid():
        user_form.save()
        profile_form.save()
        messages.success(request, "Profile updated.")
        return redirect("accounts:profile", username=request.user.username)
    return render(request, "accounts/profile_form.html", {"user_form": user_form, "profile_form": profile_form})
