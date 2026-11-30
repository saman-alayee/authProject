"""Local development settings."""
from __future__ import annotations

from .base import *  # noqa: F403
from .base import BASE_DIR, env, env_bool

DEBUG = True

# SQLite fallback when USE_SQLITE=1 (convenient for unit tests / offline local work)
if env_bool("USE_SQLITE", True) and not env_bool("USE_POSTGRES", False):
    DATABASES = {  # noqa: F405
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
    # FileBasedCache is shared across gunicorn workers (unlike LocMem).
    CACHES = {  # noqa: F405
        "default": {
            "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
            "LOCATION": str(BASE_DIR / ".cache"),
        }
    }
    SESSION_ENGINE = "django.contrib.sessions.backends.db"

SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Hybrid: real Kavenegar SMS for owner phones, console test + debugOtp for others.
AUTHENTICATION_SMS_PROVIDER = env("SMS_PROVIDER", "hybrid") or "hybrid"
AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = env_bool("SMS_DEBUG_EXPOSE_OTP", True)
AUTHENTICATION_KAVENEGAR_OWNER_PHONES = env("KAVENEGAR_OWNER_PHONES", "09051770091")
