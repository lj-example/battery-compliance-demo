"""Write the company and its two published models when DATA_DIR has no records yet."""

from __future__ import annotations

from pathlib import Path

from app.store import Store
from app.uploads import is_pdf, sniff_image

ASSETS = Path(__file__).resolve().parent / "seed_assets"

_ADDRESS = {
    "en": (
        "Room 5B1803, Huabanli, No.200, Huaqing Avenue, Qinghu Community, "
        "Longhua Street, Longhua District, Shenzhen, Guangdong, China"
    ),
    "zh": "广东省深圳市龙华区龙华街道清湖社区华清大道200号花半里5B栋1803",
}


def seed_store(store: Store) -> None:
    store.ensure()
    logo = _optional_asset(store, "sh-logo.png")
    bin_icon = _asset(store, "getrennteSammlung.jpg")
    cb = _asset(store, "cb.jpg")

    store.save_company(
        {
            "name": {
                "en": "Shenzhen SH Energy Technology Co., Ltd.",
                "zh": "深圳市山河能源科技有限公司",
            },
            "brand_name": "山河 / SH",
            "address": dict(_ADDRESS),
            "website": "http://www.shneny.cn",
            "email": "573519581@qq.com",
            "footer_logo_alt": {"en": "SH", "zh": "山河"},
            "logo": logo,
            "brand_logo": "",
            "footer_logo": logo,
            "collection_pdf": "",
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
            "sort_order": 10,
            "icon": bin_icon,
            "document": "",
        }
    )
    store.save_certification(
        {
            "id": "cb",
            "name": "CB / IEC 62133-2",
            "description": {
                "en": "CB certification mark for IEC 62133-2.",
                "zh": "IEC 62133-2 的 CB 认证标志。",
            },
            "placement": "marks",
            "sort_order": 20,
            "icon": cb,
            "document": "",
        }
    )
    store.save_product(_product_i9())
    store.save_product(_product_brp())


def _product_i9() -> dict:
    return {
        "slug": "i9",
        "published": True,
        "is_example": False,
        "name": {"en": "Lithium-ion battery pack", "zh": "锂离子电池组"},
        "brand": {"en": "山河", "zh": "山河"},
        "category": _blank(),
        "category_suggested": False,
        "model": "i9",
        "iec_designation": "",
        "place_of_origin": _blank(),
        "nominal_voltage": "",
        "rated_capacity": "",
        "rated_energy": "",
        "weight": "",
        "dimensions": "",
        "appearance": _blank(),
        "electrochemical_system": _blank(),
        "hazardous_substances": _blank(),
        "extinguishing_agents": _blank(),
        "key_raw_materials": _blank(),
        "test_reports": [],
        "image": "",
        "doc_pdf": "",
        "certification_ids": ["separate-collection"],
    }


def _product_brp() -> dict:
    return {
        "slug": "brp-37-7000",
        "published": True,
        "is_example": False,
        "name": {"en": "Li-ion battery", "zh": "锂离子电池"},
        "brand": {"en": "SH", "zh": "SH"},
        "category": {"en": "Portable battery", "zh": "便携式电池"},
        "category_suggested": True,
        "model": "BRP-37-7000",
        "iec_designation": "",
        "place_of_origin": _blank(),
        "nominal_voltage": "3.7 V",
        "rated_capacity": "7000 mAh",
        "rated_energy": "25.9 Wh",
        "weight": "109.5 g",
        "dimensions": "74.5 × 39.0 × 19.75 mm (L×W×T)",
        "appearance": {"en": "Black prismatic", "zh": "黑色棱柱形"},
        "electrochemical_system": _blank(),
        "hazardous_substances": _blank(),
        "extinguishing_agents": _blank(),
        "key_raw_materials": _blank(),
        "test_reports": [
            "IEC 62133-2:2017 CB certificate JPTUV-113635 (2020-08-04)",
            "UN38.3 test summary NCT20034228B1-4",
            "MSDS NCT20034228M1-1 (2020-08-28)",
        ],
        "image": "",
        "doc_pdf": "",
        "certification_ids": ["separate-collection", "cb"],
    }


def _blank() -> dict:
    return {"en": "", "zh": ""}


def _optional_asset(store: Store, name: str) -> str:
    path = ASSETS / name
    if not path.is_file():
        return ""
    if sniff_image(path.read_bytes()) is None:
        return ""
    return _asset(store, name)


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
