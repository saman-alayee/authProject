from __future__ import annotations

from typing import Any

from rest_framework import status
from rest_framework.response import Response


def api_response(
    *,
    success: bool,
    code: str,
    message: str,
    data: Any = None,
    errors: Any = None,
    http_status: int = status.HTTP_200_OK,
) -> Response:
    payload: dict[str, Any] = {
        "success": success,
        "code": code,
        "message": message,
        "data": data,
    }
    if not success:
        payload["errors"] = errors
    return Response(payload, status=http_status)


def success_response(
    *,
    code: str = "OK",
    message: str = "موفق",
    data: Any = None,
    http_status: int = status.HTTP_200_OK,
) -> Response:
    return api_response(
        success=True,
        code=code,
        message=message,
        data=data,
        http_status=http_status,
    )


def error_response(
    *,
    code: str,
    message: str,
    errors: Any = None,
    data: Any = None,
    http_status: int = status.HTTP_400_BAD_REQUEST,
) -> Response:
    return api_response(
        success=False,
        code=code,
        message=message,
        data=data,
        errors=errors,
        http_status=http_status,
    )
