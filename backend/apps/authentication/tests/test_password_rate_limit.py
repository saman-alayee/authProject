from __future__ import annotations

import pytest
from django.core.cache import cache
from freezegun import freeze_time
from rest_framework.test import APIClient

from apps.authentication.conf import clear_auth_settings_cache
from apps.authentication.services.password_rate_limit import PasswordLoginRateLimiter
from apps.authentication.utils.exceptions import AuthServiceError


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    clear_auth_settings_cache()
    yield
    cache.clear()
    clear_auth_settings_cache()


def _csrf_client() -> APIClient:
    client = APIClient(enforce_csrf_checks=True)
    token = client.get("/api/auth/csrf/").json()["data"]["csrfToken"]
    client.credentials(HTTP_X_CSRFTOKEN=token)
    return client


@pytest.mark.django_db
def test_password_lock_after_five_failures(user_with_password) -> None:
    client = _csrf_client()
    phone = user_with_password.phone

    for i in range(4):
        response = client.post(
            "/api/auth/login/password/",
            {"phone": phone, "password": "wrong-pass"},
            format="json",
        )
        assert response.status_code == 400, i
        assert response.json()["code"] == "INVALID_CREDENTIALS"

    fifth = client.post(
        "/api/auth/login/password/",
        {"phone": phone, "password": "wrong-pass"},
        format="json",
    )
    assert fifth.status_code == 429
    body = fifth.json()
    assert body["code"] == "PASSWORD_LOCKED"
    assert "کد یکبار مصرف پیامکی" in body["message"]
    assert "از ساعت" in body["message"]

    # Even the correct password is blocked while locked.
    locked = client.post(
        "/api/auth/login/password/",
        {"phone": phone, "password": "StrongPass!234"},
        format="json",
    )
    assert locked.status_code == 429
    assert locked.json()["code"] == "PASSWORD_LOCKED"


@pytest.mark.django_db
def test_password_lock_expires_and_allows_login(user_with_password, settings) -> None:
    settings.AUTHENTICATION_PASSWORD_LOCK_WINDOW_SECONDS = 900
    clear_auth_settings_cache()
    limiter = PasswordLoginRateLimiter()
    phone = user_with_password.phone

    with freeze_time("2026-12-02 07:30:00"):  # 11:00 Asia/Tehran
        for _ in range(5):
            err = limiter.record_failure(phone=phone, ip_address="1.1.1.1")
        assert err.code == "PASSWORD_LOCKED"
        with pytest.raises(AuthServiceError) as exc:
            limiter.enforce_allowed(phone=phone, ip_address="1.1.1.1")
        assert exc.value.code == "PASSWORD_LOCKED"
        assert "از ساعت ۱۱:۱۵" in exc.value.message

    with freeze_time("2026-12-02 07:46:00"):  # lock expired
        limiter.enforce_allowed(phone=phone, ip_address="1.1.1.1")


@pytest.mark.django_db
def test_password_ip_limit_is_higher_than_phone(settings) -> None:
    settings.AUTHENTICATION_PASSWORD_MAX_FAILURES_PER_PHONE = 5
    settings.AUTHENTICATION_PASSWORD_MAX_FAILURES_PER_IP = 8
    settings.AUTHENTICATION_PASSWORD_LOCK_WINDOW_SECONDS = 900
    clear_auth_settings_cache()
    limiter = PasswordLoginRateLimiter()

    # Failures spread across phones should eventually trip IP lock.
    for idx in range(8):
        phone = f"0912000{idx:04d}"
        err = limiter.record_failure(phone=phone, ip_address="9.9.9.9")
    assert err.code == "PASSWORD_LOCKED"
    assert "این دستگاه" in err.message
