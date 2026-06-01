"""
机构官网爬虫 — 支持批量爬取高校/医院/企业官网公告页
"""
import re
import logging
from bs4 import BeautifulSoup
from .base import BaseCrawler

logger = logging.getLogger(__name__)


class InstitutionCrawler:
    """批量爬取机构官网公告页"""

    # 每个机构尝试的公告路径（按优先级）
    ANNOUNCE_PATH_PATTERNS = [
        # 通用公告路径
        "/info/{dept}/{article}.htm",
        "/tzgg/",
        "/index/tzgg.htm",
        "/tzgg/list.htm",
        "/zbcg/",
        "/zbgg/",
        "/cggg/",
        "/xxgk/tzgg/",
        "/col/{dept}/",
        "/index/{dept}/",
        # 国资处常见路径
        "/gzc/tzgg/",
        "/gzc/",
        "/gzc/index.htm",
        "/gzc/list.htm",
        # 后勤管理处
        "/hqglc/",
        "/hqsgc/",
        "/hqgz/",
        # 招标采购中心
        "/zbcgzx/",
        "/zbzx/",
        "/cgzx/",
        # 采购信息
        "/cggg/list.htm",
        "/procurement/",
        # 通知公告（含采购/招标）
        "/tzgg.htm",
        "/notice/",
    ]

    # 公告列表页常见CSS选择器
    LIST_SELECTORS = [
        "a[href*='info']",      # /info/XXXX/XXXXX.htm
        "a[href*='tzgg']",      # 通知公告链接
        "a[href*='zbgg']",      # 招标公告链接
        "a[href*='cggg']",      # 采购公告链接
        "a[href*='content']",    # /content/XXXX
        "a[href*='detail']",     # /detail/XXXX
        ".news-list a",          # 新闻列表
        ".article-list a",       # 文章列表
        "ul.list a",             # 通用列表
        "li a[title]",           # 带标题的链接
    ]

    def __init__(self, institutions):
        """
        institutions: list of dict, each with:
          - name: 机构名称
          - url: 官网URL
          - type: 机构类型 (高校/医院/企业)
          - announce_path: 已知的公告页路径 (可选)
        """
        self.institutions = institutions
        self.results = []

    def crawl_all(self, keyword_matcher, test_mode=False):
        """爬取所有机构的公告页"""
        for inst in self.institutions:
            try:
                found = self._crawl_one(inst, keyword_matcher, test_mode)
                if found:
                    self.results.extend(found)
                    logger.info(f"  {inst['name']}: {len(found)}条匹配")
            except Exception as e:
                logger.error(f"  {inst['name']}: 爬取失败 - {e}")

        return self.results

    def _crawl_one(self, institution, keyword_matcher, test_mode=False):
        """爬取单个机构"""
        name = institution["name"]
        base_url = institution["url"].rstrip("/")
        known_path = institution.get("announce_path", "")

        results = []
        crawler = BaseCrawler({
            "name": name,
            "url": base_url,
            "search_url": base_url,
        })

        # ── 构建URL尝试列表 ──
        urls_to_try = []

        # 1. 已知的公告URL（优先）
        if known_path:
            if not known_path.startswith("http"):
                known_path = base_url + "/" + known_path.lstrip("/")
            urls_to_try.append(known_path)

        # 2. 通用模式
        for pattern in self.ANNOUNCE_PATH_PATTERNS:
            # 替换占位符
            for dept_id in ["1051", "1043", "1011", "1001", "1261", "1711"]:
                path = pattern.format(dept=dept_id, article="0000")
                if not path.startswith("http"):
                    url = base_url + path
                else:
                    url = path
                if url not in urls_to_try:
                    urls_to_try.append(url)
            # 不带占位符的路径
            if "{" not in pattern:
                url = base_url + pattern
                if url not in urls_to_try:
                    urls_to_try.append(url)

        # 3. 校园网常见公告栏目
        for extra in ["/index/tzgg.htm", "/tzgg/list.htm", "/xxgk/tzgg.htm",
                      "/zbxx.htm", "/zhaobiao.htm", "/tendering.htm"]:
            url = base_url + extra
            if url not in urls_to_try:
                urls_to_try.append(url)

        # ── 尝试每个URL ──
        tested = 0
        for url in urls_to_try[:10]:  # 最多试10个URL
            tested += 1
            resp = crawler.fetch(url)
            if not resp or resp.status_code != 200:
                continue

            soup = crawler.parse_html(resp.text)
            if not soup:
                continue

            # 查找所有链接
            links = soup.find_all("a", href=True)
            page_results = 0

            for link in links:
                title = crawler.safe_text(link).strip()
                if not title or len(title) < 6:
                    continue

                priority, kw = keyword_matcher.match_priority(title)
                if priority == 0:
                    continue

                href = link.get("href", "")
                # 补全URL
                if href.startswith("/"):
                    href = base_url + href
                elif not href.startswith("http"):
                    href = url.rsplit("/", 1)[0] + "/" + href

                announcement = {
                    "title": title,
                    "platform": "机构官网",
                    "publisher": name,
                    "date": self._extract_date(link),
                    "url": href,
                    "priority": priority,
                    "matched_keyword": kw,
                    "source_type": institution.get("type", ""),
                }

                # 非测试模式抓详情
                if not test_mode and priority <= 2:
                    from .extractor import extract_all
                    detail = self._fetch_detail(crawler, href)
                    if detail:
                        announcement.update(detail)

                results.append(announcement)
                page_results += 1

            if page_results > 0:
                logger.info(f"    {name}: URL模式验证成功 ({url})")
                # 记录这座URL模式，下次直接用
                institution["verified_path"] = url
                break  # 找到了就停

        return results

    def _extract_date(self, link_elem):
        """从链接元素提取日期"""
        parent = link_elem.parent
        if parent:
            text = parent.get_text()
            match = re.search(r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2})', text)
            if match:
                return match.group(1)
        return ""

    def _fetch_detail(self, crawler, url):
        """抓取详情页"""
        from .extractor import extract_all
        resp = crawler.fetch(url)
        if resp and resp.status_code == 200:
            soup = crawler.parse_html(resp.text)
            if soup:
                return extract_all(soup.get_text(), url)
        return {}

    def get_verified_paths(self):
        """返回已验证的公告URL模式，供后续直接使用"""
        verified = {}
        for inst in self.institutions:
            if "verified_path" in inst:
                verified[inst["name"]] = inst["verified_path"]
        return verified
