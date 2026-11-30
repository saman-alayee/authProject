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
            user = User.objects.create_user(phone=verify.phone)
            SessionService.create_session(request, user)
            record_audit(
                event_type="registered",
                phone=user.phone,
                user=user,
                success=True,
                ip_address=get_client_ip(request),
            )
            return user
