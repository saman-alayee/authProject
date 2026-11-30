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
def test_phone_change_success(monkeypatch, user_with_password) -> None:
    provider = patch_sms(monkeypatch)
    client = csrf_client()
    client.force_authenticate(user=user_with_password)
    refresh_csrf(client)

    start = client.post(
        "/api/auth/phone/change/",
        {"newPhone": "09351234567"},
        format="json",
    )
    assert start.status_code == 200
    assert start.json()["data"]["phone"] == "09351234567"
    code = provider.last_tokens["code"]

    confirm = client.post(
        "/api/auth/phone/change/confirm/",
        {"newPhone": "09351234567", "otp": code},
        format="json",
    )
    assert confirm.status_code == 200
    assert confirm.json()["code"] == "PHONE_CHANGED"
    user_with_password.refresh_from_db()
    assert user_with_password.phone == "09351234567"


@pytest.mark.django_db
def test_phone_change_duplicate(monkeypatch, user_with_password, user_without_password) -> None:
    patch_sms(monkeypatch)
    client = csrf_client()
    client.force_authenticate(user=user_with_password)
    refresh_csrf(client)

    response = client.post(
        "/api/auth/phone/change/",
        {"newPhone": user_without_password.phone},
        format="json",
    )
    assert response.status_code == 409
    assert response.json()["code"] == "CONFLICT"


@pytest.mark.django_db
def test_phone_change_same_number(user_with_password) -> None:
    client = csrf_client()
    client.force_authenticate(user=user_with_password)
    refresh_csrf(client)
    response = client.post(
        "/api/auth/phone/change/",
        {"newPhone": user_with_password.phone},
        format="json",
    )
    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"


@pytest.mark.django_db
def test_phone_change_requires_auth() -> None:
    client = csrf_client()
    response = client.post(
        "/api/auth/phone/change/",
        {"newPhone": "09351234567"},
        format="json",
    )
    assert response.status_code in {401, 403}
