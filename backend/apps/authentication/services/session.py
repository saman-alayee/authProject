from __future__ import annotations

from django.contrib.auth import login, logout
from django.http import HttpRequest
from rest_framework import status

from apps.authentication.constants import AuthErrorCode
from apps.authentication.models import User
from apps.authentication.utils.exceptions import AuthServiceError


class SessionService:
    """Cookie/session helpers with session-fixation protection."""

    ALREADY_AUTH_MESSAGE = (
        "لطفاً ابتدا از حساب قبلی خارج شوید، سپس برای ورود با این حساب تلاش کنید."
    )

    @staticmethod
    def ensure_can_authenticate(request: HttpRequest, phone: str) -> None:
        """Block switching accounts in another tab without an explicit logout."""
        user = getattr(request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            return
        current_phone = getattr(user, "phone", None)
        if current_phone and current_phone == phone:
            return
        raise AuthServiceError(
            AuthErrorCode.ALREADY_AUTHENTICATED,
            SessionService.ALREADY_AUTH_MESSAGE,
            http_status=status.HTTP_409_CONFLICT,
            data={"currentPhone": current_phone},
        )

    @staticmethod
    def create_session(request: HttpRequest, user: User) -> None:
        login(request, user)
        # Rotate session key after privilege change to prevent fixation.
        request.session.cycle_key()
        request.session["session_version"] = user.session_version
        request.session.set_expiry(request.session.get_expiry_age())

    @staticmethod
    def destroy_session(request: HttpRequest) -> None:
        logout(request)

    @staticmethod
    def sync_session_version(request: HttpRequest, user: User) -> None:
        request.session["session_version"] = int(user.session_version)
        request.session.modified = True
