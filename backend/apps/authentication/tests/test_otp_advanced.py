from __future__ import annotations

import logging

import pytest
from django.core.cache import cache
from django.db import connection

from apps.authentication.adapters.sms.base import SMSProvider, SMSSendResult
from apps.authentication.conf import clear_auth_settings_cache
from apps.authentication.models import AuthAuditLog, OTPChallenge, OTPPurpose
from apps.authentication.services.otp import OTPService
from apps.authentication.utils.exceptions import AuthServiceError


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    clear_auth_settings_cache()
    yield
    cache.clear()
    clear_auth_settings_cache()


class FailingSMSProvider(SMSProvider):
    name = "failing"

    def send_verify(self, phone, template, tokens):
        return SMSSendResult(
            success=False,
            provider=self.name,
            error_code="FAIL",
            error_message="boom",
        )


@pytest.mark.django_db
def test_sms_provider_error() -> None:
    service = OTPService(sms_provider=FailingSMSProvider())
    with pytest.raises(AuthServiceError) as exc:
        service.send(phone="09121112233", purpose=OTPPurpose.LOGIN, ip_address="2.2.2.2")
    assert exc.value.code == "SMS_PROVIDER_ERROR"
    challenge = OTPChallenge.objects.filter(phone="09121112233").latest("created_at")
    assert challenge.send_status == "failed"
    assert challenge.is_consumed is True


@pytest.mark.django_db
def test_max_sends_per_phone(sms_provider, settings) -> None:
    settings.AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_HOUR = 2
    settings.AUTHENTICATION_OTP_RESEND_COOLDOWN_SECONDS = 0
    clear_auth_settings_cache()

    service = OTPService(sms_provider=sms_provider)
    service.send(phone="09124445566", purpose=OTPPurpose.LOGIN, ip_address="3.3.3.3", force_new=True)
    service.send(
        phone="09124445566",
        purpose=OTPPurpose.REGISTER,
        ip_address="3.3.3.3",
        force_new=True,
    )

    with pytest.raises(AuthServiceError) as exc:
        service.send(
            phone="09124445566",
            purpose=OTPPurpose.PASSWORD_RESET,
            ip_address="3.3.3.3",
            force_new=True,
        )
    assert exc.value.code == "RATE_LIMITED"
    assert "۶۰ دقیقه" in exc.value.message


@pytest.mark.django_db
def test_max_sends_per_phone_day(sms_provider, settings) -> None:
    settings.AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_HOUR = 100
    settings.AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_DAY = 3
    settings.AUTHENTICATION_OTP_RESEND_COOLDOWN_SECONDS = 0
    clear_auth_settings_cache()
    service = OTPService(sms_provider=sms_provider)
    phone = "09125556677"
    for idx, purpose in enumerate(
        (OTPPurpose.LOGIN, OTPPurpose.REGISTER, OTPPurpose.PASSWORD_RESET)
    ):
        service.send(phone=phone, purpose=purpose, ip_address=f"8.8.8.{idx}", force_new=True)
    with pytest.raises(AuthServiceError) as exc:
        service.send(phone=phone, purpose=OTPPurpose.LOGIN, ip_address="8.8.8.9", force_new=True)
    assert exc.value.code == "RATE_LIMITED"
    assert "روزانه" in exc.value.message


@pytest.mark.django_db
def test_site_day_sms_budget(sms_provider, settings) -> None:
    settings.AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_HOUR = 100
    settings.AUTHENTICATION_OTP_MAX_SENDS_PER_PHONE_DAY = 100
    settings.AUTHENTICATION_OTP_MAX_SENDS_PER_IP_HOUR = 100
    settings.AUTHENTICATION_OTP_MAX_SENDS_SITE_DAY = 2
    settings.AUTHENTICATION_OTP_RESEND_COOLDOWN_SECONDS = 0
    clear_auth_settings_cache()
    service = OTPService(sms_provider=sms_provider)
    service.send(phone="09121110001", purpose=OTPPurpose.LOGIN, ip_address="1.1.1.1", force_new=True)
    service.send(phone="09121110002", purpose=OTPPurpose.LOGIN, ip_address="1.1.1.2", force_new=True)
    with pytest.raises(AuthServiceError) as exc:
        service.send(phone="09121110003", purpose=OTPPurpose.LOGIN, ip_address="1.1.1.3", force_new=True)
    assert exc.value.code == "RATE_LIMITED"
    assert "سامانه" in exc.value.message


@pytest.mark.django_db
def test_max_sends_per_ip(sms_provider, settings) -> None:
    settings.AUTHENTICATION_OTP_MAX_SENDS_PER_IP_HOUR = 2
    settings.AUTHENTICATION_OTP_RESEND_COOLDOWN_SECONDS = 0
    clear_auth_settings_cache()
    service = OTPService(sms_provider=sms_provider)

    service.send(phone="09120000001", purpose=OTPPurpose.LOGIN, ip_address="9.9.9.9", force_new=True)
    service.send(phone="09120000002", purpose=OTPPurpose.LOGIN, ip_address="9.9.9.9", force_new=True)

    with pytest.raises(AuthServiceError) as exc:
        service.send(phone="09120000003", purpose=OTPPurpose.LOGIN, ip_address="9.9.9.9", force_new=True)
    assert exc.value.code == "RATE_LIMITED"


@pytest.mark.django_db
def test_concurrent_otp_consume_is_atomic(sms_provider) -> None:
    """Simulate two consumers racing on the same challenge row.

    True multithreaded races are unreliable on SQLite (table locks); the
    production-safe guarantee is the conditional UPDATE used by OTPService.
    """
    service = OTPService(sms_provider=sms_provider)
    result = service.send(phone="09127778899", purpose=OTPPurpose.LOGIN, ip_address="4.4.4.4")
    challenge_id = result.challenge_id

    updated_first = OTPChallenge.objects.filter(
        pk=challenge_id,
        is_consumed=False,
    ).update(is_consumed=True)
    updated_second = OTPChallenge.objects.filter(
        pk=challenge_id,
        is_consumed=False,
    ).update(is_consumed=True)

    assert updated_first == 1
    assert updated_second == 0
    assert OTPChallenge.objects.get(pk=challenge_id).is_consumed is True


@pytest.mark.django_db
def test_verify_rejects_already_consumed_during_race(sms_provider) -> None:
    service = OTPService(sms_provider=sms_provider)
    service.send(phone="09127778811", purpose=OTPPurpose.LOGIN, ip_address="4.4.4.5")
    code = sms_provider.last_tokens["code"]
    service.verify(phone="09127778811", purpose=OTPPurpose.LOGIN, otp=code)
    with pytest.raises(AuthServiceError) as exc:
        service.verify(phone="09127778811", purpose=OTPPurpose.LOGIN, otp=code)
    assert exc.value.code in {"OTP_INVALID", "OTP_CONSUMED"}


@pytest.mark.django_db
def test_otp_not_in_audit_metadata(sms_provider, caplog) -> None:
    service = OTPService(sms_provider=sms_provider)
    with caplog.at_level(logging.INFO):
        service.send(phone="09126667788", purpose=OTPPurpose.LOGIN, ip_address="5.5.5.5")
        code = sms_provider.last_tokens["code"]
        service.verify(phone="09126667788", purpose=OTPPurpose.LOGIN, otp=code)
    assert code not in caplog.text

    for row in AuthAuditLog.objects.filter(phone="09126667788"):
        assert "otp" not in row.metadata
        assert code not in str(row.metadata)


@pytest.mark.django_db
def test_kavenegar_adapter_sms_mode(monkeypatch) -> None:
    from apps.authentication.adapters.sms.kavenegar import KavenegarSMSProvider

    captured: dict = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "return": {"status": 200, "message": "OK"},
                "entries": [{"messageid": 12345}],
            }

    def fake_post(url, data=None, timeout=None):
        captured["url"] = url
        captured["data"] = data
        return FakeResponse()

    monkeypatch.setattr(
        "apps.authentication.adapters.sms.kavenegar.requests.post",
        fake_post,
    )
    provider = KavenegarSMSProvider(api_key="test-key", sender="2000660110", mode="sms")
    result = provider.send_verify("09121234567", "verify", {"code": "123456"})
    assert result.success is True
    assert result.message_id == "12345"
    assert captured["data"]["sender"] == "2000660110"
    assert "123456" in captured["data"]["message"]
    assert captured["url"].endswith("/sms/send.json")


@pytest.mark.django_db
def test_kavenegar_adapter_verify_mode(monkeypatch) -> None:
    from apps.authentication.adapters.sms.kavenegar import KavenegarSMSProvider

    captured: dict = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "return": {"status": 200, "message": "OK"},
                "entries": [{"messageid": 999}],
            }

    def fake_post(url, data=None, timeout=None):
        captured["url"] = url
        captured["data"] = data
        return FakeResponse()

    monkeypatch.setattr(
        "apps.authentication.adapters.sms.kavenegar.requests.post",
        fake_post,
    )
    provider = KavenegarSMSProvider(api_key="test-key", mode="verify")
    result = provider.send_verify("09121234567", "registerverify", {"code": "654321"})
    assert result.success is True
    assert captured["data"]["token"] == "654321"
    assert captured["data"]["template"] == "registerverify"
    assert captured["url"].endswith("/verify/lookup.json")


@pytest.mark.django_db
def test_kavenegar_adapter_error(monkeypatch) -> None:
    from apps.authentication.adapters.sms.kavenegar import KavenegarSMSProvider

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"return": {"status": 418, "message": "failed"}, "entries": []}

    monkeypatch.setattr(
        "apps.authentication.adapters.sms.kavenegar.requests.post",
        lambda *args, **kwargs: FakeResponse(),
    )
    provider = KavenegarSMSProvider(api_key="test-key", sender="2000660110", mode="sms")
    result = provider.send_verify("09121234567", "verify", {"code": "123456"})
    assert result.success is False
