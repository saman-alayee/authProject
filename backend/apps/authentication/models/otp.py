from __future__ import annotations

import uuid

from django.db import models
from django.utils import timezone


class OTPPurpose(models.TextChoices):
    REGISTER = "register", "Register"
    LOGIN = "login", "Login"
    PASSWORD_RESET = "password_reset", "Password reset"
    PHONE_CHANGE = "phone_change", "Phone change"


class OTPChallenge(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone = models.CharField(max_length=15, db_index=True)
    purpose = models.CharField(max_length=32, choices=OTPPurpose.choices, db_index=True)
    code_hash = models.CharField(max_length=128)
    payload = models.JSONField(default=dict, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    is_consumed = models.BooleanField(default=False, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    consumed_at = models.DateTimeField(null=True, blank=True)
    request_ip = models.GenericIPAddressField(null=True, blank=True)
    send_status = models.CharField(max_length=32, default="pending")
    provider_message_id = models.CharField(max_length=128, blank=True, default="")

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=["phone", "purpose", "is_consumed", "expires_at"],
                name="auth_otp_lookup_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.purpose}:{self.phone}:{self.id}"

    @property
    def is_expired(self) -> bool:
        return timezone.now() >= self.expires_at

    @property
    def is_usable(self) -> bool:
        return (
            not self.is_consumed
            and not self.is_expired
            and self.attempts < self.max_attempts
        )
