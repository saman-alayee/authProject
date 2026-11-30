from __future__ import annotations

from rest_framework import serializers

from apps.authentication.utils.phone import InvalidPhoneError, normalize_iran_mobile


class IranMobileField(serializers.CharField):
    """Normalize Iranian mobiles at the serializer boundary."""

    def __init__(self, **kwargs):
        kwargs.setdefault("max_length", 20)
        super().__init__(**kwargs)

    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        try:
            return normalize_iran_mobile(value)
        except InvalidPhoneError as exc:
            raise serializers.ValidationError(str(exc)) from exc
