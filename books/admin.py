from django.contrib import admin

from .models import Book, BorrowRequest


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "isbn", "owner", "category", "listing_type", "status", "created_at")
    list_filter = ("status", "category", "listing_type", "condition")
    search_fields = ("title", "author", "isbn", "owner__username")


@admin.register(BorrowRequest)
class BorrowRequestAdmin(admin.ModelAdmin):
    list_display = ("book", "requester", "status", "needed_until", "created_at")
    list_filter = ("status",)
