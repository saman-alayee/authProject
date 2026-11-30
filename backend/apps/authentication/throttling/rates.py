from __future__ import annotations

from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class AuthCheckPhoneThrottle(AnonRateThrottle):
    scope = "auth_check_phone"


class AuthOTPThrottle(AnonRateThrottle):
    scope = "auth_otp"


class AuthLoginPasswordThrottle(AnonRateThrottle):
    scope = "auth_login_password"


class AuthAuthenticatedThrottle(UserRateThrottle):
    scope = "auth_authenticated"
