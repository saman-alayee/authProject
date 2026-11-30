# سامانه احراز هویت مستقل (Django + React)

ماژول احراز هویت قابل استفاده مجدد با تمرکز بر امنیت، معماری ماژولار، UX حرفه‌ای و استقرار با Docker.

> وضعیت فعلی: **مرحله ۲ — زیرساخت بک‌اند** تکمیل و تست شده است (۲۷ تست pytest سبز).

## مستندات مرحلهٔ معماری

| سند | شرح |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | معماری سیستم، مدل داده، امنیت، SMS، فرانت |
| [docs/API_CONTRACT.md](docs/API_CONTRACT.md) | قرارداد REST و شکل پاسخ‌ها |
| [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md) | برنامهٔ اجرایی شش‌مرحله‌ای |

مستندات نصب کامل، یکپارچه‌سازی و امنیت در مراحل ۵ و ۶ تکمیل می‌شوند.

## استک هدف

- Backend: Django, Django REST Framework, PostgreSQL, Redis, Kavenegar (VerifyLookup)
- Frontend: React, TypeScript, Vite
- Tests: pytest, Vitest, Playwright
- Ops: Docker Compose

### تنظیم تم فرم احراز هویت

در `frontend/.env` می‌توانید تم را تغییر دهید:

```env
VITE_AUTH_THEME=premium  # premium | classic
```

- `premium`: فرم خلاقانه و برجسته
- `classic`: فرم ساده و مینیمال

## اجرای با Docker

```bash
docker compose up --build
```

سرویس‌ها:
- Frontend + Nginx: http://localhost
- Backend API مستقیم: http://localhost:8000
- Swagger: http://localhost/api/docs/ یا http://localhost:8000/api/docs/
- Admin: http://localhost/admin/

توقف:

```bash
docker compose down
```
