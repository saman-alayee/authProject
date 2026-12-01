from __future__ import annotations

import pytest
from django.core.cache import cache

from apps.authentication.models import User
from apps.authentication.tests.helpers import csrf_client, patch_sms, refresh_csrf


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
def test_set_initial_password(monkeypatch, user_without_password) -> None:
    client = csrf_client()
    client.force_authenticate(user=user_without_password)
    refresh_csrf(client)

    response = client.post(
        "/api/auth/password/set/",
        {"password": "NewStrong!234", "passwordConfirm": "NewStrong!234"},
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["code"] == "PASSWORD_SET"
    user_without_password.refresh_from_db()
    assert user_without_password.has_password is True
    assert user_without_password.check_password("NewStrong!234")


@pytest.mark.django_db
def test_set_password_already_set(user_with_password) -> None:
    client = csrf_client()
    client.force_authenticate(user=user_with_password)
    refresh_csrf(client)
    response = client.post(
        "/api/auth/password/set/",
        {"password": "AnotherStrong!234", "passwordConfirm": "AnotherStrong!234"},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "PASSWORD_ALREADY_SET"


@pytest.mark.django_db
def test_change_password_success(user_with_password) -> None:
    client = csrf_client()
    login = client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "StrongPass!234"},
        format="json",
    )
    assert login.status_code == 200
    refresh_csrf(client)

    response = client.post(
        "/api/auth/password/change/",
        {
            "currentPassword": "StrongPass!234",
            "newPassword": "ChangedPass!999",
            "newPasswordConfirm": "ChangedPass!999",
        },
        format="json",
    )
    assert response.status_code == 200
    assert response.json()["code"] == "PASSWORD_CHANGED"
    user_with_password.refresh_from_db()
    assert user_with_password.check_password("ChangedPass!999")


@pytest.mark.django_db
def test_change_password_wrong_current(user_with_password) -> None:
    client = csrf_client()
    client.force_authenticate(user=user_with_password)
    refresh_csrf(client)
    response = client.post(
        "/api/auth/password/change/",
        {
            "currentPassword": "WrongPass!000",
            "newPassword": "ChangedPass!999",
            "newPasswordConfirm": "ChangedPass!999",
        },
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_CREDENTIALS"


@pytest.mark.django_db
def test_password_reset_flow(monkeypatch, user_with_password) -> None:
    provider = patch_sms(monkeypatch)
    client = csrf_client()

    start = client.post(
        "/api/auth/password/reset/",
        {"phone": user_with_password.phone},
        format="json",
    )
    assert start.status_code == 200
    assert start.json()["code"] == "OTP_SENT"
    code = provider.last_tokens["code"]

    verify = client.post(
        "/api/auth/otp/verify/",
        {
            "phone": user_with_password.phone,
            "purpose": "password_reset",
            "otp": code,
        },
        format="json",
    )
    assert verify.status_code == 200
    assert verify.json()["data"]["nextStep"] == "set_new_password"

    refresh_csrf(client)
    confirm = client.post(
        "/api/auth/password/reset/confirm/",
        {
            "newPassword": "ResetPass!555",
            "newPasswordConfirm": "ResetPass!555",
        },
        format="json",
    )
    assert confirm.status_code == 200
    assert confirm.json()["code"] == "PASSWORD_RESET"
    user_with_password.refresh_from_db()
    assert user_with_password.check_password("ResetPass!555")

    me = client.get("/api/auth/me/")
    assert me.status_code == 200


@pytest.mark.django_db
def test_password_reset_confirm_requires_verified_session(user_with_password) -> None:
    client = csrf_client()
    response = client.post(
        "/api/auth/password/reset/confirm/",
        {
            "newPassword": "ResetPass!555",
            "newPasswordConfirm": "ResetPass!555",
        },
        format="json",
    )
    assert response.status_code == 401
    body = response.json()
    assert body["code"] == "RESET_SESSION_EXPIRED"
    assert body["message"] == "تغییر رمز عبور و ورود انجام نشد"


@pytest.mark.django_db
def test_password_reset_unknown_phone() -> None:
    client = csrf_client()
    response = client.post(
        "/api/auth/password/reset/",
        {"phone": "09129998877"},
        format="json",
    )
    assert response.status_code == 404
    assert response.json()["code"] == "ACCOUNT_NOT_FOUND"


@pytest.mark.django_db
def test_password_mismatch_on_set(user_without_password) -> None:
    client = csrf_client()
    client.force_authenticate(user=user_without_password)
    refresh_csrf(client)
    response = client.post(
        "/api/auth/password/set/",
        {"password": "NewStrong!234", "passwordConfirm": "Different!234"},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
