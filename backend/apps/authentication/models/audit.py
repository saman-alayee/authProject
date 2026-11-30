from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models


class AuthAuditLog(models.Model):
    class EventType(models.TextChoices):
        OTP_SENT = "otp_sent", "OTP sent"
        OTP_SEND_FAILED = "otp_send_failed", "OTP send failed"
        OTP_VERIFIED = "otp_verified", "OTP verified"
        OTP_FAILED = "otp_failed", "OTP failed"
        REGISTERED = "registered", "Registered"
        PROFILE_COMPLETED = "profile_completed", "Profile completed"
        LOGIN_OTP = "login_otp", "Login OTP"
        LOGIN_PASSWORD = "login_password", "Login password"
        LOGIN_FAILED = "login_failed", "Login failed"
        LOGOUT = "logout", "Logout"
        PASSWORD_SET = "password_set", "Password set"
        PASSWORD_CHANGED = "password_changed", "Password changed"
        PASSWORD_RESET = "password_reset", "Password reset"
        PHONE_CHANGE = "phone_change", "Phone change"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="auth_audit_logs",
    )
    phone = models.CharField(max_length=15, blank=True, default="", db_index=True)
    event_type = models.CharField(max_length=32, choices=EventType.choices, db_index=True)
    success = models.BooleanField(default=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.event_type}:{self.phone}:{self.created_at.isoformat()}"
