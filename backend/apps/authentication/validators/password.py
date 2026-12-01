"""Password validators aligned with the frontend checklist rules."""
from __future__ import annotations

import re

from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _


class MinimumLengthPasswordValidator:
    def __init__(self, min_length: int = 8) -> None:
        self.min_length = min_length

    def validate(self, password: str, user=None) -> None:  # noqa: ANN001
        if len(password) < self.min_length:
            raise ValidationError(
                _("حداقل %(min_length)d کاراکتر داشته باشد."),
                code="password_too_short",
                params={"min_length": self.min_length},
            )

    def get_help_text(self) -> str:
        return _(f"حداقل {self.min_length} کاراکتر داشته باشد.")


class LetterAndDigitValidator:
    """Require at least one Latin letter and one digit (matches FE rule)."""

    _pattern = re.compile(r"(?=.*[A-Za-z])(?=.*\d)")

    def validate(self, password: str, user=None) -> None:  # noqa: ANN001
        if not self._pattern.search(password):
            raise ValidationError(
                _("شامل یک عدد و یک حرف انگلیسی باشد."),
                code="password_no_letter_or_digit",
            )

    def get_help_text(self) -> str:
        return _("شامل یک عدد و یک حرف انگلیسی باشد.")
