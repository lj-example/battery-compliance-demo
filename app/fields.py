"""Which product fields the public page may show, and which are legally required."""

from __future__ import annotations

# Shown on the public page whenever a value is stored. No per-field hide switch.
REGULATORY_MONO = (
    "weight",
    "rated_capacity",
    "typical_capacity",
    "minimum_capacity",
    "rated_energy",
)
REGULATORY_BI = (
    "name",
    "brand",
    "place_of_origin",
    "electrochemical_system",
    "hazardous_substances",
    "extinguishing_agents",
    "key_raw_materials",
)

# Not required by Annex VI Part A. Hidden on the public page unless the switch is on.
OPTIONAL_MONO = (
    ("nominal_voltage", "标称电压", "Nominal voltage"),
    ("charge_voltage", "充电限制电压", "Limited charge voltage"),
    ("cutoff_voltage", "放电截止电压", "Discharge cut-off voltage"),
    ("max_charge_current", "最大充电电流", "Maximum charge current"),
    ("max_discharge_current", "最大放电电流", "Maximum discharge current"),
    ("internal_resistance", "内阻", "Internal resistance"),
    ("cycle_life", "循环寿命", "Cycle life"),
    ("dimensions", "尺寸", "Dimensions"),
    ("cell_configuration", "电芯组合", "Cell configuration"),
    ("iec_designation", "IEC 标识", "IEC designation"),
    ("shipment_voltage", "出货电压", "Shipment voltage"),
)
OPTIONAL_BI = (
    ("charge_temperature", "充电工作温度", "Charging temperature"),
    ("discharge_temperature", "放电工作温度", "Discharge temperature"),
    ("storage_conditions", "储存条件", "Storage conditions"),
    ("appearance", "外观", "Appearance"),
    ("safety_notes", "安全警告", "Safety warnings"),
    ("intended_use", "预期用途", "Intended use"),
    ("reference_standard", "依据标准", "Reference standard"),
)

OPTIONAL_KEYS = tuple(item[0] for item in OPTIONAL_MONO + OPTIONAL_BI) + ("image",)


def blank_show_fields() -> dict:
    return {key: False for key in OPTIONAL_KEYS}


def normalize_show_fields(value) -> dict:
    raw = value if isinstance(value, dict) else {}
    shown = blank_show_fields()
    for key in OPTIONAL_KEYS:
        shown[key] = bool(raw.get(key, False))
    return shown


def _filled_bi(pair) -> bool:
    return bool((pair or {}).get("en") or (pair or {}).get("zh"))


def missing_required(product: dict, company: dict | None) -> list[str]:
    """Labels for regulatory items that are still empty. Admin only."""
    gaps = []
    if not product.get("category_code") and not _filled_bi(product.get("category")):
        gaps.append("类别")
    if not _filled_bi(product.get("name")):
        gaps.append("名称")
    if not product.get("model"):
        gaps.append("型号")
    if not _filled_bi(product.get("brand")):
        gaps.append("品牌")
    if not _filled_bi(product.get("place_of_origin")):
        gaps.append("生产厂")
    if not product.get("weight"):
        gaps.append("重量")
    if not (product.get("rated_capacity") or product.get("typical_capacity") or product.get("minimum_capacity")):
        gaps.append("容量")
    if not product.get("rated_energy"):
        gaps.append("额定能量")
    if not _filled_bi(product.get("electrochemical_system")):
        gaps.append("电化学体系")
    if not _filled_bi(product.get("hazardous_substances")):
        gaps.append("有害物质")
    if not _filled_bi(product.get("extinguishing_agents")):
        gaps.append("灭火剂")
    if not _filled_bi(product.get("key_raw_materials")):
        gaps.append("关键原材料")
    if not product.get("doc_pdf"):
        gaps.append("符合性声明")
    if company:
        if not _filled_bi(company.get("name")):
            gaps.append("制造商名称")
        if not _filled_bi(company.get("address")):
            gaps.append("制造商地址")
        representative = company.get("eu_representative") or {}
        importer = company.get("importer") or {}
        if not _filled_bi(representative.get("name")) and not _filled_bi(importer.get("name")):
            gaps.append("进口商或授权代表")
    return gaps
