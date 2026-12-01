from __future__ import annotations

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from rest_framework import serializers

from apps.authentication.models import OTPPurpose, User
from apps.authentication.serializers.fields import IranMobileField


class PhoneSerializer(serializers.Serializer):
    phone = IranMobileField()
    forceResend = serializers.BooleanField(required=False, default=False)


class CheckPhoneSerializer(serializers.Serializer):
    phone = IranMobileField()


class OTPSendSerializer(serializers.Serializer):
    phone = IranMobileField()
    purpose = serializers.ChoiceField(
        choices=[OTPPurpose.LOGIN, OTPPurpose.PASSWORD_RESET],
    )
    forceResend = serializers.BooleanField(required=False, default=False)


class OTPVerifySerializer(serializers.Serializer):
    phone = IranMobileField()
    purpose = serializers.ChoiceField(choices=OTPPurpose.choices)
    otp = serializers.CharField(max_length=12)


class LoginOTPSerializer(serializers.Serializer):
    phone = IranMobileField()
    otp = serializers.CharField(max_length=12)


class LoginPasswordSerializer(serializers.Serializer):
    phone = IranMobileField()
    password = serializers.CharField(max_length=128, trim_whitespace=False)


class SetPasswordSerializer(serializers.Serializer):
    password = serializers.CharField(max_length=128, trim_whitespace=False)
    passwordConfirm = serializers.CharField(max_length=128, trim_whitespace=False)


class UpdateProfileSerializer(serializers.Serializer):
    firstName = serializers.CharField(max_length=64, trim_whitespace=True)
    lastName = serializers.CharField(max_length=64, trim_whitespace=True)
    # CharField + explicit validator so invalid emails get a Persian message
    # instead of the generic «اطلاعات ورودی نامعتبر است.»
    email = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
        max_length=254,
    )

    def validate_firstName(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("نام باید حداقل ۲ کاراکتر باشد.")
        return value

    def validate_lastName(self, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("نام خانوادگی باید حداقل ۲ کاراکتر باشد.")
        return value

    def validate_email(self, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            return None
        try:
            validate_email(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError("ایمیل نامعتبر است.") from exc
        return value


# Backward-compatible alias (password no longer accepted on this path).
CompleteProfileSerializer = UpdateProfileSerializer


class ChangePasswordSerializer(serializers.Serializer):
    currentPassword = serializers.CharField(max_length=128, trim_whitespace=False)
    newPassword = serializers.CharField(max_length=128, trim_whitespace=False)
    newPasswordConfirm = serializers.CharField(max_length=128, trim_whitespace=False)


class ResetPasswordConfirmSerializer(serializers.Serializer):
    newPassword = serializers.CharField(max_length=128, trim_whitespace=False)
    newPasswordConfirm = serializers.CharField(max_length=128, trim_whitespace=False)


class PhoneChangeSerializer(serializers.Serializer):
    newPhone = IranMobileField()


class PhoneChangeConfirmSerializer(serializers.Serializer):
    newPhone = IranMobileField()
    otp = serializers.CharField(max_length=12)


class UserSerializer(serializers.ModelSerializer):
    hasPassword = serializers.BooleanField(source="has_password", read_only=True)
    firstName = serializers.CharField(source="first_name", read_only=True)
    lastName = serializers.CharField(source="last_name", read_only=True)
    fullName = serializers.CharField(source="full_name", read_only=True)
    profileCompleted = serializers.BooleanField(source="profile_completed", read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "phone",
            "firstName",
            "lastName",
            "fullName",
            "email",
            "hasPassword",
            "profileCompleted",
        )
