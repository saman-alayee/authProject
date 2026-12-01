from __future__ import annotations

from typing import Any

from apps.authentication.services.otp import OTPSendResult


def otp_send_payload(result: OTPSendResult) -> dict[str, Any]:
    data: dict[str, Any] = {
        "phone": result.phone,
        "purpose": result.purpose,
        "expiresIn": result.expires_in,
        "resendAvailableIn": result.resend_available_in,
        "testMode": bool(result.test_mode or result.debug_otp),
        "reused": bool(result.reused),
    }
    if result.debug_otp:
        data["debugOtp"] = result.debug_otp
    return data
