from __future__ import annotations

import pytest
from django.core.cache import cache

from apps.authentication.tests.helpers import csrf_client, patch_sms


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
def test_invalid_phone_on_check() -> None:
    client = csrf_client()
    response = client.post("/api/auth/check-phone/", {"phone": "12345"}, format="json")
    assert response.status_code == 400
    assert response.json()["success"] is False


@pytest.mark.django_db
def test_register_invalid_phone() -> None:
    client = csrf_client()
    response = client.post("/api/auth/register/", {"phone": "abcd"}, format="json")
    assert response.status_code == 400


@pytest.mark.django_db
def test_me_and_password_endpoints_require_auth() -> None:
    client = csrf_client()
    assert client.get("/api/auth/me/").status_code in {401, 403}
    assert client.post(
        "/api/auth/password/set/",
        {"password": "StrongPass!234", "passwordConfirm": "StrongPass!234"},
        format="json",
    ).status_code in {401, 403}


@pytest.mark.django_db
def test_login_otp_wrong_code(monkeypatch, user_without_password) -> None:
    patch_sms(monkeypatch)
    client = csrf_client()
    send = client.post(
        "/api/auth/otp/send/",
        {"phone": user_without_password.phone, "purpose": "login"},
        format="json",
    )
    assert send.status_code == 200
    bad = client.post(
        "/api/auth/login/otp/",
        {"phone": user_without_password.phone, "otp": "000000"},
        format="json",
    )
    assert bad.status_code == 400
    assert bad.json()["code"] == "OTP_INVALID"


@pytest.mark.django_db
def test_login_password_when_not_set(user_without_password) -> None:
    client = csrf_client()
    response = client.post(
        "/api/auth/login/password/",
        {"phone": user_without_password.phone, "password": "Whatever!234"},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "PASSWORD_NOT_SET"


@pytest.mark.django_db
def test_check_phone_existing_without_password(user_without_password) -> None:
    client = csrf_client()
    response = client.post(
        "/api/auth/check-phone/",
        {"phone": user_without_password.phone},
        format="json",
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["exists"] is True
    assert data["hasPassword"] is False
    assert data["nextStep"] == "login_otp"


@pytest.mark.django_db
def test_otp_verify_accepts_password_reset_purpose(monkeypatch, user_with_password) -> None:
    """Password-reset OTP must be verified before the new-password step."""
    provider = patch_sms(monkeypatch)
    client = csrf_client()
    client.post("/api/auth/password/reset/", {"phone": user_with_password.phone}, format="json")
    code = provider.last_tokens["code"]
    response = client.post(
        "/api/auth/otp/verify/",
        {
            "phone": user_with_password.phone,
            "purpose": "password_reset",
            "otp": code,
        },
        format="json",
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == "OTP_VERIFIED"
    assert body["data"]["nextStep"] == "set_new_password"
