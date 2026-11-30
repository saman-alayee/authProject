from __future__ import annotations

import logging
import re
from typing import Mapping
from urllib.parse import quote

import requests

from .base import SMSProvider, SMSSendResult

logger = logging.getLogger("apps.authentication.sms")

DEFAULT_OTP_MESSAGE = "تست کد تأیید شما: {code}"


def to_kavenegar_receptor(phone: str) -> str:
    """Normalize receptor to the format Kavenegar accepts best: ``09xxxxxxxxx``."""
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("0098"):
        digits = digits[4:]
    elif digits.startswith("98") and len(digits) >= 12:
        digits = digits[2:]
    if digits.startswith("9") and len(digits) == 10:
        digits = f"0{digits}"
    return digits



class KavenegarSMSProvider(SMSProvider):
    """Kavenegar adapter supporting both sms/send and verify/lookup."""

    name = "kavenegar"
    base_url = "https://api.kavenegar.com/v1"

    def __init__(
        self,
        api_key: str,
        *,
        sender: str = "",
        mode: str = "sms",
        message_template: str = DEFAULT_OTP_MESSAGE,
        timeout: float = 10.0,
    ) -> None:
        if not api_key:
            raise ValueError("Kavenegar API key is required.")
        self.api_key = api_key
        self.sender = sender.strip()
        self.mode = (mode or "sms").strip().lower()
        self.message_template = message_template or DEFAULT_OTP_MESSAGE
        self.timeout = timeout
        if self.mode == "sms" and not self.sender:
            raise ValueError("Kavenegar sender line is required for sms mode.")

    def send_verify(
        self,
        phone: str,
        template: str,
        tokens: Mapping[str, str],
    ) -> SMSSendResult:
        if self.mode == "verify":
            return self._send_verify_lookup(phone=phone, template=template, tokens=tokens)
        return self._send_sms(phone=phone, tokens=tokens)

    def _send_sms(self, *, phone: str, tokens: Mapping[str, str]) -> SMSSendResult:
        code = self._extract_code(tokens)
        values = {**dict(tokens), "code": code}
        message = self.message_template.format(**values)
        receptor = to_kavenegar_receptor(phone)
        params: dict[str, str] = {
            "receptor": receptor,
            "sender": self.sender,
            "message": message,
        }
        url = f"{self.base_url}/{quote(self.api_key)}/sms/send.json"
        return self._request(url=url, params=params, phone=receptor, context="sms/send")

    def _send_verify_lookup(
        self,
        *,
        phone: str,
        template: str,
        tokens: Mapping[str, str],
    ) -> SMSSendResult:
        receptor = to_kavenegar_receptor(phone)
        params: dict[str, str] = {
            "receptor": receptor,
            "template": template,
            "type": "sms",
        }
        params.update(self._map_verify_tokens(tokens))
        url = f"{self.base_url}/{quote(self.api_key)}/verify/lookup.json"
        return self._request(
            url=url,
            params=params,
            phone=receptor,
            context=f"verify/lookup:{template}",
        )

    def _request(
        self,
        *,
        url: str,
        params: dict[str, str],
        phone: str,
        context: str,
    ) -> SMSSendResult:
        try:
            response = requests.post(url, data=params, timeout=self.timeout)
            payload = response.json()
        except requests.RequestException as exc:
            logger.exception("Kavenegar request failed phone=%s context=%s", phone, context)
            return SMSSendResult(
                success=False,
                provider=self.name,
                error_code="NETWORK_ERROR",
                error_message=str(exc),
            )
        except ValueError as exc:
            logger.exception("Kavenegar invalid JSON phone=%s context=%s", phone, context)
            return SMSSendResult(
                success=False,
                provider=self.name,
                error_code="INVALID_RESPONSE",
                error_message=str(exc),
            )

        return_obj = payload.get("return", {}) if isinstance(payload, dict) else {}
        status_code = return_obj.get("status")
        message = return_obj.get("message", "")
        entries = payload.get("entries") if isinstance(payload, dict) else None
        message_id = ""
        if isinstance(entries, list) and entries:
            message_id = str(entries[0].get("messageid", ""))
        elif isinstance(entries, dict):
            message_id = str(entries.get("messageid", ""))

        if response.status_code == 200 and status_code == 200:
            logger.info(
                "Kavenegar OTP sent phone=%s context=%s message_id=%s",
                phone,
                context,
                message_id,
            )
            return SMSSendResult(
                success=True,
                provider=self.name,
                message_id=message_id,
            )

        logger.warning(
            "Kavenegar OTP failed phone=%s context=%s status=%s message=%s",
            phone,
            context,
            status_code,
            message,
        )
        return SMSSendResult(
            success=False,
            provider=self.name,
            message_id=message_id,
            error_code=str(status_code or response.status_code),
            error_message=str(message or "Kavenegar error"),
        )

    @staticmethod
    def _extract_code(tokens: Mapping[str, str]) -> str:
        for key in ("code", "token", "otp"):
            if tokens.get(key):
                return str(tokens[key])
        if tokens:
            return str(next(iter(tokens.values())))
        return ""

    def format_error(self, result: SMSSendResult) -> str:
        text = (result.error_message or "").strip()
        code = str(result.error_code or "").strip()
        if code == "501" or "صاحب حساب" in text:
            return (
                "حساب کاوه‌نگار در حالت آزمایشی است و فقط به شماره صاحب حساب "
                "اجازه ارسال می‌دهد. همان شماره پنل را وارد کنید یا حساب را ارتقا دهید."
            )
        return super().format_error(result)

    @staticmethod
    def _map_verify_tokens(tokens: Mapping[str, str]) -> dict[str, str]:
        """Map app tokens to Kavenegar verify/lookup token/token2/token3 params."""
        if "token" in tokens:
            mapped = {k: str(v) for k, v in tokens.items() if k.startswith("token")}
            if mapped:
                return mapped

        ordered: list[str] = []
        if "code" in tokens:
            ordered.append(str(tokens["code"]))
        for key, value in tokens.items():
            if key == "code":
                continue
            ordered.append(str(value))

        mapped: dict[str, str] = {}
        for index, value in enumerate(ordered[:3], start=1):
            mapped["token" if index == 1 else f"token{index}"] = value
        return mapped
