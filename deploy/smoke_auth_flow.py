#!/usr/bin/env python3
"""Smoke-test register + settings profile/password + login against a running auth API."""
from __future__ import annotations

import json
import random
import sys
import urllib.error
import urllib.request
from http.cookiejar import CookieJar


class ApiClient:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = ""

    def request(self, method: str, path: str, payload: dict | None = None) -> dict:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
            if self.csrf:
                headers["X-CSRFToken"] = self.csrf
        req = urllib.request.Request(f"{self.base}{path}", data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=20) as res:
                body = json.loads(res.read().decode("utf-8"))
                return body
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                body = {"raw": raw}
            raise RuntimeError(f"{method} {path} -> {exc.code}: {body}") from exc

    def bootstrap(self) -> None:
        body = self.request("GET", "/api/auth/csrf/")
        self.csrf = body["data"]["csrfToken"]


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"
    phone = f"0912{random.randint(1000000, 9999999)}"
    client = ApiClient(base)
    client.bootstrap()

    check = client.request("POST", "/api/auth/check-phone/", {"phone": phone})
    assert check["data"]["nextStep"] == "register", check

    reg = client.request("POST", "/api/auth/register/", {"phone": phone})
    otp = reg["data"].get("debugOtp")
    assert otp, f"debugOtp missing: {reg}"

    verify = client.request(
        "POST",
        "/api/auth/otp/verify/",
        {"phone": phone, "purpose": "register", "otp": otp},
    )
    assert verify["success"] is True, verify
    assert "nextStep" not in verify["data"], verify
    assert verify["data"]["user"]["profileCompleted"] is False, verify

    client.bootstrap()
    profile = client.request(
        "POST",
        "/api/auth/profile/",
        {
            "firstName": "تست",
            "lastName": "کاربر",
            "email": f"user{phone[-4:]}@example.com",
        },
    )
    assert profile["success"] is True, profile
    assert profile["data"]["user"]["profileCompleted"] is True, profile
    assert profile["data"]["user"]["fullName"] == "تست کاربر", profile

    client.bootstrap()
    set_pw = client.request(
        "POST",
        "/api/auth/password/set/",
        {"password": "a1234567", "passwordConfirm": "a1234567"},
    )
    assert set_pw["success"] is True, set_pw

    me = client.request("GET", "/api/auth/me/")
    assert me["data"]["user"]["phone"] == phone
    assert me["data"]["user"]["firstName"] == "تست"
    assert me["data"]["user"]["hasPassword"] is True

    client.bootstrap()
    client.request("POST", "/api/auth/logout/", {})

    client2 = ApiClient(base)
    client2.bootstrap()
    check2 = client2.request("POST", "/api/auth/check-phone/", {"phone": phone})
    assert check2["data"]["nextStep"] == "login_choice", check2

    login = client2.request(
        "POST",
        "/api/auth/login/password/",
        {"phone": phone, "password": "a1234567"},
    )
    assert login["success"] is True, login
    me2 = client2.request("GET", "/api/auth/me/")
    assert me2["data"]["user"]["phone"] == phone
    assert me2["data"]["user"]["profileCompleted"] is True

    print("SMOKE_OK", phone)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
