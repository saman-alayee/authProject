#!/bin/sh
set -e

echo "Waiting for PostgreSQL..."
python - <<'PY'
import os
import time

import psycopg

host = os.environ.get("POSTGRES_HOST", "db")
port = int(os.environ.get("POSTGRES_PORT", "5432"))
dbname = os.environ.get("POSTGRES_DB", "authdb")
user = os.environ.get("POSTGRES_USER", "authuser")
password = os.environ.get("POSTGRES_PASSWORD", "authpass")

for attempt in range(60):
    try:
        with psycopg.connect(
            host=host,
            port=port,
            dbname=dbname,
            user=user,
            password=password,
            connect_timeout=3,
        ) as conn:
            conn.execute("SELECT 1")
        print("PostgreSQL is ready.")
        break
    except Exception as exc:
        print(f"PostgreSQL not ready ({attempt + 1}/60): {exc}")
        time.sleep(2)
else:
    raise SystemExit("PostgreSQL did not become ready in time.")
PY

python manage.py migrate --noinput
python manage.py collectstatic --noinput

if [ "${CREATE_ADMIN:-True}" = "True" ] || [ "${CREATE_ADMIN:-true}" = "true" ]; then
  python - <<'PY'
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", os.environ.get("DJANGO_SETTINGS_MODULE", "config.settings.production"))
django.setup()

from django.utils import timezone

from apps.authentication.models import User

phone = os.environ.get("ADMIN_PHONE", "09120000000")
password = os.environ.get("ADMIN_PASSWORD", "AdminPass!234")
user, created = User.objects.get_or_create(
    phone=phone,
    defaults={
        "is_staff": True,
        "is_superuser": True,
        "is_active": True,
        "first_name": "Admin",
        "last_name": "User",
        "profile_completed": True,
    },
)
user.is_staff = True
user.is_superuser = True
user.is_active = True
user.first_name = user.first_name or "Admin"
user.last_name = user.last_name or "User"
user.profile_completed = True
user.set_password(password)
user.password_set_at = timezone.now()
user.save()
print("admin", user.phone, "created" if created else "updated")
PY
fi

exec gunicorn config.wsgi:application \
  --bind 0.0.0.0:8000 \
  --workers "${GUNICORN_WORKERS:-3}" \
  --timeout 60 \
  --access-logfile - \
  --error-logfile -
