#!/usr/bin/env bash
# Render build script: install, collect static files, migrate.
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
# Optional: create an admin from env vars (DJANGO_SUPERUSER_USERNAME / _EMAIL / _PASSWORD)
if [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]]; then
  python manage.py createsuperuser --noinput || true
fi
