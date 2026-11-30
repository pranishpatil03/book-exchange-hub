"""Create demo members and 14 books so pagination and requests can be shown.

    python manage.py seed_demo
Demo logins: asha / ravi / meera, password  Shelfshare#2026
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from books.models import Book, BorrowRequest

PASSWORD = "Shelfshare#2026"

BOOKS = [
    ("Introduction to Algorithms", "Cormen, Leiserson, Rivest, Stein", 4, "textbook"),
    ("Operating System Concepts", "Silberschatz, Galvin, Gagne", 10, "textbook"),
    ("Computer Networks", "Andrew S. Tanenbaum", 5, "textbook"),
    ("Database System Concepts", "Silberschatz, Korth, Sudarshan", 7, "textbook"),
    ("Artificial Intelligence: A Modern Approach", "Russell, Norvig", 4, "textbook"),
    ("Pattern Recognition and Machine Learning", "Christopher Bishop", 1, "research"),
    ("Clean Code", "Robert C. Martin", 1, "reference"),
    ("Designing Data-Intensive Applications", "Martin Kleppmann", 1, "reference"),
    ("GATE CSE Previous Years Solved Papers", "Made Easy Team", 3, "exam"),
    ("Discrete Mathematics and Its Applications", "Kenneth Rosen", 8, "textbook"),
    ("Linux Command Line Pocket Reference", "Arnold Robbins", 2, "reference"),
    ("Theory of Computation Exam Guide", "Ullman and Hopcroft", 3, "exam"),
    ("Research Methodology: A Step-by-Step Guide", "Ranjit Kumar", 5, "research"),
    ("Compilers: Principles, Techniques and Tools", "Aho, Lam, Sethi, Ullman", 2, "textbook"),
]


def isbn13(n):
    body = f"978{n:09d}"
    check = (10 - sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(body)) % 10) % 10
    return body + str(check)


class Command(BaseCommand):
    help = "Seed demo users, books and a couple of requests."

    def handle(self, *args, **opts):
        User = get_user_model()
        users = []
        for name, unit in [("asha", "Block A-204"), ("ravi", "Block B-118"), ("meera", "Block A-310")]:
            u, created = User.objects.get_or_create(username=name, defaults={"email": f"{name}@example.com"})
            if created:
                u.set_password(PASSWORD)
                u.save()
                u.profile.unit = unit
                u.profile.save()
            users.append(u)

        for i, (title, author, ed, cat) in enumerate(BOOKS):
            Book.objects.get_or_create(
                owner=users[i % 3], isbn=isbn13(100000000 + i * 7919),
                defaults=dict(
                    title=title, author=author, edition=ed, category=cat,
                    copies=1 + i % 3, condition=["new", "good", "worn"][i % 3],
                    listing_type=["lend", "swap"][i % 2],
                    status=[Book.AVAILABLE, Book.AVAILABLE, Book.RESERVED, Book.BORROWED][i % 4],
                    description="Clean copy, light highlighting in the first chapters.",
                ),
            )
        book = Book.objects.filter(status=Book.AVAILABLE).exclude(owner=users[0]).first()
        if book:
            from datetime import date, timedelta
            BorrowRequest.objects.get_or_create(
                book=book, requester=users[0], status=BorrowRequest.PENDING,
                defaults=dict(message="Need this for the semester project, can pick up tonight.",
                              needed_until=date.today() + timedelta(days=21)),
            )
        self.stdout.write(self.style.SUCCESS(f"Seeded {Book.objects.count()} books. Demo password: {PASSWORD}"))
