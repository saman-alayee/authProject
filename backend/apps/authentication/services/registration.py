from __future__ import annotations

from django.db import transaction
from django.http import HttpRequest
from rest_framework import status

from apps.authentication.models import OTPPurpose, User
from apps.authentication.selectors.users import get_user_by_phone
from apps.authentication.services.audit import record_audit
from apps.authentication.services.base import OTPBackedService
from apps.authentication.services.otp import OTPSendResult
from apps.authentication.services.phone import PhoneService
from apps.authentication.services.session import SessionService
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.request import get_client_ip


class RegistrationService(OTPBackedService):
    def start(
        self,
        *,
        raw_phone: str,
        request: HttpRequest,
        force_new: bool = False,
    ) -> OTPSendResult:
        phone = PhoneService.normalize(raw_phone)
        if get_user_by_phone(phone) is not None:
            raise AuthServiceError(
                "ACCOUNT_EXISTS",
                "این شماره قبلاً ثبت شده است.",
                http_status=status.HTTP_409_CONFLICT,
                data={"nextStep": "login_choice"},
            )
        return self.otp_service.send(
            phone=phone,
            purpose=OTPPurpose.REGISTER,
            ip_address=get_client_ip(request),
            force_new=force_new,
        )

    def complete(self, *, raw_phone: str, otp: str, request: HttpRequest) -> User:
        phone = PhoneService.normalize(raw_phone)
        if get_user_by_phone(phone) is not None:
            raise AuthServiceError(
                "ACCOUNT_EXISTS",
                "این شماره قبلاً ثبت شده است.",
                http_status=status.HTTP_409_CONFLICT,
            )

        SessionService.ensure_can_authenticate(request, phone)
        verify = self.otp_service.verify(
            phone=phone,
            purpose=OTPPurpose.REGISTER,
            otp=otp,
            ip_address=get_client_ip(request),
        )

        with transaction.atomic():
            user = User.objects.create_user(phone=verify.phone, profile_completed=False)
            SessionService.create_session(request, user)
            record_audit(
                event_type="registered",
                phone=user.phone,
                user=user,
                success=True,
                ip_address=get_client_ip(request),
            )
            return user

    def update_profile(
        self,
        *,
        user: User,
        first_name: str,
        last_name: str,
        email: str | None,
        request: HttpRequest,
    ) -> User:
        """Update personal info from Settings (password is handled separately)."""
        first_name = first_name.strip()
        last_name = last_name.strip()
        if len(first_name) < 2 or len(last_name) < 2:
            raise AuthServiceError(
                "VALIDATION_ERROR",
                "نام و نام خانوادگی الزامی است.",
                errors={
                    "firstName": ["نام باید حداقل ۲ کاراکتر باشد."] if len(first_name) < 2 else [],
                    "lastName": (
                        ["نام خانوادگی باید حداقل ۲ کاراکتر باشد."] if len(last_name) < 2 else []
                    ),
                },
            )

        normalized_email: str | None = None
        if email:
            normalized_email = email.strip().lower()
            conflict = (
                User.objects.filter(email__iexact=normalized_email)
                .exclude(pk=user.pk)
                .exists()
            )
            if conflict:
                raise AuthServiceError(
                    "VALIDATION_ERROR",
                    "این ایمیل قبلاً ثبت شده است.",
                    errors={"email": ["این ایمیل قبلاً ثبت شده است."]},
                )

        with transaction.atomic():
            user.first_name = first_name
            user.last_name = last_name
            user.email = normalized_email
            user.profile_completed = True
            user.save(
                update_fields=[
                    "first_name",
                    "last_name",
                    "email",
                    "profile_completed",
                ]
            )
            SessionService.sync_session_version(request, user)
            record_audit(
                event_type="profile_completed",
                phone=user.phone,
                user=user,
                success=True,
                ip_address=get_client_ip(request),
            )
            return user
