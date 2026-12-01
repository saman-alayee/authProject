from __future__ import annotations

from datetime import timedelta

from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import HttpRequest
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status

from apps.authentication.conf import get_auth_settings
from apps.authentication.constants import AuthErrorCode, AuthNextStep
from apps.authentication.models import OTPPurpose, User
from apps.authentication.selectors.users import get_user_by_phone
from apps.authentication.services.audit import record_audit
from apps.authentication.services.base import OTPBackedService
from apps.authentication.services.otp import OTPSendResult, OTPService
from apps.authentication.services.phone import PhoneService
from apps.authentication.services.session import SessionService
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.phone import to_english_digits
from apps.authentication.utils.request import get_client_ip

PASSWORD_RESET_SESSION_KEY = "password_reset_verified"
PASSWORD_RESET_WINDOW_SECONDS = 900  # 15 minutes after OTP verify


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
        password = self._validate_pair(password, password_confirm, user=user)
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
        current_password = to_english_digits(current_password)
        if not user.check_password(current_password):
            raise AuthServiceError(
                "INVALID_CREDENTIALS",
                "رمز عبور فعلی نادرست است.",
                errors={"currentPassword": ["رمز عبور فعلی نادرست است."]},
            )
        new_password = self._validate_pair(new_password, new_password_confirm, user=user)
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

    def start_reset(
        self,
        *,
        raw_phone: str,
        request: HttpRequest,
        force_new: bool = False,
    ) -> OTPSendResult:
        phone = PhoneService.normalize(raw_phone)
        user = get_user_by_phone(phone)
        if user is None:
            raise AuthServiceError(
                AuthErrorCode.ACCOUNT_NOT_FOUND,
                "حسابی با این شماره یافت نشد.",
                http_status=status.HTTP_404_NOT_FOUND,
            )
        self.clear_reset_session(request)
        return self.otp_service.send(
            phone=phone,
            purpose=OTPPurpose.PASSWORD_RESET,
            ip_address=get_client_ip(request),
            force_new=force_new,
        )

    def verify_reset_otp(
        self,
        *,
        raw_phone: str,
        otp: str,
        request: HttpRequest,
    ) -> str:
        """Verify SMS OTP first; only then allow the new-password step."""
        phone = PhoneService.normalize(raw_phone)
        user = get_user_by_phone(phone)
        if user is None:
            raise AuthServiceError(
                AuthErrorCode.ACCOUNT_NOT_FOUND,
                "حسابی با این شماره یافت نشد.",
                http_status=status.HTTP_404_NOT_FOUND,
            )
        self.otp_service.verify(
            phone=phone,
            purpose=OTPPurpose.PASSWORD_RESET,
            otp=otp,
            ip_address=get_client_ip(request),
        )
        expires_at = timezone.now() + timedelta(seconds=PASSWORD_RESET_WINDOW_SECONDS)
        request.session[PASSWORD_RESET_SESSION_KEY] = {
            "phone": phone,
            "expires_at": expires_at.isoformat(),
        }
        request.session.modified = True
        record_audit(
            event_type="otp_verified",
            phone=phone,
            user=user,
            success=True,
            ip_address=get_client_ip(request),
            metadata={"purpose": OTPPurpose.PASSWORD_RESET, "next": AuthNextStep.SET_NEW_PASSWORD},
        )
        return phone

    def confirm_reset(
        self,
        *,
        new_password: str,
        new_password_confirm: str,
        request: HttpRequest,
    ) -> User:
        phone = self._require_reset_session(request)
        user = get_user_by_phone(phone)
        if user is None:
            self.clear_reset_session(request)
            raise AuthServiceError(
                AuthErrorCode.ACCOUNT_NOT_FOUND,
                "حسابی با این شماره یافت نشد.",
                http_status=status.HTTP_404_NOT_FOUND,
            )
        new_password = self._validate_pair(new_password, new_password_confirm, user=user)
        user.set_password(new_password)
        user.password_set_at = timezone.now()
        user.save(update_fields=["password", "password_set_at"])
        if self.settings.invalidate_other_sessions_on_password_change:
            user.bump_session_version()
        self.clear_reset_session(request)
        SessionService.ensure_can_authenticate(request, phone)
        SessionService.create_session(request, user)
        record_audit(
            event_type="password_reset",
            phone=phone,
            user=user,
            success=True,
            ip_address=get_client_ip(request),
        )
        return user

    def _require_reset_session(self, request: HttpRequest) -> str:
        payload = request.session.get(PASSWORD_RESET_SESSION_KEY)
        if not isinstance(payload, dict):
            raise AuthServiceError(
                AuthErrorCode.RESET_SESSION_EXPIRED,
                "تغییر رمز عبور و ورود انجام نشد",
                http_status=status.HTTP_401_UNAUTHORIZED,
                data={"nextStep": "login"},
            )
        phone = str(payload.get("phone") or "")
        expires_raw = str(payload.get("expires_at") or "")
        expires_at = parse_datetime(expires_raw)
        if expires_at is not None and timezone.is_naive(expires_at):
            expires_at = timezone.make_aware(expires_at, timezone.get_current_timezone())
        if not phone or expires_at is None or timezone.now() >= expires_at:
            self.clear_reset_session(request)
            raise AuthServiceError(
                AuthErrorCode.RESET_SESSION_EXPIRED,
                "تغییر رمز عبور و ورود انجام نشد",
                http_status=status.HTTP_401_UNAUTHORIZED,
                data={"nextStep": "login"},
            )
        return phone

    @staticmethod
    def clear_reset_session(request: HttpRequest) -> None:
        if PASSWORD_RESET_SESSION_KEY in request.session:
            del request.session[PASSWORD_RESET_SESSION_KEY]
            request.session.modified = True

    @classmethod
    def _validate_pair(cls, password: str, password_confirm: str, *, user: User) -> str:
        password = to_english_digits(password)
        password_confirm = to_english_digits(password_confirm)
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
        return password
