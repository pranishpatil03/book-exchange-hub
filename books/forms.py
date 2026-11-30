from datetime import timedelta

from django import forms
from django.utils import timezone

from accounts.forms import StyledFormMixin

from .models import Book, BorrowRequest
from .validators import normalize_isbn, validate_isbn


class BookForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Book
        fields = [
            "title", "author", "isbn", "edition", "copies",
            "category", "condition", "listing_type", "status", "description",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Introduction to Algorithms"}),
            "isbn": forms.TextInput(attrs={
                "placeholder": "978-0-262-03384-8", "data-isbn": "1",
                "pattern": r"[0-9Xx\- ]{10,17}", "inputmode": "text", "autocomplete": "off",
            }),
            "edition": forms.NumberInput(attrs={"min": 1, "max": 50}),
            "copies": forms.NumberInput(attrs={"min": 1, "max": 20}),
            "description": forms.Textarea(attrs={"rows": 4, "maxlength": 1000,
                                                 "placeholder": "Highlights, missing pages, which course it suits..."}),
        }
        help_texts = {
            "isbn": "10 or 13 digits. The check digit is verified for you.",
            "edition": "1 to 50.",
            "copies": "1 to 20.",
        }

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.owner = owner or getattr(self.instance, "owner", None)
        self.style_fields()
        if not self.instance.pk:  # new listings always start as Available
            self.fields["status"].initial = Book.AVAILABLE

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if len(title) < 2:
            raise forms.ValidationError("Title must be at least 2 characters.")
        return title

    def clean_author(self):
        author = " ".join(self.cleaned_data["author"].split())
        if not any(ch.isalpha() for ch in author):
            raise forms.ValidationError("Author must contain letters, not only digits or symbols.")
        return author

    def clean_isbn(self):
        isbn = self.cleaned_data["isbn"]
        validate_isbn(isbn)
        isbn = normalize_isbn(isbn)
        dupes = Book.objects.filter(owner=self.owner, isbn=isbn).exclude(pk=self.instance.pk)
        if self.owner and dupes.exists():
            raise forms.ValidationError("You have already listed this ISBN. Edit that listing instead.")
        return isbn

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and cleaned.get("status") not in (None, Book.AVAILABLE):
            self.add_error("status", "A new listing must start as Available.")
        return cleaned


class BorrowRequestForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = BorrowRequest
        fields = ["message", "needed_until"]
        widgets = {
            "message": forms.Textarea(attrs={"rows": 3, "maxlength": 300,
                                             "placeholder": "Say hi, and when you can pick it up."}),
            "needed_until": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, book, requester, **kwargs):
        super().__init__(*args, **kwargs)
        self.book, self.requester = book, requester
        today = timezone.localdate()
        self.min_date, self.max_date = today + timedelta(days=1), today + timedelta(days=90)
        self.fields["needed_until"].widget.attrs.update(
            {"min": self.min_date.isoformat(), "max": self.max_date.isoformat()}
        )
        self.fields["needed_until"].help_text = "Between tomorrow and 90 days from now."
        self.style_fields()

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise forms.ValidationError("Write at least 10 characters so the owner knows who you are.")
        return message

    def clean_needed_until(self):
        date = self.cleaned_data["needed_until"]
        if date < self.min_date:
            raise forms.ValidationError("The date must be tomorrow or later.")
        if date > self.max_date:
            raise forms.ValidationError("Borrowing is limited to 90 days.")
        return date

    def clean(self):
        cleaned = super().clean()
        if self.book.owner_id == self.requester.id:
            raise forms.ValidationError("You cannot request your own book.")
        if not self.book.is_available:
            raise forms.ValidationError(f"This book is {self.book.get_status_display().lower()} right now.")
        if BorrowRequest.objects.filter(
            book=self.book, requester=self.requester, status=BorrowRequest.PENDING
        ).exists():
            raise forms.ValidationError("You already have a pending request for this book.")
        return cleaned

    def save(self, commit=True):
        req = super().save(commit=False)
        req.book, req.requester = self.book, self.requester
        if commit:
            req.save()
        return req
