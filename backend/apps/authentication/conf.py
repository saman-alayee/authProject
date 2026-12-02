"""Typed configuration bridge for the reusable authentication app.

Host projects configure via Django settings prefixed with AUTHENTICATION_.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from django.conf import settings


def _get(name: str, default: Any = None) -> Any:
    return getattr(settings, f"AUTHENTICATION_{name}", default)


@dataclass(frozen=True, slots=True)
class AuthenticationSettings:
    otp_length: int
    otp_ttl_seconds: int
    otp_max_attempts: int
    otp_resend_cooldown_seconds: int
    otp_max_sends_per_phone_hour: int
    otp_max_sends_per_phone_day: int
    otp_max_sends_per_ip_hour: int
    otp_max_sends_site_day: int
    password_max_failures_per_phone: int
    password_max_failures_per_ip: int
    password_lock_window_seconds: int
    otp_pepper: str
    invalidate_other_sessions_on_password_change: bool
    sms_provider: str
    sms_debug_expose_otp: bool
    sms_templates: dict[str, str]
    kavenegar_api_key: str
    kavenegar_sender: str
    kavenegar_mode: str
    kavenegar_message_template: str
    kavenegar_owner_phones: frozenset[str]

    @property
    def kavenegar_templates(self) -> dict[str, str]:
        """Backward-compatible alias for older call sites."""
        return self.sms_templates


def _parse_owner_phones(raw: object) -> frozenset[str]:
    from apps.authentication.adapters.sms.hybrid import normalize_owner_phones

    if raw is None:
        return frozenset()
    if isinstance(raw, (list, tuple, set, frozenset)):
        return normalize_owner_phones(tuple(str(item) for item in raw))
    return normalize_owner_phones(str(raw))


@lru_cache(maxsize=1)
def get_auth_settings() -> AuthenticationSettings:
    templates = _get(
        "SMS_TEMPLATES",
        None,
    ) or _get(
        "KAVENEGAR_TEMPLATES",
        {
            "register": "verify",
            "login": "verify",
            "password_reset": "verify",
            "phone_change": "verify",
        },
    )
    sms_provider = str(_get("SMS_PROVIDER", "console")).lower()
    expose_default = bool(
        getattr(settings, "DEBUG", False)
        and sms_provider in {"console", "hybrid"}
    )
    return AuthenticationSettings(
        otp_length=int(_get("OTP_LENGTH", 6)),
        otp_ttl_seconds=int(_get("OTP_TTL_SECONDS", 300)),
        otp_max_attempts=int(_get("OTP_MAX_ATTEMPTS", 5)),
        otp_resend_cooldown_seconds=int(_get("OTP_RESEND_COOLDOWN_SECONDS", 120)),
        otp_max_sends_per_phone_hour=int(_get("OTP_MAX_SENDS_PER_PHONE_HOUR", 5)),
        otp_max_sends_per_phone_day=int(_get("OTP_MAX_SENDS_PER_PHONE_DAY", 20)),
        otp_max_sends_per_ip_hour=int(_get("OTP_MAX_SENDS_PER_IP_HOUR", 20)),
        otp_max_sends_site_day=int(_get("OTP_MAX_SENDS_SITE_DAY", 5000)),
        password_max_failures_per_phone=int(_get("PASSWORD_MAX_FAILURES_PER_PHONE", 5)),
        password_max_failures_per_ip=int(_get("PASSWORD_MAX_FAILURES_PER_IP", 25)),
        password_lock_window_seconds=int(_get("PASSWORD_LOCK_WINDOW_SECONDS", 900)),
        otp_pepper=str(_get("OTP_PEPPER", settings.SECRET_KEY)),
        invalidate_other_sessions_on_password_change=bool(
            _get("INVALIDATE_OTHER_SESSIONS_ON_PASSWORD_CHANGE", True)
        ),
        sms_provider=sms_provider,
        sms_debug_expose_otp=bool(_get("SMS_DEBUG_EXPOSE_OTP", expose_default)),
        sms_templates=dict(templates),
        kavenegar_api_key=str(_get("KAVENEGAR_API_KEY", "")),
        kavenegar_sender=str(_get("KAVENEGAR_SENDER", "")),
        kavenegar_mode=str(_get("KAVENEGAR_MODE", "sms") or "sms").lower(),
        kavenegar_message_template=str(
            _get("KAVENEGAR_MESSAGE_TEMPLATE", "تست کد تأیید شما: {code}")
        ),
        kavenegar_owner_phones=_parse_owner_phones(_get("KAVENEGAR_OWNER_PHONES", "")),
    )


def clear_auth_settings_cache() -> None:
    get_auth_settings.cache_clear()
