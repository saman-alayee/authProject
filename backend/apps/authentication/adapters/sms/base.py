from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True, slots=True)
class SMSSendResult:
    success: bool
    provider: str
    message_id: str = ""
    error_code: str = ""
    error_message: str = ""

    def client_message(self) -> str:
        """Safe, user-facing message (providers may override via subclass helpers)."""
        text = (self.error_message or "").strip()
        if text:
            return f"ارسال پیامک ناموفق بود: {text}"
        return "ارسال پیامک با خطا مواجه شد. لطفاً دوباره تلاش کنید."


class SMSProvider(ABC):
    """Independent SMS interface — swap providers without touching auth logic."""

    name: str = "base"

    @abstractmethod
    def send_verify(
        self,
        phone: str,
        template: str,
        tokens: Mapping[str, str],
    ) -> SMSSendResult:
        raise NotImplementedError

    def format_error(self, result: SMSSendResult) -> str:
        """Map provider-specific failures to a clear client message."""
        return result.client_message()
