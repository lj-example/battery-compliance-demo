import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator


ROOT = Path(__file__).resolve().parents[1]


def test_cli_seeds_and_rebuilds(tmp_path, monkeypatch):
    data = tmp_path / "data"
    site = tmp_path / "site"
    monkeypatch.setenv("DATA_DIR", str(data))
    monkeypatch.setenv("SITE_DIR", str(site))
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "pw")
    monkeypatch.setenv("SESSION_SECRET", "secret-secret-secret")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://compliance.example")
    subprocess.check_call([sys.executable, "-m", "app.build"], cwd=ROOT)
    assert (data / "company.json").is_file()
    assert (data / "certifications" / "separate-collection.json").is_file()
    assert (data / "certifications" / "cb-iec62133.json").is_file()
    ce = json.loads((data / "certifications" / "ce.json").read_text(encoding="utf-8"))
    assert ce["status"] == "pending"
    assert (site / "p" / "i9" / "index.html").is_file()
    company = json.loads((data / "company.json").read_text(encoding="utf-8"))
    company["name"]["en"] = "KEEP-ME"
    (data / "company.json").write_text(json.dumps(company), encoding="utf-8")
    shutil.rmtree(site)
    subprocess.check_call([sys.executable, "-m", "app.build"], cwd=ROOT)
    rebuilt = (site / "p" / "brp-37-7000" / "index.html").read_text(encoding="utf-8")
    assert "BRP-37-7000" in rebuilt
    assert "KEEP-ME" in rebuilt
    assert "Shenzhen SH Energy Technology Co., Ltd." not in rebuilt


REQUIRED_IN_GIT = (
    "app/templates/site/base.html",
    "app/templates/site/product.html",
    "app/templates/site/home.html",
    "app/templates/site/notice.html",
    "app/static/style.css",
    "app/static/lang.js",
    "app/static/admin.css",
    "app/seed_assets/factory.png",
    "app/seed_assets/placeholder-eu-doc.pdf",
    ".python-version",
)


def test_app_files_are_tracked_and_not_gitignored():
    """A bare `site/` gitignore rule previously dropped app/templates/site/."""
    tracked = set(subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines())
    missing = [path for path in REQUIRED_IN_GIT if path not in tracked or not (ROOT / path).is_file()]
    assert missing == []
    ignored = subprocess.run(
        ["git", "check-ignore", "--", *REQUIRED_IN_GIT],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert ignored.returncode == 1, ignored.stdout


def test_python_version_is_pinned_to_3_12():
    assert (ROOT / ".python-version").read_text(encoding="utf-8").strip() == "3.12.3"
    assert (ROOT / "runtime.txt").read_text(encoding="utf-8").strip() == "python-3.12.3"
    document = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    env = {item["key"]: item.get("value") for item in document["services"][0]["envVars"]}
    assert env["PYTHON_VERSION"] == "3.12.3"


def test_runtime_deps_have_no_database():
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    assert "sqlalchemy" not in requirements
    assert "psycopg" not in requirements
    blueprint = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert "databases:" not in blueprint
    assert "fromDatabase" not in blueprint


def test_render_blueprint_matches_schema():
    schema = json.loads(
        urllib.request.urlopen("https://render.com/schema/render.yaml.json", timeout=30).read().decode("utf-8")
    )
    document = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(document)
