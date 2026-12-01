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
    assert (data / "certifications" / "ce.json").is_file()
    assert (site / "p" / "example-aaa600" / "index.html").is_file()
    shutil.rmtree(site)
    subprocess.check_call([sys.executable, "-m", "app.build"], cwd=ROOT)
    assert "EXAMPLE-INR18650-3500" in (site / "p" / "example-18650" / "index.html").read_text(encoding="utf-8")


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
