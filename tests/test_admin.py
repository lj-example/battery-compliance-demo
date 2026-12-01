import io

from PIL import Image

from tests.conftest import csrf, form_pairs, login, replace_fields


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (2, 2), (10, 64, 180)).save(buffer, format="PNG")
    return buffer.getvalue()


def test_login_required_and_rejects_bad_password(client):
    anonymous = client.get("/admin/products", follow_redirects=False)
    assert anonymous.status_code == 303
    assert anonymous.headers["location"] == "/admin/login"

    page = client.get("/admin/login")
    bad = client.post(
        "/admin/login",
        data={"username": "admin", "password": "nope", "csrf_token": csrf(page.text)},
    )
    assert bad.status_code == 401
    assert "账号或密码不正确" in bad.text


def test_company_edit_rebuilds_every_product(client):
    login(client)
    page = client.get("/admin/company")
    payload = replace_fields(form_pairs(page.text), name="Acme Cells Ltd.")
    saved = client.post("/admin/company", data=payload, follow_redirects=False)
    assert saved.status_code == 303
    for slug in ("example-aaa600", "example-18650"):
        body = client.get(f"/p/{slug}/").text
        assert "Acme Cells Ltd." in body
        assert "Example Battery Co., Ltd." not in body


def test_certification_edit_rebuilds_product_pages(client):
    login(client)
    page = client.get("/admin/certifications/ce/edit")
    payload = replace_fields(form_pairs(page.text), description_en="European conformity mark")
    saved = client.post("/admin/certifications/ce", data=payload, follow_redirects=False)
    assert saved.status_code == 303
    for slug in ("example-aaa600", "example-18650"):
        assert "European conformity mark" in client.get(f"/p/{slug}/").text


def test_create_edit_unpublish_and_asset_upload(client):
    login(client)
    created = client.post(
        "/admin/products",
        data={
            "csrf_token": csrf(client.get("/admin/products/new").text),
            "slug": "pack-100",
            "published": "1",
            "model": "PACK-100",
            "category_en": "Portable battery",
            "category_zh": "便携式电池",
            "certification_ids": ["ce", "separate-collection"],
        },
        files={"image": ("cell.png", _png(), "image/png")},
        follow_redirects=False,
    )
    assert created.status_code == 303

    page = client.get("/p/pack-100/")
    assert page.status_code == 200
    assert "PACK-100" in page.text
    assert "便携式电池" in page.text
    assert 'class="cert-logo"' in page.text
    assert 'class="waste-icon"' in page.text
    image = page.text.split('class="product-image-placeholder"')[1]
    src = image.split('src="', 1)[1].split('"', 1)[0]
    downloaded = client.get(src)
    assert downloaded.status_code == 200
    assert downloaded.content.startswith(b"\x89PNG")

    editor = client.get("/admin/products/pack-100/edit")
    updated = client.post(
        "/admin/products/pack-100",
        data=replace_fields(form_pairs(editor.text), model="PACK-100-B"),
        follow_redirects=False,
    )
    assert updated.status_code == 303
    assert "PACK-100-B" in client.get("/p/pack-100/").text
    assert client.get("/p/pack-100-b/").status_code == 404

    removed = client.post(
        "/admin/products/pack-100/unpublish",
        data={"csrf_token": csrf(client.get("/admin/products").text)},
        follow_redirects=False,
    )
    assert removed.status_code == 303
    hidden = client.get("/p/pack-100/")
    assert hidden.status_code == 404
    assert "暂不可用" in hidden.text
    assert "PACK-100" not in hidden.text
    assert "EXAMPLE-AAA-600" in client.get("/").text
    assert "PACK-100" not in client.get("/").text


def test_rejects_svg_script_and_blocks_deleting_used_certification(client):
    login(client)
    page = client.get("/admin/certifications/new")
    rejected = client.post(
        "/admin/certifications",
        data=replace_fields(form_pairs(page.text), id="evil", name="Evil", sort_order="5", placement="marks"),
        files={"icon": ("x.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>', "image/svg+xml")},
    )
    assert rejected.status_code == 400
    assert "图片" in rejected.text

    blocked = client.post(
        "/admin/certifications/ce/delete",
        data={"csrf_token": csrf(client.get("/admin/certifications").text)},
        follow_redirects=True,
    )
    assert "不能删除" in blocked.text
    assert client.get("/admin/certifications/ce/edit").status_code == 200


def test_rebuild_endpoint(client, settings):
    login(client)
    target = settings.site_dir / "p" / "example-18650"
    import shutil

    shutil.rmtree(target)
    assert client.get("/p/example-18650/").status_code == 404
    response = client.post(
        "/admin/rebuild",
        data={"csrf_token": csrf(client.get("/admin/products").text)},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert "EXAMPLE-INR18650-3500" in client.get("/p/example-18650/").text
