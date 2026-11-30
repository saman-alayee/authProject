#!/usr/bin/env bash
set -euo pipefail

cd /opt/authProject

export DJANGO_SETTINGS_MODULE=config.settings.local
export PYTHONPATH=/opt/authProject/backend

cd /opt/authProject/backend
/opt/authProject/.venv/bin/python manage.py collectstatic --noinput
/opt/authProject/.venv/bin/python - <<'PY'
from django.utils import timezone
import django
django.setup()
from apps.authentication.models import User
u, created = User.objects.get_or_create(
    phone="09120000000",
    defaults={
        "is_staff": True,
        "is_superuser": True,
        "is_active": True,
        "first_name": "Admin",
        "last_name": "User",
        "profile_completed": True,
    },
)
u.is_staff = True
u.is_superuser = True
u.is_active = True
u.first_name = u.first_name or "Admin"
u.last_name = u.last_name or "User"
u.profile_completed = True
u.set_password("AdminPass!234")
u.password_set_at = timezone.now()
u.save()
print("admin", u.phone, "created" if created else "updated")
PY

cd /opt/authProject/frontend
cat > .env <<'EOF'
VITE_API_BASE_URL=
VITE_APP_NAME=Auth Project
VITE_PRIMARY_COLOR=#70C5F5
EOF

npm install --silent
npm run build
echo BUILD_OK

# systemd unit for Django (localhost only — nginx exposes publicly on 8080)
cat > /etc/systemd/system/authproject.service <<'EOF'
[Unit]
Description=Temporary authProject Django API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/authProject/backend
Environment=DJANGO_SETTINGS_MODULE=config.settings.local
Environment=PYTHONPATH=/opt/authProject/backend
ExecStart=/opt/authProject/.venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8001 --workers 2 --timeout 60
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

# nginx site ONLY on port 8080 — does not touch 80/443/asarchin
cat > /etc/nginx/sites-available/authproject-temp <<'EOF'
server {
    listen 8080;
    listen [::]:8080;
    server_name 94.184.46.83;

    root /opt/authProject/frontend/dist;
    index index.html;

    client_max_body_size 10m;

    location /api/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Cookie $http_cookie;
        proxy_pass_header Set-Cookie;
    }

    location /admin/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Cookie $http_cookie;
        proxy_pass_header Set-Cookie;
    }

    # Django admin CSS/JS (WhiteNoise) — must NOT fall through to SPA index.html
    location /static/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        expires 7d;
        add_header Cache-Control "public";
    }

    location / {
        try_files $uri /index.html;
    }
}
EOF

ln -sfn /etc/nginx/sites-available/authproject-temp /etc/nginx/sites-enabled/authproject-temp
nginx -t
systemctl daemon-reload
systemctl enable --now authproject.service
systemctl reload nginx

sleep 1
systemctl is-active authproject.service
curl -s -o /dev/null -w "frontend:%{http_code}\n" http://127.0.0.1:8080/
curl -s -o /dev/null -w "api_csrf:%{http_code}\n" http://127.0.0.1:8080/api/auth/csrf/
echo DONE
