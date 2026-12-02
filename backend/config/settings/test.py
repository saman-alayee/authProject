"""Test settings — fast, isolated, no external services."""
from __future__ import annotations

from .base import *  # noqa: F403
from .base import BASE_DIR

DEBUG = True
SECRET_KEY = "test-secret-key"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "test_db.sqlite3",
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "auth-test",
    }
}

SESSION_ENGINE = "django.contrib.sessions.backends.db"
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

AUTHENTICATION_SMS_PROVIDER = "console"
AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = False
AUTHENTICATION_OTP_PEPPER = "test-otp-pepper"
AUTHENTICATION_OTP_TTL_SECONDS = 300
AUTHENTICATION_OTP_MAX_ATTEMPTS = 5
AUTHENTICATION_OTP_RESEND_COOLDOWN_SECONDS = 60
AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_HOUR = 5
AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_DAY = 20
AUTHENTICATION_OTP_MAX_SENDS_PER_IP_HOUR = 20
AUTHENTICATION_OTP_MAX_SENDS_SITE_DAY = 5000
AUTHENTICATION_PASSWORD_MAX_FAILURES_PER_PHONE = 5
AUTHENTICATION_PASSWORD_MAX_FAILURES_PER_IP = 25
AUTHENTICATION_PASSWORD_LOCK_WINDOW_SECONDS = 900

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
