"""Plain-text cleanup for form fields. No HTML is stored."""

from __future__ import annotations

import re

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class FormError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def clean_text(value, limit: int = 2000) -> str:
    if value is None:
        return ""
    text = str(value).replace("\r", " ").replace("\n", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]


def clean_url(value) -> str:
    text = clean_text(value, 300)
    if not text:
        return ""
    if not text.lower().startswith(("http://", "https://")):
        raise FormError("网址必须以 http:// 或 https:// 开头")
    return text


def clean_email(value) -> str:
    text = clean_text(value, 200)
    if not text:
        return ""
    if not EMAIL_RE.fullmatch(text):
        raise FormError("邮箱格式不正确")
    return text


def clean_slug(value) -> str:
    text = clean_text(value, 80).lower()
    if not text or not SLUG_RE.fullmatch(text):
        raise FormError("链接标识只能使用小写字母、数字和连字符，例如 example-18650")
    return text


def clean_sort_order(value) -> int:
    text = clean_text(value, 8) or "0"
    if not re.fullmatch(r"-?\d+", text):
        raise FormError("排序必须是整数")
    number = int(text)
    if number < -1000 or number > 10000:
        raise FormError("排序超出范围")
    return number


def require_int(value, message: str) -> int:
    text = clean_text(value, 20)
    if not text.isdigit():
        raise FormError(message)
    return int(text)
