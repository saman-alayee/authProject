from __future__ import annotations

from django.urls import path

from apps.authentication.views import (
    ChangePasswordView,
    CheckPhoneView,
    CompleteProfileView,
    CSRFView,
    LoginOTPView,
    LoginPasswordView,
    LogoutView,
    MeView,
    OTPSendView,
    OTPVerifyView,
    PhoneChangeConfirmView,
    PhoneChangeView,
    RegisterView,
    ResetPasswordConfirmView,
    ResetPasswordView,
    SetPasswordView,
)

app_name = "authentication"

urlpatterns = [
    path("csrf/", CSRFView.as_view(), name="csrf"),
    path("check-phone/", CheckPhoneView.as_view(), name="check-phone"),
    path("register/", RegisterView.as_view(), name="register"),
    path("profile/", CompleteProfileView.as_view(), name="profile-update"),
    path("register/complete/", CompleteProfileView.as_view(), name="register-complete"),
    path("otp/send/", OTPSendView.as_view(), name="otp-send"),
    path("otp/verify/", OTPVerifyView.as_view(), name="otp-verify"),
    path("login/otp/", LoginOTPView.as_view(), name="login-otp"),
    path("login/password/", LoginPasswordView.as_view(), name="login-password"),
    path("password/set/", SetPasswordView.as_view(), name="password-set"),
    path("password/change/", ChangePasswordView.as_view(), name="password-change"),
    path("password/reset/", ResetPasswordView.as_view(), name="password-reset"),
    path(
        "password/reset/confirm/",
        ResetPasswordConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    path("phone/change/", PhoneChangeView.as_view(), name="phone-change"),
    path(
        "phone/change/confirm/",
        PhoneChangeConfirmView.as_view(),
        name="phone-change-confirm",
    ),
    path("me/", MeView.as_view(), name="me"),
    path("logout/", LogoutView.as_view(), name="logout"),
]
