from __future__ import annotations

from apps.authentication.models import User


def get_user_by_phone(phone: str) -> User | None:
    return User.objects.filter(phone=phone).first()


def user_has_password(user: User) -> bool:
    return user.has_password
