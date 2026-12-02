"""Password-login attempt limits (phone + IP). OTP login is unaffected."""
from __future__ import annotations

from datetime import timedelta

from django.utils import timezone
from rest_framework import status

from apps.authentication.conf import AuthenticationSettings, get_auth_settings
from apps.authentication.constants import AuthErrorCode
from apps.authentication.services.rate_window import (
    clear_keys,
    format_tehran_hm,
    get_lock_until,
    set_lock_until,
    sliding_record,
)
from apps.authentication.utils.exceptions import AuthServiceError


class PasswordLoginRateLimiter:
    def __init__(self, settings: AuthenticationSettings | None = None) -> None:
        self.settings = settings or get_auth_settings()

    def enforce_allowed(self, *, phone: str, ip_address: str | None) -> None:
        phone_until = get_lock_until(self._phone_lock_key(phone))
        if phone_until is not None and phone_until > timezone.now():
            raise AuthServiceError(
                AuthErrorCode.PASSWORD_LOCKED,
                self._phone_lock_message(phone_until),
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={
                    "unlockAt": phone_until.isoformat(),
                    "unlockAtLocal": format_tehran_hm(phone_until),
                    "scope": "phone",
                },
            )

        if ip_address:
            ip_until = get_lock_until(self._ip_lock_key(ip_address))
            if ip_until is not None and ip_until > timezone.now():
                raise AuthServiceError(
                    AuthErrorCode.PASSWORD_LOCKED,
                    self._ip_lock_message(ip_until),
                    http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                    data={
                        "unlockAt": ip_until.isoformat(),
                        "unlockAtLocal": format_tehran_hm(ip_until),
                        "scope": "ip",
                    },
                )

    def record_failure(self, *, phone: str, ip_address: str | None) -> AuthServiceError:
        """Record a failed password attempt and return the error to raise."""
        window = self.settings.password_lock_window_seconds
        phone_count = sliding_record(
            self._phone_fail_key(phone),
            window_seconds=window,
        )
        phone_limit = self.settings.password_max_failures_per_phone
        if phone_count >= phone_limit:
            until = timezone.now() + timedelta(seconds=window)
            set_lock_until(self._phone_lock_key(phone), until)
            return AuthServiceError(
                AuthErrorCode.PASSWORD_LOCKED,
                self._phone_lock_message(until),
                http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                data={
                    "unlockAt": until.isoformat(),
                    "unlockAtLocal": format_tehran_hm(until),
                    "scope": "phone",
                },
            )

        if ip_address:
            ip_count = sliding_record(
                self._ip_fail_key(ip_address),
                window_seconds=window,
            )
            ip_limit = self.settings.password_max_failures_per_ip
            if ip_count >= ip_limit:
                until = timezone.now() + timedelta(seconds=window)
                set_lock_until(self._ip_lock_key(ip_address), until)
                return AuthServiceError(
                    AuthErrorCode.PASSWORD_LOCKED,
                    self._ip_lock_message(until),
                    http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                    data={
                        "unlockAt": until.isoformat(),
                        "unlockAtLocal": format_tehran_hm(until),
                        "scope": "ip",
                    },
                )

        return AuthServiceError(
            AuthErrorCode.INVALID_CREDENTIALS,
            "شماره موبایل یا رمز عبور نادرست است.",
        )

    def clear_phone_failures(self, *, phone: str) -> None:
        clear_keys(self._phone_fail_key(phone), self._phone_lock_key(phone))

    @staticmethod
    def _phone_lock_message(until) -> str:
        hm = format_tehran_hm(until)
        return (
            "تلاش‌های ورود با رمز عبور به حد مجاز رسیده است. "
            f"از ساعت {hm} می‌توانید دوباره رمز را امتحان کنید، "
            "یا همین حالا با کد یکبار مصرف پیامکی وارد شوید."
        )

    @staticmethod
    def _ip_lock_message(until) -> str:
        hm = format_tehran_hm(until)
        return (
            "تلاش‌های ورود با رمز عبور از این دستگاه به حد مجاز رسیده است. "
            f"از ساعت {hm} می‌توانید دوباره رمز را امتحان کنید، "
            "یا همین حالا با کد یکبار مصرف پیامکی وارد شوید."
        )

    @staticmethod
    def _phone_fail_key(phone: str) -> str:
        return f"auth:password:fail:phone:{phone}"

    @staticmethod
    def _phone_lock_key(phone: str) -> str:
        return f"auth:password:lock:phone:{phone}"

    @staticmethod
    def _ip_fail_key(ip_address: str) -> str:
        return f"auth:password:fail:ip:{ip_address}"

    @staticmethod
    def _ip_lock_key(ip_address: str) -> str:
        return f"auth:password:lock:ip:{ip_address}"
