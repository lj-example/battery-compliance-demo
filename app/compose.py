"""Join one company, the certification library, and one product for a static page."""

from __future__ import annotations

from app.copy import CERT_STATUS, WASTE_BLOCKS


def publicly_listed(cert: dict) -> bool:
    """Expired records never appear on the public page, even if the flag is on."""
    return bool(cert.get("show_on_public")) and cert.get("status") != "expired"


def compose_product(company: dict, certifications: list[dict], product: dict) -> dict:
    by_id = {item["id"]: item for item in certifications}
    selected = []
    for cert_id in product.get("certification_ids") or []:
        cert = by_id.get(cert_id)
        if cert is not None:
            selected.append(cert)
    marks = [_present(cert) for cert in selected if cert.get("placement") != "waste_icon" and publicly_listed(cert)]
    company_certs = [
        _present(cert) for cert in certifications if cert.get("level") == "company" and publicly_listed(cert)
    ]
    waste_icons = [
        _present(cert)
        for cert in selected
        if cert.get("placement") == "waste_icon" and cert.get("icon") and cert.get("status") != "expired"
    ]
    return {
        "company": company,
        "product": product,
        "marks": marks,
        "company_certs": company_certs,
        "waste_icon": waste_icons[0] if waste_icons else None,
        "waste_blocks": WASTE_BLOCKS,
    }


def _present(cert: dict) -> dict:
    shown = dict(cert)
    shown["status_label"] = CERT_STATUS.get(shown.get("status"), CERT_STATUS["pending"])
    return shown


def public_asset(rel: str) -> str:
    rel = str(rel or "").lstrip("/")
    return "/assets/" + rel if rel else ""
