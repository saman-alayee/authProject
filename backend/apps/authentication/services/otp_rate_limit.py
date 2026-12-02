"""OTP send rate limiting — isolated from OTP orchestration.

Uses sliding/calendar windows stored as plain cache values so limits work on
FileBasedCache (gunicorn workers) where cache.incr() is unavailable.
"""
from __future__ import annotations

from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone
from rest_framework import status

from apps.authentication.conf import AuthenticationSettings
from apps.authentication.constants import AuthErrorCode
from apps.authentication.services.rate_window import (
    calendar_day_count,
    calendar_day_incr,
    get_lock_until,
    set_lock_until,
    site_day_key,
    sliding_record,
    sliding_count,
)
from apps.authentication.utils.exceptions import AuthServiceError


class OTPRateLimiter:
    HOUR_SECONDS = 3600
    DAY_SECONDS = 24 * 3600

    def __init__(self, settings: AuthenticationSettings) -> None:
        self.settings = settings

    def enforce_before_send(self, *, phone: str, purpose: str, ip_address: str | None) -> None:
        self._enforce_resend_cooldown(phone, purpose)
        self._enforce_phone_hour(phone)
        self._enforce_phone_day(phone)
        self._enforce_site_day()
        if ip_address:
            self._enforce_ip_hour(ip_address)

    def mark_sent(self, *, phone: str, purpose: str, ip_address: str | None) -> None:
        # Store absolute expiry so remaining seconds work on caches without .ttl()
        expires_at = timezone.now() + timedelta(seconds=self.settings.otp_resend_cooldown_seconds)
        set_lock_until(self._cooldown_key(phone, purpose), expires_at)

        sliding_record(
            self._phone_hour_key(phone),
            window_seconds=self.HOUR_SECONDS,
        )
        sliding_record(
            self._phone_day_key(phone),
            window_seconds=self.DAY_SECONDS,
        )
        day_key, ttl = site_day_key("auth:otp:site_day")
        calendar_day_incr(day_key, ttl_seconds=ttl)
        if ip_address:
            sliding_record(
                self._ip_hour_key(ip_address),
                window_seconds=self.HOUR_SECONDS,
            )

    def clear_resend_cooldown(self, *, phone: str, purpose: str) -> None:
        cache.delete(self._cooldown_key(phone, purpose))

    def clear_all_resend_cooldowns(self, *, phone: str) -> None:
        """Drop cooldowns for every OTP purpose on this phone (e.g. after logout)."""
        for purpose in ("login", "register", "password_reset", "phone_change"):
            cache.delete(self._cooldown_key(phone, purpose))

    def get_resend_cooldown_remaining(self, *, phone: str, purpose: str) -> int:
        """Remaining seconds before a new SMS may be sent (0 if allowed now)."""
        until = get_lock_until(self._cooldown_key(phone, purpose))
        if until is None:
            # Legacy payload compatibility (bool / raw list should not appear).
            raw = cache.get(self._cooldown_key(phone, purpose))
            if not raw:
                return 0
            return self.settings.otp_resend_cooldown_seconds
        remaining = int((until - timezone.now()).total_seconds())
        return max(0, remaining)

    def _enforce_resend_cooldown(self, phone: str, purpose: str) -> None:
        retry_after = self.get_resend_cooldown_remaining(phone=phone, purpose=purpose)
        if retry_after > 0:
            raise AuthServiceError(
                AuthErrorCode.RATE_LIMITED,
                "لطفاً برای ارسال مجدد کمی صبر کنید.",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={"retryAfter": retry_after},
            )

    def _enforce_phone_hour(self, phone: str) -> None:
        limit = self.settings.otp_max_sends_per_phone_hour
        count = sliding_count(self._phone_hour_key(phone), window_seconds=self.HOUR_SECONDS)
        if count >= limit:
            raise AuthServiceError(
                AuthErrorCode.RATE_LIMITED,
                "سقف ارسال پیامک برای این شماره در ۶۰ دقیقهٔ اخیر تکمیل شده است. لطفاً بعداً تلاش کنید.",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={"limit": limit, "windowSeconds": self.HOUR_SECONDS},
            )

    def _enforce_phone_day(self, phone: str) -> None:
        limit = self.settings.otp_max_sends_per_phone_day
        count = sliding_count(self._phone_day_key(phone), window_seconds=self.DAY_SECONDS)
        if count >= limit:
            raise AuthServiceError(
                AuthErrorCode.RATE_LIMITED,
                "سقف روزانه ارسال پیامک برای این شماره تکمیل شده است.",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={"limit": limit, "windowSeconds": self.DAY_SECONDS},
            )

    def _enforce_ip_hour(self, ip_address: str) -> None:
        limit = self.settings.otp_max_sends_per_ip_hour
        count = sliding_count(self._ip_hour_key(ip_address), window_seconds=self.HOUR_SECONDS)
        if count >= limit:
            raise AuthServiceError(
                AuthErrorCode.RATE_LIMITED,
                "سقف ارسال پیامک برای این آدرس در ۶۰ دقیقهٔ اخیر تکمیل شده است.",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={"limit": limit, "windowSeconds": self.HOUR_SECONDS},
            )

    def _enforce_site_day(self) -> None:
        limit = self.settings.otp_max_sends_site_day
        if limit <= 0:
            return
        day_key, _ttl = site_day_key("auth:otp:site_day")
        count = calendar_day_count(day_key)
        if count >= limit:
            raise AuthServiceError(
                AuthErrorCode.RATE_LIMITED,
                "سقف روزانه ارسال پیامک سامانه تکمیل شده است. لطفاً فردا دوباره تلاش کنید.",
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={"limit": limit, "scope": "site_day"},
            )

    @staticmethod
    def _cooldown_key(phone: str, purpose: str) -> str:
        return f"auth:otp:cooldown:{purpose}:{phone}"

    @staticmethod
    def _phone_hour_key(phone: str) -> str:
        return f"auth:otp:phone_hour:{phone}"

    @staticmethod
    def _phone_day_key(phone: str) -> str:
        return f"auth:otp:phone_day:{phone}"

    @staticmethod
    def _ip_hour_key(ip_address: str) -> str:
        return f"auth:otp:ip_hour:{ip_address}"


__all__ = ["OTPRateLimiter"]
