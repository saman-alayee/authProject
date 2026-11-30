from __future__ import annotations

import pytest
from django.core.cache import cache

from apps.authentication.adapters.sms.console import ConsoleSMSProvider
from apps.authentication.conf import clear_auth_settings_cache
from apps.authentication.models import OTPPurpose
from apps.authentication.services.otp import OTPService
from apps.authentication.tests.helpers import csrf_client, patch_sms


@pytest.fixture(autouse=True)
def _clear():
    cache.clear()
    clear_auth_settings_cache()
    yield
    cache.clear()
    clear_auth_settings_cache()


@pytest.mark.django_db
def test_debug_otp_exposed_in_console_mode(sms_provider, settings) -> None:
    settings.AUTHENTICATION_SMS_PROVIDER = "console"
    settings.AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = True
    clear_auth_settings_cache()
    service = OTPService(sms_provider=sms_provider)
    result = service.send(phone="09121110000", purpose=OTPPurpose.LOGIN)
    assert result.debug_otp == sms_provider.last_tokens["code"]


@pytest.mark.django_db
def test_debug_otp_hidden_when_disabled(sms_provider, settings) -> None:
    settings.AUTHENTICATION_SMS_PROVIDER = "console"
    settings.AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = False
    clear_auth_settings_cache()
    service = OTPService(sms_provider=sms_provider)
    result = service.send(phone="09121110001", purpose=OTPPurpose.LOGIN)
    assert result.debug_otp is None


@pytest.mark.django_db
def test_register_api_returns_debug_otp(monkeypatch, settings) -> None:
    settings.AUTHENTICATION_SMS_PROVIDER = "console"
    settings.AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = True
    clear_auth_settings_cache()
    provider = patch_sms(monkeypatch)
    # Ensure OTPService constructed inside RegistrationService sees console + expose.
    monkeypatch.setattr(
        "apps.authentication.services.otp.get_sms_provider",
        lambda: provider,
    )
    client = csrf_client()
    response = client.post("/api/auth/register/", {"phone": "09125556677"}, format="json")
    assert response.status_code == 200
    body = response.json()
    assert body["data"]["testMode"] is True
    assert body["data"]["debugOtp"] == provider.last_tokens["code"]
