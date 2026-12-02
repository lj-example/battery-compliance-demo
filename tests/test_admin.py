import io
import json
import re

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
    for slug in ("i9", "brp-37-7000"):
        body = client.get(f"/p/{slug}/").text
        assert "Acme Cells Ltd." in body
        assert "Shenzhen SH Energy Technology Co., Ltd." not in body


def test_certification_edit_rebuilds_product_pages(client):
    login(client)
    page = client.get("/admin/certifications/separate-collection/edit")
    payload = replace_fields(form_pairs(page.text), description_en="Collected separately from household waste.")
    saved = client.post("/admin/certifications/separate-collection", data=payload, follow_redirects=False)
    assert saved.status_code == 303
    for slug in ("i9", "brp-37-7000"):
        assert "Collected separately from household waste." in client.get(f"/p/{slug}/").text


def test_create_edit_unpublish_and_asset_upload(client, settings):
    login(client)
    created = client.post(
        "/admin/products",
        data={
            "csrf_token": csrf(client.get("/admin/products/new").text),
            "slug": "pack-100",
            "published": "1",
            "model": "PACK-100",
            "category_code": "portable",
            "nominal_voltage": "3.6 V",
            "certification_ids": ["cb-iec62133", "separate-collection"],
        },
        files={"image": ("cell.png", _png(), "image/png")},
        follow_redirects=False,
    )
    assert created.status_code == 303

    page = client.get("/p/pack-100/")
    assert page.status_code == 200
    assert "PACK-100" in page.text
    assert "便携式电池" in page.text
    assert 'class="waste-icon"' in page.text
    assert "JPTUV-113635" not in page.text
    assert "3.6 V" not in page.text
    stored = json.loads((settings.data_dir / "products" / "pack-100.json").read_text(encoding="utf-8"))
    downloaded = client.get("/assets/" + stored["image"])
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
    home = client.get("/").text
    assert 'href="/p/i9/"' in home
    assert "PACK-100" not in home


def test_expired_certificate_stays_off_the_public_page(client):
    login(client)
    listed = client.get("/admin/certifications/un38-3/edit")
    saved = client.post(
        "/admin/certifications/un38-3",
        data=replace_fields(form_pairs(listed.text), show_on_public="1"),
        follow_redirects=False,
    )
    assert saved.status_code == 303
    assert "NCT20034228B1-4" in client.get("/p/brp-37-7000/").text
    assert "NCT20034228B1-4" not in client.get("/p/i9/").text

    hidden = client.get("/admin/certifications/air-transport/edit")
    blocked = client.post(
        "/admin/certifications/air-transport",
        data=replace_fields(form_pairs(hidden.text), show_on_public="1", status="expired"),
        follow_redirects=False,
    )
    assert blocked.status_code == 303
    page = client.get("/p/brp-37-7000/").text
    assert "PEKGZ202009034608GA060001" not in page
    assert "Expired" not in page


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
        "/admin/certifications/separate-collection/delete",
        data={"csrf_token": csrf(client.get("/admin/certifications").text)},
        follow_redirects=True,
    )
    assert "不能删除" in blocked.text
    assert client.get("/admin/certifications/separate-collection/edit").status_code == 200


def test_rebuild_endpoint(client, settings):
    login(client)
    target = settings.site_dir / "p" / "brp-37-7000"
    import shutil

    shutil.rmtree(target)
    assert client.get("/p/brp-37-7000/").status_code == 404
    response = client.post(
        "/admin/rebuild",
        data={"csrf_token": csrf(client.get("/admin/products").text)},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert "BRP-37-7000" in client.get("/p/brp-37-7000/").text


def test_admin_shows_unknown_fields_blank(client, settings):
    login(client)
    page = client.get("/admin/products/i9/edit").text
    for field_id in ("nominal_voltage", "rated_capacity", "rated_energy", "weight", "dimensions"):
        assert re.search(rf'<input[^>]*id="{field_id}"[^>]*value=""', page), field_id
    for field_id in ("chemistry_en", "hazard_en", "extinguisher_en", "materials_en", "test_reports"):
        assert re.search(rf'<textarea[^>]*id="{field_id}"[^>]*></textarea>', page), field_id
    assert "待补充" not in page
    assert "To be provided" not in page
    suggested = re.search(r'<input\b([^>]*name="category_suggested"[^>]*)>', page)
    assert suggested and "checked" not in suggested.group(1)

    brp = client.get("/admin/products/brp-37-7000/edit").text
    assert 'value="3.7 V"' in brp
    assert 'value="7000 mAh"' in brp
    assert 'value="25.9 Wh"' in brp
    assert "待补充" not in brp
    checked = re.search(r'<input\b([^>]*name="category_suggested"[^>]*)>', brp)
    assert checked and "checked" in checked.group(1)

    saved = client.post(
        "/admin/products/i9",
        data=replace_fields(form_pairs(page), model="i9"),
        follow_redirects=False,
    )
    assert saved.status_code == 303
    raw = (settings.data_dir / "products" / "i9.json").read_text(encoding="utf-8")
    assert "待补充" not in raw
    assert "To be provided" not in raw
    public = client.get("/p/i9/").text
    assert "待补充" not in public
    assert "To be provided" not in public
    assert "DEMO-LOT-I9" in public
    assert public.count('class="field-demo"') == 2
    assert "法规必填缺" in page


def test_clearing_demo_flag_hides_the_label_and_delete_removes_the_page(client):
    login(client)
    editor = client.get("/admin/products/i9/edit").text
    for heading in ("产品识别", "制造商", "技术参数", "有害物质与安全", "关键原材料", "废电池", "欧盟符合性声明", "证书与测试报告", "经济运营者"):
        assert heading in editor
    form = replace_fields(form_pairs(editor))
    form.pop("demo_unit_code", None)
    form.pop("demo_made_on", None)
    saved = client.post("/admin/products/i9", data=form, follow_redirects=False)
    assert saved.status_code == 303
    public = client.get("/p/i9/").text
    assert "DEMO-LOT-I9" in public
    assert "2024-01" in public
    assert 'class="field-demo"' not in public
    assert "深圳市山河能源科技有限公司" in public

    created = client.post(
        "/admin/products",
        data={
            "csrf_token": csrf(client.get("/admin/products/new").text),
            "slug": "temp-del",
            "published": "1",
            "model": "TEMP-DEL",
        },
        follow_redirects=False,
    )
    assert created.status_code == 303
    deleted = client.post(
        "/admin/products/temp-del/delete",
        data={"csrf_token": csrf(client.get("/admin/products").text)},
        follow_redirects=False,
    )
    assert deleted.status_code == 303
    assert client.get("/p/temp-del/").status_code == 404
