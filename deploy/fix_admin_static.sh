#!/usr/bin/env bash
set -euo pipefail

cd /opt/authProject
git fetch origin
git reset --hard origin/main

export DJANGO_SETTINGS_MODULE=config.settings.local
export PYTHONPATH=/opt/authProject/backend
cd /opt/authProject/backend
/opt/authProject/.venv/bin/python manage.py collectstatic --noinput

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

    location /static/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        expires 7d;
        add_header Cache-Control "public";
    }

    location / {
        try_files $uri /index.html;
    }
}
EOF

nginx -t
systemctl restart authproject
systemctl reload nginx
sleep 1

echo -n "css_status="
curl -s -o /tmp/base.css -w "%{http_code}" http://127.0.0.1:8080/static/admin/css/base.css
echo
head -c 60 /tmp/base.css
echo
curl -s -o /dev/null -w "asarchin:%{http_code}\n" https://asarchin.com/ --max-time 10
echo FIX_DONE
