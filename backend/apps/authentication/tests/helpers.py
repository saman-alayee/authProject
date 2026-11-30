from __future__ import annotations

from rest_framework.test import APIClient

from apps.authentication.adapters.sms.console import ConsoleSMSProvider


def csrf_client() -> APIClient:
    client = APIClient(enforce_csrf_checks=True)
    refresh_csrf(client)
    return client


def refresh_csrf(client: APIClient) -> str:
    response = client.get("/api/auth/csrf/")
    assert response.status_code == 200
    token = response.json()["data"]["csrfToken"]
    client.credentials(HTTP_X_CSRFTOKEN=token)
    return token


def patch_sms(monkeypatch) -> ConsoleSMSProvider:
    provider = ConsoleSMSProvider()
    monkeypatch.setattr(
        "apps.authentication.services.otp.get_sms_provider",
        lambda: provider,
    )
    return provider
