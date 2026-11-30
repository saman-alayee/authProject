# معماری سیستم احراز هویت

نسخه: ۱.۰  
وضعیت: مرحلهٔ اول — تحلیل و طراحی  
هدف: ماژول احراز هویت مستقل، قابل استفاده مجدد، امن (Django + React)

---

## ۱. خلاصهٔ تصمیم‌های معماری

| موضوع | تصمیم | دلیل |
|---|---|---|
| هویت کاربر | Custom User با `phone` به‌عنوان شناسه | ثبت‌نام صرفاً با موبایل؛ بدون وابستگی به username/email اجباری |
| نشست | Django Session + Cookie (HttpOnly) | مطابق الزامات: ماندگاری، Secure، SameSite، بدون LocalStorage، Session Fixation |
| احراز هویت API | SessionAuthentication + CSRF | امن برای SPA هم‌دامنه/پروکسی؛ توکن در JS قابل سرقت نیست |
| OTP | هش‌شده در PostgreSQL + Redis برای محدودیت نرخ | پایداری داده + اتمیک بودن مصرف؛ Redis برای throttle سریع |
| لایهٔ منطق | Service / Selector | View و Serializer نازک؛ منطق قابل تست و قابل انتقال |
| SMS | Adapter Pattern (`SMSProvider`) | تعویض کاوه‌نگار بدون تغییر منطق احراز هویت |
| فرانت‌اند | Vite + React 18 + TypeScript | ماژول `src/auth` مستقل و قابل export |
| استقرار | Docker Compose: backend, frontend, postgres, redis | یک دستور `docker compose up --build` |

---

## ۲. ساختار مخزن

```text
authProject/
├── backend/
│   ├── config/                 # تنظیمات پروژهٔ نمونه (قابل جداسازی)
│   │   ├── settings/
│   │   ├── urls.py
│   │   ├── wsgi.py
│   │   └── asgi.py
│   ├── apps/
│   │   └── authentication/     # اپ مستقل قابل انتقال
│   │       ├── models/
│   │       ├── serializers/
│   │       ├── views/
│   │       ├── services/
│   │       ├── selectors/
│   │       ├── permissions/
│   │       ├── middleware/
│   │       ├── adapters/sms/
│   │       ├── throttling/
│   │       ├── utils/
│   │       ├── tests/
│   │       ├── urls.py
│   │       ├── admin.py
│   │       ├── apps.py
│   │       └── conf.py         # تنظیمات اپ از Django settings
│   ├── requirements/
│   │   ├── base.txt
│   │   ├── local.txt
│   │   └── production.txt
│   ├── manage.py
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── auth/               # ماژول مستقل
│   │   ├── shared/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   ├── Dockerfile
│   └── .env.example
├── e2e/                        # Playwright
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API_CONTRACT.md
│   ├── SECURITY.md             # تکمیل در مراحل بعد
│   └── IMPLEMENTATION_PLAN.md
├── docker-compose.yml
├── README.md
├── BACKEND_INTEGRATION.md
└── FRONTEND_INTEGRATION.md
```

**اصل استقلال:** پوشهٔ `apps/authentication` نباید به `config` یا منطق تجاری وابسته باشد. تنظیمات فقط از طریق `AUTHENTICATION_*` / `SMS_*` در Django settings خوانده می‌شوند (`conf.py`).

---

## ۳. مدل داده

### ۳.۱ User (`authentication.User`)

| فیلد | نوع | توضیح |
|---|---|---|
| id | UUID / BigAuto | شناسه |
| phone | CharField(15), unique | نرمال‌شده به `09xxxxxxxxx` |
| password | Django hashed | اختیاری تا تعیین اول |
| is_active | bool | پیش‌فرض True پس از تأیید OTP ثبت‌نام |
| is_staff / is_superuser | bool | ادمین |
| date_joined | datetime | |
| last_login | datetime | |
| password_set_at | datetime, null | تشخیص «دارای رمز» |

بدون نام/ایمیل در ثبت‌نام اولیه. پروفایل قابل گسترش در پروژهٔ میزبان.

### ۳.۲ OTPChallenge

| فیلد | نوع | توضیح |
|---|---|---|
| id | UUID | |
| phone | CharField | شماره هدف |
| purpose | Enum | `register` \| `login` \| `password_reset` \| `phone_change` |
| code_hash | CharField | هش OTP (هرگز plaintext) |
| payload | JSONField | مثلاً `new_phone` برای تغییر شماره |
| attempts | PositiveInt | تلاش‌های ناموفق |
| max_attempts | PositiveInt | از تنظیمات |
| is_consumed | bool | یک‌بارمصرف |
| expires_at | datetime | |
| created_at | datetime | |
| consumed_at | datetime, null | |
| request_ip | GenericIPAddress, null | |
| send_status | CharField | وضعیت ارسال SMS (بدون کد) |

ایندکس: `(phone, purpose, is_consumed, expires_at)`

### ۳.۳ AuthAuditLog (اختیاری ولی توصیه‌شده)

رویدادهای امنیتی: ارسال OTP، تأیید موفق/ناموفق، ورود، خروج، تغییر رمز/شماره — بدون ذخیرهٔ OTP یا رمز.

### ۳.۴ نشست

از جدول پیش‌فرض `django_session` استفاده می‌شود. در صورت نیاز به «لغو همهٔ نشست‌ها»:

- ذخیرهٔ `session_version` روی User و مقایسه در middleware، یا
- پاک‌سازی نشست‌های مرتبط در logout امنیتی.

**انتخاب پیشنهادی:** فیلد `session_version` روی User + middleware سبک برای ابطال سراسری.

---

## ۴. جریان‌های احراز هویت

### ۴.۱ ثبت‌نام

```text
check-phone → (not exists) → register → OTP send → otp/verify
  → create User → login(session) → (اختیاری) پیشنهاد set password
```

### ۴.۲ ورود با OTP

```text
check-phone → (exists) → otp/send (login) → login/otp (verify+session)
```

### ۴.۳ ورود با رمز

```text
check-phone → (exists && has_password) → login/password → session
```

### ۴.۴ بازیابی رمز

```text
password/reset → OTP → password/reset/confirm → set password → session
```

### ۴.۵ تغییر شماره (احراز هویت‌شده)

```text
phone/change → OTP به شمارهٔ جدید → phone/change/confirm → update phone
```

ویرایش شماره در مراحل ورود/ثبت‌نام قبل از تأیید OTP صرفاً بازگشت به مرحلهٔ ورود شماره است (بدون API جدا تا زمان تأیید هویت).

### ۴.۶ تعیین / تغییر رمز

- `password/set`: فقط اگر `password_set_at` خالی باشد (لاگین‌شده)
- `password/change`: نیاز به رمز فعلی + رمز جدید

---

## ۵. لایهٔ سرویس (بک‌اند)

| سرویس | مسئولیت |
|---|---|
| `PhoneService` | نرمال‌سازی و اعتبارسنجی موبایل ایران |
| `OTPService` | تولید، هش، ارسال، تأیید اتمیک، محدودیت‌ها |
| `RegistrationService` | آغاز ثبت‌نام و ایجاد حساب پس از OTP |
| `LoginService` | ورود OTP / رمز، ایجاد نشست، چرخش session key |
| `PasswordService` | set / change / reset |
| `PhoneChangeService` | آغاز و تأیید تغییر شماره |
| `SessionService` | login، logout، invalidate، fixation prevention |
| `SMSDispatcher` | انتخاب adapter و ارسال VerifyLookup |

Selectors فقط خواندن: `user_by_phone`, `active_otp_challenge`, `user_has_password`.

---

## ۶. امنیت

### ۶.۱ نشست و CSRF

- `SESSION_COOKIE_HTTPONLY = True`
- `SESSION_COOKIE_SECURE = True` در production
- `SESSION_COOKIE_SAMESITE = 'Lax'` (یا `None` فقط با Secure برای cross-site عمدی)
- `CSRF_COOKIE_HTTPONLY = False` (لازم برای خواندن توسط SPA)
- Endpoint `GET /api/auth/csrf/` برای bootstrap توکن
- پس از login موفق: `cycle_key()` برای جلوگیری از Session Fixation
- عدم ذخیرهٔ token/session در LocalStorage

### ۶.۲ OTP

| پارامتر | پیش‌فرض پیشنهادی | env |
|---|---|---|
| طول کد | ۶ رقم | `OTP_LENGTH` |
| اعتبار | ۳۰۰ ثانیه | `OTP_TTL_SECONDS` |
| حداکثر تلاش | ۵ | `OTP_MAX_ATTEMPTS` |
| فاصلهٔ ارسال مجدد | ۶۰ ثانیه | `OTP_RESEND_COOLDOWN_SECONDS` |
| سقف پیامک / شماره / ساعت | ۵ | `OTP_MAX_SENDS_PER_PHONE_HOUR` |
| سقف پیامک / IP / ساعت | ۲۰ | `OTP_MAX_SENDS_PER_IP_HOUR` |

- ذخیرهٔ `hash(code + phone + purpose + server_pepper)`
- مصرف اتمیک با `select_for_update` یا `UPDATE ... WHERE is_consumed=False`
- لاگ بدون plaintext کد

### ۶.۳ Throttling

DRF throttling + محدودیت‌های دامنه در `OTPService` (منبع حقیقت سمت سرور).

### ۶.۴ SMS

- API Key فقط در backend env
- Templates از settings
- Adapter: `KavenegarSMSAdapter` پیاده‌سازی `SMSProvider.send_verify(phone, template, tokens)`

---

## ۷. قرارداد پاسخ API

شکل یکسان:

```json
{
  "success": true,
  "code": "OTP_SENT",
  "message": "کد تأیید ارسال شد.",
  "data": { }
}
```

خطا:

```json
{
  "success": false,
  "code": "INVALID_OTP",
  "message": "کد واردشده نامعتبر است.",
  "errors": { "otp": ["..."] },
  "data": null
}
```

جزئیات endpointها در `docs/API_CONTRACT.md`.

نسخه‌بندی: پیشوند `/api/auth/` در v1 کافی است؛ در صورت شکست سازگاری، `/api/v2/auth/`.

مستندسازی: `drf-spectacular` (Swagger/OpenAPI).

---

## ۸. فرانت‌اند

### ۸.۱ مرز ماژول

`frontend/src/auth` export می‌کند:

- `AuthProvider` / `useAuth`
- صفحات/فلو: `AuthFlow`
- تنظیمات: `createAuthConfig({ apiBaseUrl, brand, theme })`
- کامپوننت‌های UI قابل شخصی‌سازی

### ۸.۲ وضعیت فلو (state machine)

```text
phone_entry → checking →
  register_otp | login_choice (otp|password) |
  password_login | set_password | reset_* | phone_edit | success | error
```

### ۸.۳ UI/UX

- RTL، فونت فارسی (مثلاً Vazirmatn)
- تم از CSS variables (رنگ برند قابل تنظیم)
- OTP input چندرقمی با paste/backspace
- اولویت موبایل؛ breakpoints از ۳۲۰ تا ۱۴۴۰
- بدون LocalStorage برای session؛ فقط cookie + memory state برای UI

### ۸.۴ ارتباط با API

- `credentials: 'include'`
- CSRF از cookie/`/csrf/` روی mutationها
- لایهٔ `auth/services/api.ts` جدا از UI

---

## ۹. Docker

سرویس‌ها:

1. `db` — PostgreSQL 16 + volume + healthcheck
2. `redis` — Redis 7 + healthcheck
3. `backend` — Gunicorn/ Daphne + wait-for db/redis + migrate
4. `frontend` — Nginx سروینگ build (یا Vite dev در profile توسعه)

شبکهٔ داخلی؛ فقط frontend:80 و در صورت نیاز backend:8000 expose.

---

## ۱۰. تست

| لایه | ابزار |
|---|---|
| Backend | pytest + pytest-django + freezegun + mock SMS |
| Frontend | Vitest + Testing Library |
| E2E | Playwright (علیه compose یا local) |

معیار پذیرش مرحله: تست‌های همان مرحله واقعاً اجرا و سبز باشند.

---

## ۱۱. ابهامات و تصمیم‌های باز

موارد زیر قبل از کدنویسی گسترده بهتر است تأیید شوند:

1. **دامنهٔ استقرار SPA و API**  
   فرض فعلی: reverse-proxy هم‌منشأ (`/api` → backend) تا SameSite=Lax ساده بماند. آیا cross-origin جدا نیاز است؟

2. **مدل کاربر پیش‌فرض پروژهٔ میزبان**  
   فرض: این اپ `AUTH_USER_MODEL = 'authentication.User'` را معرفی می‌کند. آیا باید از ابتدا AbstractUser با فیلدهای اختیاری name/email هم داشته باشیم؟

3. **محیط توسعه بدون کاوه‌نگار**  
   فرض: `SMS_PROVIDER=console` برای چاپ کد در لاگ توسعه (نه production) + mock در تست. تأیید؟

4. **طول و الفبای OTP**  
   فرض: ۶ رقم عددی.

5. **پس از ثبت‌نام**  
   فرض: ورود خودکار به نشست + امکان رد کردن «تعیین رمز» و ورود بعدی با OTP.

اگر خلاف این فرض‌ها مدنظر است، قبل از مرحلهٔ ۲ اعلام کنید.
