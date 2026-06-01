"""
爬虫基类 — HTTP请求、重试、解析
"""
import time
import logging
import requests
from bs4 import BeautifulSoup
from .config import USER_AGENT, TIMEOUT, MAX_RETRIES, REQUEST_DELAY

logger = logging.getLogger(__name__)


class BaseCrawler:
    """所有平台爬虫的基类"""

    def __init__(self, platform_config):
        self.config = platform_config
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        })
        self.last_request_time = 0

    def _respect_delay(self):
        """请求间隔控制"""
        elapsed = time.time() - self.last_request_time
        if elapsed < REQUEST_DELAY:
            time.sleep(REQUEST_DELAY - elapsed)
        self.last_request_time = time.time()

    def fetch(self, url, params=None, method="GET"):
        """带重试的HTTP请求"""
        self._respect_delay()

        for attempt in range(MAX_RETRIES):
            try:
                if method == "GET":
                    resp = self.session.get(
                        url, params=params,
                        timeout=TIMEOUT, allow_redirects=True
                    )
                else:
                    resp = self.session.post(
                        url, data=params,
                        timeout=TIMEOUT, allow_redirects=True
                    )
                resp.raise_for_status()
                resp.encoding = resp.apparent_encoding or "utf-8"
                return resp
            except requests.RequestException as e:
                logger.warning(f"[{self.config['name']}] 请求失败 (attempt {attempt+1}/{MAX_RETRIES}): {url} - {e}")
                if attempt < MAX_RETRIES - 1:
                    time.sleep(2 ** attempt)

        logger.error(f"[{self.config['name']}] 请求最终失败: {url}")
        return None

    def fetch_json(self, url, params=None):
        """API JSON请求"""
        resp = self.fetch(url, params)
        if resp:
            try:
                return resp.json()
            except Exception as e:
                logger.warning(f"[{self.config['name']}] JSON解析失败: {e}")
        return None

    def parse_html(self, html):
        """解析HTML"""
        return BeautifulSoup(html, "html.parser")

    def crawl(self, keywords):
        """爬取公告列表 — 子类实现"""
        raise NotImplementedError

    def extract_detail(self, url):
        """提取公告详情 — 子类实现"""
        resp = self.fetch(url)
        if not resp:
            return None
        return self.parse_html(resp.text)

    @staticmethod
    def safe_text(element, default=""):
        """安全获取文本"""
        if element:
            return element.get_text(strip=True)
        return default
