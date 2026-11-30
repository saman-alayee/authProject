from __future__ import annotations

from django.contrib.auth import logout
from django.contrib.auth.models import AnonymousUser
from django.http import HttpRequest, HttpResponse


class SessionVersionMiddleware:
    """Invalidate sessions when user.session_version no longer matches."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        user = getattr(request, "user", None)
        if user is not None and getattr(user, "is_authenticated", False):
            session_version = request.session.get("session_version")
            current = getattr(user, "session_version", 0)
            if session_version is None:
                request.session["session_version"] = current
            elif int(session_version) != int(current):
                logout(request)
                request.user = AnonymousUser()
        return self.get_response(request)
