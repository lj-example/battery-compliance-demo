"""Join one company, the certification library, and one product for a static page."""

from __future__ import annotations

from app.copy import WASTE_BODY_EN, WASTE_BODY_ZH, WASTE_WARNING_EN, WASTE_WARNING_ZH


def compose_product(company: dict, certifications: list[dict], product: dict) -> dict:
    by_id = {item["id"]: item for item in certifications}
    selected = []
    for cert_id in product.get("certification_ids") or []:
        cert = by_id.get(cert_id)
        if cert is not None:
            selected.append(cert)
    marks = [cert for cert in selected if cert.get("placement") != "waste_icon" and cert.get("icon")]
    waste_icons = [cert for cert in selected if cert.get("placement") == "waste_icon" and cert.get("icon")]
    return {
        "company": company,
        "product": product,
        "marks": marks,
        "waste_icon": waste_icons[0] if waste_icons else None,
        "documents": [cert for cert in selected if cert.get("document")],
        "waste_warning": {"en": WASTE_WARNING_EN, "zh": WASTE_WARNING_ZH},
        "waste_body": {"en": WASTE_BODY_EN, "zh": WASTE_BODY_ZH},
    }


def public_asset(rel: str) -> str:
    rel = str(rel or "").lstrip("/")
    return "/assets/" + rel if rel else ""
