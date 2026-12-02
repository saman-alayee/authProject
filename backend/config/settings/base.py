"""Shared Django settings for the sample host project."""
from __future__ import annotations

import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ENV = BASE_DIR.parent / ".env"
BACKEND_ENV = BASE_DIR / ".env"

# Load repo .env first, then backend/.env (backend values win on conflict).
if REPO_ENV.exists():
    load_dotenv(REPO_ENV, override=False)
if BACKEND_ENV.exists():
    load_dotenv(BACKEND_ENV, override=True)


def env(key: str, default: str | None = None) -> str | None:
    return os.environ.get(key, default)


def env_bool(key: str, default: bool = False) -> bool:
    value = env(key)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(key: str, default: int) -> int:
    value = env(key)
    if value is None or value == "":
        return default
    return int(value)


def env_list(key: str, default: str = "") -> list[str]:
    raw = env(key, default) or ""
    return [item.strip() for item in raw.split(",") if item.strip()]


SECRET_KEY = env("DJANGO_SECRET_KEY", "insecure-dev-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
    "apps.authentication",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.authentication.middleware.session_version.SessionVersionMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("POSTGRES_DB", "authdb"),
        "USER": env("POSTGRES_USER", "authuser"),
        "PASSWORD": env("POSTGRES_PASSWORD", "authpass"),
        "HOST": env("POSTGRES_HOST", "localhost"),
        "PORT": env("POSTGRES_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "authentication.User"

# Keep in sync with frontend/src/auth/utils/passwordRules.ts
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "apps.authentication.validators.MinimumLengthPasswordValidator",
        "OPTIONS": {"min_length": 8},
    },
    {"NAME": "apps.authentication.validators.LetterAndDigitValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Compressed (non-manifest) avoids hard 500s when a hashed file is missing after deploy.
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REDIS_URL = env("REDIS_URL", "redis://localhost:6379/0")
CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": REDIS_URL,
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    }
}

SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "default"
SESSION_COOKIE_NAME = "sessionid"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", False)
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = env_int("AUTH_SESSION_AGE_SECONDS", int(timedelta(days=14).total_seconds()))

CSRF_COOKIE_NAME = "csrftoken"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", False)
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = env_list(
    "CSRF_TRUSTED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
CORS_ALLOW_CREDENTIALS = True

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.authentication.authentication.CSRFSessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "auth_check_phone": "30/min",
        # Keep above business SMS caps so phone-hour/day messages surface first.
        "auth_otp": "60/min",
        # Secondary flood control; business lock is 5 failures / 15 minutes.
        "auth_login_password": "60/min",
        "auth_authenticated": "60/min",
    },
    "EXCEPTION_HANDLER": "apps.authentication.utils.exceptions.custom_exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Authentication API",
    "DESCRIPTION": "Reusable phone-based authentication module",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# --- Authentication app settings (read via apps.authentication.conf) ---
AUTHENTICATION_OTP_LENGTH = env_int("OTP_LENGTH", 6)
AUTHENTICATION_OTP_TTL_SECONDS = env_int("OTP_TTL_SECONDS", 300)
AUTHENTICATION_OTP_MAX_ATTEMPTS = env_int("OTP_MAX_ATTEMPTS", 5)
AUTHENTICATION_OTP_RESEND_COOLDOWN_SECONDS = env_int("OTP_RESEND_COOLDOWN_SECONDS", 120)
AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_HOUR = env_int("OTP_MAX_SENDS_PER_PHONE_HOUR", 5)
AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_DAY = env_int("OTP_MAX_SENDS_PER_PHONE_DAY", 20)
AUTHENTICATION_OTP_MAX_SENDS_PER_IP_HOUR = env_int("OTP_MAX_SENDS_PER_IP_HOUR", 20)
AUTHENTICATION_OTP_MAX_SENDS_SITE_DAY = env_int("OTP_MAX_SENDS_SITE_DAY", 5000)
AUTHENTICATION_PASSWORD_MAX_FAILURES_PER_PHONE = env_int("PASSWORD_MAX_FAILURES_PER_PHONE", 5)
AUTHENTICATION_PASSWORD_MAX_FAILURES_PER_IP = env_int("PASSWORD_MAX_FAILURES_PER_IP", 25)
AUTHENTICATION_PASSWORD_LOCK_WINDOW_SECONDS = env_int("PASSWORD_LOCK_WINDOW_SECONDS", 900)
AUTHENTICATION_OTP_PEPPER = env("OTP_PEPPER", SECRET_KEY)
AUTHENTICATION_INVALIDATE_OTHER_SESSIONS_ON_PASSWORD_CHANGE = env_bool(
    "AUTH_INVALIDATE_OTHER_SESSIONS_ON_PASSWORD_CHANGE",
    True,
)

AUTHENTICATION_SMS_PROVIDER = env("SMS_PROVIDER", "console")
# When True (default in DEBUG + console/hybrid), OTP is returned as debugOtp in API for test routes.
_SMS_PROVIDER_NAME = (env("SMS_PROVIDER", "console") or "console").lower()
AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = env_bool(
    "SMS_DEBUG_EXPOSE_OTP",
    DEBUG and _SMS_PROVIDER_NAME in {"console", "hybrid"},
)
AUTHENTICATION_KAVENEGAR_API_KEY = env("KAVENEGAR_API_KEY", "")
AUTHENTICATION_KAVENEGAR_SENDER = env("KAVENEGAR_SENDER", "")
# sms = plain sms/send (needs sender). verify = verify/lookup (needs panel template).
AUTHENTICATION_KAVENEGAR_MODE = (env("KAVENEGAR_MODE", "sms") or "sms").lower()
AUTHENTICATION_KAVENEGAR_MESSAGE_TEMPLATE = env(
    "KAVENEGAR_MESSAGE_TEMPLATE",
    "تست کد تأیید شما: {code}",
)
# Comma-separated phones that receive real Kavenegar SMS when SMS_PROVIDER=hybrid.
AUTHENTICATION_KAVENEGAR_OWNER_PHONES = env("KAVENEGAR_OWNER_PHONES", "")
AUTHENTICATION_SMS_TEMPLATES = {
    "register": env("KAVENEGAR_REGISTER_TEMPLATE", "verify"),
    "login": env("KAVENEGAR_LOGIN_TEMPLATE", "verify"),
    "password_reset": env("KAVENEGAR_PASSWORD_RESET_TEMPLATE", "verify"),
    "phone_change": env("KAVENEGAR_PHONE_CHANGE_TEMPLATE", "verify"),
}
# Backward-compatible alias
AUTHENTICATION_KAVENEGAR_TEMPLATES = AUTHENTICATION_SMS_TEMPLATES

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{asctime}] {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "loggers": {
        "apps.authentication": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
