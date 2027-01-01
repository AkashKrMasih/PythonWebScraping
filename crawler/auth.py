"""Simple session login verified against login_credentials.json."""

from __future__ import annotations

import json
from functools import wraps
from pathlib import Path

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect

SESSION_AUTH_KEY = "webcrawler_authenticated"


def credentials_path() -> Path:
    return Path(getattr(settings, "LOGIN_CREDENTIALS_FILE", settings.BASE_DIR / "login_credentials.json"))


def load_credentials() -> tuple[str, str]:
    path = credentials_path()
    if not path.is_file():
        raise FileNotFoundError(f"Missing credentials file: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    username = data.get("username") or ""
    password = data.get("password") or ""
    if not username or not password:
        raise ValueError(f"Credentials file must define username and password: {path}")
    return username, password


def verify_login(username: str, password: str) -> bool:
    try:
        expected_user, expected_pass = load_credentials()
    except (FileNotFoundError, ValueError, json.JSONDecodeError):
        return False
    return username == expected_user and password == expected_pass


def login_user(request: HttpRequest) -> None:
    request.session[SESSION_AUTH_KEY] = True
    request.session.set_expiry(60 * 60 * 12)  # 12 hours


def logout_user(request: HttpRequest) -> None:
    request.session.flush()


def is_authenticated(request: HttpRequest) -> bool:
    return bool(request.session.get(SESSION_AUTH_KEY))


def login_required(view):
    @wraps(view)
    def wrapper(request: HttpRequest, *args, **kwargs) -> HttpResponse:
        if not is_authenticated(request):
            return redirect("login")
        return view(request, *args, **kwargs)

    return wrapper