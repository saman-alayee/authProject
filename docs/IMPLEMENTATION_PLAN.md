# برنامهٔ اجرایی مرحله‌ای

## وضعیت فعلی مخزن

- مخزن در شروع مرحلهٔ ۱ **خالی** بود (بدون git و بدون کد).
- ساختار استاندارد از صفر ایجاد می‌شود؛ قراردادهای موجود برای حفظ وجود ندارد.

---

## مرحله ۱ — تحلیل و معماری ✅

**خروجی‌ها**

- [x] `docs/ARCHITECTURE.md`
- [x] `docs/API_CONTRACT.md`
- [x] `docs/IMPLEMENTATION_PLAN.md`
- [x] تأیید ابهامات (هم‌منشأ، User با phone، console SMS، OTP شش‌رقمی، ورود خودکار)

---

## مرحله ۲ — زیرساخت بک‌اند ✅

**انجام‌شده**

1. [x] اسکلت Django + `apps.authentication`
2. [x] تنظیمات `base` / `local` / `production` / `test`
3. [x] مدل‌های `User`, `OTPChallenge`, `AuthAuditLog`
4. [x] `conf.py`
5. [x] Phone / OTP / Session / Registration / Login / Password / PhoneChange
6. [x] SMS adapters: console + kavenegar + factory
7. [x] تمام APIهای قرارداد + CSRFSessionAuthentication
8. [x] Migration اولیه
9. [x] pytest — ۲۷ تست سبز
10. [x] Dockerfile بک‌اند + `.env.example` + docker-compose اولیه
11. [x] `drf-spectacular` روی `/api/docs/`

**نتیجه پذیرش (اجرا شده)**

```text
pytest → 27 passed
manage.py migrate → OK
manage.py check → no issues
```

---

## مرحله ۳ — احراز هویت کامل بک‌اند

**کارها**

1. Adapter کاوه‌نگار + `console` provider
2. چرخه کامل OTP (هش، TTL، تلاش، resend، سقف شماره/IP، اتمیک)
3. ثبت‌نام / ورود OTP / ورود رمز
4. set / change / reset password
5. تغییر شماره
6. نشست: cycle_key، logout، session_version
7. CSRF endpoint و تنظیمات cookie
8. Throttling DRF
9. تست‌های امنیتی فهرست‌شده در نیازمندی‌ها (با mock SMS)
10. عدم نشت OTP در لاگ (تست)

**خروجی:** بک‌اند feature-complete با pytest سبز.

---

## مرحله ۴ — فرانت‌اند

**کارها**

1. Vite + React + TS + ماژول `src/auth`
2. Auth config / theme / brand
3. API client با credentials + CSRF
4. State machine فلو
5. تمام صفحات/حالت‌های UI فهرست‌شده
6. OTP input حرفه‌ای
7. Responsive + a11y پایه
8. Vitest برای واحدهای کلیدی
9. Dockerfile فرانت

**خروجی:** UI متصل به API؛ بررسی بصری روی breakpoints.

---

## مرحله ۵ — تست یکپارچه، امنیت، Docker

**کارها**

1. `docker compose up --build` end-to-end
2. Playwright مسیرهای اصلی
3. مرور SECURITY checklist
4. رفع باگ
5. Healthcheck و volumes

**خروجی:** compose پایدار + e2e سبز + گزارش امنیت کوتاه.

---

## مرحله ۶ — مستندات و تحویل

**کارها**

1. `README.md` کامل
2. `BACKEND_INTEGRATION.md`
3. `FRONTEND_INTEGRATION.md`
4. `SECURITY.md`
5. تکمیل Swagger با مثال‌ها
6. نصب از صفر و اجرای مجدد تست‌ها

**خروجی:** ماژول آمادهٔ reuse مطابق معیارهای بخش ۱۳ نیازمندی.

---

## ترتیب اولویت فنی داخل بک‌اند

```text
User model → Phone utils → OTP model/service → SMS adapter
  → Auth services → API views → Throttle/CSRF/Session → Tests
```

## ترتیب اولویت فنی فرانت

```text
Config + API client → Auth context/flow → Phone step → OTP step
  → Password steps → Account settings hooks → Polish/a11y → Tests
```

---

## ریسک‌ها و کاهش آن‌ها

| ریسک | کاهش |
|---|---|
| وابستگی به کاوه‌نگار در dev | provider=`console` + mock تست |
| Session در cross-origin | فرض reverse-proxy؛ در غیر این صورت SameSite=None+Secure |
| انتقال اپ به پروژه با User موجود | مستند migration و هشدار AUTH_USER_MODEL از روز اول |
| Brute-force OTP | هش + max attempts + IP/phone limits + atomic consume |
| پیچیدگی بیش از حد | Service لایهٔ متوسط؛ بدون CQRS سنگین |

---

## تعریف «تمام‌شده» برای هر مرحله

صرفاً وجود فایل کافی نیست. برای اعلام اتمام:

1. دستورات پذیرش همان مرحله اجرا شده باشند
2. نتیجه در گزارش مرحله ذکر شود
3. مشکلات باقی‌مانده صریحاً لیست شوند
