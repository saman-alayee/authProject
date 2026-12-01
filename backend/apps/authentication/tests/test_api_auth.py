from __future__ import annotations

import pytest
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APIClient

from apps.authentication.adapters.sms.console import ConsoleSMSProvider
from apps.authentication.models import User


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def _csrf_client() -> APIClient:
    client = APIClient(enforce_csrf_checks=True)
    _refresh_csrf(client)
    return client


def _refresh_csrf(client: APIClient) -> str:
    response = client.get("/api/auth/csrf/")
    assert response.status_code == 200
    token = response.json()["data"]["csrfToken"]
    client.credentials(HTTP_X_CSRFTOKEN=token)
    return token


@pytest.mark.django_db
def test_check_phone_endpoint() -> None:
    client = _csrf_client()
    response = client.post("/api/auth/check-phone/", {"phone": "09123334455"}, format="json")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["exists"] is False
    assert body["data"]["nextStep"] == "register"


@pytest.mark.django_db
def test_register_flow(monkeypatch) -> None:
    provider = ConsoleSMSProvider()
    monkeypatch.setattr(
        "apps.authentication.services.otp.get_sms_provider",
        lambda: provider,
    )
    client = _csrf_client()

    start = client.post("/api/auth/register/", {"phone": "09123334455"}, format="json")
    assert start.status_code == 200
    assert start.json()["code"] == "OTP_SENT"
    code = provider.last_tokens["code"]

    verify = client.post(
        "/api/auth/otp/verify/",
        {"phone": "09123334455", "purpose": "register", "otp": code},
        format="json",
    )
    assert verify.status_code == 200
    body = verify.json()
    assert body["code"] == "REGISTERED"
    assert "nextStep" not in body["data"]
    assert body["data"]["user"]["profileCompleted"] is False
    assert User.objects.filter(phone="09123334455").exists()

    _refresh_csrf(client)
    profile = client.post(
        "/api/auth/profile/",
        {
            "firstName": "سامان",
            "lastName": "علایی",
            "email": "saman@example.com",
        },
        format="json",
    )
    assert profile.status_code == 200
    profile_body = profile.json()
    assert profile_body["code"] == "PROFILE_COMPLETED"
    assert profile_body["data"]["user"]["profileCompleted"] is True
    assert profile_body["data"]["user"]["firstName"] == "سامان"
    assert profile_body["data"]["user"]["fullName"] == "سامان علایی"

    _refresh_csrf(client)
    set_pw = client.post(
        "/api/auth/password/set/",
        {"password": "a1234567", "passwordConfirm": "a1234567"},
        format="json",
    )
    assert set_pw.status_code == 200

    me = client.get("/api/auth/me/")
    assert me.status_code == 200
    assert me.json()["data"]["user"]["phone"] == "09123334455"
    assert me.json()["data"]["user"]["email"] == "saman@example.com"
    assert me.json()["data"]["user"]["hasPassword"] is True


@pytest.mark.django_db
def test_register_duplicate(user_with_password) -> None:
    client = _csrf_client()
    response = client.post(
        "/api/auth/register/",
        {"phone": user_with_password.phone},
        format="json",
    )
    assert response.status_code == status.HTTP_409_CONFLICT
    assert response.json()["code"] == "ACCOUNT_EXISTS"


@pytest.mark.django_db
def test_login_password_and_logout(user_with_password) -> None:
    client = _csrf_client()
    login = client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "StrongPass!234"},
        format="json",
    )
    assert login.status_code == 200
    assert login.json()["code"] == "LOGGED_IN"

    me = client.get("/api/auth/me/")
    assert me.status_code == 200

    _refresh_csrf(client)
    logout = client.post("/api/auth/logout/", {}, format="json")
    assert logout.status_code == 200
    assert client.get("/api/auth/me/").status_code == 403


@pytest.mark.django_db
def test_login_password_wrong(user_with_password) -> None:
    client = _csrf_client()
    response = client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "wrong-pass-123"},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_CREDENTIALS"


@pytest.mark.django_db
def test_csrf_required_for_post() -> None:
    client = APIClient(enforce_csrf_checks=True)
    response = client.post("/api/auth/check-phone/", {"phone": "09123334455"}, format="json")
    assert response.status_code == 403


@pytest.mark.django_db
def test_login_otp_flow(monkeypatch, user_without_password) -> None:
    provider = ConsoleSMSProvider()
    monkeypatch.setattr(
        "apps.authentication.services.otp.get_sms_provider",
        lambda: provider,
    )
    client = _csrf_client()
    send = client.post(
        "/api/auth/otp/send/",
        {"phone": user_without_password.phone, "purpose": "login"},
        format="json",
    )
    assert send.status_code == 200
    code = provider.last_tokens["code"]
    login = client.post(
        "/api/auth/login/otp/",
        {"phone": user_without_password.phone, "otp": code},
        format="json",
    )
    assert login.status_code == 200
    assert login.json()["code"] == "LOGGED_IN"


@pytest.mark.django_db
def test_otp_login_logout_allows_immediate_resend(monkeypatch, user_without_password) -> None:
    """Logout after OTP login must not leave the user stuck on resend cooldown."""
    provider = ConsoleSMSProvider()
    monkeypatch.setattr(
        "apps.authentication.services.otp.get_sms_provider",
        lambda: provider,
    )
    client = _csrf_client()
    phone = user_without_password.phone

    send = client.post(
        "/api/auth/otp/send/",
        {"phone": phone, "purpose": "login"},
        format="json",
    )
    assert send.status_code == 200
    code = provider.last_tokens["code"]

    login = client.post(
        "/api/auth/login/otp/",
        {"phone": phone, "otp": code},
        format="json",
    )
    assert login.status_code == 200

    _refresh_csrf(client)
    logout = client.post("/api/auth/logout/", {}, format="json")
    assert logout.status_code == 200

    _refresh_csrf(client)
    again = client.post(
        "/api/auth/otp/send/",
        {"phone": phone, "purpose": "login"},
        format="json",
    )
    assert again.status_code == 200, again.content
    assert again.json()["code"] == "OTP_SENT"


@pytest.mark.django_db
def test_login_blocked_while_another_account_authenticated(user_with_password) -> None:
    other = User.objects.create_user(
        phone="09127654321",
        password="OtherPass!234",
        first_name="Other",
        last_name="User",
        profile_completed=True,
    )
    client = _csrf_client()
    first = client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "StrongPass!234"},
        format="json",
    )
    assert first.status_code == 200

    # Same browser session (shared cookie) tries another account without logout.
    _refresh_csrf(client)
    blocked = client.post(
        "/api/auth/login/password/",
        {"phone": other.phone, "password": "OtherPass!234"},
        format="json",
    )
    assert blocked.status_code == 409
    body = blocked.json()
    assert body["code"] == "ALREADY_AUTHENTICATED"
    assert "خارج شوید" in body["message"]


@pytest.mark.django_db
def test_profile_invalid_email_message(user_with_password) -> None:
    client = _csrf_client()
    login = client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "StrongPass!234"},
        format="json",
    )
    assert login.status_code == 200
    _refresh_csrf(client)
    response = client.post(
        "/api/auth/profile/",
        {"firstName": "Ali", "lastName": "Test", "email": "bad@mail.c"},
        format="json",
    )
    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["message"] == "ایمیل نامعتبر است."
