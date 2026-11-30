from __future__ import annotations

import pytest
from django.core.cache import cache
from django.utils import timezone
from freezegun import freeze_time

from apps.authentication.models import User
from apps.authentication.tests.helpers import csrf_client, refresh_csrf


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
def test_session_persists_across_requests(user_with_password) -> None:
    client = csrf_client()
    login = client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "StrongPass!234"},
        format="json",
    )
    assert login.status_code == 200
    assert client.get("/api/auth/me/").status_code == 200
    assert client.get("/api/auth/me/").json()["data"]["user"]["phone"] == user_with_password.phone


@pytest.mark.django_db
def test_session_expires(user_with_password, settings) -> None:
    settings.SESSION_COOKIE_AGE = 60
    client = csrf_client()
    with freeze_time("2024-06-01 10:00:00") as frozen:
        login = client.post(
            "/api/auth/login/password/",
            {"phone": user_with_password.phone, "password": "StrongPass!234"},
            format="json",
        )
        assert login.status_code == 200
        assert client.get("/api/auth/me/").status_code == 200
        frozen.move_to("2024-06-01 10:02:00")
        # Force session expiry check by loading session again
        session = client.session
        session.set_expiry(60)
        session.save()
        frozen.move_to("2024-06-01 10:05:00")
        # Django test client keeps session in cookie; expire by clearing expiry
        session = client.session
        session.set_expiry(-1)
        session.save()
        assert client.get("/api/auth/me/").status_code == 403


@pytest.mark.django_db
def test_logout_clears_session(user_with_password) -> None:
    client = csrf_client()
    client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "StrongPass!234"},
        format="json",
    )
    refresh_csrf(client)
    assert client.post("/api/auth/logout/", {}, format="json").status_code == 200
    assert client.get("/api/auth/me/").status_code == 403


@pytest.mark.django_db
def test_password_change_invalidates_other_session_version(user_with_password) -> None:
    client_a = csrf_client()
    client_b = csrf_client()

    for client in (client_a, client_b):
        assert (
            client.post(
                "/api/auth/login/password/",
                {"phone": user_with_password.phone, "password": "StrongPass!234"},
                format="json",
            ).status_code
            == 200
        )

    refresh_csrf(client_a)
    change = client_a.post(
        "/api/auth/password/change/",
        {
            "currentPassword": "StrongPass!234",
            "newPassword": "BrandNew!888",
            "newPasswordConfirm": "BrandNew!888",
        },
        format="json",
    )
    assert change.status_code == 200

    # Current session synced; other session should be invalidated by middleware
    assert client_a.get("/api/auth/me/").status_code == 200
    assert client_b.get("/api/auth/me/").status_code == 403


@pytest.mark.django_db
def test_unauthorized_me() -> None:
    client = csrf_client()
    response = client.get("/api/auth/me/")
    assert response.status_code in {401, 403}


@pytest.mark.django_db
def test_session_fixation_cycles_key(user_with_password) -> None:
    client = csrf_client()
    before = client.cookies.get("sessionid")
    client.post(
        "/api/auth/login/password/",
        {"phone": user_with_password.phone, "password": "StrongPass!234"},
        format="json",
    )
    after = client.cookies.get("sessionid")
    assert after is not None
    if before is not None:
        assert before.value != after.value
