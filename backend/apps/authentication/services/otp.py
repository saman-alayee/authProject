from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone
from rest_framework import status

from apps.authentication.adapters.sms import SMSProvider, get_sms_provider
from apps.authentication.adapters.sms.hybrid import HybridSMSProvider
from apps.authentication.conf import get_auth_settings
from apps.authentication.constants import AuthErrorCode
from apps.authentication.models import AuthAuditLog, OTPChallenge, OTPPurpose
from apps.authentication.services.audit import record_audit
from apps.authentication.services.otp_rate_limit import OTPRateLimiter
from apps.authentication.utils.exceptions import AuthServiceError

logger = logging.getLogger("apps.authentication.otp")


@dataclass(frozen=True, slots=True)
class OTPSendResult:
    phone: str
    purpose: str
    expires_in: int
    resend_available_in: int
    challenge_id: str
    debug_otp: str | None = None
    test_mode: bool = False
    reused: bool = False


@dataclass(frozen=True, slots=True)
class OTPVerifyResult:
    challenge: OTPChallenge
    phone: str
    purpose: str
    payload: dict[str, Any]


class OTPService:
    def __init__(self, sms_provider: SMSProvider | None = None) -> None:
        self.sms_provider = sms_provider or get_sms_provider()
        self.settings = get_auth_settings()
        self.rate_limiter = OTPRateLimiter(self.settings)

    def send(
        self,
        *,
        phone: str,
        purpose: str,
        ip_address: str | None = None,
        payload: dict[str, Any] | None = None,
        force_new: bool = False,
    ) -> OTPSendResult:
        self._validate_purpose(purpose)

        # Soft reopen (password↔OTP, edit-same-phone, new tab): reuse active SMS
        # and return backend-remaining countdown instead of RATE_LIMITED.
        if not force_new:
            reused = self._reuse_active_challenge(phone=phone, purpose=purpose)
            if reused is not None:
                return reused

        self.rate_limiter.enforce_before_send(phone=phone, purpose=purpose, ip_address=ip_address)

        code = self._generate_code()
        code_hash = self.hash_code(code=code, phone=phone, purpose=purpose)
        expires_at = timezone.now() + timedelta(seconds=self.settings.otp_ttl_seconds)
        challenge_payload = dict(payload or {})
        if self.settings.sms_debug_expose_otp:
            challenge_payload["_debug_otp"] = code

        with transaction.atomic():
            OTPChallenge.objects.filter(
                phone=phone,
                purpose=purpose,
                is_consumed=False,
            ).update(is_consumed=True, consumed_at=timezone.now())

            challenge = OTPChallenge.objects.create(
                phone=phone,
                purpose=purpose,
                code_hash=code_hash,
                payload=challenge_payload,
                max_attempts=self.settings.otp_max_attempts,
                expires_at=expires_at,
                request_ip=ip_address,
                send_status="pending",
            )

        template = self.settings.sms_templates.get(purpose, "verify")
        provider = self.sms_provider
        sms_result = provider.send_verify(
            phone=phone,
            template=template,
            tokens={"code": code},
        )

        if not sms_result.success:
            challenge.send_status = "failed"
            challenge.is_consumed = True
            challenge.consumed_at = timezone.now()
            challenge.save(update_fields=["send_status", "is_consumed", "consumed_at"])
            record_audit(
                event_type=AuthAuditLog.EventType.OTP_SEND_FAILED,
                phone=phone,
                success=False,
                ip_address=ip_address,
                metadata={"purpose": purpose, "provider": sms_result.provider},
            )
            raise AuthServiceError(
                AuthErrorCode.SMS_PROVIDER_ERROR,
                provider.format_error(sms_result),
                http_status=status.HTTP_502_BAD_GATEWAY,
                data={"provider": sms_result.provider},
            )

        challenge.send_status = "sent"
        challenge.provider_message_id = sms_result.message_id
        challenge.save(update_fields=["send_status", "provider_message_id"])

        self.rate_limiter.mark_sent(phone=phone, purpose=purpose, ip_address=ip_address)
        record_audit(
            event_type=AuthAuditLog.EventType.OTP_SENT,
            phone=phone,
            success=True,
            ip_address=ip_address,
            metadata={
                "purpose": purpose,
                "message_id": sms_result.message_id,
                "provider": sms_result.provider,
            },
        )
        logger.info(
            "OTP sent phone=%s purpose=%s challenge_id=%s provider=%s",
            phone,
            purpose,
            challenge.id,
            sms_result.provider,
        )

        test_mode = self._is_test_mode_send(provider=provider, sms_result_provider=sms_result.provider)
        debug_otp = None
        if test_mode and self.settings.sms_debug_expose_otp:
            debug_otp = code
            logger.warning(
                "SMS test mode: OTP exposed in API response for phone=%s purpose=%s",
                phone,
                purpose,
            )

        return OTPSendResult(
            phone=phone,
            purpose=purpose,
            expires_in=self.settings.otp_ttl_seconds,
            resend_available_in=self.settings.otp_resend_cooldown_seconds,
            challenge_id=str(challenge.id),
            debug_otp=debug_otp,
            test_mode=test_mode,
            reused=False,
        )

    def _reuse_active_challenge(self, *, phone: str, purpose: str) -> OTPSendResult | None:
        """Return remaining timers for an in-flight OTP without sending a new SMS."""
        cooldown_remaining = self.rate_limiter.get_resend_cooldown_remaining(
            phone=phone,
            purpose=purpose,
        )
        challenge = (
            OTPChallenge.objects.filter(phone=phone, purpose=purpose, is_consumed=False)
            .order_by("-created_at")
            .first()
        )

        if challenge is not None and challenge.is_usable:
            expires_in = max(0, int((challenge.expires_at - timezone.now()).total_seconds()))
            debug_otp = None
            if self.settings.sms_debug_expose_otp:
                raw = (challenge.payload or {}).get("_debug_otp")
                if isinstance(raw, str) and raw.isdigit():
                    debug_otp = raw
            return OTPSendResult(
                phone=phone,
                purpose=purpose,
                expires_in=expires_in,
                resend_available_in=max(0, cooldown_remaining),
                challenge_id=str(challenge.id),
                debug_otp=debug_otp,
                test_mode=bool(debug_otp),
                reused=True,
            )

        # OTP expired/missing but resend cooldown still running — open OTP UI with wait.
        if cooldown_remaining > 0:
            return OTPSendResult(
                phone=phone,
                purpose=purpose,
                expires_in=0,
                resend_available_in=cooldown_remaining,
                challenge_id=str(challenge.id) if challenge is not None else "",
                debug_otp=None,
                test_mode=False,
                reused=True,
            )

        return None

    def _is_test_mode_send(self, *, provider: SMSProvider, sms_result_provider: str) -> bool:
        if isinstance(provider, HybridSMSProvider):
            return bool(getattr(provider, "last_test_mode", True))
        if self.settings.sms_provider == "console" or provider.name == "console":
            return True
        if sms_result_provider == "console":
            return True
        return False

    def verify(
        self,
        *,
        phone: str,
        purpose: str,
        otp: str,
        ip_address: str | None = None,
    ) -> OTPVerifyResult:
        self._validate_purpose(purpose)
        otp_clean = (otp or "").strip()
        if not otp_clean.isdigit() or len(otp_clean) != self.settings.otp_length:
            raise AuthServiceError(
                AuthErrorCode.OTP_INVALID,
                "کد تأیید نامعتبر است.",
                errors={"otp": ["کد تأیید نامعتبر است."]},
            )

        with transaction.atomic():
            challenge = (
                OTPChallenge.objects.select_for_update()
                .filter(phone=phone, purpose=purpose, is_consumed=False)
                .order_by("-created_at")
                .first()
            )
            if challenge is None:
                record_audit(
                    event_type=AuthAuditLog.EventType.OTP_FAILED,
                    phone=phone,
                    success=False,
                    ip_address=ip_address,
                    metadata={"purpose": purpose, "reason": "not_found"},
                )
                raise AuthServiceError(AuthErrorCode.OTP_INVALID, "کد تأیید نامعتبر است.")

            if challenge.is_expired:
                challenge.is_consumed = True
                challenge.consumed_at = timezone.now()
                challenge.save(update_fields=["is_consumed", "consumed_at"])
                record_audit(
                    event_type=AuthAuditLog.EventType.OTP_FAILED,
                    phone=phone,
                    success=False,
                    ip_address=ip_address,
                    metadata={"purpose": purpose, "reason": "expired"},
                )
                self.rate_limiter.clear_resend_cooldown(phone=phone, purpose=purpose)
                raise AuthServiceError(AuthErrorCode.OTP_EXPIRED, "کد تأیید منقضی شده است.")

            if challenge.attempts >= challenge.max_attempts:
                challenge.is_consumed = True
                challenge.consumed_at = timezone.now()
                challenge.save(update_fields=["is_consumed", "consumed_at"])
                self.rate_limiter.clear_resend_cooldown(phone=phone, purpose=purpose)
                raise AuthServiceError(
                    AuthErrorCode.OTP_MAX_ATTEMPTS,
                    "تعداد تلاش‌های مجاز برای این کد به پایان رسیده است.",
                    http_status=status.HTTP_429_TOO_MANY_REQUESTS,
                )

            expected = challenge.code_hash
            actual = self.hash_code(code=otp_clean, phone=phone, purpose=purpose)
            if not hmac.compare_digest(expected, actual):
                challenge.attempts += 1
                update_fields = ["attempts"]
                if challenge.attempts >= challenge.max_attempts:
                    challenge.is_consumed = True
                    challenge.consumed_at = timezone.now()
                    update_fields.extend(["is_consumed", "consumed_at"])
                challenge.save(update_fields=update_fields)
                record_audit(
                    event_type=AuthAuditLog.EventType.OTP_FAILED,
                    phone=phone,
                    success=False,
                    ip_address=ip_address,
                    metadata={"purpose": purpose, "reason": "mismatch"},
                )
                raise AuthServiceError(AuthErrorCode.OTP_INVALID, "کد تأیید نامعتبر است.")

            updated = OTPChallenge.objects.filter(
                pk=challenge.pk,
                is_consumed=False,
            ).update(is_consumed=True, consumed_at=timezone.now())
            if updated != 1:
                raise AuthServiceError(
                    AuthErrorCode.OTP_CONSUMED,
                    "این کد قبلاً استفاده شده است.",
                )

            challenge.refresh_from_db()

        # Successful verify ends this OTP cycle — allow an immediate new send after logout/re-login.
        self.rate_limiter.clear_resend_cooldown(phone=phone, purpose=purpose)

        record_audit(
            event_type=AuthAuditLog.EventType.OTP_VERIFIED,
            phone=phone,
            success=True,
            ip_address=ip_address,
            metadata={"purpose": purpose},
        )
        return OTPVerifyResult(
            challenge=challenge,
            phone=phone,
            purpose=purpose,
            payload=dict(challenge.payload or {}),
        )

    def hash_code(self, *, code: str, phone: str, purpose: str) -> str:
        material = f"{code}:{phone}:{purpose}:{self.settings.otp_pepper}"
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def _generate_code(self) -> str:
        upper = 10**self.settings.otp_length
        return str(secrets.randbelow(upper)).zfill(self.settings.otp_length)

    @staticmethod
    def _validate_purpose(purpose: str) -> None:
        valid = {choice.value for choice in OTPPurpose}
        if purpose not in valid:
            raise AuthServiceError(
                AuthErrorCode.VALIDATION_ERROR,
                "نوع عملیات نامعتبر است.",
                errors={"purpose": ["نوع عملیات نامعتبر است."]},
            )
