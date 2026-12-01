"""QR images for a model page. One code per model, not per batch."""

from __future__ import annotations

import io

import qrcode
from qrcode.image.svg import SvgPathImage

_ERROR = qrcode.constants.ERROR_CORRECT_M
_BOX = 8
_BORDER = 2


def product_url(public_base_url: str, slug: str) -> str:
    return public_base_url.rstrip("/") + "/p/" + slug + "/"


def _code(url: str) -> qrcode.QRCode:
    code = qrcode.QRCode(error_correction=_ERROR, box_size=_BOX, border=_BORDER)
    code.add_data(url)
    code.make(fit=True)
    return code


def qr_png(url: str) -> bytes:
    image = _code(url).make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def qr_svg(url: str) -> bytes:
    buffer = io.BytesIO()
    _code(url).make_image(image_factory=SvgPathImage).save(buffer)
    return buffer.getvalue()
