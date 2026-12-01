"""Session helpers. The cookie identifies an admin browser, not a battery owner."""

from __future__ import annotations

import secrets

from starlette.requests import Request
from starlette.responses import RedirectResponse


class AdminRequired(Exception):
    pass


def ensure_csrf(request: Request) -> str:
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return token


def csrf_ok(request: Request, token: str) -> bool:
    expected = request.session.get("csrf_token") or ""
    if not expected or not token:
        return False
    return secrets.compare_digest(expected, token)


def login_ok(username: str, password: str, expected_user: str, expected_password: str) -> bool:
    if not expected_user or not expected_password:
        return False
    user_match = secrets.compare_digest(username, expected_user)
    pass_match = secrets.compare_digest(password, expected_password)
    return user_match and pass_match


def require_admin(request: Request) -> None:
    if not request.session.get("is_admin"):
        raise AdminRequired()


def redirect(request: Request, url: str, message: str | None = None) -> RedirectResponse:
    if message:
        request.session["flash"] = message
    return RedirectResponse(url, status_code=303)
