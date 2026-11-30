from __future__ import annotations

from rest_framework.authentication import SessionAuthentication


class CSRFSessionAuthentication(SessionAuthentication):
    """Session auth that enforces CSRF for anonymous unsafe requests too.

    DRF's default SessionAuthentication only runs CSRF checks after a user is
    authenticated. For cookie-based SPA login/register flows we need CSRF on
    all mutating endpoints.
    """

    def authenticate(self, request):
        result = super().authenticate(request)
        if result is None and request.method not in SAFE_METHODS:
            self.enforce_csrf(request)
        return result


SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})
