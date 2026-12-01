"""OTP send rate limiting — isolated from OTP orchestration."""
from __future__ import annotations

from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status

from apps.authentication.conf import AuthenticationSettings
from apps.authentication.constants import AuthErrorCode
from apps.authentication.utils.exceptions import AuthServiceError


class OTPRateLimiter:
    def __init__(self, settings: AuthenticationSettings) -> None:
        self.settings = settings

    def enforce_before_send(self, *, phone: str, purpose: str, ip_address: str | None) -> None:
        self._enforce_resend_cooldown(phone, purpose)
        self._enforce_hourly_caps(phone=phone, ip_address=ip_address)

    def mark_sent(self, *, phone: str, purpose: str, ip_address: str | None) -> None:
        # Store absolute expiry so remaining seconds work on caches without .ttl()
        # (e.g. LocMemCache used in tests / simple deploys).
        expires_at = timezone.now() + timedelta(seconds=self.settings.otp_resend_cooldown_seconds)
        cache.set(
            self._cooldown_key(phone, purpose),
            expires_at.isoformat(),
            timeout=self.settings.otp_resend_cooldown_seconds,
        )
        self._incr_hourly(self._phone_hour_key(phone))
        if ip_address:
            self._incr_hourly(self._ip_hour_key(ip_address))

    def clear_resend_cooldown(self, *, phone: str, purpose: str) -> None:
        cache.delete(self._cooldown_key(phone, purpose))

    def clear_all_resend_cooldowns(self, *, phone: str) -> None:
        """Drop cooldowns for every OTP purpose on this phone (e.g. after logout)."""
        for purpose in ("login", "register", "password_reset"):
            cache.delete(self._cooldown_key(phone, purpose))

    def get_resend_cooldown_remaining(self, *, phone: str, purpose: str) -> int:
        """Remaining seconds before a new SMS may be sent (0 if allowed now)."""
        key = self._cooldown_key(phone, purpose)
        raw = cache.get(key)
        if not raw:
            return 0

        expires_at = None
        if isinstance(raw, str):
            expires_at = parse_datetime(raw)
        if expires_at is not None:
            remaining = int((expires_at - timezone.now()).total_seconds())
            return max(0, remaining)

        # Legacy bool marker / unknown payload — fall back to cache TTL when available.
        ttl = cache.ttl(key) if hasattr(cache, "ttl") else None
        if isinstance(ttl, int) and ttl > 0:
            return ttl
        return self.settings.otp_resend_cooldown_seconds

    def _enforce_resend_cooldown(self, phone: str, purpose: str) -> None:
        retry_after = self.get_resend_cooldown_remaining(phone=phone, purpose=purpose)
        if retry_after > 0:
            raise AuthServiceError(
                AuthErrorCode.RATE_LIMITED,
                "لطفاً برای ارسال مجدد کمی صبر کنید.",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={"retryAfter": retry_after},
            )

    def _enforce_hourly_caps(self, *, phone: str, ip_address: str | None) -> None:
        phone_count = cache.get(self._phone_hour_key(phone), 0)
        if phone_count >= self.settings.otp_max_sends_per_phone_hour:
            raise AuthServiceError(
                AuthErrorCode.RATE_LIMITED,
                "سقف ارسال پیامک برای این شماره تکمیل شده است.",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if ip_address:
            ip_count = cache.get(self._ip_hour_key(ip_address), 0)
            if ip_count >= self.settings.otp_max_sends_per_ip_hour:
                raise AuthServiceError(
                    AuthErrorCode.RATE_LIMITED,
                    "سقف ارسال پیامک برای این آدرس تکمیل شده است.",
                    http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

    @staticmethod
    def _incr_hourly(key: str) -> None:
        cache.add(key, 0, timeout=3600)
        try:
            cache.incr(key)
        except ValueError:
            cache.set(key, 1, timeout=3600)

    @staticmethod
    def _cooldown_key(phone: str, purpose: str) -> str:
        return f"auth:otp:cooldown:{purpose}:{phone}"

    @staticmethod
    def _phone_hour_key(phone: str) -> str:
        return f"auth:otp:phone_hour:{phone}"

    @staticmethod
    def _ip_hour_key(ip_address: str) -> str:
        return f"auth:otp:ip_hour:{ip_address}"
