#!/usr/bin/env python3
"""Live verification for password lock, OTP reuse, multi-account, email."""
from __future__ import annotations

import json
import random
import sys
import time
import urllib.error
import urllib.request
from http.cookiejar import CookieJar


class Api:
    def __init__(self, base: str) -> None:
        self.base = base.rstrip("/")
        self.jar = CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf = ""

    def request(self, method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
            if self.csrf:
                headers["X-CSRFToken"] = self.csrf
        req = urllib.request.Request(f"{self.base}{path}", data=data, headers=headers, method=method)
        try:
            with self.opener.open(req, timeout=25) as res:
                return res.status, json.loads(res.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8")
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                body = {"raw": raw}
            return exc.code, body

    def bootstrap(self) -> None:
        _, body = self.request("GET", "/api/auth/csrf/")
        self.csrf = body["data"]["csrfToken"]


def ok(name: str, cond: bool, detail: object = None) -> None:
    mark = "PASS" if cond else "FAIL"
    extra = f" | {detail}" if detail is not None and not cond else ""
    print(f"[{mark}] {name}{extra}")
    if not cond:
        raise SystemExit(1)


def main() -> int:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8080"
    phone = f"0912{random.randint(1000000, 9999999)}"
    client = Api(base)
    client.bootstrap()

    code, reg = client.request("POST", "/api/auth/register/", {"phone": phone})
    ok("register", code == 200 and bool(reg.get("data", {}).get("debugOtp")), reg)
    client.bootstrap()
    code, verify = client.request(
        "POST",
        "/api/auth/otp/verify/",
        {"phone": phone, "purpose": "register", "otp": reg["data"]["debugOtp"]},
    )
    ok("register verify", code == 200, verify)
    client.bootstrap()
    code, set_pw = client.request(
        "POST",
        "/api/auth/password/set/",
        {"password": "GoodPass!234", "passwordConfirm": "GoodPass!234"},
    )
    ok("set password", code == 200, set_pw)
    client.bootstrap()
    ok("logout", client.request("POST", "/api/auth/logout/", {})[0] == 200)

    c = Api(base)
    for i in range(4):
        c.bootstrap()
        code, body = c.request(
            "POST",
            "/api/auth/login/password/",
            {"phone": phone, "password": "wrong"},
        )
        ok(f"wrong password #{i+1}", code == 400 and body.get("code") == "INVALID_CREDENTIALS", body)

    c.bootstrap()
    code, fifth = c.request(
        "POST",
        "/api/auth/login/password/",
        {"phone": phone, "password": "wrong"},
    )
    ok(
        "5th wrong locks password",
        code == 429
        and fifth.get("code") == "PASSWORD_LOCKED"
        and "کد یکبار مصرف" in fifth.get("message", "")
        and "از ساعت" in fifth.get("message", ""),
        fifth,
    )

    c.bootstrap()
    code, correct = c.request(
        "POST",
        "/api/auth/login/password/",
        {"phone": phone, "password": "GoodPass!234"},
    )
    ok("correct password blocked while locked", code == 429 and correct.get("code") == "PASSWORD_LOCKED", correct)

    c.bootstrap()
    code, otp_send = c.request("POST", "/api/auth/otp/send/", {"phone": phone, "purpose": "login"})
    ok("OTP available while password locked", code == 200 and bool(otp_send["data"].get("debugOtp")), otp_send)
    first_resend = otp_send["data"]["resendAvailableIn"]
    login_otp = otp_send["data"]["debugOtp"]

    time.sleep(2)
    c.bootstrap()
    code, reused = c.request("POST", "/api/auth/otp/send/", {"phone": phone, "purpose": "login"})
    ok(
        "OTP soft reuse",
        code == 200 and reused["data"].get("reused") is True and reused["data"].get("debugOtp") == login_otp,
        reused,
    )
    ok(
        "backend remaining countdown",
        reused["data"]["resendAvailableIn"] < first_resend,
        reused,
    )

    c.bootstrap()
    code, logged = c.request("POST", "/api/auth/login/otp/", {"phone": phone, "otp": login_otp})
    ok("OTP login while password locked", code == 200, logged)
    c.bootstrap()
    c.request("POST", "/api/auth/logout/", {})

    # Multi-account: login A then try B
    a = Api(base)
    a.bootstrap()
    code, admin = a.request(
        "POST",
        "/api/auth/login/password/",
        {"phone": "09120000000", "password": "AdminPass!234"},
    )
    ok("account A login", code == 200, admin)
    a.bootstrap()
    code, blocked = a.request(
        "POST",
        "/api/auth/login/password/",
        {"phone": phone, "password": "GoodPass!234"},
    )
    ok(
        "account B blocked without logout",
        code == 409 and blocked.get("code") == "ALREADY_AUTHENTICATED",
        blocked,
    )
    a.bootstrap()
    code, blocked_otp = a.request(
        "POST",
        "/api/auth/login/otp/",
        {"phone": phone, "otp": "123456"},
    )
    ok(
        "account B OTP login also blocked",
        code == 409 and blocked_otp.get("code") == "ALREADY_AUTHENTICATED",
        blocked_otp,
    )
    a.bootstrap()
    a.request("POST", "/api/auth/logout/", {})

    # Invalid email
    u = Api(base)
    u.bootstrap()
    code, send_u = u.request("POST", "/api/auth/otp/send/", {"phone": phone, "purpose": "login"})
    ok("OTP for email test", code == 200, send_u)
    u.bootstrap()
    code, login_u = u.request(
        "POST",
        "/api/auth/login/otp/",
        {"phone": phone, "otp": send_u["data"]["debugOtp"]},
    )
    ok("login for email test", code == 200, login_u)
    u.bootstrap()
    code, email_bad = u.request(
        "POST",
        "/api/auth/profile/",
        {"firstName": "تست", "lastName": "کاربر", "email": "bad@mail.c"},
    )
    ok("invalid email Persian message", code == 400 and email_bad.get("message") == "ایمیل نامعتبر است.", email_bad)

    # password success message path (change password)
    u.bootstrap()
    code, changed = u.request(
        "POST",
        "/api/auth/password/change/",
        {
            "currentPassword": "GoodPass!234",
            "newPassword": "GoodPass!345",
            "newPasswordConfirm": "GoodPass!345",
        },
    )
    # may fail if still under password lock from earlier failures on same phone —
    # lock is independent of OTP login success. Clear by waiting is not option.
    # After OTP login we did not clear password lock. So change might work (authenticated)
    # while password LOGIN is locked. Password change uses different endpoint.
    ok("password change while authenticated", code == 200, changed)

    print("ALL_LIVE_CHECKS_OK", phone)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
