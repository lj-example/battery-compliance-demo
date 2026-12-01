def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_published_page_is_static_html(client, settings):
    response = client.get("/p/example-aaa600/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    body = response.text
    assert '<html lang="en">' in body
    assert "EXAMPLE-AAA-600" in body
    assert "Example Battery Co., Ltd." in body
    assert "Portable battery" in body
    assert "便携式电池" in body
    assert "600 mAh / 3.6 V / 2.16 Wh" in body
    assert "Batch No" not in body
    assert "批次号" not in body
    assert "2026-01-01" not in body
    assert "2026010100001" not in body
    assert "/assets/lang.js" in body
    assert 'class="cert-logo"' in body
    assert 'class="waste-icon"' in body
    assert "Declaration of Conformity" in body
    page = settings.site_dir / "p" / "example-aaa600" / "index.html"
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
    assert "EXAMPLE-AAA-600" not in missing.text

    escaped = client.get("/p/..%2F..%2Fetc/passwd")
    assert escaped.status_code == 404
    assert "暂不可用" in escaped.text


def test_home_lists_only_published_models(client):
    home = client.get("/")
    assert home.status_code == 200
    assert "EXAMPLE-AAA-600" in home.text
    assert "EXAMPLE-INR18650-3500" in home.text


def test_seed_json_has_no_batch_fields(settings, client):
    raw = (settings.data_dir / "products" / "example-aaa600.json").read_text(encoding="utf-8")
    assert "batch" not in raw.lower()
    assert "date" not in raw.lower()
    assert list(settings.data_dir.rglob("*.tmp")) == []
