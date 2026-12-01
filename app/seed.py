"""Write the two example models when DATA_DIR has no records yet."""

from __future__ import annotations

from pathlib import Path

from app.store import Store
from app.uploads import is_pdf, sniff_image

ASSETS = Path(__file__).resolve().parent / "seed_assets"

_ADDRESS = {
    "en": "[Placeholder] Example Industrial Park, Sample City, Example Province, Country",
    "zh": "【请替换】示例省示例市示例工业园",
}
_HAZARD = {
    "en": "In compliance with the limit requirements of Regulation (EU) 2023/1542",
    "zh": "符合欧盟法规 (EU) 2023/1542 限值要求",
}
_FIRE = {
    "en": "Dry powder fire extinguisher, carbon dioxide fire extinguisher",
    "zh": "干粉灭火器、二氧化碳灭火器",
}


def seed_store(store: Store) -> None:
    store.ensure()
    logo = _asset(store, "factory.png")
    brand = _asset(store, "brand-placeholder.svg")
    footer = _asset(store, "footer-logo-placeholder.svg")
    collection = _asset(store, "placeholder-collection-info.pdf")
    doc = _asset(store, "placeholder-eu-doc.pdf")
    ce = _asset(store, "ce.jpg")
    cb = _asset(store, "cb.jpg")
    rohs = _asset(store, "rohs.png")
    bin_icon = _asset(store, "getrennteSammlung.jpg")

    store.save_company(
        {
            "name": "Example Battery Co., Ltd.",
            "brand_name": "EXAMPLE BRAND",
            "address": dict(_ADDRESS),
            "website": "https://www.example.com",
            "email": "compliance@example.com",
            "footer_logo_alt": {
                "en": "Example Company (placeholder logo — replace me)",
                "zh": "示例公司标志（请替换）",
            },
            "logo": logo,
            "brand_logo": brand,
            "footer_logo": footer,
            "collection_pdf": collection,
        }
    )
    store.save_certification(
        {
            "id": "ce",
            "name": "CE",
            "description": {"en": "", "zh": ""},
            "placement": "marks",
            "sort_order": 10,
            "icon": ce,
            "document": "",
        }
    )
    store.save_certification(
        {
            "id": "cb",
            "name": "CB",
            "description": {"en": "", "zh": ""},
            "placement": "marks",
            "sort_order": 20,
            "icon": cb,
            "document": "",
        }
    )
    store.save_certification(
        {
            "id": "rohs",
            "name": "RoHS",
            "description": {"en": "", "zh": ""},
            "placement": "marks",
            "sort_order": 30,
            "icon": rohs,
            "document": "",
        }
    )
    store.save_certification(
        {
            "id": "separate-collection",
            "name": "Separate collection",
            "description": {
                "en": "Separate collection mark. Do not dispose of batteries with household waste.",
                "zh": "废电池单独收集标志。请勿将电池投入生活垃圾。",
            },
            "placement": "waste_icon",
            "sort_order": 40,
            "icon": bin_icon,
            "document": "",
        }
    )
    selected = ["ce", "cb", "rohs", "separate-collection"]
    store.save_product(
        {
            "slug": "example-aaa600",
            "published": True,
            "is_example": True,
            "category": {"en": "Portable battery", "zh": "便携式电池"},
            "model": "EXAMPLE-AAA-600",
            "iec_designation": "3HRH10/43",
            "place_of_origin": dict(_ADDRESS),
            "rated_capacity": "600 mAh / 3.6 V / 2.16 Wh",
            "weight": "0.038 kg",
            "electrochemical_system": {
                "en": "Cobalt, light rare earth elements, manganese, battery-grade nickel, aluminum",
                "zh": "钴、轻稀土元素、锰、电池级镍、铝",
            },
            "hazardous_substances": dict(_HAZARD),
            "extinguishing_agents": dict(_FIRE),
            "key_raw_materials": {"en": "Ni, Fe, Co, and other elements", "zh": "Ni、Fe、Co 等元素"},
            "image": "",
            "doc_pdf": doc,
            "certification_ids": list(selected),
        }
    )
    store.save_product(
        {
            "slug": "example-18650",
            "published": True,
            "is_example": True,
            "category": {"en": "Portable battery", "zh": "便携式电池"},
            "model": "EXAMPLE-INR18650-3500",
            "iec_designation": "INR19/65",
            "place_of_origin": dict(_ADDRESS),
            "rated_capacity": "3500 mAh / 3.6 V / 12.60 Wh",
            "weight": "0.048 kg",
            "electrochemical_system": {
                "en": "Lithium nickel manganese cobalt oxide (NMC)",
                "zh": "锂镍锰钴氧化物（NMC）",
            },
            "hazardous_substances": dict(_HAZARD),
            "extinguishing_agents": dict(_FIRE),
            "key_raw_materials": {
                "en": "Li, Ni, Mn, Co, graphite, and other elements",
                "zh": "Li、Ni、Mn、Co、石墨及其他元素",
            },
            "image": "",
            "doc_pdf": doc,
            "certification_ids": list(selected),
        }
    )


def _asset(store: Store, name: str) -> str:
    data = (ASSETS / name).read_bytes()
    if name.lower().endswith(".pdf"):
        if not is_pdf(data):
            raise RuntimeError(f"seed PDF is not a PDF: {name}")
        content_type = "application/pdf"
    else:
        content_type = sniff_image(data)
        if content_type is None:
            raise RuntimeError(f"seed image was rejected: {name}")
    return store.save_upload(data, content_type)
