#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
三级心跳监控 — 低成本全天候扫描170个机构官网
用法: python heartbeat.py           # 完整扫描
      python heartbeat.py --test    # 只Tier 0，测可达性
      python heartbeat.py --quick   # 只HEAD检查，报告变化数
"""
import sys, os, re, json, time, csv, hashlib
from datetime import datetime
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_targets import UNIVERSITIES, HOSPITALS, ENTERPRISES
from crawler.config import PLATFORMS
from crawler.extractor import extract_all

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml",
}

OUTDIR = "../output/爬虫结果"
STATE_PATH = "heartbeat_state.json"
os.makedirs(OUTDIR, exist_ok=True)

# ═══════════════════════════════
# 关键词: 只要含"拍卖",不要"采购公告"
# ═══════════════════════════════
P1_KW = ["拍卖 比选", "拍卖 遴选", "拍卖 磋商", "拍卖 询价", "拍卖 预告", "拍卖 采购"]
P2_KW = ["拍卖 公告", "拍卖 通知"]
SKIP_KW = ["成交公告", "结果公告", "中标", "废标", "终止", "流标",
           "更正公告", "变更公告", "土地拍卖", "房产拍卖", "司法拍卖"]


def is_auction(text):
    if "拍卖" not in text:
        return False
    # 排除一般采购公告（除非是拍卖相关的采购）
    if "采购公告" in text and not any(k in text for k in ["拍卖服务采购", "拍卖机构采购"]):
        return False
    for kw in SKIP_KW:
        if kw in text:
            return False
    return True


def classify(title):
    """返回优先级 1/2/3, 0=不相关"""
    if not is_auction(title):
        return 0
    # P1: 拍卖 + 比选/遴选/磋商/询价/预告/采购
    for kw in P1_KW:
        if " " in kw:
            if all(k in title for k in kw.split()):
                return 1
        elif kw in title:
            return 1
    # 排除纯公司名录、培训、会议、党建活动
    noise = ["有限公司", "培训", "会议", "召开", "举办", "党建", "学习", "考察",
             "慰问", "调研", "参观", "团建", "活动圆满", "胜利召开"]
    for n in noise:
        if n in title:
            return 0
    # P2: 拍卖 + 公告/通知
    for kw in P2_KW:
        if " " in kw:
            if all(k in title for k in kw.split()):
                return 2
        elif kw in title:
            return 2
    # P3: 含"拍卖"但不是纯公司名
    if len(title) > 15 and "拍卖" in title:
        return 3
    return 0


# ═══════════════════════════════
# 状态管理
# ═══════════════════════════════
def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {"sites": {}, "last_full_scan": None, "total_scans": 0}


def save_state(state):
    state["last_full_scan"] = datetime.now().isoformat()
    state["total_scans"] = state.get("total_scans", 0) + 1
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def site_key(name, url):
    return hashlib.md5(f"{name}|{url}".encode()).hexdigest()[:12]


# ═══════════════════════════════
# 构建监控目标
# ═══════════════════════════════
def build_targets():
    targets = []

    # 公共平台
    for p in PLATFORMS:
        targets.append({
            "name": p["name"], "url": p["url"],
            "type": "公共平台", "category": "platform",
        })

    # 高校（取前70所——剩下的按需扩展）
    for u in UNIVERSITIES[:70]:
        if u.get("url") and "待确认" not in u["url"]:
            targets.append({
                "name": u["name"], "url": u["url"],
                "type": "高校", "category": "edu",
            })

    # 医院
    for h in HOSPITALS:
        if h.get("url") and "待确认" not in h["url"]:
            targets.append({
                "name": h["name"], "url": f"http://{h['url']}" if not h["url"].startswith("http") else h["url"],
                "type": "医院", "category": "hospital",
            })

    # 企业
    for e in ENTERPRISES:
        if e.get("url") and "待确认" not in e["url"]:
            targets.append({
                "name": e["name"], "url": e["url"],
                "type": "企业", "category": "enterprise",
            })

    return targets


# ═══════════════════════════════
# Tier 0: HEAD 探测
# ═══════════════════════════════
def head_check(target, state):
    """返回 (changed: bool, error: bool)"""
    key = site_key(target["name"], target["url"])
    prev = state["sites"].get(key, {})

    try:
        resp = requests.get(target["url"], headers=HEADERS, timeout=10, allow_redirects=True, stream=True)
        # 只读前 64KB 做 hash
        chunk = resp.raw.read(65536, decode_content=True)
        content_hash = hashlib.md5(chunk).hexdigest()

        changed = (content_hash != prev.get("content_hash", ""))

        state["sites"][key] = {
            "name": target["name"], "url": target["url"],
            "content_hash": content_hash,
            "last_checked": datetime.now().isoformat(),
            "last_changed": datetime.now().isoformat() if changed else prev.get("last_changed", ""),
        }
        return changed, False

    except requests.RequestException:
        state["sites"][key] = {
            "name": target["name"], "url": target["url"],
            "content_hash": prev.get("content_hash", ""),
            "last_checked": datetime.now().isoformat(),
            "last_changed": prev.get("last_changed", ""),
            "error": True,
        }
        return False, True


# ═══════════════════════════════
# Tier 1: HTML 文本扫描
# ═══════════════════════════════
def html_scan(target):
    """下载HTML,扫描所有链接文本,找含'拍卖'的链接"""
    try:
        resp = requests.get(target["url"], headers=HEADERS, timeout=12, allow_redirects=True)
        if resp.status_code != 200:
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        auction_links = []
        for a in soup.find_all("a", href=True):
            title = a.get_text(strip=True)
            if len(title) < 8:
                continue
            p = classify(title)
            if p == 0:
                continue
            href = a["href"]
            if href.startswith("/"):
                base = "/".join(target["url"].split("/")[:3])
                href = base + href
            elif not href.startswith("http"):
                base = target["url"].rsplit("/", 1)[0]
                href = base + "/" + href
            auction_links.append((p, title, href))
        return auction_links
    except Exception:
        return []


# ═══════════════════════════════
# Tier 2: Playwright 详情验证
# ═══════════════════════════════
def verify_details(links, target):
    """用 Playwright 打开详情页,提取截止日期和联系方式"""
    from playwright.sync_api import sync_playwright

    results = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1920, "height": 1080}, locale="zh-CN")

            for priority, title, url in links[:5]:  # 最多验证5条
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=12000)
                    time.sleep(0.8)
                    text = page.evaluate("() => (document.body || {}).innerText || ''")
                    detail = extract_all(text, url)

                    # 日期过滤
                    deadline = detail.get("deadline", "?")
                    if deadline and deadline != "?":
                        try:
                            dl = datetime.strptime(deadline, "%Y-%m-%d")
                            if dl < datetime.now():
                                continue  # 已过期
                        except:
                            pass

                    results.append({
                        "priority": priority,
                        "source": target["name"],
                        "type": target["type"],
                        "title": title[:120],
                        "url": url,
                        "file_method": detail.get("file_method", ""),
                        "file_price": detail.get("file_price", ""),
                        "deadline": deadline,
                        "phone": detail.get("phone", ""),
                        "email": detail.get("email", ""),
                        "contact": detail.get("contact_name", ""),
                        "found_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    })
                except Exception:
                    continue
                time.sleep(0.5)

            browser.close()
    except Exception:
        pass

    return results


# ═══════════════════════════════
# 主流程
# ═══════════════════════════════
def run(test_mode=False, quick_mode=False):
    print(f"心跳监控 v1 — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'测试模式' if test_mode else '完整模式'}")

    targets = build_targets()
    state = load_state()
    print(f"监控目标: {len(targets)} 个")

    all_results = []
    checked = 0
    changed = 0
    errors = 0
    auction_found = 0

    for i, t in enumerate(targets):
        # Tier 0
        is_new, has_error = head_check(t, state)
        checked += 1

        if has_error:
            errors += 1
            if test_mode:
                print(f"  [ERR] {t['name']}")
            continue

        if not is_new:
            continue

        changed += 1
        print(f"  [CHG] {t['name']} ({t['type']})")

        if test_mode or quick_mode:
            continue

        # Tier 1
        links = html_scan(t)
        if not links:
            continue

        auction_found += len(links)
        for p, title, _ in links:
            try:
                print(f"    [P{p}] {title[:80]}")
            except UnicodeEncodeError:
                print(f"    [P{p}] (title with special chars)")

        # Tier 2
        details = verify_details(links, t)
        all_results.extend(details)

        if (i + 1) % 30 == 0:
            print(f"  进度: {i+1}/{len(targets)}")

    # 保存状态
    save_state(state)

    # 保存结果
    all_results.sort(key=lambda x: (x["priority"], x.get("deadline", "Z")))
    if all_results and not test_mode and not quick_mode:
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        csv_path = os.path.join(OUTDIR, f"拍卖公告_{stamp}.csv")
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=all_results[0].keys())
            w.writeheader()
            w.writerows(all_results)

    # 摘要
    p1 = sum(1 for r in all_results if r["priority"] == 1)
    p2 = sum(1 for r in all_results if r["priority"] == 2)
    p3 = sum(1 for r in all_results if r["priority"] == 3)

    print(f"\n{'='*50}")
    print(f"扫描: {checked} | 变化: {changed} | 错误: {errors}")
    print(f"拍卖: {auction_found} 链接 → 有效: {len(all_results)} 条")
    print(f"  P1(比选/遴选/磋商): {p1}")
    print(f"  P2(公告/通知): {p2}")
    print(f"  P3(仅含拍卖): {p3}")

    if all_results:
        print(f"\n文件: {csv_path}")
        for r in all_results:
            p_label = {1: "P1", 2: "P2", 3: "P3"}[r["priority"]]
            print(f"  [{p_label}] {r['source']}: {r['title'][:80]}")
            print(f"  截止:{r['deadline']} 电话:{r['phone'][:40]} 邮箱:{r['email']}")

    return all_results


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--test", action="store_true", help="只跑Tier 0")
    p.add_argument("--quick", action="store_true", help="HEAD+报告变化数")
    args = p.parse_args()
    run(test_mode=args.test, quick_mode=args.quick)
