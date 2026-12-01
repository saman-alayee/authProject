from __future__ import annotations

from typing import Any

from rest_framework import status
from rest_framework.exceptions import APIException, Throttled, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler


class AuthServiceError(Exception):
    """Domain error raised by authentication services."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        http_status: int = status.HTTP_400_BAD_REQUEST,
        errors: Any = None,
        data: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status
        self.errors = errors
        self.data = data


class AuthAPIException(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "auth_error"
    default_detail = "خطای احراز هویت."

    def __init__(
        self,
        code: str,
        detail: str,
        *,
        http_status: int | None = None,
        errors: Any = None,
        data: Any = None,
    ) -> None:
        self.auth_code = code
        self.auth_errors = errors
        self.auth_data = data
        if http_status is not None:
            self.status_code = http_status
        super().__init__(detail=detail, code=code)


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, AuthServiceError):
        return Response(
            {
                "success": False,
                "code": exc.code,
                "message": exc.message,
                "errors": exc.errors,
                "data": exc.data,
            },
            status=exc.http_status,
        )

    if isinstance(exc, AuthAPIException):
        return Response(
            {
                "success": False,
                "code": exc.auth_code,
                "message": str(exc.detail),
                "errors": exc.auth_errors,
                "data": exc.auth_data,
            },
            status=exc.status_code,
        )

    response = exception_handler(exc, context)
    if response is None:
        return None

    code = "ERROR"
    message = "خطایی رخ داد."
    errors = None
    data = None

    if isinstance(exc, ValidationError):
        code = "VALIDATION_ERROR"
        message = "اطلاعات ورودی نامعتبر است."
        errors = response.data
        # Prefer explicit email field message over the generic validation banner.
        if isinstance(errors, dict):
            email_errors = errors.get("email")
            if isinstance(email_errors, list) and email_errors:
                first = email_errors[0]
                message = str(getattr(first, "string", first))
            elif isinstance(email_errors, str) and email_errors:
                message = email_errors
    elif isinstance(exc, Throttled):
        code = "RATE_LIMITED"
        message = "تعداد درخواست‌ها بیش از حد مجاز است."
        wait = getattr(exc, "wait", None)
        data = {"retryAfter": int(wait) if wait is not None else None}
    elif isinstance(exc, APIException):
        code = str(getattr(exc, "default_code", "ERROR")).upper()
        detail = response.data.get("detail", message) if isinstance(response.data, dict) else response.data
        message = str(detail)

    response.data = {
        "success": False,
        "code": code,
        "message": message,
        "errors": errors,
        "data": data,
    }
    return response
