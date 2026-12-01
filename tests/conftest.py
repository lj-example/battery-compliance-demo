import re
from html import unescape

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.factory import create_app


@pytest.fixture
def settings(tmp_path):
    return Settings(
        data_dir=tmp_path / "data",
        site_dir=tmp_path / "site",
        admin_username="admin",
        admin_password="s3cret-pass",
        session_secret="s" * 32,
        public_base_url="https://compliance.example",
        secure_cookies=False,
    )


@pytest.fixture
def client(settings):
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


def csrf(html: str) -> str:
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, html[:500]
    return match.group(1)


def login(client: TestClient) -> None:
    page = client.get("/admin/login")
    response = client.post(
        "/admin/login",
        data={"username": "admin", "password": "s3cret-pass", "csrf_token": csrf(page.text)},
        follow_redirects=False,
    )
    assert response.status_code == 303


def _attr(attrs: str, key: str) -> str | None:
    match = re.search(rf'\b{key}="([^"]*)"', attrs)
    return unescape(match.group(1)) if match else None


def form_pairs(html: str) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for match in re.finditer(r"<input\b([^>]*)>", html):
        attrs = match.group(1)
        name = _attr(attrs, "name")
        if not name or _attr(attrs, "type") == "file":
            continue
        input_type = _attr(attrs, "type") or "text"
        if input_type in {"checkbox", "radio"} and "checked" not in attrs:
            continue
        pairs.append((name, _attr(attrs, "value") or ""))
    for match in re.finditer(r'<textarea\b([^>]*)>(.*?)</textarea>', html, re.S):
        name = _attr(match.group(1), "name")
        if name:
            pairs.append((name, unescape(match.group(2))))
    for match in re.finditer(r'<select\b([^>]*)>(.*?)</select>', html, re.S):
        name = _attr(match.group(1), "name")
        selected = re.search(r'<option value="([^"]+)"[^>]*selected', match.group(2))
        if name and selected:
            pairs.append((name, unescape(selected.group(1))))
    return pairs


def replace_fields(pairs: list[tuple[str, str]], **overrides) -> dict:
    """httpx 0.29 only encodes a mapping as a form body."""
    form: dict = {}
    for key, value in pairs:
        if key in overrides:
            continue
        if key in form:
            current = form[key]
            if isinstance(current, list):
                current.append(value)
            else:
                form[key] = [current, value]
        else:
            form[key] = value
    form.update(overrides)
    return form
