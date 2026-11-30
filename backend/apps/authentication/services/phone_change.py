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
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.request import get_client_ip


class PhoneChangeService(OTPBackedService):
    def start(self, *, user: User, raw_new_phone: str, request: HttpRequest) -> OTPSendResult:
        new_phone = PhoneService.normalize(raw_new_phone)
        if new_phone == user.phone:
            raise AuthServiceError(
                "VALIDATION_ERROR",
                "شماره جدید با شماره فعلی یکسان است.",
                errors={"newPhone": ["شماره جدید با شماره فعلی یکسان است."]},
            )
        existing = get_user_by_phone(new_phone)
        if existing is not None:
            raise AuthServiceError(
                "CONFLICT",
                "این شماره قبلاً توسط حساب دیگری استفاده شده است.",
                http_status=status.HTTP_409_CONFLICT,
            )
        return self.otp_service.send(
            phone=new_phone,
            purpose=OTPPurpose.PHONE_CHANGE,
            ip_address=get_client_ip(request),
            payload={"user_id": str(user.id), "old_phone": user.phone},
        )

    def confirm(
        self,
        *,
        user: User,
        raw_new_phone: str,
        otp: str,
        request: HttpRequest,
    ) -> User:
        new_phone = PhoneService.normalize(raw_new_phone)
        verify = self.otp_service.verify(
            phone=new_phone,
            purpose=OTPPurpose.PHONE_CHANGE,
            otp=otp,
            ip_address=get_client_ip(request),
        )
        payload_user_id = str(verify.payload.get("user_id", ""))
        if payload_user_id != str(user.id):
            raise AuthServiceError("FORBIDDEN", "کد تأیید متعلق به این حساب نیست.")

        existing = get_user_by_phone(new_phone)
        if existing is not None and existing.id != user.id:
            raise AuthServiceError(
                "CONFLICT",
                "این شماره قبلاً توسط حساب دیگری استفاده شده است.",
                http_status=status.HTTP_409_CONFLICT,
            )

        with transaction.atomic():
            user.phone = new_phone
            user.save(update_fields=["phone"])
            record_audit(
                event_type="phone_change",
                phone=new_phone,
                user=user,
                success=True,
                ip_address=get_client_ip(request),
                metadata={"old_phone": verify.payload.get("old_phone")},
            )
        return user
