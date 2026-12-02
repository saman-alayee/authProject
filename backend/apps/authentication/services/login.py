from __future__ import annotations

from django.contrib.auth import authenticate
from django.http import HttpRequest
from rest_framework import status

from apps.authentication.models import OTPPurpose, User
from apps.authentication.selectors.users import get_user_by_phone
from apps.authentication.services.audit import record_audit
from apps.authentication.services.base import OTPBackedService
from apps.authentication.services.otp import OTPSendResult
from apps.authentication.services.password_rate_limit import PasswordLoginRateLimiter
from apps.authentication.services.phone import PhoneService
from apps.authentication.services.session import SessionService
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.phone import to_english_digits
from apps.authentication.utils.request import get_client_ip


class LoginService(OTPBackedService):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.password_limiter = PasswordLoginRateLimiter()

    def send_login_otp(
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
                "ACCOUNT_NOT_FOUND",
                "حسابی با این شماره یافت نشد.",
                http_status=status.HTTP_404_NOT_FOUND,
                data={"nextStep": "register"},
            )
        if not user.is_active:
            raise AuthServiceError(
                "FORBIDDEN",
                "حساب کاربری غیرفعال است.",
                http_status=status.HTTP_403_FORBIDDEN,
            )
        return self.otp_service.send(
            phone=phone,
            purpose=OTPPurpose.LOGIN,
            ip_address=get_client_ip(request),
            force_new=force_new,
        )

    def login_with_otp(self, *, raw_phone: str, otp: str, request: HttpRequest) -> User:
        phone = PhoneService.normalize(raw_phone)
        SessionService.ensure_can_authenticate(request, phone)
        user = get_user_by_phone(phone)
        if user is None:
            raise AuthServiceError(
                "ACCOUNT_NOT_FOUND",
                "حسابی با این شماره یافت نشد.",
                http_status=status.HTTP_404_NOT_FOUND,
            )
        self.otp_service.verify(
            phone=phone,
            purpose=OTPPurpose.LOGIN,
            otp=otp,
            ip_address=get_client_ip(request),
        )
        SessionService.create_session(request, user)
        record_audit(
            event_type="login_otp",
            phone=phone,
            user=user,
            success=True,
            ip_address=get_client_ip(request),
        )
        return user

    def login_with_password(
        self,
        *,
        raw_phone: str,
        password: str,
        request: HttpRequest,
    ) -> User:
        phone = PhoneService.normalize(raw_phone)
        password = to_english_digits(password)
        ip_address = get_client_ip(request)
        SessionService.ensure_can_authenticate(request, phone)
        self.password_limiter.enforce_allowed(phone=phone, ip_address=ip_address)

        user = get_user_by_phone(phone)
        if user is None:
            # Count against IP only (unknown phone) to slow credential spraying.
            raise self.password_limiter.record_failure(phone=phone, ip_address=ip_address)

        if not user.has_password:
            raise AuthServiceError(
                "PASSWORD_NOT_SET",
                "برای این حساب رمز عبور تعریف نشده است.",
                data={"nextStep": "login_otp"},
            )

        authenticated = authenticate(request, username=phone, password=password)
        if authenticated is None:
            record_audit(
                event_type="login_failed",
                phone=phone,
                user=user,
                success=False,
                ip_address=ip_address,
            )
            raise self.password_limiter.record_failure(phone=phone, ip_address=ip_address)

        self.password_limiter.clear_phone_failures(phone=phone)
        SessionService.create_session(request, authenticated)
        record_audit(
            event_type="login_password",
            phone=phone,
            user=authenticated,
            success=True,
            ip_address=ip_address,
        )
        return authenticated
