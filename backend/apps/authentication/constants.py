"""Shared auth domain constants — keep API/service strings in one place."""
from __future__ import annotations

from enum import StrEnum


class AuthErrorCode(StrEnum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    ACCOUNT_NOT_FOUND = "ACCOUNT_NOT_FOUND"
    ACCOUNT_EXISTS = "ACCOUNT_EXISTS"
    ACCOUNT_DISABLED = "ACCOUNT_DISABLED"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    PASSWORD_NOT_SET = "PASSWORD_NOT_SET"
    PASSWORD_ALREADY_SET = "PASSWORD_ALREADY_SET"
    PROFILE_ALREADY_COMPLETE = "PROFILE_ALREADY_COMPLETE"
    OTP_INVALID = "OTP_INVALID"
    OTP_EXPIRED = "OTP_EXPIRED"
    OTP_MAX_ATTEMPTS = "OTP_MAX_ATTEMPTS"
    OTP_CONSUMED = "OTP_CONSUMED"
    RESET_SESSION_EXPIRED = "RESET_SESSION_EXPIRED"
    RATE_LIMITED = "RATE_LIMITED"
    PASSWORD_LOCKED = "PASSWORD_LOCKED"
    SMS_PROVIDER_ERROR = "SMS_PROVIDER_ERROR"
    FORBIDDEN = "FORBIDDEN"
    ALREADY_AUTHENTICATED = "ALREADY_AUTHENTICATED"


class AuthResponseCode(StrEnum):
    OK = "OK"
    OTP_SENT = "OTP_SENT"
    REGISTERED = "REGISTERED"
    PROFILE_COMPLETED = "PROFILE_COMPLETED"
    LOGGED_IN = "LOGGED_IN"
    LOGGED_OUT = "LOGGED_OUT"


class AuthNextStep(StrEnum):
    """Server-driven next steps returned by check-phone / verify flows."""

    REGISTER = "register"
    LOGIN_OTP = "login_otp"
    LOGIN_CHOICE = "login_choice"
    COMPLETE_PROFILE = "complete_profile"
    SET_NEW_PASSWORD = "set_new_password"
    SET_PASSWORD_OPTIONAL = "set_password_optional"
