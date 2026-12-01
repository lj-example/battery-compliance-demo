"""Join one company, the certification library, and one product for a static page."""

from __future__ import annotations

from app.copy import HAZARD_EN, HAZARD_ZH, WASTE_BODY_EN, WASTE_BODY_ZH, WASTE_WARNING_EN, WASTE_WARNING_ZH


def compose_product(company: dict, certifications: list[dict], product: dict) -> dict:
    by_id = {item["id"]: item for item in certifications}
    selected = []
    for cert_id in product.get("certification_ids") or []:
        cert = by_id.get(cert_id)
        if cert is not None:
            selected.append(cert)
    marks = [cert for cert in selected if cert.get("placement") != "waste_icon" and cert.get("icon")]
    waste_icons = [cert for cert in selected if cert.get("placement") == "waste_icon" and cert.get("icon")]
    hazard = product.get("hazardous_substances") or {"en": "", "zh": ""}
    if not hazard.get("en") and not hazard.get("zh"):
        hazard = {"en": HAZARD_EN, "zh": HAZARD_ZH}
    return {
        "company": company,
        "product": product,
        "marks": marks,
        "waste_icon": waste_icons[0] if waste_icons else None,
        "documents": [cert for cert in selected if cert.get("document")],
        "hazard": hazard,
        "waste_warning": {"en": WASTE_WARNING_EN, "zh": WASTE_WARNING_ZH},
        "waste_body": {"en": WASTE_BODY_EN, "zh": WASTE_BODY_ZH},
    }


def public_asset(rel: str) -> str:
    rel = str(rel or "").lstrip("/")
    return "/assets/" + rel if rel else ""
