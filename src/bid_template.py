"""
Bid template structure — defines the required sections, variable fields,
and validation rules for auction company bid documents.
"""

from dataclasses import dataclass, field
from typing import Optional

# Standard sections in a Chinese auction company bid document
REQUIRED_SECTIONS = [
    "投标函",
    "法定代表人身份证明",
    "授权委托书",
    "投标人基本情况表",
    "同类项目业绩",
    "项目服务方案",
    "拟投入人员配置",
    "报价一览表",
]


@dataclass
class TemplateField:
    """A variable field within a bid template section."""

    key: str
    label: str  # Chinese display name
    field_type: str  # "text", "number", "date", "money", "certificate", "phone", "email"
    section: str  # Which section this field belongs to
    required: bool = True
    validation_pattern: Optional[str] = None  # Regex for validation
    description: str = ""


# All template fields that must be filled and validated
TEMPLATE_FIELDS: list[TemplateField] = [
    # 投标函
    TemplateField("company_name", "公司全称", "text", "投标函", True, None, "必须与营业执照一致"),
    TemplateField("legal_person", "法定代表人姓名", "text", "投标函", True, None, ""),
    TemplateField("project_name", "项目名称", "text", "投标函", True, None, "必须与招标文件完全一致"),
    TemplateField("bid_date", "投标日期", "date", "投标函", True, r"\d{4}年\d{1,2}月\d{1,2}日", ""),

    # 法定代表人
    TemplateField("company_address", "公司地址", "text", "法定代表人身份证明", True, None, "必须与营业执照一致"),
    TemplateField("legal_person_id", "法人身份证号", "certificate", "法定代表人身份证明", True,
                   r"\d{6}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]", ""),
    TemplateField("legal_person_phone", "法人联系电话", "phone", "法定代表人身份证明", True,
                   r"1[3-9]\d{9}", ""),

    # 授权委托书
    TemplateField("agent_name", "授权代表姓名", "text", "授权委托书", False, None, "如无法人授权则不需要"),
    TemplateField("agent_id", "授权代表身份证号", "certificate", "授权委托书", False,
                   r"\d{6}(19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]", ""),

    # 基本情况表
    TemplateField("credit_code", "统一社会信用代码", "certificate", "投标人基本情况表", True,
                   r"91\d{16}[\dA-Z]", "18位统一社会信用代码"),
    TemplateField("registered_capital", "注册资本", "money", "投标人基本情况表", True, None, ""),
    TemplateField("establish_date", "成立日期", "date", "投标人基本情况表", True, None, ""),
    TemplateField("auction_license_no", "拍卖经营批准证书编号", "certificate", "投标人基本情况表", True,
                   r"\d{6,}", "由商务厅颁发的证书编号"),
    TemplateField("business_scope", "经营范围", "text", "投标人基本情况表", True, None, "必须包含'拍卖经营'"),
    TemplateField("employee_count", "从业人员总数", "number", "投标人基本情况表", False, None, ""),
    TemplateField("auctioneer_count", "注册拍卖师人数", "number", "投标人基本情况表", True, None, "至少1名"),

    # 报价
    TemplateField("commission_rate", "拍卖佣金比例", "money", "报价一览表", True, None, "如：成交价的3%"),
    TemplateField("commission_rate_cn", "佣金比例（大写）", "text", "报价一览表", True, None, "必须与数字一致"),
]


def get_fields_by_section() -> dict[str, list[TemplateField]]:
    """Group template fields by section."""
    result: dict[str, list[TemplateField]] = {}
    for f in TEMPLATE_FIELDS:
        result.setdefault(f.section, []).append(f)
    return result


def get_required_sections() -> list[str]:
    return REQUIRED_SECTIONS


def build_template_prompt(company_info: dict) -> str:
    """Build the template structure as a prompt for the AI."""
    sections = get_fields_by_section()
    parts = ["## 标书模板结构\n"]

    for section_name in REQUIRED_SECTIONS:
        fields = sections.get(section_name, [])
        parts.append(f"### {section_name}")
        parts.append("必须包含以下内容：")
        for f in fields:
            filled = company_info.get(f.key, f"【待填写：{f.label}】")
            parts.append(f"- {f.label}：{filled}")
            if f.description:
                parts.append(f"  （{f.description}）")
        parts.append("")

    return "\n".join(parts)
