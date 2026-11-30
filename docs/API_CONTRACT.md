# قرارداد API احراز هویت

پایه: `/api/auth/`  
فرمت: JSON  
احراز هویت نشست: Cookie session  
CSRF: الزامی برای تمام متدهای ناامن (POST/PUT/PATCH/DELETE) به‌جز bootstrap اولیه در صورت پیکربندی صریح

---

## قرارداد پاسخ

### موفق

| فیلد | نوع | توضیح |
|---|---|---|
| success | `true` | |
| code | string | کد ماشین‌خوان |
| message | string | پیام کاربرپسند (فارسی) |
| data | object \| null | بار مفید |

### ناموفق

| فیلد | نوع | توضیح |
|---|---|---|
| success | `false` | |
| code | string | مثلاً `VALIDATION_ERROR` |
| message | string | |
| errors | object \| null | جزئیات فیلدی |
| data | object \| null | اطلاعات کمکی (مثلاً `retry_after`) |

### کدهای رایج

| code | HTTP | معنی |
|---|---|---|
| OK | 200 | عمومی |
| CREATED | 201 | منبع ایجاد شد |
| VALIDATION_ERROR | 400 | ورودی نامعتبر |
| UNAUTHENTICATED | 401 | نیاز به ورود |
| FORBIDDEN | 403 | CSRF یا عدم دسترسی |
| NOT_FOUND | 404 | یافت نشد |
| CONFLICT | 409 | تعارض (شماره تکراری) |
| RATE_LIMITED | 429 | محدودیت نرخ |
| OTP_INVALID | 400 | کد اشتباه |
| OTP_EXPIRED | 400 | منقضی |
| OTP_CONSUMED | 400 | قبلاً مصرف‌شده |
| ACCOUNT_EXISTS | 409 | حساب موجود |
| ACCOUNT_NOT_FOUND | 404 | حساب نیست |
| PASSWORD_NOT_SET | 400 | رمز تعریف نشده |
| SMS_PROVIDER_ERROR | 502 | خطای پیامک |

---

## ۱. GET `/api/auth/csrf/`

**احراز هویت:** خیر  
**هدف:** اطمینان از ست شدن CSRF cookie و برگرداندن توکن برای هدر `X-CSRFToken`

### پاسخ ۲۰۰

```json
{
  "success": true,
  "code": "OK",
  "message": "توکن CSRF آماده است.",
  "data": { "csrfToken": "..." }
}
```

---

## ۲. POST `/api/auth/check-phone/`

**احراز هویت:** خیر  
**Throttle:** متوسط بر اساس IP

### درخواست

```json
{ "phone": "09121234567" }
```

### پاسخ ۲۰۰ — حساب موجود

```json
{
  "success": true,
  "code": "OK",
  "message": "وضعیت شماره مشخص شد.",
  "data": {
    "phone": "09121234567",
    "exists": true,
    "hasPassword": true,
    "nextStep": "login_choice"
  }
}
```

### پاسخ ۲۰۰ — حساب جدید

```json
{
  "success": true,
  "code": "OK",
  "message": "وضعیت شماره مشخص شد.",
  "data": {
    "phone": "09121234567",
    "exists": false,
    "hasPassword": false,
    "nextStep": "register"
  }
}
```

`nextStep`: `register` | `login_choice` | `login_otp` | `login_password`

---

## ۳. POST `/api/auth/register/`

**احراز هویت:** خیر  
آغاز ثبت‌نام: اگر شماره آزاد باشد، OTP با purpose=`register` ارسال می‌شود.

### درخواست

```json
{ "phone": "09121234567" }
```

### پاسخ ۲۰۰

```json
{
  "success": true,
  "code": "OTP_SENT",
  "message": "کد تأیید ارسال شد.",
  "data": {
    "phone": "09121234567",
    "purpose": "register",
    "expiresIn": 300,
    "resendAvailableIn": 60
  }
}
```

### خطا ۴۰۹ — تکراری

```json
{
  "success": false,
  "code": "ACCOUNT_EXISTS",
  "message": "این شماره قبلاً ثبت شده است.",
  "errors": null,
  "data": { "nextStep": "login_choice" }
}
```

---

## ۴. POST `/api/auth/otp/send/`

**احراز هویت:** خیر (بسته به purpose ممکن است بعداً محدود شود)  
ارسال/ارسال مجدد OTP برای `login` یا سایر purposeهای مجاز عمومی.

### درخواست

```json
{
  "phone": "09121234567",
  "purpose": "login"
}
```

`purpose` مجاز عمومی: `login` | `password_reset`  
`register` از طریق `/register/`  
`phone_change` از طریق `/phone/change/`

### پاسخ ۲۰۰

مشابه `OTP_SENT` در register.

### خطا ۴۲۹

```json
{
  "success": false,
  "code": "RATE_LIMITED",
  "message": "لطفاً پس از مدتی دوباره تلاش کنید.",
  "errors": null,
  "data": { "retryAfter": 42 }
}
```

---

## ۵. POST `/api/auth/otp/verify/`

**احراز هویت:** خیر  
تأیید عمومی OTP؛ برای register پس از موفقیت حساب ساخته و نشست ایجاد می‌شود.

### درخواست

```json
{
  "phone": "09121234567",
  "purpose": "register",
  "otp": "123456"
}
```

### پاسخ ۲۰۰ — ثبت‌نام

```json
{
  "success": true,
  "code": "REGISTERED",
  "message": "حساب شما ایجاد شد.",
  "data": {
    "user": {
      "id": "…",
      "phone": "09121234567",
      "hasPassword": false
    },
    "nextStep": "set_password_optional"
  }
}
```

برای purposeهایی که ورود کامل نیستند، فقط `verified: true` برمی‌گردد (در این پروژه verify ثبت‌نام و login/otp مسیرهای اصلی هستند).

---

## ۶. POST `/api/auth/login/otp/`

**احراز هویت:** خیر

### درخواست

```json
{
  "phone": "09121234567",
  "otp": "123456"
}
```

رفتار: verify purpose=`login` + ایجاد نشست.

### پاسخ ۲۰۰

```json
{
  "success": true,
  "code": "LOGGED_IN",
  "message": "ورود موفق.",
  "data": {
    "user": {
      "id": "…",
      "phone": "09121234567",
      "hasPassword": true
    }
  }
}
```

---

## ۷. POST `/api/auth/login/password/`

**احراز هویت:** خیر

### درخواست

```json
{
  "phone": "09121234567",
  "password": "SecretPass!23"
}
```

### پاسخ ۲۰۰

مشابه `LOGGED_IN`.

### خطا ۴۰۰ — رمز اشتباه / تعریف‌نشده

کدهای `INVALID_CREDENTIALS` یا `PASSWORD_NOT_SET` بدون افشای جزئیات غیرضروری.

---

## ۸. POST `/api/auth/password/set/`

**احراز هویت:** بله  
فقط اگر هنوز رمز ست نشده.

### درخواست

```json
{
  "password": "SecretPass!23",
  "passwordConfirm": "SecretPass!23"
}
```

### پاسخ ۲۰۰

```json
{
  "success": true,
  "code": "PASSWORD_SET",
  "message": "رمز عبور تعیین شد.",
  "data": { "hasPassword": true }
}
```

---

## ۹. POST `/api/auth/password/change/`

**احراز هویت:** بله

### درخواست

```json
{
  "currentPassword": "OldPass!23",
  "newPassword": "NewPass!45",
  "newPasswordConfirm": "NewPass!45"
}
```

پس از موفقیت: افزایش `session_version` اختیاری (ابطال نشست‌های دیگر) — قابل تنظیم.

---

## ۱۰. POST `/api/auth/password/reset/`

**احراز هویت:** خیر

### درخواست

```json
{ "phone": "09121234567" }
```

ارسال OTP با purpose=`password_reset`. پاسخ همیشه خنثی از نظر افشای وجود حساب یا پیام یکسان کنترل‌شده (ترجیح امنیتی: اگر حساب نباشد هم پاسخ کلی، یا خطای صریح — **فرض پروژه:** خطای `ACCOUNT_NOT_FOUND` برای UX بهتر در محصول داخلی؛ در integration doc قابل تغییر به پاسخ خنثی).

---

## ۱۱. POST `/api/auth/password/reset/confirm/`

**احراز هویت:** خیر

### درخواست

```json
{
  "phone": "09121234567",
  "otp": "123456",
  "newPassword": "NewPass!45",
  "newPasswordConfirm": "NewPass!45"
}
```

رفتار: مصرف OTP + set password + login نشست.

---

## ۱۲. POST `/api/auth/phone/change/`

**احراز هویت:** بله

### درخواست

```json
{ "newPhone": "09351234567" }
```

OTP به شمارهٔ جدید با purpose=`phone_change` و payload شامل شماره جدید.

---

## ۱۳. POST `/api/auth/phone/change/confirm/`

**احراز هویت:** بله

### درخواست

```json
{
  "newPhone": "09351234567",
  "otp": "123456"
}
```

---

## ۱۴. GET `/api/auth/me/`

**احراز هویت:** بله

### پاسخ ۲۰۰

```json
{
  "success": true,
  "code": "OK",
  "message": "اطلاعات کاربر.",
  "data": {
    "user": {
      "id": "…",
      "phone": "09121234567",
      "hasPassword": true
    }
  }
}
```

---

## ۱۵. POST `/api/auth/logout/`

**احراز هویت:** بله (اگر نشست نباشد هم ۲۰۰ ایدمپوتنت قابل قبول)

### پاسخ ۲۰۰

```json
{
  "success": true,
  "code": "LOGGED_OUT",
  "message": "خروج انجام شد.",
  "data": null
}
```

---

## محدودیت نرخ (خلاصه برای مستند Swagger)

| گروه | پیش‌فرض |
|---|---|
| check-phone | ۳۰ / دقیقه / IP |
| otp send / register / reset | هم‌تراز سقف OTP سرویس |
| login password | ۱۰ / دقیقه / IP |
| authenticated mutations | ۶۰ / دقیقه / user |

مقادیر از settings قابل تغییرند.

---

## هدرهای الزامی کلاینت

```http
Content-Type: application/json
X-CSRFToken: <token>
Cookie: sessionid=…; csrftoken=…
```

CORS: فقط در صورت جدا بودن origin؛ ترجیح reverse-proxy هم‌منشأ.
