from __future__ import annotations

import pytest

from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.phone import InvalidPhoneError, normalize_iran_mobile
from apps.authentication.services.phone import PhoneService


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("09121234567", "09121234567"),
        ("9121234567", "09121234567"),
        ("+989121234567", "09121234567"),
        ("00989121234567", "09121234567"),
        ("0912 123 4567", "09121234567"),
        ("۰۹۱۲۱۲۳۴۵۶۷", "09121234567"),
        ("٠٩١٢١٢٣٤٥٦٧", "09121234567"),
    ],
)
def test_normalize_iran_mobile(raw: str, expected: str) -> None:
    assert normalize_iran_mobile(raw) == expected


@pytest.mark.parametrize("raw", ["", "123", "08121234567", "07121234567", "abcd"])
def test_normalize_invalid(raw: str) -> None:
    with pytest.raises(InvalidPhoneError):
        normalize_iran_mobile(raw)


@pytest.mark.django_db
def test_check_phone_new() -> None:
    result = PhoneService.check_phone("09120000001")
    assert result.exists is False
    assert result.next_step == "register"


@pytest.mark.django_db
def test_check_phone_existing_with_password(user_with_password) -> None:
    result = PhoneService.check_phone(user_with_password.phone)
    assert result.exists is True
    assert result.has_password is True
    assert result.next_step == "login_choice"


@pytest.mark.django_db
def test_check_phone_invalid_raises() -> None:
    with pytest.raises(AuthServiceError) as exc:
        PhoneService.check_phone("123")
    assert exc.value.code == "VALIDATION_ERROR"
