from __future__ import annotations

from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpRequest
from django.utils import timezone
from rest_framework import status

from apps.authentication.conf import get_auth_settings
from apps.authentication.models import OTPPurpose, User
from apps.authentication.selectors.users import get_user_by_phone
from apps.authentication.services.audit import record_audit
from apps.authentication.services.base import OTPBackedService
from apps.authentication.services.otp import OTPSendResult, OTPService
from apps.authentication.services.phone import PhoneService
from apps.authentication.services.session import SessionService
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.request import get_client_ip


class PasswordService(OTPBackedService):
    def __init__(self, otp_service: OTPService | None = None) -> None:
        super().__init__(otp_service)
        self.settings = get_auth_settings()

    def set_password(
        self,
        *,
        user: User,
        password: str,
        password_confirm: str,
        request: HttpRequest | None = None,
    ) -> User:
        if user.has_password:
            raise AuthServiceError(
                "PASSWORD_ALREADY_SET",
                "رمز عبور قبلاً تعیین شده است. از تغییر رمز استفاده کنید.",
            )
        self._validate_pair(password, password_confirm, user=user)
        user.set_password(password)
        user.password_set_at = timezone.now()
        user.save(update_fields=["password", "password_set_at"])
        if request is not None:
            update_session_auth_hash(request, user)
            SessionService.sync_session_version(request, user)
        record_audit(
            event_type="password_set",
            phone=user.phone,
            user=user,
            success=True,
        )
        return user

    def change_password(
        self,
        *,
        user: User,
        current_password: str,
        new_password: str,
        new_password_confirm: str,
        request: HttpRequest,
    ) -> User:
        if not user.check_password(current_password):
            raise AuthServiceError(
                "INVALID_CREDENTIALS",
                "رمز عبور فعلی نادرست است.",
                errors={"currentPassword": ["رمز عبور فعلی نادرست است."]},
            )
        self._validate_pair(new_password, new_password_confirm, user=user)
        user.set_password(new_password)
        user.password_set_at = timezone.now()
        user.save(update_fields=["password", "password_set_at"])
        update_session_auth_hash(request, user)
        if self.settings.invalidate_other_sessions_on_password_change:
            user.bump_session_version()
        request.session.cycle_key()
        SessionService.sync_session_version(request, user)
        record_audit(
            event_type="password_changed",
            phone=user.phone,
            user=user,
            success=True,
            ip_address=get_client_ip(request),
        )
        return user

    def start_reset(self, *, raw_phone: str, request: HttpRequest) -> OTPSendResult:
        phone = PhoneService.normalize(raw_phone)
        user = get_user_by_phone(phone)
        if user is None:
            raise AuthServiceError(
                "ACCOUNT_NOT_FOUND",
                "حسابی با این شماره یافت نشد.",
                http_status=status.HTTP_404_NOT_FOUND,
            )
        return self.otp_service.send(
            phone=phone,
            purpose=OTPPurpose.PASSWORD_RESET,
            ip_address=get_client_ip(request),
        )

    def confirm_reset(
        self,
        *,
        raw_phone: str,
        otp: str,
        new_password: str,
        new_password_confirm: str,
        request: HttpRequest,
    ) -> User:
        phone = PhoneService.normalize(raw_phone)
        user = get_user_by_phone(phone)
        if user is None:
            raise AuthServiceError(
                "ACCOUNT_NOT_FOUND",
                "حسابی با این شماره یافت نشد.",
                http_status=status.HTTP_404_NOT_FOUND,
            )
        self.otp_service.verify(
            phone=phone,
            purpose=OTPPurpose.PASSWORD_RESET,
            otp=otp,
            ip_address=get_client_ip(request),
        )
        self._validate_pair(new_password, new_password_confirm, user=user)
        user.set_password(new_password)
        user.password_set_at = timezone.now()
        user.save(update_fields=["password", "password_set_at"])
        if self.settings.invalidate_other_sessions_on_password_change:
            user.bump_session_version()
        SessionService.create_session(request, user)
        record_audit(
            event_type="password_reset",
            phone=phone,
            user=user,
            success=True,
            ip_address=get_client_ip(request),
        )
        return user

    @staticmethod
    def _validate_pair(password: str, password_confirm: str, *, user: User) -> None:
        if password != password_confirm:
            raise AuthServiceError(
                "VALIDATION_ERROR",
                "تکرار رمز عبور مطابقت ندارد.",
                errors={"passwordConfirm": ["تکرار رمز عبور مطابقت ندارد."]},
            )
        try:
            validate_password(password, user=user)
        except DjangoValidationError as exc:
            raise AuthServiceError(
                "VALIDATION_ERROR",
                "رمز عبور انتخاب‌شده قابل قبول نیست.",
                errors={"password": list(exc.messages)},
            ) from exc
