"""
Bid document validator — checks generated bid content for common errors
and data consistency issues. Designed for Chinese auction company bids.
"""

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ValidationIssue:
    field: str
    severity: str  # "error", "warning", "info"
    message: str
    location: str = ""  # Where in the document the issue was found


# ── ID / Certificate validators ────────────────────────────────────────────

def validate_id_number(id_str: str) -> Optional[str]:
    """Validate 18-digit Chinese ID number format and checksum."""
    id_str = id_str.strip().upper()
    if not re.match(r"^\d{17}[\dX]$", id_str):
        return "身份证号格式不正确（应为18位，末位可为X）"

    # Checksum validation
    weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    check_chars = "10X98765432"
    total = sum(int(id_str[i]) * weights[i] for i in range(17))
    expected = check_chars[total % 11]
    if id_str[17] != expected:
        return f"身份证号校验位不正确（期望{expected}，实际{id_str[17]}）"
    return None


def validate_credit_code(code: str) -> Optional[str]:
    """Validate 18-digit Unified Social Credit Code."""
    code = code.strip().upper()
    if not re.match(r"^[0-9A-HJ-NPQRTUWXY]{2}\d{6}[0-9A-HJ-NPQRTUWXY]{10}$", code):
        return "统一社会信用代码格式不正确（应为18位）"
    return None


def validate_phone(phone: str) -> Optional[str]:
    """Validate Chinese mobile phone number."""
    digits = re.sub(r"[\s\-（）()]", "", phone.strip())
    if not re.match(r"^1[3-9]\d{9}$", digits):
        return "手机号码格式不正确"
    return None


def validate_landline(phone: str) -> Optional[str]:
    """Validate Chinese landline number."""
    digits = re.sub(r"[\s\-（）()]", "", phone.strip())
    if re.match(r"^(0\d{2,3}-?)?[1-9]\d{6,7}$", digits):
        return None
    if re.match(r"^1[3-9]\d{9}$", digits):
        return None  # It's a mobile, also acceptable
    # Allow partial matches for landline
    if len(digits) >= 10:
        return None
    return "固定电话格式可能不正确"


# ── Content validators ─────────────────────────────────────────────────────

def validate_company_name_consistency(content: str, expected_name: str) -> list[ValidationIssue]:
    """Check that the company name appears consistently throughout."""
    if not expected_name:
        return []
    issues = []
    # Find all occurrences that look like company names (ending with 有限公司/有限责任公司)
    pattern = r"([一-龥（）()]+(?:有限公司|有限责任公司|股份有限公司))"
    matches = re.findall(pattern, content)
    for match in matches:
        if match != expected_name and expected_name not in match:
            issues.append(ValidationIssue(
                field="公司名称",
                severity="error",
                message=f"发现不一致的公司名称：'{match}'，期望：'{expected_name}'",
            ))
    return issues


def validate_amount_uppercase(content: str) -> list[ValidationIssue]:
    """Check that monetary amounts have correct uppercase Chinese equivalents."""
    issues = []
    # Find patterns like "人民币XXX元" or "¥XXX" and check for uppercase
    amount_patterns = re.findall(r"(?:人民币|¥|￥)\s*([\d,]+\.?\d*)\s*[万元亿]*", content)
    cn_upper_pattern = re.findall(r"[零壹贰叁肆伍陆柒捌玖拾佰仟万亿圆整]+", content)

    if amount_patterns and not cn_upper_pattern:
        issues.append(ValidationIssue(
            field="金额大写",
            severity="warning",
            message="文档中有金额数字但未找到对应的大写金额，请补充",
        ))
    return issues


def validate_required_sections(content: str, required: list[str]) -> list[ValidationIssue]:
    """Check that all required sections are present."""
    issues = []
    for section in required:
        if section not in content:
            issues.append(ValidationIssue(
                field=section,
                severity="error",
                message=f"缺少必要章节：{section}",
            ))
    return issues


def validate_date_format(content: str) -> list[ValidationIssue]:
    """Check date formats are consistent and valid."""
    issues = []
    # Find dates in various formats
    dates = re.findall(r"(\d{4})[年\-\/\.](\d{1,2})[月\-\/\.](\d{1,2})日?", content)

    for year_str, month_str, day_str in dates:
        year, month, day = int(year_str), int(month_str), int(day_str)
        if month < 1 or month > 12:
            issues.append(ValidationIssue(
                field="日期",
                severity="error",
                message=f"无效月份：{year_str}年{month_str}月{day_str}日",
            ))
        if day < 1 or day > 31:
            issues.append(ValidationIssue(
                field="日期",
                severity="error",
                message=f"无效日期：{year_str}年{month_str}月{day_str}日",
            ))
        if year < 2000 or year > 2100:
            issues.append(ValidationIssue(
                field="日期",
                severity="warning",
                message=f"日期年份异常：{year_str}年",
            ))

    return issues


def validate_business_scope(content: str) -> list[ValidationIssue]:
    """Check that business scope mentions auction-related keywords."""
    issues = []
    auction_keywords = ["拍卖经营", "拍卖", "拍卖业务"]
    scope_match = re.search(r"经营范围[：:](.*?)(?:。|\n|$)", content)
    if scope_match:
        scope_text = scope_match.group(1)
        if not any(kw in scope_text for kw in auction_keywords):
            issues.append(ValidationIssue(
                field="经营范围",
                severity="error",
                message="经营范围中未包含'拍卖经营'相关描述",
            ))
    return issues


def validate_certificate_numbers(content: str, expected_license: str = "") -> list[ValidationIssue]:
    """Validate certificate numbers (auction license, etc.)."""
    issues = []
    # Find auction license numbers
    license_matches = re.findall(r"拍卖经营批准证书[编号号：:]*\s*(\d+)", content)
    if not license_matches:
        issues.append(ValidationIssue(
            field="拍卖经营批准证书",
            severity="warning",
            message="未找到拍卖经营批准证书编号",
        ))
    elif expected_license and expected_license not in license_matches:
        issues.append(ValidationIssue(
            field="拍卖经营批准证书",
            severity="error",
            message=f"证书编号与配置不一致：找到{license_matches}，期望{expected_license}",
        ))

    return issues


# ── Main validation runner ─────────────────────────────────────────────────

def validate_bid(
    content: str,
    company_name: str = "",
    expected_license: str = "",
) -> list[ValidationIssue]:
    """Run all validation checks on a generated bid document."""
    all_issues: list[ValidationIssue] = []

    # 1. Required sections
    all_issues.extend(validate_required_sections(content, [
        "投标函", "法定代表人", "授权委托", "基本情况", "业绩", "服务方案", "人员配置", "报价"
    ]))

    # 2. Company name consistency
    if company_name:
        all_issues.extend(validate_company_name_consistency(content, company_name))

    # 3. Date format
    all_issues.extend(validate_date_format(content))

    # 4. Amount uppercase
    all_issues.extend(validate_amount_uppercase(content))

    # 5. Business scope
    all_issues.extend(validate_business_scope(content))

    # 6. Certificate numbers
    all_issues.extend(validate_certificate_numbers(content, expected_license))

    return all_issues


def format_validation_report(issues: list[ValidationIssue]) -> str:
    """Generate a human-readable validation report in Chinese."""
    if not issues:
        return "恭喜！未发现明显问题。请仍人工核对关键数据。"

    errors = [i for i in issues if i.severity == "error"]
    warnings = [i for i in issues if i.severity == "warning"]
    infos = [i for i in issues if i.severity == "info"]

    lines = [f"## 校验报告：发现 {len(errors)} 个错误，{len(warnings)} 个警告\n"]

    if errors:
        lines.append("### 错误（必须修复）")
        for i, issue in enumerate(errors, 1):
            lines.append(f"{i}. **{issue.field}**：{issue.message}")
        lines.append("")

    if warnings:
        lines.append("### 警告（建议修复）")
        for i, issue in enumerate(warnings, 1):
            lines.append(f"{i}. {issue.field}：{issue.message}")
        lines.append("")

    if infos:
        lines.append("### 提示")
        for i, issue in enumerate(infos, 1):
            lines.append(f"{i}. {issue.message}")

    return "\n".join(lines)
