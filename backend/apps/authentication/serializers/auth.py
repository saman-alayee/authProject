from __future__ import annotations

from rest_framework import serializers

from apps.authentication.models import OTPPurpose, User
from apps.authentication.serializers.fields import IranMobileField


class PhoneSerializer(serializers.Serializer):
    phone = IranMobileField()


class CheckPhoneSerializer(PhoneSerializer):
    pass


class OTPSendSerializer(serializers.Serializer):
    phone = IranMobileField()
    purpose = serializers.ChoiceField(
        choices=[OTPPurpose.LOGIN, OTPPurpose.PASSWORD_RESET],
    )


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


class ChangePasswordSerializer(serializers.Serializer):
    currentPassword = serializers.CharField(max_length=128, trim_whitespace=False)
    newPassword = serializers.CharField(max_length=128, trim_whitespace=False)
    newPasswordConfirm = serializers.CharField(max_length=128, trim_whitespace=False)


class ResetPasswordConfirmSerializer(serializers.Serializer):
    phone = IranMobileField()
    otp = serializers.CharField(max_length=12)
    newPassword = serializers.CharField(max_length=128, trim_whitespace=False)
    newPasswordConfirm = serializers.CharField(max_length=128, trim_whitespace=False)


class PhoneChangeSerializer(serializers.Serializer):
    newPhone = IranMobileField()


class PhoneChangeConfirmSerializer(serializers.Serializer):
    newPhone = IranMobileField()
    otp = serializers.CharField(max_length=12)


class UserSerializer(serializers.ModelSerializer):
    hasPassword = serializers.BooleanField(source="has_password", read_only=True)

    class Meta:
        model = User
        fields = ("id", "phone", "hasPassword")
