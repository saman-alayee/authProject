from __future__ import annotations

from django.contrib.auth import update_session_auth_hash
from django.db import transaction
from django.http import HttpRequest
from django.utils import timezone
from rest_framework import status

from apps.authentication.models import OTPPurpose, User
from apps.authentication.selectors.users import get_user_by_phone
from apps.authentication.services.audit import record_audit
from apps.authentication.services.base import OTPBackedService
from apps.authentication.services.otp import OTPSendResult
from apps.authentication.services.password import PasswordService
from apps.authentication.services.phone import PhoneService
from apps.authentication.services.session import SessionService
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.request import get_client_ip


class RegistrationService(OTPBackedService):
    def start(self, *, raw_phone: str, request: HttpRequest) -> OTPSendResult:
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
        )

    def complete(self, *, raw_phone: str, otp: str, request: HttpRequest) -> User:
        phone = PhoneService.normalize(raw_phone)
        if get_user_by_phone(phone) is not None:
            raise AuthServiceError(
                "ACCOUNT_EXISTS",
                "این شماره قبلاً ثبت شده است.",
                http_status=status.HTTP_409_CONFLICT,
            )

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

    def complete_profile(
        self,
        *,
        user: User,
        first_name: str,
        last_name: str,
        email: str | None,
        password: str,
        password_confirm: str,
        request: HttpRequest,
    ) -> User:
        if user.profile_completed:
            raise AuthServiceError(
                "PROFILE_ALREADY_COMPLETE",
                "پروفایل شما قبلاً تکمیل شده است.",
                http_status=status.HTTP_409_CONFLICT,
            )

        first_name = first_name.strip()
        last_name = last_name.strip()
        if not first_name or not last_name:
            raise AuthServiceError(
                "VALIDATION_ERROR",
                "نام و نام خانوادگی الزامی است.",
                errors={
                    "firstName": ["نام الزامی است."] if not first_name else [],
                    "lastName": ["نام خانوادگی الزامی است."] if not last_name else [],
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

        PasswordService._validate_pair(password, password_confirm, user=user)

        with transaction.atomic():
            user.first_name = first_name
            user.last_name = last_name
            user.email = normalized_email
            user.set_password(password)
            user.password_set_at = timezone.now()
            user.profile_completed = True
            user.save(
                update_fields=[
                    "first_name",
                    "last_name",
                    "email",
                    "password",
                    "password_set_at",
                    "profile_completed",
                ]
            )
            update_session_auth_hash(request, user)
            SessionService.sync_session_version(request, user)
            record_audit(
                event_type="profile_completed",
                phone=user.phone,
                user=user,
                success=True,
                ip_address=get_client_ip(request),
            )
            return user
