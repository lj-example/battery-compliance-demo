import json
import re


SECTIONS = (
    "product-identification",
    "manufacturer",
    "technical-data",
    "hazard-safety",
    "critical-raw-materials",
    "separate-collection",
    "declaration-of-conformity",
    "due-diligence",
    "certificates",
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
    assert "Declaration of Conformity" in body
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
    for key in ("nominal_voltage", "rated_capacity", "rated_energy", "weight", "dimensions", "unit_code", "made_on", "doc_number"):
        assert i9[key] == ""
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
    assert ce["icon"].endswith(".svg")
    air = json.loads((settings.data_dir / "certifications" / "air-transport.json").read_text(encoding="utf-8"))
    assert air["status"] == "expired"
    assert air["valid_until"] == "2020-12-31"


def test_empty_fields_render_pending_and_known_fields_stay_specific(client):
    i9 = client.get("/p/i9/").text
    brp = client.get("/p/brp-37-7000/").text

    assert i9.count("To be provided") >= 8
    assert "待补充" in i9
    assert "3.7 V" not in i9
    assert "7000 mAh" not in i9
    assert "25.9 Wh" not in i9
    assert "JPTUV-113635" not in i9
    assert "IEC 62133-2" not in i9
    assert 'class="cert-logo"' not in i9
    assert "example-banner" not in i9
    assert "product-image-placeholder is-empty" in i9
    assert 'alt="CE"' not in i9 and 'alt="RoHS"' not in i9

    assert "3.7 V" in brp
    assert "7000 mAh" in brp
    assert "25.9 Wh" in brp
    assert "109.5 g" in brp
    assert "74.5 × 39.0 × 19.75 mm (L×W×T)" in brp
    assert "Black prismatic" in brp
    assert "黑色棱柱形" in brp
    assert "(suggested)" in brp
    assert "（建议）" in brp
    assert "JPTUV-113635" in brp
    assert "NCT20034228B1-4" in brp
    assert "NCT20034228M1-1" in brp
    assert "NN20RN1E 001" in brp
    assert "NCT20034228B1-2" in brp
    assert "CKC-2020-006658" in brp
    assert "PEKGZ202009034608GA060001" in brp
    assert "Expired" in brp
    assert "已过期" in brp
    assert "IEC 62133-2" in brp
    assert "CE pending" in brp
    assert "待提供" in brp
    assert 'class="cert-logo"' in brp
    assert 'class="waste-icon"' in brp
    assert "To be provided" in brp
    assert "NMC" not in brp
    assert "EVERPOWER" not in brp
    assert "MTI151008001CS" not in brp
    assert 'alt="CE"' not in brp and 'alt="RoHS"' not in brp
    assert "573519581@qq.com" in brp
    assert "http://www.shneny.cn" in brp
    assert "花半里" in brp
    assert "Huabanli" in brp
    assert "doc-link" not in brp
    assert "Manufacturing plant" in brp
    assert "EU authorised representative" in brp
    assert "0.1 %" in brp
    assert "18 August 2027" in brp
    assert "product-image-placeholder is-empty" in brp
    assert 'data-section="product-identification" open' in brp
    assert 'data-section="hazard-safety" open' not in brp

    assert "JPTUV-113635" not in i9
    assert "IEC 62133-2" not in i9
    assert "PEKGZ202009034608GA060001" not in i9
    assert "MTI151008001CS" not in i9
    assert "CE pending" in i9
    assert "待提供" in i9
    assert "19821QC0556R0S" in i9
    assert "Expired" in i9
    assert 'data-waste="a"' in i9 and 'data-waste="f"' in i9
    for body in (i9, brp):
        indexes = [body.index(f'data-section="{name}"') for name in SECTIONS]
        assert indexes == sorted(indexes)
        assert "Article 13" in body
        assert "第13条" in body
        assert "Battery Passport" in body


def test_public_accent_uses_brand_colors(client):
    css = client.get("/assets/style.css").text
    assert "#362E2B" in css
    assert "#008000" in css
    assert "#1a40ad" not in css
    assert "position: sticky" in css
    assert "min-height: 44px" in css
    assert "grid-template-columns: 1fr" in css
