from __future__ import annotations

import pytest
from rest_framework.test import APIClient

from apps.authentication.adapters.sms.console import ConsoleSMSProvider
from apps.authentication.conf import clear_auth_settings_cache
from apps.authentication.models import User


@pytest.fixture(autouse=True)
def _clear_caches(settings):
    clear_auth_settings_cache()
    yield
    clear_auth_settings_cache()


@pytest.fixture
def api_client() -> APIClient:
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def sms_provider() -> ConsoleSMSProvider:
    return ConsoleSMSProvider()


@pytest.fixture
def user_with_password(db) -> User:
    return User.objects.create_user(
        phone="09121234567",
        password="StrongPass!234",
        first_name="Ali",
        last_name="Test",
        profile_completed=True,
    )


@pytest.fixture
def user_without_password(db) -> User:
    return User.objects.create_user(
        phone="09129876543",
        first_name="Sara",
        last_name="Test",
        profile_completed=True,
    )
