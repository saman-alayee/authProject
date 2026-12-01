from __future__ import annotations

from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.authentication.models import OTPPurpose
from apps.authentication.serializers import (
    ChangePasswordSerializer,
    CheckPhoneSerializer,
    LoginOTPSerializer,
    LoginPasswordSerializer,
    OTPSendSerializer,
    OTPVerifySerializer,
    PhoneChangeConfirmSerializer,
    PhoneChangeSerializer,
    PhoneSerializer,
    ResetPasswordConfirmSerializer,
    SetPasswordSerializer,
    UpdateProfileSerializer,
    UserSerializer,
)
from apps.authentication.services.login import LoginService
from apps.authentication.services.otp import OTPService
from apps.authentication.services.password import PasswordService
from apps.authentication.services.phone import PhoneService
from apps.authentication.services.phone_change import PhoneChangeService
from apps.authentication.services.registration import RegistrationService
from apps.authentication.services.session import SessionService
from apps.authentication.throttling import (
    AuthAuthenticatedThrottle,
    AuthCheckPhoneThrottle,
    AuthLoginPasswordThrottle,
    AuthOTPThrottle,
)
from apps.authentication.constants import AuthErrorCode, AuthNextStep, AuthResponseCode
from apps.authentication.utils.exceptions import AuthServiceError
from apps.authentication.utils.otp_payload import otp_send_payload
from apps.authentication.utils.responses import error_response, success_response


def _user_payload(user) -> dict:
    return UserSerializer(user).data


def _login_success_data(user) -> dict:
    return {"user": _user_payload(user)}


def _send_login_otp(phone: str, request: Request, *, force_new: bool = False):
    return LoginService().send_login_otp(
        raw_phone=phone,
        request=request,
        force_new=force_new,
    )


def _send_password_reset_otp(phone: str, request: Request, *, force_new: bool = False):
    return PasswordService().start_reset(
        raw_phone=phone,
        request=request,
        force_new=force_new,
    )


OTP_SEND_HANDLERS = {
    OTPPurpose.LOGIN: _send_login_otp,
    OTPPurpose.PASSWORD_RESET: _send_password_reset_otp,
}


class CSRFView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(ensure_csrf_cookie)
    @extend_schema(tags=["auth"], summary="Bootstrap CSRF cookie/token")
    def get(self, request: Request):
        token = get_token(request)
        return success_response(
            code="OK",
            message="توکن CSRF آماده است.",
            data={"csrfToken": token},
        )


class CheckPhoneView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthCheckPhoneThrottle]

    @extend_schema(tags=["auth"], request=CheckPhoneSerializer, summary="Check phone status")
    def post(self, request: Request):
        serializer = CheckPhoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = PhoneService.check_phone(serializer.validated_data["phone"])
        return success_response(
            message="وضعیت شماره مشخص شد.",
            data={
                "phone": result.phone,
                "exists": result.exists,
                "hasPassword": result.has_password,
                "nextStep": result.next_step,
            },
        )


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthOTPThrottle]

    @extend_schema(tags=["auth"], request=PhoneSerializer, summary="Start registration")
    def post(self, request: Request):
        serializer = PhoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = RegistrationService().start(
            raw_phone=serializer.validated_data["phone"],
            request=request,
            force_new=bool(serializer.validated_data.get("forceResend")),
        )
        message = (
            "کد تأیید قبلی هنوز معتبر است."
            if result.reused
            else "کد تأیید ارسال شد."
        )
        return success_response(
            code=AuthResponseCode.OTP_SENT,
            message=message,
            data=otp_send_payload(result),
        )


class OTPSendView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthOTPThrottle]

    @extend_schema(tags=["auth"], request=OTPSendSerializer, summary="Send OTP")
    def post(self, request: Request):
        serializer = OTPSendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone"]
        purpose = serializer.validated_data["purpose"]
        force_new = bool(serializer.validated_data.get("forceResend"))
        handler = OTP_SEND_HANDLERS.get(purpose)
        if handler is None:
            raise AuthServiceError(AuthErrorCode.VALIDATION_ERROR, "نوع عملیات مجاز نیست.")
        result = handler(phone, request, force_new=force_new)
        message = (
            "کد تأیید قبلی هنوز معتبر است."
            if result.reused
            else "کد تأیید ارسال شد."
        )
        return success_response(
            code=AuthResponseCode.OTP_SENT,
            message=message,
            data=otp_send_payload(result),
        )


class OTPVerifyView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthOTPThrottle]

    @extend_schema(tags=["auth"], request=OTPVerifySerializer, summary="Verify OTP")
    def post(self, request: Request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone = serializer.validated_data["phone"]
        purpose = serializer.validated_data["purpose"]
        otp = serializer.validated_data["otp"]

        if purpose == OTPPurpose.REGISTER:
            user = RegistrationService().complete(
                raw_phone=phone,
                otp=otp,
                request=request,
            )
            return success_response(
                code=AuthResponseCode.REGISTERED,
                message="ثبت‌نام با موفقیت انجام شد.",
                data={"user": _user_payload(user)},
            )

        if purpose == OTPPurpose.LOGIN:
            user = LoginService().login_with_otp(
                raw_phone=phone,
                otp=otp,
                request=request,
            )
            return success_response(
                code=AuthResponseCode.LOGGED_IN,
                message="ورود موفق.",
                data=_login_success_data(user),
            )

        if purpose == OTPPurpose.PASSWORD_RESET:
            verified_phone = PasswordService().verify_reset_otp(
                raw_phone=phone,
                otp=otp,
                request=request,
            )
            return success_response(
                code="OTP_VERIFIED",
                message="شماره موبایل تأیید شد. رمز جدید را تعیین کنید.",
                data={
                    "phone": verified_phone,
                    "nextStep": AuthNextStep.SET_NEW_PASSWORD,
                },
            )

        return error_response(
            code="VALIDATION_ERROR",
            message="برای این عملیات از مسیر مخصوص همان فرایند استفاده کنید.",
            errors={"purpose": ["مسیر تأیید برای این عملیات مجاز نیست."]},
            http_status=status.HTTP_400_BAD_REQUEST,
        )


class LoginOTPView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthOTPThrottle]

    @extend_schema(tags=["auth"], request=LoginOTPSerializer, summary="Login with OTP")
    def post(self, request: Request):
        serializer = LoginOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = LoginService().login_with_otp(
            raw_phone=serializer.validated_data["phone"],
            otp=serializer.validated_data["otp"],
            request=request,
        )
        return success_response(
            code=AuthResponseCode.LOGGED_IN,
            message="ورود موفق.",
            data=_login_success_data(user),
        )


class LoginPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthLoginPasswordThrottle]

    @extend_schema(tags=["auth"], request=LoginPasswordSerializer, summary="Login with password")
    def post(self, request: Request):
        serializer = LoginPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = LoginService().login_with_password(
            raw_phone=serializer.validated_data["phone"],
            password=serializer.validated_data["password"],
            request=request,
        )
        return success_response(
            code=AuthResponseCode.LOGGED_IN,
            message="ورود موفق.",
            data=_login_success_data(user),
        )


class UpdateProfileView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthAuthenticatedThrottle]

    @extend_schema(
        tags=["auth"],
        request=UpdateProfileSerializer,
        summary="Update personal information (Settings)",
    )
    def post(self, request: Request):
        serializer = UpdateProfileSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = RegistrationService().update_profile(
            user=request.user,
            first_name=serializer.validated_data["firstName"],
            last_name=serializer.validated_data["lastName"],
            email=serializer.validated_data.get("email"),
            request=request,
        )
        return success_response(
            code=AuthResponseCode.PROFILE_COMPLETED,
            message="اطلاعات با موفقیت به‌روزرسانی شد.",
            data={"user": _user_payload(user)},
        )


# Alias kept for older clients / smoke scripts.
CompleteProfileView = UpdateProfileView


class SetPasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthAuthenticatedThrottle]

    @extend_schema(tags=["auth"], request=SetPasswordSerializer, summary="Set initial password")
    def post(self, request: Request):
        serializer = SetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = PasswordService().set_password(
            user=request.user,
            password=serializer.validated_data["password"],
            password_confirm=serializer.validated_data["passwordConfirm"],
            request=request,
        )
        return success_response(
            code="PASSWORD_SET",
            message="رمز عبور تعیین شد.",
            data={"hasPassword": user.has_password},
        )


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthAuthenticatedThrottle]

    @extend_schema(tags=["auth"], request=ChangePasswordSerializer, summary="Change password")
    def post(self, request: Request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = PasswordService().change_password(
            user=request.user,
            current_password=serializer.validated_data["currentPassword"],
            new_password=serializer.validated_data["newPassword"],
            new_password_confirm=serializer.validated_data["newPasswordConfirm"],
            request=request,
        )
        return success_response(
            code="PASSWORD_CHANGED",
            message="رمز عبور تغییر کرد.",
            data={"hasPassword": user.has_password},
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthOTPThrottle]

    @extend_schema(tags=["auth"], request=PhoneSerializer, summary="Start password reset")
    def post(self, request: Request):
        serializer = PhoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = PasswordService().start_reset(
            raw_phone=serializer.validated_data["phone"],
            request=request,
            force_new=bool(serializer.validated_data.get("forceResend")),
        )
        message = (
            "کد تأیید قبلی هنوز معتبر است."
            if result.reused
            else "کد بازیابی ارسال شد."
        )
        return success_response(
            code=AuthResponseCode.OTP_SENT,
            message=message,
            data=otp_send_payload(result),
        )


class ResetPasswordConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthOTPThrottle]

    @extend_schema(
        tags=["auth"],
        request=ResetPasswordConfirmSerializer,
        summary="Confirm password reset",
    )
    def post(self, request: Request):
        serializer = ResetPasswordConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = PasswordService().confirm_reset(
            new_password=serializer.validated_data["newPassword"],
            new_password_confirm=serializer.validated_data["newPasswordConfirm"],
            request=request,
        )
        return success_response(
            code="PASSWORD_RESET",
            message="رمز عبور با موفقیت تغییر کرد.",
            data={"user": _user_payload(user)},
        )


class PhoneChangeView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthAuthenticatedThrottle]

    @extend_schema(tags=["auth"], request=PhoneChangeSerializer, summary="Start phone change")
    def post(self, request: Request):
        serializer = PhoneChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = PhoneChangeService().start(
            user=request.user,
            raw_new_phone=serializer.validated_data["newPhone"],
            request=request,
        )
        return success_response(
            code=AuthResponseCode.OTP_SENT,
            message="کد تأیید به شماره جدید ارسال شد.",
            data=otp_send_payload(result),
        )


class PhoneChangeConfirmView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthAuthenticatedThrottle]

    @extend_schema(
        tags=["auth"],
        request=PhoneChangeConfirmSerializer,
        summary="Confirm phone change",
    )
    def post(self, request: Request):
        serializer = PhoneChangeConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = PhoneChangeService().confirm(
            user=request.user,
            raw_new_phone=serializer.validated_data["newPhone"],
            otp=serializer.validated_data["otp"],
            request=request,
        )
        return success_response(
            code="PHONE_CHANGED",
            message="شماره موبایل با موفقیت تغییر کرد.",
            data={"user": _user_payload(user)},
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["auth"], summary="Current user")
    def get(self, request: Request):
        return success_response(
            message="اطلاعات کاربر.",
            data={"user": _user_payload(request.user)},
        )


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(tags=["auth"], summary="Logout")
    def post(self, request: Request):
        if request.user and request.user.is_authenticated:
            phone = getattr(request.user, "phone", None)
            if phone:
                OTPService().rate_limiter.clear_all_resend_cooldowns(phone=phone)
            SessionService.destroy_session(request)
        return success_response(code="LOGGED_OUT", message="خروج انجام شد.", data=None)
