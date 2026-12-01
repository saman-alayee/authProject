from __future__ import annotations

import pytest
from django.core.cache import cache
from freezegun import freeze_time

from apps.authentication.models import OTPChallenge, OTPPurpose
from apps.authentication.services.otp import OTPService
from apps.authentication.utils.exceptions import AuthServiceError


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.mark.django_db
def test_otp_send_and_verify(sms_provider) -> None:
    service = OTPService(sms_provider=sms_provider)
    result = service.send(phone="09121111111", purpose=OTPPurpose.LOGIN, ip_address="1.1.1.1")
    assert result.expires_in == 300
    code = sms_provider.last_tokens["code"]
    challenge = OTPChallenge.objects.get(pk=result.challenge_id)
    assert challenge.code_hash != code
    assert code not in challenge.code_hash

    verified = service.verify(
        phone="09121111111",
        purpose=OTPPurpose.LOGIN,
        otp=code,
        ip_address="1.1.1.1",
    )
    assert verified.challenge.is_consumed is True


@pytest.mark.django_db
def test_otp_single_use(sms_provider) -> None:
    service = OTPService(sms_provider=sms_provider)
    service.send(phone="09121111112", purpose=OTPPurpose.LOGIN)
    code = sms_provider.last_tokens["code"]
    service.verify(phone="09121111112", purpose=OTPPurpose.LOGIN, otp=code)
    with pytest.raises(AuthServiceError) as exc:
        service.verify(phone="09121111112", purpose=OTPPurpose.LOGIN, otp=code)
    assert exc.value.code == "OTP_INVALID"


@pytest.mark.django_db
def test_otp_wrong_code_and_max_attempts(sms_provider, settings) -> None:
    settings.AUTHENTICATION_OTP_MAX_ATTEMPTS = 3
    from apps.authentication.conf import clear_auth_settings_cache

    clear_auth_settings_cache()
    service = OTPService(sms_provider=sms_provider)
    service.send(phone="09121111113", purpose=OTPPurpose.LOGIN)
    for _ in range(3):
        with pytest.raises(AuthServiceError) as exc:
            service.verify(phone="09121111113", purpose=OTPPurpose.LOGIN, otp="000000")
        assert exc.value.code in {"OTP_INVALID", "OTP_MAX_ATTEMPTS"}


@pytest.mark.django_db
def test_otp_expiry(sms_provider) -> None:
    service = OTPService(sms_provider=sms_provider)
    with freeze_time("2024-01-01 12:00:00"):
        service.send(phone="09121111114", purpose=OTPPurpose.LOGIN)
        code = sms_provider.last_tokens["code"]
    with freeze_time("2024-01-01 12:10:00"):
        with pytest.raises(AuthServiceError) as exc:
            service.verify(phone="09121111114", purpose=OTPPurpose.LOGIN, otp=code)
        assert exc.value.code == "OTP_EXPIRED"


@pytest.mark.django_db
def test_otp_purpose_binding(sms_provider) -> None:
    service = OTPService(sms_provider=sms_provider)
    service.send(phone="09121111115", purpose=OTPPurpose.LOGIN)
    code = sms_provider.last_tokens["code"]
    with pytest.raises(AuthServiceError):
        service.verify(phone="09121111115", purpose=OTPPurpose.REGISTER, otp=code)


@pytest.mark.django_db
def test_otp_resend_cooldown(sms_provider) -> None:
    service = OTPService(sms_provider=sms_provider)
    first = service.send(phone="09121111116", purpose=OTPPurpose.LOGIN)
    code = sms_provider.last_tokens["code"]
    # Soft reopen reuses the active challenge instead of rate-limiting.
    reused = service.send(phone="09121111116", purpose=OTPPurpose.LOGIN)
    assert reused.reused is True
    assert reused.challenge_id == first.challenge_id
    assert sms_provider.last_tokens["code"] == code
    with pytest.raises(AuthServiceError) as exc:
        service.send(phone="09121111116", purpose=OTPPurpose.LOGIN, force_new=True)
    assert exc.value.code == "RATE_LIMITED"


@pytest.mark.django_db
def test_otp_soft_reuse_returns_remaining_cooldown(sms_provider, settings) -> None:
    settings.AUTHENTICATION_OTP_RESEND_COOLDOWN_SECONDS = 120
    settings.AUTHENTICATION_OTP_TTL_SECONDS = 300
    from apps.authentication.conf import clear_auth_settings_cache

    clear_auth_settings_cache()
    service = OTPService(sms_provider=sms_provider)
    with freeze_time("2024-01-01 12:00:00"):
        first = service.send(phone="09121111119", purpose=OTPPurpose.LOGIN)
    with freeze_time("2024-01-01 12:00:14"):
        reused = service.send(phone="09121111119", purpose=OTPPurpose.LOGIN)
    assert reused.reused is True
    assert reused.challenge_id == first.challenge_id
    assert reused.resend_available_in == 106
    assert 280 <= reused.expires_in <= 286


@pytest.mark.django_db
def test_otp_cooldown_cleared_after_successful_verify(sms_provider) -> None:
    """After a successful OTP login, the user must be able to request a new OTP immediately."""
    service = OTPService(sms_provider=sms_provider)
    phone = "09121111118"
    service.send(phone=phone, purpose=OTPPurpose.LOGIN)
    code = sms_provider.last_tokens["code"]
    service.verify(phone=phone, purpose=OTPPurpose.LOGIN, otp=code)
    # Must not raise RATE_LIMITED from resend cooldown.
    again = service.send(phone=phone, purpose=OTPPurpose.LOGIN)
    assert again.challenge_id


@pytest.mark.django_db
def test_otp_not_logged_plaintext(sms_provider, caplog) -> None:
    import logging

    service = OTPService(sms_provider=sms_provider)
    with caplog.at_level(logging.INFO, logger="apps.authentication.sms"):
        service.send(phone="09121111117", purpose=OTPPurpose.LOGIN)
        code = sms_provider.last_tokens["code"]
    assert code not in caplog.text
