"""Production / Docker settings."""
from __future__ import annotations

from .base import *  # noqa: F403
from .base import env, env_bool

DEBUG = env_bool("DJANGO_DEBUG", False)
SESSION_COOKIE_SECURE = env_bool("SESSION_COOKIE_SECURE", False)
CSRF_COOKIE_SECURE = env_bool("CSRF_COOKIE_SECURE", False)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# Hybrid/console test OTP can stay on for staging; default off for pure kavenegar.
_SMS_PROVIDER = (env("SMS_PROVIDER", "hybrid") or "hybrid").lower()
AUTHENTICATION_SMS_PROVIDER = _SMS_PROVIDER
AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = env_bool(
    "SMS_DEBUG_EXPOSE_OTP",
    _SMS_PROVIDER in {"console", "hybrid"},
)
AUTHENTICATION_KAVENEGAR_OWNER_PHONES = env("KAVENEGAR_OWNER_PHONES", "")
