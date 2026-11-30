from __future__ import annotations

from typing import Any

from apps.authentication.models import AuthAuditLog, User


def record_audit(
    *,
    event_type: AuthAuditLog.EventType | str,
    phone: str = "",
    user: User | None = None,
    success: bool = True,
    ip_address: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuthAuditLog:
    safe_metadata = dict(metadata or {})
    for banned in ("otp", "code", "password", "token"):
        safe_metadata.pop(banned, None)

    resolved = event_type.value if isinstance(event_type, AuthAuditLog.EventType) else event_type
    return AuthAuditLog.objects.create(
        event_type=resolved,
        phone=phone,
        user=user,
        success=success,
        ip_address=ip_address,
        metadata=safe_metadata,
    )
