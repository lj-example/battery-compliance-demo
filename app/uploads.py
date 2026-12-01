"""Check uploads before they are written under DATA_DIR/uploads."""

from __future__ import annotations

import re

from starlette.datastructures import UploadFile

from app.text import FormError, clean_text

MAX_BYTES = 5 * 1024 * 1024

_SVG_FORBIDDEN = re.compile(
    r"<!doctype|<\s*script|<\s*foreignobject|<\s*iframe|<\s*embed|<\s*object|"
    r"on[a-z]+\s*=|javascript\s*:|data\s*:",
    re.IGNORECASE,
)

CONTENT_EXT = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
    "application/pdf": ".pdf",
}


def sniff_image(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if _safe_svg(data):
        return "image/svg+xml"
    return None


def is_pdf(data: bytes) -> bool:
    return data.startswith(b"%PDF-")


def _safe_svg(data: bytes) -> bool:
    if not data or b"\x00" in data:
        return False
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return False
    stripped = text.lstrip()
    if "<svg" not in stripped.lower():
        return False
    return _SVG_FORBIDDEN.search(stripped) is None


def read_image(upload: UploadFile) -> tuple[bytes, str]:
    data = _read(upload)
    content_type = sniff_image(data)
    if content_type is None:
        raise FormError("图片必须是 PNG、JPEG、GIF、WEBP 或安全的 SVG")
    return data, content_type


def read_pdf(upload: UploadFile) -> tuple[bytes, str]:
    data = _read(upload)
    if not is_pdf(data):
        raise FormError("文档必须是 PDF 文件")
    return data, "application/pdf"


def _read(upload: UploadFile) -> bytes:
    data = upload.file.read(MAX_BYTES + 1)
    if not data:
        raise FormError("上传的文件是空的")
    if len(data) > MAX_BYTES:
        raise FormError("文件不能超过 5 MB")
    return data


def has_upload(value) -> bool:
    return isinstance(value, UploadFile) and bool(value.filename)


def checked(form, name: str) -> bool:
    return clean_text(form.get(name)) in {"1", "on", "true", "yes"}
