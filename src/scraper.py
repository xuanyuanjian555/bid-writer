"""
Bid monitoring scraper — searches public bidding platforms for auction
agency selection announcements relevant to Hebei Province.
"""

import hashlib
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

# ── Data models ────────────────────────────────────────────────────────────


@dataclass
class BidAnnouncement:
    title: str
    url: str
    source_platform: str
    publish_date: str = ""
    deadline: str = ""
    buyer: str = ""  # 采购单位
    contact_person: str = ""
    contact_phone: str = ""
    content_snippet: str = ""  # First 500 chars
    raw_hash: str = ""  # Dedup hash

    def __post_init__(self):
        if not self.raw_hash:
            self.raw_hash = hashlib.md5(
                (self.title + self.url).encode()
            ).hexdigest()[:12]


@dataclass
class SearchResult:
    platform: str
    announcements: list[BidAnnouncement] = field(default_factory=list)
    error: str = ""


# ── Search keywords ────────────────────────────────────────────────────────

KEYWORDS = [
    "拍卖代理机构比选",
    "拍卖中介服务采购",
    "拍卖服务机构采购",
    "拍卖代理机构遴选",
    "抽签选定拍卖代理",
    "拍卖机构竞争性磋商",
    "拍卖服务采购项目",
]

# Hebei-specific keywords
HEBEI_KEYWORDS = [
    "河北", "石家庄", "唐山", "秦皇岛", "邯郸", "邢台", "保定",
    "张家口", "承德", "沧州", "廊坊", "衡水",
]

# Target institutions
TARGET_INSTITUTIONS = [
    "大学", "学院", "医院", "人民医院", "中医院", "中心医院",
    "钢铁", "煤", "电力", "高速", "水务", "燃气", "交通",
    "河北钢铁", "冀中能源", "开滦", "河北建投", "河北港口",
]


# ── Platform configurations ────────────────────────────────────────────────

PLATFORMS = {
    "ccgp": {
        "name": "中国政府采购网",
        "base_url": "https://search.ccgp.gov.cn",
        "search_url": "https://search.ccgp.gov.cn/search",
        "params": lambda keyword, page: {
            "searchtype": "1",
            "page_index": str(page),
            "bidSort": "0",
            "buyerName": "",
            "projectId": "",
            "pinMu": "0",
            "bidType": "0",
            "dbselect": "bidx",
            "kw": keyword,
            "start_time": "",
            "end_time": "",
            "timeType": "6",  # Last 6 months
            "province": "130000",  # Hebei
        },
        "item_selector": "ul.vT-srch-result-list-bid > li",
        "title_selector": "a",
        "date_selector": "span",
    },
    # Note: actual scraping of these platforms requires handling of
    # anti-scraping measures, CAPTCHAs, and dynamic JS rendering.
    # For production, consider using Playwright/Selenium for JS-heavy sites.
}


# ── HTTP session ───────────────────────────────────────────────────────────

def create_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/125.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate",
    })
    return session


# ── Core search function ───────────────────────────────────────────────────

def search_ccgp(
    keyword: str,
    max_pages: int = 3,
    session: Optional[requests.Session] = None,
) -> SearchResult:
    """Search the China Government Procurement website (ccgp.gov.cn)."""
    platform = PLATFORMS["ccgp"]
    result = SearchResult(platform=platform["name"])
    sess = session or create_session()

    for page in range(1, max_pages + 1):
        try:
            params = platform["params"](keyword, page)
            resp = sess.get(
                platform["search_url"],
                params=params,
                timeout=30,
            )
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "lxml")
            items = soup.select(platform["item_selector"])

            for item in items:
                try:
                    title_el = item.select_one(platform["title_selector"])
                    date_el = item.select_one(platform["date_selector"])

                    if not title_el:
                        continue

                    title = title_el.get_text(strip=True)
                    href = title_el.get("href", "")
                    if href and not href.startswith("http"):
                        href = urljoin(platform["base_url"], href)

                    publish_date = ""
                    if date_el:
                        publish_date = date_el.get_text(strip=True)

                    announcement = BidAnnouncement(
                        title=title,
                        url=href,
                        source_platform=platform["name"],
                        publish_date=publish_date,
                    )

                    # Check if relevant to Hebei auction
                    if _is_relevant(title):
                        result.announcements.append(announcement)

                except Exception:
                    continue

            time.sleep(1.5)  # Polite delay

            # Stop if fewer results than expected (last page)
            if len(items) < 10:
                break

        except requests.RequestException as e:
            result.error = str(e)
            break

    return result


def search_hebei_procurement(
    keyword: str,
    session: Optional[requests.Session] = None,
) -> SearchResult:
    """Search Hebei Province procurement website."""
    result = SearchResult(platform="河北省政府采购网")
    sess = session or create_session()

    try:
        # Hebei ccgp search endpoint
        search_url = "http://www.ccgp-hebei.gov.cn/WXGzh/Search"
        params = {
            "key": keyword,
            "province": "13",
            "page": "1",
        }
        resp = sess.get(search_url, params=params, timeout=30)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")
        # Selectors depend on actual page structure — generic approach
        for link in soup.select("a[href]"):
            title = link.get_text(strip=True)
            href = link.get("href", "")
            if _is_relevant(title) and href:
                announcement = BidAnnouncement(
                    title=title,
                    url=urljoin("http://www.ccgp-hebei.gov.cn", href),
                    source_platform="河北省政府采购网",
                )
                result.announcements.append(announcement)

    except requests.RequestException as e:
        result.error = str(e)

    return result


def search_all(
    keywords: Optional[list[str]] = None,
    session: Optional[requests.Session] = None,
) -> list[SearchResult]:
    """Run all platform searches for all keywords."""
    kw_list = keywords or KEYWORDS
    sess = session or create_session()
    all_results: list[SearchResult] = []

    for kw in kw_list:
        # CCGP
        result = search_ccgp(kw, max_pages=2, session=sess)
        if result.announcements:
            all_results.append(result)

        # Hebei CCGP
        result = search_hebei_procurement(kw, session=sess)
        if result.announcements:
            all_results.append(result)

        time.sleep(2)

    return all_results


# ── Filtering ──────────────────────────────────────────────────────────────


def _is_relevant(title: str) -> bool:
    """Check if a search result is relevant to auction agency selection in Hebei."""
    # Must contain auction-related keywords
    has_auction = any(
        kw in title for kw in [
            "拍卖代理", "拍卖机构", "拍卖中介", "拍卖服务",
            "拍卖", "拍卖公司",
        ]
    )

    # Must contain selection-related keywords
    has_selection = any(
        kw in title for kw in [
            "比选", "遴选", "采购", "招标", "竞争性磋商",
            "询价", "谈判", "征集", "入围", "抽签",
        ]
    )

    if not (has_auction and has_selection):
        return False

    # Prefer Hebei-related, but don't strictly require it
    # (some national-level announcements may still be relevant)
    return True


def filter_hebei_only(announcements: list[BidAnnouncement]) -> list[BidAnnouncement]:
    """Filter announcements to Hebei Province only."""
    result = []
    for ann in announcements:
        text = ann.title + ann.buyer
        if any(kw in text for kw in HEBEI_KEYWORDS):
            result.append(ann)
    return result


def filter_by_institution_type(
    announcements: list[BidAnnouncement],
    institution_types: Optional[list[str]] = None,
) -> list[BidAnnouncement]:
    """Filter by institution type (university, hospital, SOE, etc.)."""
    types = institution_types or TARGET_INSTITUTIONS
    result = []
    for ann in announcements:
        text = ann.title + ann.buyer
        if any(kw in text for kw in types):
            result.append(ann)
    return result


# ── Deduplication ──────────────────────────────────────────────────────────


def deduplicate(announcements: list[BidAnnouncement]) -> list[BidAnnouncement]:
    """Remove duplicate announcements based on title + URL hash."""
    seen: set[str] = set()
    unique: list[BidAnnouncement] = []
    for ann in announcements:
        if ann.raw_hash not in seen:
            seen.add(ann.raw_hash)
            unique.append(ann)
    return unique


# ── Export ─────────────────────────────────────────────────────────────────


def to_excel(announcements: list[BidAnnouncement], filepath: str):
    """Export announcements to an Excel file."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "招标信息"

    # Headers
    headers = [
        "序号", "公告标题", "发布平台", "发布日期", "截止日期",
        "采购单位", "联系人", "联系电话", "链接",
    ]
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    # Data rows
    for i, ann in enumerate(announcements, 1):
        row_data = [
            i,
            ann.title,
            ann.source_platform,
            ann.publish_date,
            ann.deadline,
            ann.buyer,
            ann.contact_person,
            ann.contact_phone,
            ann.url,
        ]
        for col, value in enumerate(row_data, 1):
            ws.cell(row=i + 1, column=col, value=value)

    # Column widths
    widths = [6, 50, 15, 12, 12, 20, 10, 15, 40]
    for col, width in enumerate(widths, 1):
        ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = width

    wb.save(filepath)
    return filepath
