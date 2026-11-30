from django.conf import settings
from django.core.validators import MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.urls import reverse

from .validators import normalize_isbn, validate_isbn


class Book(models.Model):
    AVAILABLE, RESERVED, BORROWED = "available", "reserved", "borrowed"
    STATUS_CHOICES = [(AVAILABLE, "Available"), (RESERVED, "Reserved"), (BORROWED, "Borrowed")]

    LEND, SWAP = "lend", "swap"
    TYPE_CHOICES = [(LEND, "Lend"), (SWAP, "Swap")]

    CATEGORY_CHOICES = [
        ("textbook", "Textbook"),
        ("reference", "Reference manual"),
        ("exam", "Exam guide"),
        ("research", "Research / papers"),
        ("other", "Other"),
    ]
    CONDITION_CHOICES = [("new", "Like new"), ("good", "Good"), ("worn", "Well used")]

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="books")
    title = models.CharField(max_length=200, validators=[MinLengthValidator(2)])
    author = models.CharField(max_length=150, validators=[MinLengthValidator(2)])
    isbn = models.CharField("ISBN", max_length=17, validators=[validate_isbn])
    edition = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1), MaxValueValidator(50)]
    )
    copies = models.PositiveSmallIntegerField(
        "Copies on offer", default=1, validators=[MinValueValidator(1), MaxValueValidator(20)]
    )
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="textbook")
    condition = models.CharField(max_length=10, choices=CONDITION_CHOICES, default="good")
    listing_type = models.CharField("Offer as", max_length=5, choices=TYPE_CHOICES, default=LEND)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=AVAILABLE)
    description = models.TextField(blank=True, max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "category"], name="book_status_category_idx")]
        constraints = [
            models.UniqueConstraint(fields=["owner", "isbn"], name="unique_isbn_per_owner"),
        ]

    def __str__(self):
        return f"{self.title} ({self.owner})"

    def get_absolute_url(self):
        return reverse("books:detail", args=[self.pk])

    def save(self, *args, **kwargs):
        self.isbn = normalize_isbn(self.isbn)
        super().save(*args, **kwargs)

    @property
    def is_available(self):
        return self.status == self.AVAILABLE

    @property
    def spine_hue(self):
        """Stable colour for the book's 'spine', derived from its title."""
        return sum(ord(c) for c in self.title) * 7 % 360


class BorrowRequest(models.Model):
    PENDING, ACCEPTED, DECLINED, CANCELLED, COMPLETED = (
        "pending", "accepted", "declined", "cancelled", "completed",
    )
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (ACCEPTED, "Accepted"),
        (DECLINED, "Declined"),
        (CANCELLED, "Cancelled"),
        (COMPLETED, "Completed"),
    ]

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="requests")
    requester = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="borrow_requests")
    message = models.TextField(max_length=300)
    needed_until = models.DateField("Return / swap-back date")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["book", "requester"],
                condition=Q(status="pending"),
                name="one_pending_request_per_user_and_book",
            ),
        ]

    def __str__(self):
        return f"{self.requester} -> {self.book.title} [{self.status}]"
