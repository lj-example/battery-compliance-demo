"""Write the company, certification library, and two published models when DATA_DIR is empty."""

from __future__ import annotations

from pathlib import Path

from app.copy import CATEGORIES
from app.fields import blank_show_fields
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
_BLANK = {"en": "", "zh": ""}
_PARTY = {"name": dict(_BLANK), "address": dict(_BLANK), "email": ""}


def seed_store(store: Store) -> None:
    store.ensure()
    logo = _optional_asset(store, "sh-logo-cropped.png")
    bin_icon = _asset(store, "getrennteSammlung.jpg")
    cb_icon = _asset(store, "cb.jpg")
    ce_icon = _asset(store, "ce-mark.svg")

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
            "eu_representative": dict(_PARTY),
            "importer": {
                "name": dict(_BLANK),
                "address": dict(_BLANK),
                "email": "",
            },
            "due_diligence_status": "pending",
            "due_diligence_pdf": "",
        }
    )
    for cert in _certifications(bin_icon, cb_icon, ce_icon):
        store.save_certification(cert)
    store.save_product(_product_i9())
    store.save_product(_product_brp())
    store.save_product(_product_lc())
    picture = _asset(store, "demo-cell.svg")
    document = _asset(store, "demo-doc.pdf")
    store.save_product(_product_demo(picture, document))


def _certifications(bin_icon: str, cb_icon: str, ce_icon: str) -> list[dict]:
    return [
        _cert(
            "separate-collection",
            "Separate collection (Annex VI Part B)",
            {
                "en": "Crossed-out wheeled bin. Do not dispose of batteries with household waste.",
                "zh": "打叉带轮垃圾桶。请勿将电池投入生活垃圾。",
            },
            placement="waste_icon",
            sort_order=10,
            icon=bin_icon,
            status="required",
            scope={
                "en": "All batteries. Required on the battery since 18 August 2025.",
                "zh": "所有电池。自2025年8月18日起必须标在电池上。",
            },
        ),
        _cert(
            "ce",
            "CE marking",
            {
                "en": "Shown only as pending. No EU declaration of conformity is on file, so this is not a granted CE approval.",
                "zh": "仅作为待提供显示。尚未归档欧盟符合性声明，因此这不是已经授予的 CE 认证。",
            },
            sort_order=20,
            icon=ce_icon,
            status="pending",
            scope={
                "en": "Per model, once a declaration of conformity exists.",
                "zh": "有符合性声明之后，按型号适用。",
            },
        ),
        _cert(
            "cb-iec62133",
            "CB / IEC 62133-2:2017",
            {
                "en": (
                    "CB certificate JPTUV-113635 (2020-08-04) and test report NN20RN1E 001 (2020-08-31). "
                    "Applies to BRP-37-7000 only (3.7 V, 7000 mAh, 25.9 Wh). "
                    "Not a substitute for a Regulation (EU) 2023/1542 declaration of conformity."
                ),
                "zh": (
                    "CB 证书 JPTUV-113635（2020-08-04）和检测报告 NN20RN1E 001（2020-08-31）。"
                    "仅适用于 BRP-37-7000（3.7 V、7000 mAh、25.9 Wh）。"
                    "不能代替 (EU) 2023/1542 的符合性声明。"
                ),
            },
            sort_order=30,
            icon=cb_icon,
            status="historical",
            number="JPTUV-113635",
            issued_on="2020-08-04",
            scope={"en": "BRP-37-7000 only", "zh": "仅 BRP-37-7000"},
        ),
        _cert(
            "un38-3",
            "UN 38.3 test summary",
            {
                "en": "Transport test summary for the 2020 NCT pack. Not an EU declaration of conformity.",
                "zh": "2020 年 NCT 包装的运输测试摘要。不是欧盟符合性声明。",
            },
            sort_order=40,
            status="historical",
            number="NCT20034228B1-4",
            issued_on="2020",
            scope={"en": "BRP-37-7000 (109.5 g)", "zh": "BRP-37-7000（109.5 g）"},
        ),
        _cert(
            "msds",
            "MSDS",
            {
                "en": "2020 safety data sheet. Only the published first page is on record. It is not a full substance or critical-raw-material inventory.",
                "zh": "2020 年安全数据表。在档的只有已公开的第 1 页，不能当作完整的物质或关键原材料清单。",
            },
            sort_order=50,
            status="historical",
            number="NCT20034228M1-1",
            issued_on="2020-08-28",
            scope={"en": "BRP-37-7000", "zh": "BRP-37-7000"},
        ),
        _cert(
            "drop-1m2",
            "1.2 m drop test",
            {
                "en": "Report cover only. The conclusion page was not published.",
                "zh": "仅有报告封面。结论页未公开。",
            },
            sort_order=60,
            status="incomplete",
            number="NCT20034228B1-2",
            issued_on="2020-08-28",
            scope={"en": "BRP-37-7000", "zh": "BRP-37-7000"},
        ),
        _cert(
            "kc",
            "KC 62133-2",
            {
                "en": "The applicant is the Korean importer. Shanhe is named as the manufacturer. This is not a general Shanhe KC licence.",
                "zh": "申请人是韩国进口商。山河被列为制造商。这不是山河的一般 KC 许可。",
            },
            sort_order=70,
            status="historical",
            number="CKC-2020-006658",
            issued_on="2020-09-25",
            scope={"en": "BRP-37-7000, for that Korean importer", "zh": "BRP-37-7000，针对该韩国进口商"},
        ),
        _cert(
            "air-transport",
            "Air transport identification",
            {
                "en": "Expired on 2020-12-31. Scope was BRP-37-7000 packed with PDA SD35. This is not a current air-transport approval.",
                "zh": "2020-12-31 已过期。范围是与 PDA SD35 一起包装的 BRP-37-7000。不是现行的空运批准。",
            },
            sort_order=80,
            status="expired",
            number="PEKGZ202009034608GA060001",
            issued_on="2020-09-03",
            valid_until="2020-12-31",
            scope={"en": "BRP-37-7000 packed with PDA SD35", "zh": "与 PDA SD35 一起包装的 BRP-37-7000"},
        ),
        _cert(
            "rohs",
            "RoHS (Directive 2011/65/EU)",
            {
                "en": "Pending evidence. A website claim is not a test report. This is not an Article 13 QR requirement.",
                "zh": "证据待提供。网站上的表述不是检测报告。这不是第13条二维码信息的要求。",
            },
            sort_order=90,
            status="pending",
            scope={"en": "No Shanhe RoHS report on file", "zh": "没有在档的山河 RoHS 报告"},
        ),
        _cert(
            "reach",
            "REACH",
            {
                "en": "Pending evidence. A website claim is not a dossier.",
                "zh": "证据待提供。网站上的表述不是卷宗。",
            },
            sort_order=100,
            status="pending",
            scope={"en": "No REACH dossier on file", "zh": "没有在档的 REACH 卷宗"},
        ),
        _cert(
            "iso9001",
            "ISO 9001:2015 / GB/T 19001-2016",
            {
                "en": "Organisation certificate. Expired. Not a product approval.",
                "zh": "组织证书。已过期。不是产品认证。",
            },
            sort_order=110,
            status="expired",
            level="company",
            number="19821QC0556R0S",
            issued_on="2021-03-22",
            valid_until="2024-03-21",
            scope={"en": "Sales of lithium-ion batteries", "zh": "锂离子电池销售"},
        ),
        _cert(
            "iso14001",
            "ISO 14001:2015",
            {
                "en": "Organisation certificate. Expired. Not a product approval.",
                "zh": "组织证书。已过期。不是产品认证。",
            },
            sort_order=120,
            status="expired",
            level="company",
            number="U006619E0141R2M",
            issued_on="2019-07-24",
            valid_until="2022-07-16",
            scope={"en": "Design and manufacture of lithium-ion batteries", "zh": "锂离子电池的设计与制造"},
        ),
        _cert(
            "pse",
            "PSE (METI) certificate of conformity",
            {
                "en": "2015 sample certificate for model PL2662141P, trade name SH, report MTI151008001RS. Not i9 and not BRP-37-7000.",
                "zh": "2015 年样品证书，型号 PL2662141P，商标 SH，报告 MTI151008001RS。不是 i9，也不是 BRP-37-7000。",
            },
            sort_order=130,
            status="historical",
            number="MTI151008001CS",
            issued_on="2015-10-27",
            scope={"en": "PL2662141P only", "zh": "仅 PL2662141P"},
        ),
        _cert(
            "demo-cb",
            "CB scheme (demo)",
            {
                "en": "Fictional demonstration record for SH-DEMO-01. Not a real certificate.",
                "zh": "SH-DEMO-01 的虚构演示记录，不是真实证书。",
            },
            sort_order=200,
            status="historical",
            show_on_public=True,
            number="DEMO-CB-0001",
            issued_on="2024-06-01",
            valid_until="2027-06-01",
            scope={"en": "SH-DEMO-01 only", "zh": "仅 SH-DEMO-01"},
        ),
        _cert(
            "demo-un38",
            "UN 38.3 test summary (demo)",
            {
                "en": "Fictional demonstration summary. Not a real test report.",
                "zh": "虚构的演示摘要，不是真实测试报告。",
            },
            sort_order=210,
            status="historical",
            show_on_public=True,
            number="DEMO-UN-0001",
            issued_on="2024-06-02",
            scope={"en": "SH-DEMO-01 only", "zh": "仅 SH-DEMO-01"},
        ),
        _cert(
            "demo-doc-mark",
            "EU declaration of conformity (demo)",
            {
                "en": "Points at the demonstration PDF on this page. Not a granted approval.",
                "zh": "指向本页的演示 PDF，不是已经授予的批准。",
            },
            sort_order=220,
            status="historical",
            show_on_public=True,
            number="DEMO-DOC-0001",
            issued_on="2024-06-03",
            scope={"en": "SH-DEMO-01 only", "zh": "仅 SH-DEMO-01"},
        ),
    ]


def _cert(
    cert_id: str,
    name: str,
    description: dict,
    *,
    placement: str = "marks",
    sort_order: int = 0,
    icon: str = "",
    status: str = "pending",
    level: str = "model",
    show_on_public: bool = False,
    number: str = "",
    issued_on: str = "",
    valid_until: str = "",
    scope: dict | None = None,
) -> dict:
    return {
        "id": cert_id,
        "name": name,
        "description": description,
        "placement": placement,
        "sort_order": sort_order,
        "icon": icon,
        "document": "",
        "number": number,
        "issued_on": issued_on,
        "valid_until": valid_until,
        "scope": scope or dict(_BLANK),
        "status": status,
        "level": level,
        "show_on_public": show_on_public,
    }


def _shown(*keys: str) -> dict:
    flags = blank_show_fields()
    for key in keys:
        flags[key] = True
    return flags


def _product_lc() -> dict:
    """Values copied from the LC-P5309 pack specification, revision A.0, 2026-10-26, Table 1 and sections 1, 5 and 8."""
    return _product(
        slug="lc-p5309",
        name={"en": "Lithium-ion battery pack", "zh": "锂离子电池组"},
        brand={"en": "SH", "zh": "山河"},
        model="LC-P5309",
        category_code="",
        category_suggested=False,
        typical_capacity="5000 mAh",
        minimum_capacity="4950 mAh",
        rated_capacity="5000 mAh typical; 4950 mAh minimum",
        rated_energy="19.35 Wh",
        nominal_voltage="3.87 V",
        charge_voltage="4.45 V",
        cutoff_voltage="2.5 V",
        internal_resistance="≤120 mΩ",
        max_charge_current="0.5C",
        max_discharge_current="0.5C",
        shipment_voltage="3.9 V or above",
        cycle_life="400 cycles at 25 °C; discharge capacity ≥80% of nominal capacity",
        charge_temperature={
            "en": "0–15 °C and 15–45 °C, ≤0.5C constant-current charge",
            "zh": "0～15℃ 与 15～45℃，≤0.5C 恒流充电",
        },
        discharge_temperature={
            "en": "-20–10 °C ≤0.2C; 10–45 °C ≤0.5C; 45–60 °C ≤0.2C",
            "zh": "-20～10℃ ≤0.2C；10～45℃ ≤0.5C；45～60℃ ≤0.2C",
        },
        storage_conditions={
            "en": "Less than 1 year: -10 to +25 °C; less than 6 months: -10 to +30 °C; less than 1 month: -10 to +40 °C; humidity 65±20% RH",
            "zh": "少于 1 年：-10～+25℃；少于 6 个月：-10～+30℃；少于 1 个月：-10～+40℃；湿度 65±20% RH",
        },
        safety_notes={
            "en": "Do not put the battery in fire or heat, reverse the terminals, short-circuit it, shock it, disassemble it, or immerse it. Do not mix it with other types or models. Keep it away from children.",
            "zh": "不要把电池丢入火中或热源，不要反接正负极，不要短路、冲击、解剖或浸水。不要与其他型号混用。远离儿童。",
        },
        intended_use={
            "en": "The specification applies to this lithium-ion battery pack manufactured by Shenzhen SH Energy Technology Co., Ltd.",
            "zh": "本说明书适用于深圳市山河能源科技有限公司制造的该锂离子电池组。",
        },
        reference_standard={
            "en": "GB 31241-2022 Lithium ion cells and batteries used in portable electronic equipment — Safety requirements",
            "zh": "GB 31241-2022《便携式电子产品用锂离子电池和电池组安全要求》",
        },
        unit_code="DEMO-LOT-LC",
        made_on="2024-01",
        demo_fields=["unit_code", "made_on"],
        certification_ids=["separate-collection", "ce", "rohs", "reach"],
        reveal_cert_ids=["ce", "rohs", "reach"],
        show_fields=_shown(
            "nominal_voltage",
            "charge_voltage",
            "cutoff_voltage",
            "max_charge_current",
            "max_discharge_current",
            "internal_resistance",
            "cycle_life",
            "shipment_voltage",
            "charge_temperature",
            "discharge_temperature",
            "storage_conditions",
            "safety_notes",
            "intended_use",
            "reference_standard",
        ),
    )


def _product_i9() -> dict:
    return _product(
        slug="i9",
        name={"en": "Lithium-ion battery pack", "zh": "锂离子电池组"},
        brand={"en": "山河", "zh": "山河"},
        model="i9",
        category_code="",
        category_suggested=False,
        unit_code="DEMO-LOT-I9",
        made_on="2024-01",
        demo_fields=["unit_code", "made_on"],
        certification_ids=["separate-collection", "ce", "rohs", "reach"],
    )


def _product_brp() -> dict:
    return _product(
        slug="brp-37-7000",
        name={"en": "Li-ion battery", "zh": "锂离子电池"},
        brand={"en": "SH", "zh": "SH"},
        model="BRP-37-7000",
        category_code="portable",
        category_suggested=True,
        nominal_voltage="3.7 V",
        rated_capacity="7000 mAh",
        rated_energy="25.9 Wh",
        weight="109.5 g",
        dimensions="74.5 × 39.0 × 19.75 mm (L×W×T)",
        appearance={"en": "Black prismatic", "zh": "黑色棱柱形"},
        certification_ids=[
            "separate-collection",
            "ce",
            "cb-iec62133",
            "un38-3",
            "msds",
            "drop-1m2",
            "kc",
            "air-transport",
            "rohs",
            "reach",
        ],
        reveal_cert_ids=["ce", "rohs", "reach", "cb-iec62133", "un38-3", "msds", "drop-1m2", "kc"],
        show_fields=_shown("nominal_voltage", "dimensions", "appearance"),
        unit_code="DEMO-LOT-BRP",
        made_on="2024-01",
        demo_fields=["unit_code", "made_on"],
    )


def _product_demo(image: str, doc_pdf: str) -> dict:
    return _product(
        slug="demo",
        is_demo=True,
        model="SH-DEMO-01",
        category_code="portable",
        name={"en": "Demonstration portable battery", "zh": "演示用便携式电池"},
        brand={"en": "SH", "zh": "山河"},
        place_of_origin={"en": "Shenzhen, China", "zh": "中国深圳"},
        unit_code="DEMO-LOT-2024-06",
        made_on="2024-06",
        demo_fields=["unit_code", "made_on"],
        plant_name={"en": "Example plant, Shenzhen", "zh": "深圳示例工厂"},
        weight="48 g",
        rated_capacity="2000 mAh",
        typical_capacity="2000 mAh",
        minimum_capacity="1950 mAh",
        rated_energy="7.4 Wh",
        electrochemical_system={"en": "Lithium cobalt oxide / graphite (demo)", "zh": "钴酸锂 / 石墨（演示）"},
        hazardous_substances={
            "en": "Electrolyte is flammable. Keep away from heat and flame. Demonstration text only.",
            "zh": "电解液可燃。远离热源和明火。仅为演示文字。",
        },
        extinguishing_agents={"en": "Dry powder or carbon dioxide", "zh": "干粉或二氧化碳"},
        key_raw_materials={
            "en": "Cobalt 12%, lithium 3%, copper 8%, aluminium 6%. Demonstration shares.",
            "zh": "钴 12%，锂 3%，铜 8%，铝 6%。演示占比。",
        },
        heavy_metals="below_threshold",
        mercury_status={"en": "Below threshold", "zh": "低于阈值"},
        cadmium_status={"en": "Below threshold", "zh": "低于阈值"},
        lead_status={"en": "Below threshold", "zh": "低于阈值"},
        nominal_voltage="3.7 V",
        charge_voltage="4.2 V",
        cutoff_voltage="3.0 V",
        max_charge_current="1.0 A",
        max_discharge_current="2.0 A",
        internal_resistance="80 mΩ",
        cycle_life="500 cycles to 80% at 25 °C",
        dimensions="50 × 34 × 10 mm (L×W×T)",
        cell_configuration="1S1P",
        iec_designation="ICP043450",
        shipment_voltage="3.7 V",
        charge_temperature={"en": "0 to 45 °C", "zh": "0～45℃"},
        discharge_temperature={"en": "-20 to 60 °C", "zh": "-20～60℃"},
        storage_conditions={"en": "-20 to 25 °C, less than 12 months", "zh": "-20～25℃，少于 12 个月"},
        appearance={"en": "Silver prismatic cell, demonstration drawing", "zh": "银色棱柱电芯，演示插图"},
        safety_notes={
            "en": "Do not short-circuit, disassemble, or place in fire. Demonstration wording.",
            "zh": "不要短路、拆解或投入火中。演示用语。",
        },
        intended_use={"en": "Shows every field on the public page. Not a product for sale.", "zh": "用来展示公开页的全部字段，不是在售产品。"},
        reference_standard={"en": "Demonstration reference, not a granted approval", "zh": "演示用参考，不是已经授予的批准"},
        image=image,
        doc_pdf=doc_pdf,
        doc_number="DEMO-DOC-0001",
        doc_issued_on="2024-06-03",
        doc_signatory="Example signatory",
        doc_languages="EN, ZH",
        certification_ids=[
            "separate-collection",
            "demo-cb",
            "demo-un38",
            "demo-doc-mark",
        ],
        product_importer={
            "name": {"en": "Example Importer GmbH", "zh": "Example Importer GmbH"},
            "address": {"en": "Example Street 1, 10115 Berlin, Germany", "zh": "Example Street 1, 10115 Berlin, Germany"},
            "email": "importer@example.test",
        },
        product_representative={
            "name": {"en": "Example Authorised Representative GmbH", "zh": "Example Authorised Representative GmbH"},
            "address": {"en": "Example Allee 2, 10115 Berlin, Germany", "zh": "Example Allee 2, 10115 Berlin, Germany"},
            "email": "rep@example.test",
        },
        show_fields=_shown(
            "nominal_voltage",
            "charge_voltage",
            "cutoff_voltage",
            "max_charge_current",
            "max_discharge_current",
            "internal_resistance",
            "cycle_life",
            "dimensions",
            "cell_configuration",
            "iec_designation",
            "shipment_voltage",
            "charge_temperature",
            "discharge_temperature",
            "storage_conditions",
            "appearance",
            "safety_notes",
            "intended_use",
            "reference_standard",
            "image",
        ),
    )


def _product(**overrides) -> dict:
    code = overrides.get("category_code") or ""
    data = {
        "slug": "",
        "published": True,
        "is_example": False,
        "name": dict(_BLANK),
        "brand": dict(_BLANK),
        "category_code": "",
        "category": dict(CATEGORIES[code]) if code in CATEGORIES else dict(_BLANK),
        "category_suggested": False,
        "model": "",
        "iec_designation": "",
        "place_of_origin": dict(_BLANK),
        "nominal_voltage": "",
        "rated_capacity": "",
        "rated_energy": "",
        "weight": "",
        "dimensions": "",
        "appearance": dict(_BLANK),
        "electrochemical_system": dict(_BLANK),
        "hazardous_substances": dict(_BLANK),
        "extinguishing_agents": dict(_BLANK),
        "key_raw_materials": dict(_BLANK),
        "heavy_metals": "pending",
        "test_reports": [],
        "unit_code": "",
        "made_on": "",
        "doc_number": "",
        "doc_issued_on": "",
        "doc_signatory": "",
        "doc_languages": "",
        "image": "",
        "doc_pdf": "",
        "certification_ids": [],
        "show_fields": blank_show_fields(),
    }
    data.update(overrides)
    if data["category_code"] in CATEGORIES:
        data["category"] = dict(CATEGORIES[data["category_code"]])
    return data


def _optional_asset(store: Store, name: str) -> str:
    path = ASSETS / name
    if not path.is_file() or sniff_image(path.read_bytes()) is None:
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
