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
        "body_en": (
            "Keep the battery in service for as long as it is safe to do so, and follow the care "
            "instructions supplied with it. Reuse, and preparation for reuse, avoid waste."
        ),
        "body_zh": "在仍然可以安全使用时继续使用电池，并遵守随附的保养说明。再使用和为再使用做准备可以减少废弃。",
    },
    {
        "id": "b",
        "title_en": "(b) Separate collection",
        "title_zh": "(b) 单独收集",
        "body_en": (
            "Do not put waste batteries in unsorted municipal waste. End-users must return them "
            "to a separate collection point so they can be treated. Returning them to a collection "
            "point is free of charge."
        ),
        "body_zh": "不要把废电池投入未分类的城市生活垃圾。终端用户必须把废电池交到单独收集点，以便进行处理。交到收集点不收费。",
    },
    {
        "id": "c",
        "title_en": "(c) Take-back and collection points",
        "title_zh": "(c) 回收与收集点",
        "body_en": (
            "Use the separate collection system of the Member State where the battery is sold. "
            "A producer take-back map for the European Union is not on file yet."
        ),
        "body_zh": "请使用电池销售所在成员国的单独收集系统。面向欧盟的生产者回收点地图尚未提供。",
    },
    {
        "id": "d",
        "title_en": "(d) Handling waste lithium batteries",
        "title_zh": "(d) 废锂电的处理",
        "body_en": (
            "Do not crush, puncture or open a waste lithium battery, and do not put it in a fire. "
            "Tape or otherwise insulate the terminals, and keep the battery away from metal objects, "
            "before you take it to a collection point."
        ),
        "body_zh": "不要挤压、刺穿或拆开废锂电池，也不要投入火中。送到收集点之前，请用胶带或其他方式绝缘极端子，并让电池远离金属物品。",
    },
    {
        "id": "e",
        "title_en": "(e) Meaning of the marks",
        "title_zh": "(e) 标志的含义",
        "body_en": (
            "The crossed-out wheeled bin means the battery is collected separately and must not go "
            "into household waste. It has been required on the battery since 18 August 2025. "
            "A cadmium (Cd) or lead (Pb) symbol under the bin is printed only when that metal is "
            "above the Article 13(5) threshold; it is not shown here while substance data is pending. "
            "A CE mark travels with an EU declaration of conformity. Until that declaration is on file, "
            "the mark on this page is pending and is not a granted approval. The QR code opens this "
            "Article 13(6)(b) information page. It is not a battery passport."
        ),
        "body_zh": (
            "打叉的带轮垃圾桶表示电池必须单独收集，不能投入生活垃圾。该标志自2025年8月18日起必须标在电池上。"
            "只有镉（Cd）或铅（Pb）超过第13条第5款的阈值时，才在垃圾桶下方标注该化学符号；物质数据待提供期间，本页不展示这些符号。"
            "CE 标志与欧盟符合性声明一起使用。声明尚未归档时，本页上的 CE 是待提供，不是已经授予的认证。"
            "二维码打开的是本第13条第6款(b)信息页，不是电池护照。"
        ),
    },
    {
        "id": "f",
        "title_en": "(f) Health and the environment",
        "title_zh": "(f) 健康与环境",
        "body_en": (
            "Substances in a battery can harm health and the environment if the battery is littered "
            "or discarded as unsorted waste. Separate collection allows those substances to be treated "
            "and recovered instead."
        ),
        "body_zh": "如果电池被随意丢弃或作为未分类垃圾扔掉，其中的物质可能危害健康和环境。单独收集才能对这些物质进行处理和回收。",
    },
)
