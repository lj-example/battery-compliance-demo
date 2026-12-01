from app.qr_codes import product_url, qr_png, qr_svg
from tests.conftest import login


def test_qr_requires_login(client):
    response = client.get("/admin/products/i9/qr.png", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/admin/login"


def test_qr_png_and_svg_encode_public_url(client):
    login(client)
    url = product_url("https://compliance.example", "i9")
    assert url == "https://compliance.example/p/i9/"

    png = client.get("/admin/products/i9/qr.png")
    assert png.status_code == 200
    assert png.headers["content-type"].startswith("image/png")
    assert png.content == qr_png(url)

    svg = client.get("/admin/products/i9/qr.svg")
    assert svg.status_code == 200
    assert svg.headers["content-type"].startswith("image/svg+xml")
    assert svg.content == qr_svg(url)
    assert b"<svg" in svg.content
