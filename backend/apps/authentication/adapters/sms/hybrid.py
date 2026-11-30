from __future__ import annotations

import logging
from typing import Mapping

from apps.authentication.utils.phone import InvalidPhoneError, normalize_iran_mobile

from .base import SMSProvider, SMSSendResult
from .console import ConsoleSMSProvider
from .kavenegar import KavenegarSMSProvider

logger = logging.getLogger("apps.authentication.sms")


def normalize_owner_phones(raw_phones: list[str] | tuple[str, ...] | str) -> frozenset[str]:
    """Normalize a comma-separated or iterable list of owner phones to ``09…`` form."""
    if isinstance(raw_phones, str):
        parts = [part.strip() for part in raw_phones.split(",")]
    else:
        parts = [str(part).strip() for part in raw_phones]

    normalized: set[str] = set()
    for part in parts:
        if not part:
            continue
        try:
            normalized.add(normalize_iran_mobile(part))
        except InvalidPhoneError:
            digits = "".join(ch for ch in part if ch.isdigit())
            if digits.startswith("98") and len(digits) >= 12:
                digits = f"0{digits[2:]}"
            elif digits.startswith("9") and len(digits) == 10:
                digits = f"0{digits}"
            if len(digits) == 11 and digits.startswith("09"):
                normalized.add(digits)
    return frozenset(normalized)


class HybridSMSProvider(SMSProvider):
    """Send real Kavenegar SMS only to owner phones; everyone else uses console test mode."""

    name = "hybrid"

    def __init__(
        self,
        *,
        owner_phones: frozenset[str],
        kavenegar: KavenegarSMSProvider | None,
        console: ConsoleSMSProvider | None = None,
    ) -> None:
        self.owner_phones = frozenset(owner_phones)
        self.kavenegar = kavenegar
        self.console = console or ConsoleSMSProvider()
        self.last_route = "console"
        self.last_test_mode = True

    def is_owner(self, phone: str) -> bool:
        try:
            normalized = normalize_iran_mobile(phone)
        except InvalidPhoneError:
            normalized = phone
        return normalized in self.owner_phones

    def send_verify(
        self,
        phone: str,
        template: str,
        tokens: Mapping[str, str],
    ) -> SMSSendResult:
        if self.is_owner(phone) and self.kavenegar is not None:
            self.last_route = "kavenegar"
            self.last_test_mode = False
            logger.info("Hybrid SMS route=kavenegar phone=%s", phone)
            return self.kavenegar.send_verify(phone=phone, template=template, tokens=tokens)

        self.last_route = "console"
        self.last_test_mode = True
        logger.info("Hybrid SMS route=console(test) phone=%s", phone)
        return self.console.send_verify(phone=phone, template=template, tokens=tokens)

    def format_error(self, result: SMSSendResult) -> str:
        if self.kavenegar is not None and result.provider == self.kavenegar.name:
            return self.kavenegar.format_error(result)
        return super().format_error(result)
