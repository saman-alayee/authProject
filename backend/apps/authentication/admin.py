from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from apps.authentication.models import AuthAuditLog, OTPChallenge, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering = ("-date_joined",)
    list_display = (
        "phone",
        "first_name",
        "last_name",
        "profile_completed",
        "is_active",
        "is_staff",
        "has_password",
        "date_joined",
    )
    list_filter = ("profile_completed", "is_active", "is_staff", "is_superuser")
    search_fields = ("phone", "first_name", "last_name", "email")
    readonly_fields = ("date_joined", "last_login", "password_set_at", "session_version")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Profile", {"fields": ("first_name", "last_name", "email", "profile_completed")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Meta", {"fields": ("date_joined", "last_login", "password_set_at", "session_version")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "phone",
                    "password1",
                    "password2",
                    "first_name",
                    "last_name",
                    "email",
                    "is_staff",
                    "is_superuser",
                ),
            },
        ),
    )
    filter_horizontal = ("groups", "user_permissions")

    @admin.display(boolean=True, description="Has password")
    def has_password(self, obj: User) -> bool:
        return obj.has_password


@admin.register(OTPChallenge)
class OTPChallengeAdmin(admin.ModelAdmin):
    list_display = (
        "phone",
        "purpose",
        "is_consumed",
        "attempts",
        "send_status",
        "expires_at",
        "created_at",
    )
    list_filter = ("purpose", "is_consumed", "send_status")
    search_fields = ("phone", "provider_message_id")
    readonly_fields = ("code_hash", "created_at", "consumed_at")


@admin.register(AuthAuditLog)
class AuthAuditLogAdmin(admin.ModelAdmin):
    list_display = ("event_type", "phone", "success", "ip_address", "created_at")
    list_filter = ("event_type", "success")
    search_fields = ("phone",)
    readonly_fields = ("created_at",)
