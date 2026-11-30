from __future__ import annotations

import logging
from typing import Mapping
from uuid import uuid4

from .base import SMSProvider, SMSSendResult

logger = logging.getLogger("apps.authentication.sms")


class ConsoleSMSProvider(SMSProvider):
    """Development provider — never logs the OTP code itself."""

    name = "console"

    def send_verify(
        self,
        phone: str,
        template: str,
        tokens: Mapping[str, str],
    ) -> SMSSendResult:
        message_id = f"console-{uuid4().hex[:12]}"
        token_keys = sorted(tokens.keys())
        # Intentionally omit token values from logs to avoid leaking OTP.
        logger.info(
            "SMS console dispatch phone=%s template=%s token_keys=%s message_id=%s",
            phone,
            template,
            token_keys,
            message_id,
        )
        # Store last payload on instance for tests (not logged).
        self.last_tokens = dict(tokens)
        self.last_phone = phone
        self.last_template = template
        return SMSSendResult(success=True, provider=self.name, message_id=message_id)
