from __future__ import annotations

from typing import Mapping

import pytest
from django.core.cache import cache

from apps.authentication.adapters.sms.base import SMSSendResult
from apps.authentication.adapters.sms.console import ConsoleSMSProvider
from apps.authentication.adapters.sms.hybrid import HybridSMSProvider, normalize_owner_phones
from apps.authentication.conf import clear_auth_settings_cache
from apps.authentication.models import OTPPurpose
from apps.authentication.services.otp import OTPService


class FakeKavenegar:
    name = "kavenegar"

    def __init__(self) -> None:
        self.calls: list[str] = []

    def send_verify(
        self,
        phone: str,
        template: str,
        tokens: Mapping[str, str],
    ) -> SMSSendResult:
        self.calls.append(phone)
        return SMSSendResult(success=True, provider=self.name, message_id="kv-1")

    def format_error(self, result: SMSSendResult) -> str:
        return result.client_message()


@pytest.fixture(autouse=True)
def _clear():
    cache.clear()
    clear_auth_settings_cache()
    yield
    cache.clear()
    clear_auth_settings_cache()


def test_normalize_owner_phones() -> None:
    phones = normalize_owner_phones("09051770091, +989121234567")
    assert "09051770091" in phones
    assert "09121234567" in phones


@pytest.mark.django_db
def test_hybrid_routes_owner_to_kavenegar(settings) -> None:
    settings.AUTHENTICATION_SMS_PROVIDER = "hybrid"
    settings.AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = True
    settings.AUTHENTICATION_KAVENEGAR_OWNER_PHONES = "09051770091"
    clear_auth_settings_cache()

    fake = FakeKavenegar()
    console = ConsoleSMSProvider()
    hybrid = HybridSMSProvider(
        owner_phones=normalize_owner_phones("09051770091"),
        kavenegar=fake,  # type: ignore[arg-type]
        console=console,
    )
    service = OTPService(sms_provider=hybrid)
    result = service.send(phone="09051770091", purpose=OTPPurpose.LOGIN)

    assert fake.calls == ["09051770091"]
    assert result.debug_otp is None
    assert result.test_mode is False


@pytest.mark.django_db
def test_hybrid_routes_other_phones_to_console_test(settings) -> None:
    settings.AUTHENTICATION_SMS_PROVIDER = "hybrid"
    settings.AUTHENTICATION_SMS_DEBUG_EXPOSE_OTP = True
    settings.AUTHENTICATION_KAVENEGAR_OWNER_PHONES = "09051770091"
    clear_auth_settings_cache()

    fake = FakeKavenegar()
    console = ConsoleSMSProvider()
    hybrid = HybridSMSProvider(
        owner_phones=normalize_owner_phones("09051770091"),
        kavenegar=fake,  # type: ignore[arg-type]
        console=console,
    )
    service = OTPService(sms_provider=hybrid)
    result = service.send(phone="09121112233", purpose=OTPPurpose.REGISTER)

    assert fake.calls == []
    assert result.test_mode is True
    assert result.debug_otp == console.last_tokens["code"]
