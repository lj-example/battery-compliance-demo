import json
import re

from tests.conftest import form_pairs, login, replace_fields


SECTIONS = (
    "product-identification",
    "manufacturer",
    "technical-data",
    "hazard-safety",
    "critical-raw-materials",
    "separate-collection",
    "declaration-of-conformity",
)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_published_page_is_static_html(client, settings):
    response = client.get("/p/i9/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert '<html lang="en">' in body
    assert "i9" in body
    assert "Lithium-ion battery pack" in body
    assert "锂离子电池组" in body
    assert "Shenzhen SH Energy Technology Co., Ltd." in body
    assert "深圳市山河能源科技有限公司" in body
    assert "Batch No" not in body
    assert "实物标签" in body
    assert "2026-01-01" not in body
    assert "/assets/lang.js" in body
    assert 'class="waste-icon"' in body
    assert "physical label" in body
    assert "Battery Passport" in body
    assert "电池护照" in body
    page = settings.site_dir / "p" / "i9" / "index.html"
    assert page.is_file()
    assert page.read_text(encoding="utf-8") == body


def test_language_script_reads_query(client):
    script = client.get("/assets/lang.js")
    assert script.status_code == 200
    assert "URLSearchParams" in script.text
    assert 'get("lang")' in script.text


def test_unknown_and_traversal_show_notice(client):
    missing = client.get("/p/does-not-exist/")
    assert missing.status_code == 404
    assert "暂不可用" in missing.text
    assert "unavailable" in missing.text
    assert "BRP-37-7000" not in missing.text

    escaped = client.get("/p/..%2F..%2Fetc/passwd")
    assert escaped.status_code == 404
    assert "暂不可用" in escaped.text


def test_retired_example_slugs_show_notice(client):
    for slug in ("example-aaa600", "example-18650"):
        missing = client.get(f"/p/{slug}/")
        assert missing.status_code == 404
        assert "暂不可用" in missing.text
        assert "unavailable" in missing.text
        assert "EXAMPLE-AAA-600" not in missing.text


def test_home_lists_only_published_models(client):
    home = client.get("/")
    assert home.status_code == 200
    assert 'href="/p/i9/"' in home.text
    assert 'href="/p/brp-37-7000/"' in home.text
    assert "BRP-37-7000" in home.text
    assert "example-aaa600" not in home.text
    assert "example-18650" not in home.text


def test_seed_json_has_no_batch_fields(settings, client):
    raw = (settings.data_dir / "products" / "i9.json").read_text(encoding="utf-8")
    assert "batch" not in raw.lower()
    assert "date" not in raw.lower()
    assert list(settings.data_dir.rglob("*.tmp")) == []


def test_seed_company_and_known_product_facts(settings, client):
    company = json.loads((settings.data_dir / "company.json").read_text(encoding="utf-8"))
    assert company["name"]["zh"] == "深圳市山河能源科技有限公司"
    assert company["name"]["en"] == "Shenzhen SH Energy Technology Co., Ltd."
    assert company["brand_name"] == "山河 / SH"
    assert company["email"] == "573519581@qq.com"
    assert company["website"] == "http://www.shneny.cn"
    assert company["address"]["zh"] == "广东省深圳市龙华区龙华街道清湖社区华清大道200号花半里5B栋1803"
    assert company["address"]["en"] == (
        "Room 5B1803, Huabanli, No.200, Huaqing Avenue, Qinghu Community, "
        "Longhua Street, Longhua District, Shenzhen, Guangdong, China"
    )
    assert company["logo"]
    assert not company["collection_pdf"]
    raw_company = json.dumps(company, ensure_ascii=False)
    assert "9144030034985835XM" not in raw_company
    assert "tel" not in raw_company.lower()

    i9 = json.loads((settings.data_dir / "products" / "i9.json").read_text(encoding="utf-8"))
    assert i9["published"] is True
    assert i9["model"] == "i9"
    assert i9["name"] == {"en": "Lithium-ion battery pack", "zh": "锂离子电池组"}
    assert i9["brand"] == {"en": "山河", "zh": "山河"}
    assert i9["certification_ids"] == ["separate-collection", "ce", "rohs", "reach"]
    for key in ("nominal_voltage", "rated_capacity", "rated_energy", "weight", "dimensions", "doc_number"):
        assert i9[key] == ""
    assert i9["unit_code"] == "DEMO-LOT-I9"
    assert i9["made_on"] == "2024-01"
    assert i9["demo_fields"] == ["unit_code", "made_on"]
    assert i9.get("is_demo", False) is False
    assert i9["test_reports"] == []
    assert i9["heavy_metals"] == "pending"
    assert i9["category_code"] == ""
    assert i9["doc_pdf"] == ""
    assert i9["image"] == ""
    assert i9["category_suggested"] is False

    brp = json.loads((settings.data_dir / "products" / "brp-37-7000.json").read_text(encoding="utf-8"))
    assert brp["published"] is True
    assert brp["model"] == "BRP-37-7000"
    assert brp["name"] == {"en": "Li-ion battery", "zh": "锂离子电池"}
    assert brp["brand"] == {"en": "SH", "zh": "SH"}
    assert brp["nominal_voltage"] == "3.7 V"
    assert brp["rated_capacity"] == "7000 mAh"
    assert brp["rated_energy"] == "25.9 Wh"
    assert brp["weight"] == "109.5 g"
    assert brp["dimensions"] == "74.5 × 39.0 × 19.75 mm (L×W×T)"
    assert brp["appearance"] == {"en": "Black prismatic", "zh": "黑色棱柱形"}
    assert brp["category"] == {"en": "Portable battery", "zh": "便携式电池"}
    assert brp["category_code"] == "portable"
    assert brp["category_suggested"] is True
    assert brp["test_reports"] == []
    assert brp["heavy_metals"] == "pending"
    assert brp["certification_ids"] == [
        "separate-collection",
        "ce",
        "cb-iec62133",
        "un38-3",
        "msds",
        "drop-1m2",
        "kc",
        "air-transport",
        "rohs",
        "reach",
    ]
    assert "iso9001" not in brp["certification_ids"]
    assert "pse" not in brp["certification_ids"]
    assert brp["image"] == ""
    assert brp["doc_pdf"] == ""
    for product in (i9, brp):
        for key in ("electrochemical_system", "hazardous_substances", "extinguishing_agents", "key_raw_materials"):
            assert product[key] == {"en": "", "zh": ""}

    certs = {path.stem for path in (settings.data_dir / "certifications").glob("*.json")}
    assert "separate-collection" in certs
    assert "cb-iec62133" in certs
    assert "pse" in certs
    assert "ce" in certs
    cb = json.loads((settings.data_dir / "certifications" / "cb-iec62133.json").read_text(encoding="utf-8"))
    assert cb["number"] == "JPTUV-113635"
    assert cb["issued_on"] == "2020-08-04"
    assert cb["status"] == "historical"
    ce = json.loads((settings.data_dir / "certifications" / "ce.json").read_text(encoding="utf-8"))
    assert ce["status"] == "pending"
    assert ce["show_on_public"] is False
    assert ce["icon"].endswith(".svg")
    air = json.loads((settings.data_dir / "certifications" / "air-transport.json").read_text(encoding="utf-8"))
    assert air["status"] == "expired"
    assert air["show_on_public"] is False


def test_empty_fields_render_pending_and_known_fields_stay_specific(client):
    i9 = client.get("/p/i9/").text
    brp = client.get("/p/brp-37-7000/").text

    assert "待补充" not in i9
    assert "To be provided" not in i9
    assert "3.7 V" not in i9
    assert "19.35 Wh" not in i9
    assert "RSK" not in i9
    assert "example-banner" not in i9
    assert 'alt="CE"' not in i9 and 'alt="RoHS"' not in i9
    assert "JPTUV-113635" not in i9
    assert "IEC 62133-2" not in i9
    assert "product-image-placeholder is-empty" not in i9

    assert "7000 mAh" in brp
    assert "109.5 g" in brp
    assert "25.9 Wh" in brp
    assert "3.7 V" in brp
    assert "74.5" in brp
    assert "Black prismatic" in brp
    assert "待补充" not in brp
    assert "To be provided" not in brp
    assert "Portable battery" in brp
    assert "(suggested)" in brp
    assert "（建议）" in brp
    assert "JPTUV-113635" in brp
    assert "NCT20034228" in brp
    assert "PEKGZ202009034608GA060001" not in brp
    assert "19821QC0556R0S" not in brp
    assert "MTI151008001CS" not in brp
    assert "CE pending" not in brp
    assert "Expired" not in brp
    assert "已过期" not in brp
    assert 'class="waste-icon"' in brp
    assert "NMC" not in brp
    assert "EVERPOWER" not in brp
    assert "573519581@qq.com" in brp
    assert "http://www.shneny.cn" in brp
    assert "花半里" in brp
    assert "Place of manufacture" not in brp
    assert "待提供" not in i9
    assert "待补充" not in i9
    assert 'data-waste="a"' in i9 and 'data-waste="f"' in i9
    for body in (i9, brp):
        assert 'data-section="product-identification"' in body
        assert 'data-section="manufacturer"' in body
        assert 'data-section="separate-collection"' in body
        assert "Article 13" in body
        assert "第13条" in body
        assert "Battery Passport" in body


def test_lc_p5309_uses_only_specification_values(client, settings):
    page = client.get("/p/lc-p5309/").text
    assert "LC-P5309" in page
    assert "5000 mAh" in page
    assert "4950 mAh" in page
    assert "19.35 Wh" in page
    assert "3.87 V" in page
    assert "GB 31241" in page
    assert "RSK" not in page
    assert "黄江" not in page
    assert "待补充" not in page
    stored = json.loads((settings.data_dir / "products" / "lc-p5309.json").read_text(encoding="utf-8"))
    assert stored["weight"] == ""
    assert stored["dimensions"] == ""
    assert stored["electrochemical_system"] == {"en": "", "zh": ""}
    assert stored["nominal_voltage"] == "3.87 V"
    assert stored["show_fields"]["nominal_voltage"] is True
    assert stored["show_fields"]["reference_standard"] is True
    assert "RSK" not in json.dumps(stored, ensure_ascii=False)


def test_optional_switch_defaults_off_and_required_gap_is_admin_only(client):
    login(client)
    editor = client.get("/admin/products/lc-p5309/edit").text
    assert "法规必填缺" in editor
    box = re.search(r'<input\b([^>]*name="show_nominal_voltage"[^>]*)>', editor)
    assert box and "checked" in box.group(1)
    assert 'value="3.87 V"' in editor
    assert "3.87 V" in client.get("/p/lc-p5309/").text
    form = replace_fields(form_pairs(editor))
    form.pop("show_nominal_voltage", None)
    turned_off = client.post(
        "/admin/products/lc-p5309",
        data=form,
        follow_redirects=False,
    )
    assert turned_off.status_code == 303
    hidden = client.get("/p/lc-p5309/").text
    assert "3.87 V" not in hidden
    demo = client.get("/p/demo/").text
    assert 'data-section="technical-data"' in demo
    assert "1.0 A" in demo

    css = client.get("/assets/style.css").text
    assert "#362E2B" in css
    assert "#008000" in css
    assert "#1a40ad" not in css
    assert "position: sticky" in css
    assert "min-height: 44px" in css
    assert "grid-template-columns: 2fr 3fr" in css
    assert "grid-template-columns: 1fr" not in css


def test_demo_product_shows_fictional_full_page(client):
    page = client.get("/p/demo/").text
    zh = client.get("/p/demo/?lang=zh").text
    assert "SH-DEMO-01" in page
    assert "Demo data" in page
    assert "演示数据" in zh
    assert "2000 mAh" in page
    assert "1950 mAh" in page
    assert "Above threshold" not in page
    assert "高于阈值" not in zh
    assert "Example Importer GmbH" in page
    assert "Example Authorised Representative GmbH" in page
    assert "DEMO-CB-0001" in page
    assert "DEMO-DOC-0001" in page
    assert page.count(".pdf") >= 1
    assert "JPTUV-113635" not in page
    assert "NCT20034228" not in page
    assert "Example Importer GmbH" not in client.get("/p/i9/").text
    for slug, lot in (("i9", "DEMO-LOT-I9"), ("lc-p5309", "DEMO-LOT-LC"), ("brp-37-7000", "DEMO-LOT-BRP")):
        body = client.get(f"/p/{slug}/").text
        assert lot in body
        assert "2024-01" in body
        assert body.count('class="field-demo"') == 2
        assert 'class="note"' in body
        assert not re.search(r'<p class="note">\s*<span data-lang="en">Demo data</span>', body)
        assert "深圳市山河能源科技有限公司" in body
        manufacturer = body.split('data-section="manufacturer"', 1)[1].split("</section>", 1)[0]
        assert "field-demo" not in manufacturer
