from __future__ import annotations

from dataclasses import dataclass

from rest_framework import status

from apps.authentication.constants import AuthErrorCode, AuthNextStep
from apps.authentication.selectors.users import get_user_by_phone
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.phone import InvalidPhoneError, normalize_iran_mobile


@dataclass(frozen=True, slots=True)
class PhoneCheckResult:
    phone: str
    exists: bool
    has_password: bool
    next_step: str


class PhoneService:
    @staticmethod
    def normalize(raw: str) -> str:
        try:
            return normalize_iran_mobile(raw)
        except InvalidPhoneError as exc:
            raise AuthServiceError(
                AuthErrorCode.VALIDATION_ERROR,
                str(exc),
                http_status=status.HTTP_400_BAD_REQUEST,
                errors={"phone": [str(exc)]},
            ) from exc

    @classmethod
    def check_phone(cls, raw: str) -> PhoneCheckResult:
        phone = cls.normalize(raw)
        user = get_user_by_phone(phone)
        if user is None:
            return PhoneCheckResult(
                phone=phone,
                exists=False,
                has_password=False,
                next_step=AuthNextStep.REGISTER,
            )
        has_password = user.has_password
        next_step = AuthNextStep.LOGIN_CHOICE if has_password else AuthNextStep.LOGIN_OTP
        return PhoneCheckResult(
            phone=phone,
            exists=True,
            has_password=has_password,
            next_step=next_step,
        )
