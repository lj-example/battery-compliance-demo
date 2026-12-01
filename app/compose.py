"""Join one company, the certification library, and one product for a static page."""

from __future__ import annotations

from app.copy import CERT_STATUS, WASTE_BLOCKS


def compose_product(company: dict, certifications: list[dict], product: dict) -> dict:
    by_id = {item["id"]: item for item in certifications}
    selected = []
    for cert_id in product.get("certification_ids") or []:
        cert = by_id.get(cert_id)
        if cert is not None:
            selected.append(cert)
    marks = [_present(cert) for cert in selected if cert.get("placement") != "waste_icon"]
    waste_icons = [_present(cert) for cert in selected if cert.get("placement") == "waste_icon" and cert.get("icon")]
    company_certs = [_present(cert) for cert in certifications if cert.get("level") == "company"]
    return {
        "company": company,
        "product": product,
        "marks": marks,
        "company_certs": company_certs,
        "cert_chip": _cert_chip(marks),
        "waste_icon": waste_icons[0] if waste_icons else None,
        "documents": [cert for cert in selected if cert.get("document")],
        "waste_blocks": WASTE_BLOCKS,
    }


def _present(cert: dict) -> dict:
    shown = dict(cert)
    shown["status_label"] = CERT_STATUS.get(shown.get("status"), CERT_STATUS["pending"])
    return shown


def _cert_chip(marks: list[dict]) -> dict:
    english = []
    chinese = []
    if any(cert.get("id") == "ce" and cert.get("status") == "pending" for cert in marks):
        english.append("CE pending")
        chinese.append("CE 待提供")
    if any(str(cert.get("id") or "").startswith("cb") and cert.get("status") != "pending" for cert in marks):
        english.append("CB on file")
        chinese.append("CB 在档")
    expired = sum(1 for cert in marks if cert.get("status") == "expired")
    if expired:
        english.append(f"{expired} expired")
        chinese.append(f"{expired} 项已过期")
    return {"en": " · ".join(english), "zh": " · ".join(chinese)}


def public_asset(rel: str) -> str:
    rel = str(rel or "").lstrip("/")
    return "/assets/" + rel if rel else ""
