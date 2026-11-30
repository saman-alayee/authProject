# سامانه احراز هویت (Django + React)

ماژول احراز هویت قابل استفاده مجدد با OTP موبایل، سشن امن، SMS هیبرید (کاوه‌نگار/تست) و استقرار Docker.

## استک

- Backend: Django 5, DRF, PostgreSQL, Redis, Gunicorn
- Frontend: React, TypeScript, Vite, Nginx
- SMS: `console` | `kavenegar` | `hybrid`
- Ops: Docker Compose

## اجرای Docker (لوکال / اختیاری)

> استقرار فعلی سرور همچنان بدون Docker (nginx + gunicorn) است. این استک فقط برای اجرای محلی یا استقرار اختیاری Docker است.

```bash
cp .env.example .env
docker compose up --build -d
# یا: bash deploy/docker_up.sh
```

سرویس‌ها:

| سرویس | آدرس |
|---|---|
| اپ + Nginx | http://localhost:8080 |
| Admin | http://localhost:8080/admin/ |
| Swagger | http://localhost:8080/api/docs/ |
| Health | http://localhost:8080/healthz |

ادمین پیش‌فرض (قابل تغییر در `.env`):

- یوزر: `09120000000`
- پسورد: `AdminPass!234`

توقف:

```bash
docker compose down
```

پورت عمومی با `PUBLIC_PORT` در `.env` تنظیم می‌شود (پیش‌فرض `8080`). بک‌اند روی هاست پابلیش نمی‌شود و فقط از طریق Nginx در دسترس است.

## توسعه لوکال بدون Docker

```bash
# backend
cd backend
python -m venv ../.venv
../.venv/Scripts/activate   # Windows
pip install -r requirements/local.txt
cp .env.example .env
python manage.py migrate
python manage.py runserver

# frontend
cd frontend
npm install
npm run dev
```

## تست

```bash
cd backend
pytest
python ../deploy/smoke_auth_flow.py http://127.0.0.1:8080
```

## مستندات

| سند | شرح |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | معماری |
| [docs/API_CONTRACT.md](docs/API_CONTRACT.md) | قرارداد API |
| [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) | برنامه اجرایی |
