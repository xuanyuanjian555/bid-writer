#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
智能发现引擎 — Web搜索 + 公共平台双重发现
策略: 搜索引擎发现 → 详情验证 → 日期过滤 → 输出Excel
"""
import sys, os, re, json, time, csv, hashlib
from datetime import datetime, date
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ═══════════════════════════════════════
# 搜索策略 — 多关键词覆盖
# ═══════════════════════════════════════
SEARCH_QUERIES = [
    # P1 核心
    '"拍卖代理机构比选" 河北 2026',
    '"拍卖代理机构遴选" 河北 2026',
    '"拍卖机构比选" 河北 2026',
    '"拍卖机构遴选" 河北 site:edu.cn',
    # P1 机构类型
    '拍卖机构 比选 河北 site:edu.cn',
    '拍卖机构 遴选 河北 医院',
    '国有资产 拍卖机构 比选 河北',
    '资产处置 拍卖服务 比选 河北',
    # P2 相关
    '"拍卖服务机构采购" 河北 2026',
    '"拍卖中介服务" 河北 2026',
]

# ═══════════════════════════════════════
# 公共平台(Playwright渲染)
# ═══════════════════════════════════════
PUBLIC_ENTRIES = [
    "http://szj.hebei.gov.cn/hbggfwpt/jydt/salesPlat.html",
    "http://www.hebeieb.com/",
]

# ═══════════════════════════════════════
# 分析函数
# ═══════════════════════════════════════
P1_KW = ["拍卖代理机构比选", "拍卖代理机构遴选", "拍卖机构比选", "拍卖机构遴选",
        "拍卖服务机构采购", "抽签选定拍卖代理", "拍卖中介服务"]
P2_KW = ["拍卖 竞争性磋商", "拍卖 比选", "拍卖 询价", "国有资产 拍卖服务"]
SKIP_KW = ["成交公告", "结果公告", "中标", "废标", "终止", "流标", "更正公告"]


def classify(title):
    for kw in SKIP_KW:
        if kw in title:
            return 0
    for kw in P1_KW:
        if " " in kw:
            if all(k in title for k in kw.split()):
                return 1
        elif kw in title:
            return 1
    for kw in P2_KW:
        if " " in kw:
            if all(k in title for k in kw.split()):
                return 2
        elif kw in title:
            return 2
    # Also match any title containing 拍卖 + (比选|遴选|磋商|询价|采购)
    if '拍卖' in title and any(k in title for k in ['比选', '遴选', '磋商', '询价', '采购']):
        return 2
    return 0


def extract_info(text):
    now = datetime.now()
    deadlines = []
    for m in re.finditer(r'(\d{4})[年/-](\d{1,2})[月/-](\d{1,2})[日]?', text):
        try:
            d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), 23, 59)
            if d > now:
                deadlines.append(d)
        except:
            pass

    phones = list(set(re.findall(r'1[3-9]\d{9}', text) + re.findall(r'0\d{2,3}-\d{7,8}', text)))
    emails = list(set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)))
    contacts = list(set(re.findall(r'(?:联系人|项目联系人|经办人|被授权人)[：:]\s*(\S{2,4})', text)))

    return (
        max(deadlines).strftime("%Y-%m-%d") if deadlines else "未识别",
        "; ".join(phones[:5]),
        "; ".join(emails[:3]),
        "; ".join(contacts[:3]),
    )


def fetch_detail(page, url):
    """Playwright打开详情页提取全文"""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(1)
        return page.evaluate("() => (document.body || {}).innerText || ''")
    except:
        return ""


def crawl_public(page, url, source_name):
    """从公共平台页面提取拍卖相关链接"""
    results = []
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=20000)
    except:
        return results
    time.sleep(1.5)

    links = page.evaluate("""() => {
        return Array.from(document.querySelectorAll('a[href]')).map(a => {
            let h = a.href;
            if (!h) h = a.getAttribute('href') || '';
            if (h.startsWith('/')) h = location.origin + h;
            return {title: (a.textContent||'').trim(), href: h};
        }).filter(l => l.title.length > 10 && l.href.startsWith('http'))
    }""")

    seen = set()
    for l in links[:50]:
        p = classify(l["title"])
        if p == 0 or l["href"] in seen:
            continue
        seen.add(l["href"])

        content = fetch_detail(page, l["href"])
        deadline, phone, email, contact = extract_info(f"{l['title']} {content}")

        if deadline != "未识别":
            try:
                if datetime.strptime(deadline, "%Y-%m-%d") < datetime.now():
                    continue
            except:
                pass

        results.append({
            "priority": p, "source": source_name, "type": "公共平台",
            "title": l["title"][:120], "url": l["href"],
            "deadline": deadline, "phone": phone, "email": email, "contact": contact,
        })
    return results


# ═══════════════════════════════════════
# 去重 — 用URL的hash
# ═══════════════════════════════════════
class Dedup:
    def __init__(self, path="output/爬虫结果/seen.json"):
        self.path = path
        self.seen = set()
        if os.path.exists(path):
            try:
                with open(path) as f:
                    self.seen = set(json.load(f).get("urls", []))
            except:
                pass

    def is_new(self, url):
        h = hashlib.md5(url.encode()).hexdigest()
        return h not in self.seen

    def add(self, url):
        self.seen.add(hashlib.md5(url.encode()).hexdigest())

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "w") as f:
            json.dump({"urls": list(self.seen), "updated": datetime.now().isoformat()}, f)


# ═══════════════════════════════════════
# 主流程
# ═══════════════════════════════════════
def run():
    print(f"bid-writer 智能发现引擎 — {datetime.now()}")
    print(f"搜索策略: {len(SEARCH_QUERIES)} 个搜索词")
    print(f"公共平台: {len(PUBLIC_ENTRIES)} 个")

    all_results = []
    dedup = Dedup()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--no-sandbox'])
        page = browser.new_page(
            viewport={"width": 1920, "height": 1080}, locale="zh-CN"
        )

        # ── 1. 公共平台 ──
        print("\n[1] 公共平台...")
        for url in PUBLIC_ENTRIES:
            name = url.split("/")[2]
            try:
                r = crawl_public(page, url, name)
                for item in r:
                    if dedup.is_new(item["url"]):
                        dedup.add(item["url"])
                        all_results.append(item)
                print(f"  {name}: {len(r)} 条")
            except Exception as e:
                print(f"  {name}: {e}")

        browser.close()

    # ── 2. 搜索引擎发现 — 这里需要WebSearch ──
    # 实际运行时由外部调用WebSearch，结果作为输入
    print(f"\n[2] 搜索发现: 请用以下关键词在WebSearch中搜索:")
    for q in SEARCH_QUERIES:
        print(f"    {q}")

    # ── 排序保存 ──
    all_results.sort(key=lambda x: (x["priority"], x["deadline"]))

    outdir = "output/爬虫结果"
    os.makedirs(outdir, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")

    if all_results:
        with open(f"{outdir}/拍卖比选_{stamp}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=all_results[0].keys())
            w.writeheader()
            w.writerows(all_results)
        with open(f"{outdir}/拍卖比选_{stamp}.json", "w", encoding="utf-8") as f:
            json.dump(all_results, f, ensure_ascii=False, indent=2)

    dedup.save()

    p1 = sum(1 for r in all_results if r["priority"] == 1)
    p2 = sum(1 for r in all_results if r["priority"] == 2)
    print(f"\n总计: {len(all_results)} 条 (P1:{p1} P2:{p2})")
    for r in all_results:
        print(f"  [P{r['priority']}] {r['source']}: {r['title'][:80]}")
        print(f"  截止:{r['deadline']} 电话:{r['phone'][:40]}")

    return all_results


if __name__ == "__main__":
    run()
