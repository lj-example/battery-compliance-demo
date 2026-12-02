"""JSON records and uploads on the local filesystem. Writes are atomic."""

from __future__ import annotations

import json
import os
import tempfile
import uuid
from pathlib import Path

from app.fields import normalize_show_fields
from app.uploads import CONTENT_EXT


class Store:
    def __init__(self, data_dir: Path):
        self.root = Path(data_dir)
        self.uploads = self.root / "uploads"
        self.certifications = self.root / "certifications"
        self.products = self.root / "products"

    def ensure(self) -> None:
        for path in (self.root, self.uploads, self.certifications, self.products):
            path.mkdir(parents=True, exist_ok=True)

    def is_empty(self) -> bool:
        if (self.root / "company.json").is_file():
            return False
        if any(self.certifications.glob("*.json")):
            return False
        if any(self.products.glob("*.json")):
            return False
        return True

    def load_company(self) -> dict | None:
        path = self.root / "company.json"
        if not path.is_file():
            return None
        data = _read_json(path)
        data["address"] = _bilingual(data.get("address"))
        data["footer_logo_alt"] = _bilingual(data.get("footer_logo_alt"))
        data["name"] = _company_name(data.get("name"))
        for key in ("brand_name", "website", "email", "logo", "brand_logo", "footer_logo", "collection_pdf", "due_diligence_pdf"):
            data[key] = str(data.get(key) or "")
        status = str(data.get("due_diligence_status") or "pending")
        data["due_diligence_status"] = status if status in {"pending", "not_applicable", "published"} else "pending"
        data["eu_representative"] = _party(data.get("eu_representative"))
        data["importer"] = _party(data.get("importer"))
        return data

    def save_company(self, data: dict) -> None:
        _atomic_write_text(self.root / "company.json", _dump(data))

    def list_certifications(self) -> list[dict]:
        rows = []
        for path in self.certifications.glob("*.json"):
            if path.name.startswith("."):
                continue
            rows.append(self._load_cert(path))
        rows.sort(key=lambda row: (int(row.get("sort_order") or 0), row["id"]))
        return rows

    def get_certification(self, cert_id: str) -> dict | None:
        path = self._cert_path(cert_id)
        if path is None or not path.is_file():
            return None
        return self._load_cert(path)

    def save_certification(self, data: dict) -> None:
        cert_id = str(data["id"])
        path = self._cert_path(cert_id)
        if path is None:
            raise ValueError("invalid certification id")
        _atomic_write_text(path, _dump(data))

    def delete_certification(self, cert_id: str) -> None:
        path = self._cert_path(cert_id)
        if path is not None and path.is_file():
            path.unlink()

    def list_products(self) -> list[dict]:
        rows = []
        for path in self.products.glob("*.json"):
            if path.name.startswith("."):
                continue
            rows.append(self._load_product(path))
        rows.sort(key=lambda row: (row.get("model") or "", row["slug"]))
        return rows

    def get_product(self, slug: str) -> dict | None:
        path = self._product_path(slug)
        if path is None or not path.is_file():
            return None
        return self._load_product(path)

    def save_product(self, data: dict) -> None:
        slug = str(data["slug"])
        path = self._product_path(slug)
        if path is None:
            raise ValueError("invalid product slug")
        _atomic_write_text(path, _dump(data))

    def delete_product(self, slug: str) -> None:
        path = self._product_path(slug)
        if path is None or not path.is_file():
            return
        path.unlink()

    def save_upload(self, data: bytes, content_type: str) -> str:
        ext = CONTENT_EXT.get(content_type)
        if not ext:
            raise ValueError("unsupported content type")
        name = uuid.uuid4().hex + ext
        atomic_write_bytes(self.uploads / name, data)
        return f"uploads/{name}"

    def resolve_upload(self, rel: str) -> Path | None:
        rel = str(rel or "")
        if not rel.startswith("uploads/"):
            return None
        name = rel[len("uploads/") :]
        if not name or "/" in name or "\\" in name or name.startswith("."):
            return None
        path = (self.uploads / name).resolve()
        try:
            path.relative_to(self.uploads.resolve())
        except ValueError:
            return None
        return path

    def used_uploads(self) -> set[str]:
        used: set[str] = set()
        company = self.load_company() or {}
        for key in ("logo", "brand_logo", "footer_logo", "collection_pdf", "due_diligence_pdf"):
            if company.get(key):
                used.add(company[key])
        for cert in self.list_certifications():
            for key in ("icon", "document"):
                if cert.get(key):
                    used.add(cert[key])
        for product in self.list_products():
            for key in ("image", "doc_pdf"):
                if product.get(key):
                    used.add(product[key])
        return used

    def drop_upload_if_unused(self, rel: str) -> None:
        if not rel or rel in self.used_uploads():
            return
        path = self.resolve_upload(rel)
        if path is not None and path.is_file():
            path.unlink()

    def products_using_certification(self, cert_id: str) -> list[str]:
        slugs = []
        for product in self.list_products():
            if cert_id in (product.get("certification_ids") or []):
                slugs.append(product["slug"])
        return slugs

    def _cert_path(self, cert_id: str) -> Path | None:
        if not _safe_id(cert_id):
            return None
        return self.certifications / f"{cert_id}.json"

    def _product_path(self, slug: str) -> Path | None:
        if not _safe_id(slug):
            return None
        return self.products / f"{slug}.json"

    def _load_cert(self, path: Path) -> dict:
        data = _read_json(path)
        data["id"] = path.stem
        data["name"] = str(data.get("name") or "")
        data["description"] = _bilingual(data.get("description"))
        placement = str(data.get("placement") or "marks")
        data["placement"] = placement if placement in {"marks", "waste_icon"} else "marks"
        try:
            data["sort_order"] = int(data.get("sort_order") or 0)
        except (TypeError, ValueError):
            data["sort_order"] = 0
        data["icon"] = str(data.get("icon") or "")
        data["document"] = str(data.get("document") or "")
        data["number"] = str(data.get("number") or "")
        data["issued_on"] = str(data.get("issued_on") or "")
        data["valid_until"] = str(data.get("valid_until") or "")
        data["scope"] = _bilingual(data.get("scope"))
        status = str(data.get("status") or "pending")
        data["status"] = status if status in {"required", "pending", "historical", "expired", "incomplete"} else "pending"
        level = str(data.get("level") or "model")
        data["level"] = level if level in {"model", "company"} else "model"
        data["show_on_public"] = bool(data.get("show_on_public", False))
        return data

    def _load_product(self, path: Path) -> dict:
        data = _read_json(path)
        data["slug"] = path.stem
        data["published"] = bool(data.get("published", True))
        data["is_example"] = bool(data.get("is_example", False))
        data["model"] = str(data.get("model") or "")
        data["iec_designation"] = str(data.get("iec_designation") or "")
        data["rated_capacity"] = str(data.get("rated_capacity") or "")
        data["nominal_voltage"] = str(data.get("nominal_voltage") or "")
        data["rated_energy"] = str(data.get("rated_energy") or "")
        data["weight"] = str(data.get("weight") or "")
        data["dimensions"] = str(data.get("dimensions") or "")
        data["charge_voltage"] = str(data.get("charge_voltage") or "")
        data["cutoff_voltage"] = str(data.get("cutoff_voltage") or "")
        data["typical_capacity"] = str(data.get("typical_capacity") or "")
        data["minimum_capacity"] = str(data.get("minimum_capacity") or "")
        data["max_charge_current"] = str(data.get("max_charge_current") or "")
        data["max_discharge_current"] = str(data.get("max_discharge_current") or "")
        data["internal_resistance"] = str(data.get("internal_resistance") or "")
        data["cycle_life"] = str(data.get("cycle_life") or "")
        data["cell_configuration"] = str(data.get("cell_configuration") or "")
        data["shipment_voltage"] = str(data.get("shipment_voltage") or "")
        data["category_suggested"] = bool(data.get("category_suggested", False))
        code = str(data.get("category_code") or "")
        data["category_code"] = code if code in {"portable", "lmt", "sli", "industrial", "ev"} else ""
        metals = str(data.get("heavy_metals") or "pending")
        data["heavy_metals"] = metals if metals in {"pending", "below_threshold", "cd", "pb", "cd_and_pb"} else "pending"
        for key in ("doc_number", "doc_issued_on", "doc_signatory", "doc_languages", "unit_code", "made_on"):
            data[key] = str(data.get(key) or "")
        for key in (
            "name",
            "brand",
            "category",
            "place_of_origin",
            "appearance",
            "electrochemical_system",
            "hazardous_substances",
            "extinguishing_agents",
            "key_raw_materials",
            "charge_temperature",
            "discharge_temperature",
            "storage_conditions",
            "safety_notes",
            "intended_use",
            "reference_standard",
            "plant_name",
        ):
            data[key] = _bilingual(data.get(key))
        data["is_demo"] = bool(data.get("is_demo", False))
        raw_demo_fields = list(data.get("demo_fields") or [])
        data["demo_fields"] = []
        for item in raw_demo_fields:
            text = str(item)
            if text in {"unit_code", "made_on"} and text not in data["demo_fields"]:
                data["demo_fields"].append(text)
        raw_reveal = list(data.get("reveal_cert_ids") or [])
        data["reveal_cert_ids"] = []
        for item in raw_reveal:
            text = str(item)
            if _safe_id(text) and text not in data["reveal_cert_ids"]:
                data["reveal_cert_ids"].append(text)
        for key in ("mercury_status", "cadmium_status", "lead_status"):
            data[key] = _bilingual(data.get(key))
        data["product_importer"] = _party(data.get("product_importer"))
        data["product_representative"] = _party(data.get("product_representative"))
        data["show_fields"] = normalize_show_fields(data.get("show_fields"))
        data["test_reports"] = _report_lines(data.get("test_reports"))
        data["image"] = str(data.get("image") or "")
        data["doc_pdf"] = str(data.get("doc_pdf") or "")
        ids = []
        for item in data.get("certification_ids") or []:
            text = str(item)
            if _safe_id(text) and text not in ids:
                ids.append(text)
        data["certification_ids"] = ids
        return data


def _party(value) -> dict:
    value = value if isinstance(value, dict) else {}
    return {
        "name": _bilingual(value.get("name")),
        "address": _bilingual(value.get("address")),
        "email": str(value.get("email") or ""),
    }


def _company_name(value) -> dict:
    if isinstance(value, dict):
        return _bilingual(value)
    text = str(value or "")
    return {"en": text, "zh": text}


def _report_lines(value) -> list[str]:
    if isinstance(value, str):
        value = value.splitlines()
    lines: list[str] = []
    for item in value or []:
        text = str(item).strip()
        if text and text not in lines:
            lines.append(text)
    return lines


def _bilingual(value) -> dict:
    if isinstance(value, dict):
        return {"en": str(value.get("en") or ""), "zh": str(value.get("zh") or "")}
    if value:
        text = str(value)
        return {"en": text, "zh": text}
    return {"en": "", "zh": ""}


def _safe_id(value: str) -> bool:
    if not value or len(value) > 80:
        return False
    return all(char.islower() or char.isdigit() or char == "-" for char in value) and not value.startswith("-") and not value.endswith("-") and "--" not in value


def _dump(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _atomic_write_text(path: Path, text: str) -> None:
    atomic_write_bytes(path, text.encode("utf-8"))


def atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
