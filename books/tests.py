import io
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.forms import SignupForm
from accounts.validators import validate_avatar

from .models import Book, BorrowRequest
from .validators import validate_isbn

User = get_user_model()
VALID_ISBN = "978-0-262-03384-8"


def make_book(owner, i=0, **kw):
    data = dict(title=f"Book {i}", author="Some Author", isbn=f"978000000{i:03d}"[:12] + "0",
                edition=1, copies=1)
    data.update(kw)
    return Book(owner=owner, **data)


def png(name="a.png", size=(10, 10)):
    buf = io.BytesIO()
    Image.new("RGB", size, "red").save(buf, "PNG")
    return SimpleUploadedFile(name, buf.getvalue(), content_type="image/png")


class ISBNTests(TestCase):
    def test_valid(self):
        validate_isbn(VALID_ISBN)
        validate_isbn("0306406152")

    def test_bad_checksum_and_format(self):
        for bad in ["978-0-262-03384-9", "12345", "abcdefghij"]:
            with self.assertRaises(ValidationError):
                validate_isbn(bad)


class AvatarTests(TestCase):
    def test_extension_rejected(self):
        with self.assertRaises(ValidationError):
            validate_avatar(SimpleUploadedFile("x.gif", b"GIF89a"))

    @override_settings(AVATAR_MAX_MB=0)
    def test_size_rejected(self):
        with self.assertRaises(ValidationError):
            validate_avatar(png())

    def test_signup_with_avatar_and_replace(self):
        form = SignupForm(
            {"username": "zed", "email": "z@x.com", "password1": "Str0ng!Pass99", "password2": "Str0ng!Pass99"},
            {"avatar": png()},
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertTrue(user.profile.avatar)


class CrudAndPermissionTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", "o@x.com", "pw12345!x")
        self.other = User.objects.create_user("other", "t@x.com", "pw12345!x")
        self.book = Book.objects.create(owner=self.owner, title="Algorithms", author="CLRS",
                                        isbn=VALID_ISBN, edition=4, copies=2)

    def test_create_requires_login(self):
        self.assertEqual(self.client.get(reverse("books:create")).status_code, 302)

    def test_create_book(self):
        self.client.login(username="owner", password="pw12345!x")
        r = self.client.post(reverse("books:create"), {
            "title": "Compilers", "author": "Aho", "isbn": "0-306-40615-2", "edition": 2, "copies": 1,
            "category": "textbook", "condition": "good", "listing_type": "lend", "status": "available",
            "description": "",
        })
        self.assertEqual(r.status_code, 302)
        self.assertTrue(Book.objects.filter(title="Compilers", isbn="0306406152").exists())

    def test_invalid_bounds_rejected(self):
        self.client.login(username="owner", password="pw12345!x")
        r = self.client.post(reverse("books:create"), {
            "title": "X", "author": "123", "isbn": "bad", "edition": 0, "copies": 99,
            "category": "textbook", "condition": "good", "listing_type": "lend", "status": "reserved",
        })
        self.assertEqual(r.status_code, 200)
        for f in ["title", "author", "isbn", "edition", "copies", "status"]:
            self.assertIn(f, r.context["form"].errors)

    def test_only_owner_can_edit_and_delete(self):
        self.client.login(username="other", password="pw12345!x")
        self.assertEqual(self.client.get(reverse("books:update", args=[self.book.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("books:delete", args=[self.book.pk])).status_code, 403)
        self.assertTrue(Book.objects.filter(pk=self.book.pk).exists())

    def test_owner_update_and_delete(self):
        self.client.login(username="owner", password="pw12345!x")
        self.client.post(reverse("books:update", args=[self.book.pk]), {
            "title": "Algorithms 4e", "author": "CLRS", "isbn": VALID_ISBN, "edition": 4, "copies": 2,
            "category": "textbook", "condition": "good", "listing_type": "swap", "status": "reserved",
        })
        self.book.refresh_from_db()
        self.assertEqual((self.book.title, self.book.status), ("Algorithms 4e", "reserved"))
        self.client.post(reverse("books:delete", args=[self.book.pk]))
        self.assertFalse(Book.objects.filter(pk=self.book.pk).exists())

    def test_request_flow(self):
        self.client.login(username="other", password="pw12345!x")
        when = (date.today() + timedelta(days=10)).isoformat()
        self.client.post(self.book.get_absolute_url(), {"message": "Please lend it, thanks!", "needed_until": when})
        req = BorrowRequest.objects.get()
        self.client.login(username="owner", password="pw12345!x")
        self.client.post(reverse("books:request_respond", args=[req.pk]), {"action": "accept"})
        self.book.refresh_from_db()
        self.assertEqual(self.book.status, Book.RESERVED)

    def test_cannot_request_own_book(self):
        self.client.login(username="owner", password="pw12345!x")
        self.assertIsNone(self.client.get(self.book.get_absolute_url()).context["form"])


class PaginationTests(TestCase):
    def setUp(self):
        owner = User.objects.create_user("p", "p@x.com", "pw12345!x")
        for i in range(14):
            body = f"978{i:09d}"
            chk = (10 - sum(int(c) * (1 if j % 2 == 0 else 3) for j, c in enumerate(body)) % 10) % 10
            Book.objects.create(owner=owner, title=f"B{i}", author="Auth", isbn=body + str(chk))

    def test_pages(self):
        r = self.client.get(reverse("books:list"))
        self.assertEqual(len(r.context["page_obj"]), 6)
        self.assertEqual(r.context["page_obj"].paginator.num_pages, 3)

    def test_out_of_range_and_garbage(self):
        self.assertEqual(self.client.get(reverse("books:list") + "?page=999").context["page_obj"].number, 3)
        self.assertEqual(self.client.get(reverse("books:list") + "?page=abc").context["page_obj"].number, 1)
