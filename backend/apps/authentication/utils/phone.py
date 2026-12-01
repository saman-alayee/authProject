"""Iranian mobile phone normalization and validation."""
from __future__ import annotations

import re

import phonenumbers
from phonenumbers import NumberParseException

_IRAN_MOBILE_RE = re.compile(r"^09\d{9}$")
_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


class InvalidPhoneError(ValueError):
    """Raised when a phone number cannot be normalized."""


def to_english_digits(value: str) -> str:
    """Convert Persian / Arabic-Indic digits to ASCII 0-9."""
    return value.translate(_PERSIAN_DIGITS)


def normalize_iran_mobile(raw: str) -> str:
    """Normalize various Iranian mobile formats to ``09xxxxxxxxx``."""
    if raw is None:
        raise InvalidPhoneError("شماره موبایل الزامی است.")

    text = to_english_digits(str(raw).strip())
    if not text:
        raise InvalidPhoneError("شماره موبایل الزامی است.")

    # Keep leading + for international parse; strip other separators.
    cleaned = re.sub(r"[^\d+]", "", text)
    if cleaned.startswith("00"):
        cleaned = f"+{cleaned[2:]}"

    candidates = [cleaned]
    if cleaned.startswith("9") and len(cleaned) == 10:
        candidates.append(f"0{cleaned}")
    if cleaned.startswith("98") and not cleaned.startswith("+"):
        candidates.append(f"+{cleaned}")

    for candidate in candidates:
        normalized = _try_normalize(candidate)
        if normalized:
            return normalized

    raise InvalidPhoneError("شماره موبایل معتبر نیست.")


def _try_normalize(value: str) -> str | None:
    try:
        parsed = phonenumbers.parse(value, "IR")
    except NumberParseException:
        return None

    if not phonenumbers.is_valid_number(parsed):
        return None
    if parsed.country_code != 98:
        return None

    national = phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)
    digits = re.sub(r"\D", "", national)
    if digits.startswith("0") and len(digits) == 11:
        candidate = digits
    else:
        candidate = f"0{digits}" if not digits.startswith("0") else digits

    if _IRAN_MOBILE_RE.match(candidate):
        return candidate
    return None


def is_valid_iran_mobile(raw: str) -> bool:
    try:
        normalize_iran_mobile(raw)
        return True
    except InvalidPhoneError:
        return False
