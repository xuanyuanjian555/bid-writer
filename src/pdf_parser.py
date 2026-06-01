"""
PDF parsing module — extract text and structured requirements from bid invitation documents.
"""

import io
from dataclasses import dataclass, field

import pdfplumber


@dataclass
class BidDocument:
    raw_text: str
    page_count: int
    requirements: list[str] = field(default_factory=list)
    key_info: dict = field(default_factory=dict)


def extract_text(file_bytes: bytes) -> BidDocument:
    """Extract all text from a PDF file."""
    all_text: list[str] = []
    page_count = 0

    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                all_text.append(text)

    raw_text = "\n\n".join(all_text)
    return BidDocument(raw_text=raw_text, page_count=page_count)


def extract_requirements(raw_text: str) -> list[str]:
    """Extract bid requirements from document text using keyword matching."""
    keywords = [
        "资格要求", "资质要求", "供应商资格", "投标人资格",
        "技术要求", "服务要求", "项目要求", "采购需求",
        "商务要求", "报价要求", "业绩要求", "人员要求",
        "需提供", "须提供", "必须", "应具备",
        "注册资本", "经营年限", "证书",
        "拍卖经营批准证书", "拍卖师",
        "政府采购", "不良记录", "违法", "失信",
    ]

    lines = raw_text.replace("\n\n", "\n").split("\n")
    requirements: list[str] = []

    for line in lines:
        line = line.strip()
        if not line or len(line) < 4:
            continue
        if any(kw in line for kw in keywords):
            requirements.append(line)

    return requirements


def extract_key_info(raw_text: str) -> dict:
    """Extract key structured info: project name, deadline, contact, etc."""
    info: dict = {}
    lines = raw_text.replace("\n\n", "\n").split("\n")

    project_name_patterns = ["项目名称", "采购项目名称", "招标项目名称"]
    deadline_patterns = ["截止时间", "开标时间", "投标截止", "递交截止"]
    contact_patterns = ["联系人", "联系电话", "联系方式"]
    buyer_patterns = ["采购人", "招标人", "采购单位"]

    all_patterns = {
        "project_name": project_name_patterns,
        "deadline": deadline_patterns,
        "contact": contact_patterns,
        "buyer": buyer_patterns,
    }

    for field, patterns in all_patterns.items():
        for line in lines:
            line_stripped = line.strip()
            for pat in patterns:
                if pat in line_stripped:
                    info[field] = line_stripped
                    break
            if field in info:
                break

    return info
