from __future__ import annotations

from apps.authentication.services.otp import OTPService


class OTPBackedService:
    """Shared constructor for services that depend on OTPService."""

    def __init__(self, otp_service: OTPService | None = None) -> None:
        self.otp_service = otp_service or OTPService()
