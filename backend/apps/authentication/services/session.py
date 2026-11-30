from __future__ import annotations

from django.contrib.auth import login, logout
from django.http import HttpRequest

from apps.authentication.models import User


class SessionService:
    """Cookie/session helpers with session-fixation protection."""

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
