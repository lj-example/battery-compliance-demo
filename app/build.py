"""Compose records into a static site under SITE_DIR.

Run `python -m app.build` to seed an empty DATA_DIR and rebuild every page.
"""

from __future__ import annotations

import logging
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.compose import compose_product, public_asset
from app.config import Settings
from app.seed import seed_store
from app.store import Store

log = logging.getLogger(__name__)

PACKAGE = Path(__file__).resolve().parent
STATIC = PACKAGE / "static"
TEMPLATES = Environment(
    loader=FileSystemLoader(PACKAGE / "templates"),
    autoescape=select_autoescape(["html"]),
)

CHROME_ICONS = (
    "battery1.png",
    "weight.png",
    "chemistry.png",
    "warning.png",
    "extinguisher.png",
    "raw-materials.png",
    "getrennteSammlung.jpg",
)


def prepare(settings: Settings) -> None:
    store = Store(settings.data_dir)
    store.ensure()
    if store.is_empty():
        seed_store(store)
        log.info("Seeded company, certifications, and products in %s", settings.data_dir)
    build_site(settings)


def build_site(settings: Settings) -> None:
    store = Store(settings.data_dir)
    store.ensure()
    site = Path(settings.site_dir)
    assets = site / "assets"
    _copy_chrome(assets)

    company = store.load_company()
    certifications = store.list_certifications()
    products = store.list_products()
    published = [product for product in products if product.get("published")]

    referenced = _referenced_uploads(company or {}, certifications, published)
    upload_root = assets / "uploads"
    if upload_root.exists():
        shutil.rmtree(upload_root)
    upload_root.mkdir(parents=True, exist_ok=True)
    for rel in sorted(referenced):
        source = store.resolve_upload(rel)
        if source is None or not source.is_file():
            continue
        _write_bytes(assets / rel, source.read_bytes())

    product_root = site / "p"
    product_root.mkdir(parents=True, exist_ok=True)
    live = {product["slug"] for product in published}
    for entry in list(product_root.iterdir()):
        if entry.is_dir() and entry.name not in live:
            shutil.rmtree(entry)

    page = TEMPLATES.get_template("site/product.html")
    home = TEMPLATES.get_template("site/home.html")
    notice = TEMPLATES.get_template("site/notice.html")
    if company is None:
        company = _empty_company()

    for product in published:
        view = compose_product(company, certifications, product)
        html = page.render(
            view=view,
            asset=public_asset,
            title_en=f"{product['model']} · EU Battery Regulation (EU) 2023/1542 Compliance Portal",
            title_zh=f"{product['model']} · 欧盟电池法规 (EU) 2023/1542 合规信息门户",
        )
        destination = product_root / product["slug"] / "index.html"
        _write_text(destination, html)

    home_items = [
        {
            "slug": product["slug"],
            "model": product["model"],
            "name": product["name"],
            "category": product["category"],
            "category_suggested": bool(product.get("category_suggested")),
        }
        for product in published
    ]
    _write_text(
        site / "index.html",
        home.render(
            products=home_items,
            title_en="EU Battery Regulation (EU) 2023/1542 Compliance Portal",
            title_zh="欧盟电池法规 (EU) 2023/1542 合规信息门户",
        ),
    )
    _write_text(
        site / "notice" / "index.html",
        notice.render(
            title_en="Page unavailable · EU Battery Regulation (EU) 2023/1542",
            title_zh="页面暂不可用 · 欧盟电池法规 (EU) 2023/1542",
        ),
    )
    log.info("Built %s published product page(s) in %s", len(published), site)


def _referenced_uploads(company: dict, certifications: list[dict], published: list[dict]) -> set[str]:
    by_id = {item["id"]: item for item in certifications}
    refs: set[str] = set()
    for key in ("logo", "brand_logo", "footer_logo", "collection_pdf", "due_diligence_pdf"):
        if company.get(key):
            refs.add(company[key])
    for product in published:
        for key in ("image", "doc_pdf"):
            if product.get(key):
                refs.add(product[key])
        for cert_id in product.get("certification_ids") or []:
            cert = by_id.get(cert_id)
            if cert is None:
                continue
            if cert.get("icon"):
                refs.add(cert["icon"])
            if cert.get("document"):
                refs.add(cert["document"])
    return refs


def _copy_chrome(assets: Path) -> None:
    _write_bytes(assets / "style.css", (STATIC / "style.css").read_bytes())
    _write_bytes(assets / "lang.js", (STATIC / "lang.js").read_bytes())
    for name in CHROME_ICONS:
        _write_bytes(assets / "icons" / name, (STATIC / "icons" / name).read_bytes())
    brand = STATIC / "brand" / "sh-logo-cropped.png"
    if brand.is_file():
        _write_bytes(assets / "brand" / "sh-logo-cropped.png", brand.read_bytes())


def _empty_company() -> dict:
    blank = {"en": "", "zh": ""}
    return {
        "name": {"en": "", "zh": ""},
        "brand_name": "",
        "address": dict(blank),
        "website": "",
        "email": "",
        "footer_logo_alt": dict(blank),
        "logo": "",
        "brand_logo": "",
        "footer_logo": "",
        "collection_pdf": "",
        "eu_representative": {"name": dict(blank), "address": dict(blank), "email": ""},
        "importer": {"name": dict(blank), "address": dict(blank), "email": ""},
        "due_diligence_status": "pending",
        "due_diligence_pdf": "",
    }


def _write_text(path: Path, text: str) -> None:
    _write_bytes(path, text.encode("utf-8"))


def _write_bytes(path: Path, data: bytes) -> None:
    from app.store import atomic_write_bytes

    atomic_write_bytes(path, data)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    prepare(Settings.from_env())


if __name__ == "__main__":
    main()
