import books.validators
import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="Book",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200, validators=[django.core.validators.MinLengthValidator(2)])),
                ("author", models.CharField(max_length=150, validators=[django.core.validators.MinLengthValidator(2)])),
                ("isbn", models.CharField(max_length=17, validators=[books.validators.validate_isbn], verbose_name="ISBN")),
                ("edition", models.PositiveSmallIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(50)])),
                ("copies", models.PositiveSmallIntegerField(default=1, validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(20)], verbose_name="Copies on offer")),
                ("category", models.CharField(choices=[("textbook", "Textbook"), ("reference", "Reference manual"), ("exam", "Exam guide"), ("research", "Research / papers"), ("other", "Other")], default="textbook", max_length=20)),
                ("condition", models.CharField(choices=[("new", "Like new"), ("good", "Good"), ("worn", "Well used")], default="good", max_length=10)),
                ("listing_type", models.CharField(choices=[("lend", "Lend"), ("swap", "Swap")], default="lend", max_length=5, verbose_name="Offer as")),
                ("status", models.CharField(choices=[("available", "Available"), ("reserved", "Reserved"), ("borrowed", "Borrowed")], default="available", max_length=10)),
                ("description", models.TextField(blank=True, max_length=1000)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="books", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="BorrowRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("message", models.TextField(max_length=300)),
                ("needed_until", models.DateField(verbose_name="Return / swap-back date")),
                ("status", models.CharField(choices=[("pending", "Pending"), ("accepted", "Accepted"), ("declined", "Declined"), ("cancelled", "Cancelled"), ("completed", "Completed")], default="pending", max_length=10)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("book", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="requests", to="books.book")),
                ("requester", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="borrow_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"]},
        ),
        migrations.AddIndex(
            model_name="book",
            index=models.Index(fields=["status", "category"], name="book_status_category_idx"),
        ),
        migrations.AddConstraint(
            model_name="book",
            constraint=models.UniqueConstraint(fields=("owner", "isbn"), name="unique_isbn_per_owner"),
        ),
        migrations.AddConstraint(
            model_name="borrowrequest",
            constraint=models.UniqueConstraint(condition=models.Q(("status", "pending")), fields=("book", "requester"), name="one_pending_request_per_user_and_book"),
        ),
    ]
