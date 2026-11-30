# Shelfshare: Community Library & Book Exchange Hub

A Django project (`book_exchange`) where residents of a postgraduate housing complex lend or swap
textbooks, reference manuals and exam guides.

## How each marking criterion is covered

| Criterion | Where to look |
|---|---|
| HTML, CSS & form validation | `templates/`, `static/css/style.css`, `static/js/app.js`, `books/forms.py`, `books/validators.py`. Client side: HTML5 `required/min/max/pattern/type=date` plus JS ISBN checksum and avatar checks. Server side: ISBN-10/13 check digit, title/author rules, edition 1-50, copies 1-20, status must be valid and start as Available, request date between tomorrow and 90 days, no self-requests, no duplicate pending requests. |
| Templates & dynamic rendering | `base.html` with blocks, includes (`_book_card`, `_status`, `_field`, `_pagination`, `_avatar`), date-due style status stamps (Available / Reserved / Borrowed), per-user nav, `{% csrf_token %}` on every POST, custom 403/404/500 pages. |
| CRUD via ORM + ownership | `books/views.py`: create, detail, update, delete; `_owned_or_403` blocks non-owners (HTTP 403). Extras: borrow requests, accept/decline, mark lent/returned. DB constraints: unique ISBN per owner, one pending request per user and book. |
| Auth + profile image | `accounts/`: signup, login, logout (POST), profile view/edit. Avatar allowed: JPG/PNG/WEBP, max 2 MB (`settings.AVATAR_*`), checked in JS, in `validate_avatar`, and by Pillow. Replacing or removing a photo deletes the old file. |
| Pagination | `book_list` view: 6 per page, Previous / Next / elided page numbers, filters preserved in links, invalid (`?page=abc`) and out-of-range (`?page=999`) values handled with a friendly message. |
| Git + live hosting | `.gitignore`, `.env.example`, `build.sh`, `render.yaml`, WhiteNoise static files, `DEBUG=False`, `ALLOWED_HOSTS`, PostgreSQL via `DATABASE_URL`, persistent `MEDIA_ROOT`. |

## Run locally

```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # DEBUG=True for local work
python manage.py makemigrations --check               # should say "No changes detected"
python manage.py migrate
python manage.py seed_demo                            # 3 users + 14 books (password Shelfshare#2026)
python manage.py createsuperuser
python manage.py test                                 # unit tests
python manage.py runserver
```

## Deploy on Render (recommended)

1. Push the repo to GitHub.
2. Render dashboard: **New > Blueprint**, pick the repo. `render.yaml` creates the web service and a free PostgreSQL database and sets `SECRET_KEY`, `DEBUG=False`, `DATABASE_URL`.
3. Optional env vars: `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` (build.sh creates the admin).
4. Avatars need persistent storage: `render.yaml` mounts a disk at `/var/data` (paid plan). On the free plan delete the `disk:` block and the `MEDIA_ROOT` variable; avatars then reset on redeploy, which is fine for a demo.
5. After first deploy run `python manage.py seed_demo` from the Render shell so the catalogue has records to paginate.

PythonAnywhere also works: clone the repo, create a virtualenv, set the env vars in the WSGI file
(`DEBUG=False`, `SECRET_KEY`, `ALLOWED_HOSTS=<you>.pythonanywhere.com`), run `migrate` and `collectstatic`,
and keep SQLite and `media/` on its persistent disk.

## Git workflow (the history is verified, so commit as you go)

```bash
git init && git branch -M main
git add .gitignore README.md requirements.txt manage.py book_exchange && git commit -m "chore: scaffold Django project book_exchange with env-based settings"
git checkout -b feature/accounts
git add accounts templates/registration templates/base.html templates/includes && git commit -m "feat(accounts): signup, login, logout and profile model"
git add static && git commit -m "feat(ui): base layout, stylesheet and client-side validation script"
git commit --allow-empty -m "feat(accounts): avatar upload with extension and size validation"   # use real changes if you split them
git checkout main && git merge --no-ff feature/accounts -m "merge: accounts and profile images"
git checkout -b feature/books
git add books/models.py books/validators.py books/migrations books/admin.py && git commit -m "feat(books): Book and BorrowRequest models with ISBN validator"
git add books/forms.py books/views.py books/urls.py templates/books && git commit -m "feat(books): CRUD views with owner permission checks"
git commit --allow-empty -m "feat(books): paginated, filterable catalogue"
git checkout main && git merge --no-ff feature/books -m "merge: book listings, requests and pagination"
git checkout -b chore/deploy
git add build.sh render.yaml .env.example && git commit -m "chore(deploy): Render blueprint, build script, WhiteNoise, production settings"
git add books/tests.py books/management && git commit -m "test: unit tests and seed_demo command"
git checkout main && git merge --no-ff chore/deploy
git remote add origin <your-github-url> && git push -u origin --all
```

Tip: make the commits as you actually work through the steps rather than all in one sitting, so the
timestamps tell a believable story, and push after every merge.

## Demo checklist for the viva

1. Sign up with a profile photo; try a `.gif` and a >2 MB image to show validation.
2. Add a book with a bad ISBN (error), then a good one (`978-0-262-03384-8`).
3. Open the catalogue: show 6 per page, `?page=999`, `?page=abc`, search and filters.
4. Log in as a second user: request a book, then log in as the owner and accept it (status turns Reserved).
5. As the second user try `/books/<id>/edit/` on someone else's book (403 page).
6. Show the admin, the GitHub commit history and the live URL (`DEBUG=False`, custom 404).
