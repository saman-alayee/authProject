from __future__ import annotations

from collections.abc import Callable

from apps.authentication.conf import get_auth_settings

from .base import SMSProvider
from .console import ConsoleSMSProvider
from .hybrid import HybridSMSProvider
from .kavenegar import KavenegarSMSProvider

ProviderFactory = Callable[[], SMSProvider]


def _build_console() -> SMSProvider:
    return ConsoleSMSProvider()


def _build_kavenegar() -> SMSProvider:
    settings = get_auth_settings()
    return KavenegarSMSProvider(
        api_key=settings.kavenegar_api_key,
        sender=settings.kavenegar_sender,
        mode=settings.kavenegar_mode,
        message_template=settings.kavenegar_message_template,
    )


def _build_hybrid() -> SMSProvider:
    settings = get_auth_settings()
    kavenegar: KavenegarSMSProvider | None = None
    if settings.kavenegar_api_key and settings.kavenegar_owner_phones:
        try:
            kavenegar = KavenegarSMSProvider(
                api_key=settings.kavenegar_api_key,
                sender=settings.kavenegar_sender,
                mode=settings.kavenegar_mode,
                message_template=settings.kavenegar_message_template,
            )
        except ValueError:
            kavenegar = None
    return HybridSMSProvider(
        owner_phones=settings.kavenegar_owner_phones,
        kavenegar=kavenegar,
    )


PROVIDER_REGISTRY: dict[str, ProviderFactory] = {
    "console": _build_console,
    "kavenegar": _build_kavenegar,
    "hybrid": _build_hybrid,
}


def register_sms_provider(name: str, factory: ProviderFactory) -> None:
    """Allow host apps to register additional SMS providers at startup."""
    PROVIDER_REGISTRY[name.lower()] = factory


def get_sms_provider(name: str | None = None) -> SMSProvider:
    settings = get_auth_settings()
    provider_name = (name or settings.sms_provider or "console").lower()
    factory = PROVIDER_REGISTRY.get(provider_name)
    if factory is None:
        raise ValueError(f"Unknown SMS provider: {provider_name}")
    return factory()
