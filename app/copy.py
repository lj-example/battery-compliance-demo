"""Built-in regulatory sentences. They are page copy, not product data."""

CATEGORIES = {
    "portable": {"en": "Portable battery", "zh": "便携式电池"},
    "lmt": {"en": "LMT battery", "zh": "轻型运输工具电池"},
    "sli": {"en": "SLI battery", "zh": "启动、照明和点火电池"},
    "industrial": {"en": "Industrial battery", "zh": "工业电池"},
    "ev": {"en": "Electric vehicle (EV) battery", "zh": "电动汽车电池"},
}

HEAVY_METALS = ("pending", "below_threshold", "cd", "pb", "cd_and_pb")

CERT_STATUS = {
    "required": {"en": "Required mark", "zh": "法规要求的标志"},
    "pending": {"en": "Pending", "zh": "待提供"},
    "historical": {"en": "On file", "zh": "在档"},
    "expired": {"en": "Expired", "zh": "已过期"},
    "incomplete": {"en": "Cover only; conclusion not on file", "zh": "仅有封面，结论不在档"},
}

DUE_DILIGENCE_STATUS = ("pending", "not_applicable", "published")

PHYSICAL_LABEL_EN = (
    "The batch or serial number, and the month and year of manufacture, "
    "are printed on the physical label."
)
PHYSICAL_LABEL_ZH = "批次号或序列号，以及制造的年月，印在实物标签上。"

CRM_HELP_EN = (
    "Materials present above 0.1 % weight by weight, from the EU critical raw materials list "
    "(Regulation (EU) 2024/1252, Annex II)."
)
CRM_HELP_ZH = "列出质量分数超过 0.1% 的欧盟关键原材料（法规 (EU) 2024/1252 附件 II）。"

HEAVY_METAL_PENDING_EN = (
    "Pending substance data. Cadmium and lead symbols are not shown until tests show they "
    "are above the Article 13(5) labelling thresholds."
)
HEAVY_METAL_PENDING_ZH = (
    "物质数据待提供。在检测表明镉或铅超过第13条第5款的标注阈值之前，不展示镉、铅符号。"
)

HEAVY_METAL_BELOW_EN = (
    "Reported below the Article 13(5) labelling thresholds. The cadmium and lead symbols are not required."
)
HEAVY_METAL_BELOW_ZH = "已报告低于第13条第5款的标注阈值，因此不要求标注镉、铅符号。"

DUE_DILIGENCE_PENDING_EN = (
    "Pending. The Article 52(3) supply-chain due-diligence report applies from 18 August 2027 "
    "if the operator is in scope, unless Article 47 excludes it (net turnover below EUR 40 million, "
    "and not part of a group above that limit). This company has not confirmed that test."
)
DUE_DILIGENCE_PENDING_ZH = (
    "待提供。若经营者属于适用对象，第52条第3款的供应链尽职调查报告自2027年8月18日起适用，"
    "除非第47条因净营业额低于4000万欧元且不属于超过该限额的集团而排除。本公司尚未确认该营业额测试。"
)

DUE_DILIGENCE_EXCLUDED_EN = (
    "Not applicable. The operator states that Article 47 excludes it from the Article 52(3) duty."
)
DUE_DILIGENCE_EXCLUDED_ZH = "不适用。经营者说明其属于第47条排除的对象，因此不适用第52条第3款。"

ART11_EN = (
    "Article 11 removability and replaceability instructions apply to the appliance that contains "
    "a portable battery, from 18 February 2027. This page describes the battery itself."
)
ART11_ZH = (
    "第11条关于可拆卸和可更换的说明，自2027年2月18日起适用于装有便携式电池的器具。本页说明的是电池本身。"
)

WASTE_BLOCKS = (
    {
        "id": "a",
        "title_en": "(a) Preventing waste",
        "title_zh": "(a) 预防废弃",
        "body_en": "Use the battery while it remains safe. Reuse avoids waste.",
        "body_zh": "在仍可安全使用时继续使用。再使用可以减少废弃。",
    },
    {
        "id": "b",
        "title_en": "(b) Separate collection",
        "title_zh": "(b) 单独收集",
        "body_en": "Do not put waste batteries in unsorted municipal waste. Return them to a separate collection point free of charge.",
        "body_zh": "不要把废电池投入未分类的生活垃圾。请免费交到单独收集点。",
    },
    {
        "id": "c",
        "title_en": "(c) Take-back and collection points",
        "title_zh": "(c) 回收与收集点",
        "body_en": "Use the separate collection system of the Member State where the battery was sold.",
        "body_zh": "请使用电池销售所在成员国的单独收集系统。",
    },
    {
        "id": "d",
        "title_en": "(d) Handling waste lithium batteries",
        "title_zh": "(d) 废锂电的处理",
        "body_en": "Do not crush, open, or burn a waste lithium battery. Insulate the terminals before you hand it in.",
        "body_zh": "不要挤压、拆开或焚烧废锂电池。交回前请绝缘极端子。",
    },
    {
        "id": "e",
        "title_en": "(e) Meaning of the marks",
        "title_zh": "(e) 标志的含义",
        "body_en": "The crossed-out bin means separate collection, not household waste. A Cd or Pb mark is added under the bin only when that metal is above the Article 13(5) threshold.",
        "body_zh": "打叉垃圾桶表示单独收集，不能投入生活垃圾。只有镉或铅超过第13条第5款阈值时，才在标志下标注 Cd 或 Pb。",
    },
    {
        "id": "f",
        "title_en": "(f) Health and the environment",
        "title_zh": "(f) 健康与环境",
        "body_en": "Substances in a battery can harm health and the environment if it is thrown away as unsorted waste.",
        "body_zh": "若把电池当未分类垃圾扔掉，其中的物质可能危害健康和环境。",
    },
)
