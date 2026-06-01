#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
bid-writer 招标信息监控主程序 — 智能调度版
用法:
  python main.py                  # 单次运行（智能判断哪些平台需要爬）
  python main.py --daemon         # 守护进程模式，自适应调度
  python main.py --test           # 测试模式，只看列表不抓详情
  python main.py --notify         # 开启Push通知
  python main.py --force          # 强制全量抓取（忽略调度）
"""

import sys
import os
import time
import argparse
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crawler.config import PLATFORMS, VERIFIED_UNIVERSITIES
from crawler.keyword_matcher import KeywordMatcher
from crawler.extractor import extract_all
from crawler.excel_writer import ExcelWriter
from crawler.notifier import FeishuNotifier, DingTalkNotifier
from crawler.scheduler import SmartScheduler

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('crawler.log', encoding='utf-8'),
    ]
)
logger = logging.getLogger(__name__)


class BidMonitor:
    """招标信息监控主程序"""

    def __init__(self, notify=False, feishu_url=None, dingtalk_url=None):
        self.matcher = KeywordMatcher()
        self.writer = ExcelWriter(output_dir="output/爬虫结果")
        self.scheduler = SmartScheduler()
        self.notifier = None
        self.results = []

        if notify and feishu_url:
            self.notifier = FeishuNotifier(feishu_url)
            logger.info("飞书通知已启用")
        elif notify and dingtalk_url:
            self.notifier = DingTalkNotifier(dingtalk_url)
            logger.info("钉钉通知已启用")

    def run_once(self, test_mode=False, force=False):
        """执行一次智能抓取"""
        now = datetime.now()
        logger.info(f"========== 开始抓取 ({now}) {'强制模式' if force else '智能调度'} ==========")
        self.results = []

        # ── 1. 爬取公共平台（逐个判断是否需要爬） ──
        for platform in PLATFORMS:
            pname = platform["name"]
            ptype = platform["type"]

            # 智能调度判断
            if not force:
                should, reason = self.scheduler.should_crawl(pname, ptype)
                if not should:
                    if test_mode:
                        logger.info(f"  ⏭ {pname}: {reason}")
                    continue

            try:
                logger.info(f"  抓取: {pname}")
                announcements = self._crawl_platform(platform, test_mode)
                self.results.extend(announcements)

                # 记录结果
                self.scheduler.record_result(pname, len(announcements))

                if announcements:
                    p1_count = sum(1 for a in announcements if a.get("priority") == 1)
                    logger.info(f"    {pname}: {len(announcements)}条 (P1:{p1_count})")
            except Exception as e:
                logger.error(f"    {pname}: 失败 - {e}")
                self.scheduler.record_result(pname, 0, errors=1)

        # ── 2. 爬取高校（分类为university） ──
        for uni in VERIFIED_UNIVERSITIES:
            uname = uni["name"]

            if not force:
                should, reason = self.scheduler.should_crawl(uname, "高校官网")
                if not should:
                    continue

            try:
                announcements = self._crawl_university(uni, test_mode)
                self.results.extend(announcements)
                self.scheduler.record_result(uname, len(announcements))
                if announcements:
                    logger.info(f"    {uname}: {len(announcements)}条")
            except Exception as e:
                logger.error(f"    {uname}: 失败 - {e}")
                self.scheduler.record_result(uname, 0, errors=1)

        # ── 3. 按优先级排序 ──
        self.results.sort(key=lambda x: (x.get("priority", 9), x.get("date", "")), reverse=False)

        # ── 4. 保存 Excel（有结果才存） ──
        if self.results:
            filepath = self.writer.write(self.results)
            logger.info(f"Excel: {filepath}")
        else:
            logger.info("本轮未发现匹配公告")

        # ── 5. 推送通知 ──
        if self.notifier and self.results:
            self._push_notifications()

        # ── 6. 打印摘要 ──
        self._print_summary()
        self.scheduler.save_state()

        logger.info("========== 抓取完成 ==========")
        return self.results

    def _crawl_platform(self, platform, test_mode):
        """爬取单个平台"""
        import requests
        from bs4 import BeautifulSoup
        from crawler.base import BaseCrawler

        crawler = BaseCrawler(platform)
        results = []

        try:
            resp = crawler.fetch(platform["search_url"])
            if not resp:
                return results

            soup = crawler.parse_html(resp.text)
            if not soup:
                return results

            # 查找所有链接
            links = soup.find_all("a", href=True)
            found = 0
            for link in links:
                title = crawler.safe_text(link).strip()
                if not title or len(title) < 6:
                    continue

                priority, kw = self.matcher.match_priority(title)
                if priority == 0:
                    continue

                href = link.get("href", "")
                # 补全相对URL
                if href.startswith("/"):
                    base_url = platform["url"].rstrip("/")
                    href = base_url + href
                elif not href.startswith("http"):
                    base_url = resp.url.rsplit("/", 1)[0]
                    href = f"{base_url}/{href}"

                announcement = {
                    "title": title,
                    "platform": platform["name"],
                    "publisher": platform["name"],
                    "date": self._extract_date(soup, link),
                    "url": href,
                    "priority": priority,
                    "matched_keyword": kw,
                }

                # 非测试模式下抓详情页
                if not test_mode and priority <= 2:
                    detail_info = self._fetch_detail(href)
                    announcement.update(detail_info)

                results.append(announcement)
                found += 1

        except Exception as e:
            logger.error(f"爬取 {platform['name']} 出错: {e}")

        return results

    def _crawl_university(self, uni, test_mode):
        """爬取单个高校公告页"""
        import requests
        from bs4 import BeautifulSoup
        from crawler.base import BaseCrawler

        # 用高校配置模拟一个平台
        platform = {
            "name": uni["name"],
            "url": uni["url"],
            "search_url": uni["url"],
        }
        crawler = BaseCrawler(platform)
        results = []

        try:
            # 尝试多个可能的公告页面
            announce_paths = [
                uni.get("announce_url", ""),
                "/info/",
                "/tzgg/",
                "/index/tzgg.htm",
                "/zbcg/",
            ]

            for path in announce_paths:
                if not path:
                    continue
                url = path if path.startswith("http") else uni["url"].rstrip("/") + path
                resp = crawler.fetch(url)
                if not resp:
                    continue

                soup = crawler.parse_html(resp.text)
                if not soup:
                    continue

                links = soup.find_all("a", href=True)
                for link in links:
                    title = crawler.safe_text(link).strip()
                    if not title or len(title) < 6:
                        continue

                    priority, kw = self.matcher.match_priority(title)
                    if priority == 0:
                        continue

                    href = link.get("href", "")
                    if not href.startswith("http"):
                        if href.startswith("/"):
                            href = uni["url"].rstrip("/") + href
                        else:
                            href = url.rsplit("/", 1)[0] + "/" + href

                    announcement = {
                        "title": title,
                        "platform": "高校官网",
                        "publisher": uni["name"],
                        "date": "",
                        "url": href,
                        "priority": priority,
                        "matched_keyword": kw,
                    }

                    if not test_mode and priority <= 2:
                        detail_info = self._fetch_detail(href)
                        announcement.update(detail_info)

                    results.append(announcement)

        except Exception as e:
            logger.error(f"爬取 {uni['name']} 出错: {e}")

        return results

    def _fetch_detail(self, url):
        """抓取公告详情页，提取联系信息"""
        try:
            import requests
            resp = requests.get(url, timeout=15, headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            })
            if resp.status_code == 200:
                resp.encoding = resp.apparent_encoding or "utf-8"
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(resp.text, "html.parser")
                text = soup.get_text()
                return extract_all(text, url)
        except Exception as e:
            logger.debug(f"获取详情失败 {url}: {e}")
        return {}

    def _extract_date(self, soup, link_elem):
        """尝试提取发布日期"""
        # 在链接附近找日期
        parent = link_elem.parent
        if parent:
            import re
            text = parent.get_text()
            date_match = re.search(r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2})', text)
            if date_match:
                return date_match.group(1)
        return datetime.now().strftime("%Y-%m-%d")

    def _push_notifications(self):
        """推送P1/P2公告通知"""
        if not self.notifier:
            return
        for ann in self.results:
            if ann.get("priority") in [1, 2]:
                self.notifier.send_announcement(ann)

    def _print_summary(self):
        """打印摘要"""
        p1 = sum(1 for r in self.results if r.get("priority") == 1)
        p2 = sum(1 for r in self.results if r.get("priority") == 2)
        p3 = sum(1 for r in self.results if r.get("priority") == 3)

        print("\n" + "=" * 60)
        print(f"  Finished at {datetime.now().strftime('%Y-%m-%d %H:%M')}")
        print(f"  Results: {len(self.results)}")
        print(f"    P1 (Auto-register): {p1}")
        print(f"    P2 (Manual review): {p2}")
        print(f"    P3 (Reference):     {p3}")
        print("=" * 60)

        if p1 > 0:
            print("\n  !! P1 - Register immediately:")
            for r in self.results:
                if r.get("priority") == 1:
                    print(f"    - {r['title'][:60]}")
                    print(f"      {r['platform']} | {r.get('phone', 'N/A')} | {r.get('url', '')[:80]}")


def main():
    parser = argparse.ArgumentParser(description="bid-writer 招标信息监控 — 智能调度")
    parser.add_argument("--daemon", action="store_true", help="守护进程模式，持续运行")
    parser.add_argument("--test", action="store_true", help="测试模式(只列标题不抓详情)")
    parser.add_argument("--force", action="store_true", help="强制全量抓取(跳过调度)")
    parser.add_argument("--notify", action="store_true", help="开启Push通知")
    parser.add_argument("--feishu", type=str, default="", help="飞书Webhook URL")
    parser.add_argument("--dingtalk", type=str, default="", help="钉钉Webhook URL")
    parser.add_argument("--report", action="store_true", help="显示统计报告")
    args = parser.parse_args()

    # ── 统计报告模式 ──
    if args.report:
        scheduler = SmartScheduler()
        print(scheduler.get_report())
        return

    monitor = BidMonitor(
        notify=args.notify or bool(args.feishu or args.dingtalk),
        feishu_url=args.feishu or os.environ.get("FEISHU_WEBHOOK"),
        dingtalk_url=args.dingtalk or os.environ.get("DINGTALK_WEBHOOK"),
    )

    if args.daemon:
        logger.info("守护进程模式启动，按 Ctrl+C 停止")
        scheduler = SmartScheduler()
        # 守护模式：每分钟检查一次，各平台按自己的节奏跑
        try:
            while True:
                now = datetime.now()
                scheduler.now = lambda: now  # 固定时刻
                monitor.run_once(test_mode=args.test, force=False)
                logger.info(f"下次检查: 1分钟后")
                time.sleep(60)
        except KeyboardInterrupt:
            logger.info("收到停止信号，保存状态...")
            scheduler.save_state()
            print(monitor.scheduler.get_report())
    else:
        monitor.run_once(test_mode=args.test, force=args.force)
        if not args.test:
            print(monitor.scheduler.get_report())


if __name__ == "__main__":
    main()
