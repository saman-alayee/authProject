#!/usr/bin/env python3
"""End-to-end checklist against feedback PDF items for live auth API."""
from __future__ import annotations

import json
import random
import sys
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
                raw = res.read().decode("utf-8")
                try:
                    return res.status, json.loads(raw)
                except json.JSONDecodeError:
                    return res.status, {"raw": raw}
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
    phone_fa = "۰۹۱۲" + "".join("۰۱۲۳۴۵۶۷۸۹"[int(d)] for d in phone[4:])
    client = Api(base)
    client.bootstrap()

    # 1) SPA route exists
    code, page = client.request("GET", "/authentication")
    ok(
        "GET /authentication serves SPA",
        code == 200 and "root" in str(page.get("raw", "")),
        page,
    )

    # 2) Persian digits accepted on check-phone
    code, body = client.request("POST", "/api/auth/check-phone/", {"phone": phone_fa})
    ok("Persian digits check-phone", code == 200 and body["data"]["phone"] == phone, body)

    # 3) Register completes at OTP (no complete_profile nextStep)
    code, reg = client.request("POST", "/api/auth/register/", {"phone": phone})
    ok("register OTP sent", code == 200 and reg["data"].get("debugOtp"), reg)
    otp = reg["data"]["debugOtp"]
    client.bootstrap()
    code, verify = client.request(
        "POST",
        "/api/auth/otp/verify/",
        {"phone": phone, "purpose": "register", "otp": otp},
    )
    ok("register verify no complete_profile gate", code == 200 and "nextStep" not in verify.get("data", {}), verify)
    ok("register creates session user", verify["data"]["user"]["phone"] == phone)

    # 4) Settings profile update + weak-but-valid password a1234567
    client.bootstrap()
    code, profile = client.request(
        "POST",
        "/api/auth/profile/",
        {"firstName": "محسن", "lastName": "زارع", "email": f"u{phone[-4:]}@ex.com"},
    )
    ok("settings personal info update", code == 200 and profile["data"]["user"]["profileCompleted"] is True, profile)

    client.bootstrap()
    code, set_pw = client.request(
        "POST",
        "/api/auth/password/set/",
        {"password": "a1234567", "passwordConfirm": "a1234567"},
    )
    ok("password a1234567 accepted (FE/BE aligned)", code == 200, set_pw)

    # 5) Password reset: OTP verify first, then new password; expired OTP stays on OTP path
    client.bootstrap()
    client.request("POST", "/api/auth/logout/", {})
    c2 = Api(base)
    c2.bootstrap()
    code, reset = c2.request("POST", "/api/auth/password/reset/", {"phone": phone})
    ok("password reset OTP sent", code == 200 and reset["data"].get("debugOtp"), reset)
    bad = Api(base)
    bad.bootstrap()
    # Confirm without verify session → RESET_SESSION_EXPIRED style message
    code, confirm_early = bad.request(
        "POST",
        "/api/auth/password/reset/confirm/",
        {"newPassword": "b1234567", "newPasswordConfirm": "b1234567"},
    )
    ok(
        "new-password without OTP session blocked",
        code in {401, 400} and confirm_early.get("code") == "RESET_SESSION_EXPIRED",
        confirm_early,
    )
    ok(
        "expired-session message redirects login intent",
        "تغییر رمز عبور و ورود انجام نشد" in confirm_early.get("message", ""),
        confirm_early,
    )

    c2.bootstrap()
    code, vreset = c2.request(
        "POST",
        "/api/auth/otp/verify/",
        {"phone": phone, "purpose": "password_reset", "otp": reset["data"]["debugOtp"]},
    )
    ok("reset OTP verified before new password", code == 200 and vreset["data"].get("nextStep") == "set_new_password", vreset)
    c2.bootstrap()
    code, done = c2.request(
        "POST",
        "/api/auth/password/reset/confirm/",
        {"newPassword": "c1234567", "newPasswordConfirm": "c1234567"},
    )
    ok("reset confirm after OTP works", code == 200, done)

    # 6) Login OTP → logout → immediate OTP again (cooldown cleared)
    c3 = Api(base)
    c3.bootstrap()
    # ensure logout if logged in from confirm
    c3.request("POST", "/api/auth/logout/", {})
    c3.bootstrap()
    code, send1 = c3.request("POST", "/api/auth/otp/send/", {"phone": phone, "purpose": "login"})
    ok("login OTP send #1", code == 200 and send1["data"].get("debugOtp"), send1)
    c3.bootstrap()
    code, login = c3.request(
        "POST",
        "/api/auth/login/otp/",
        {"phone": phone, "otp": send1["data"]["debugOtp"]},
    )
    ok("login OTP success", code == 200, login)
    c3.bootstrap()
    code, logout = c3.request("POST", "/api/auth/logout/", {})
    ok("logout", code == 200, logout)
    c3.bootstrap()
    code, send2 = c3.request("POST", "/api/auth/otp/send/", {"phone": phone, "purpose": "login"})
    ok("immediate OTP after logout (no cooldown trap)", code == 200, send2)

    # 7) Password login with previously set password
    c4 = Api(base)
    c4.bootstrap()
    code, pw_login = c4.request(
        "POST",
        "/api/auth/login/password/",
        {"phone": phone, "password": "c1234567"},
    )
    ok("password login after reset", code == 200, pw_login)

    print("ALL_FEEDBACK_CHECKS_OK", phone)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
