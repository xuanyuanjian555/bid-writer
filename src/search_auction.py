#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
拍卖公告自动搜索脚本
用法: python search_auction.py          # 单次搜索
      python search_auction.py --daily  # 日常定时任务模式
"""
import sys, os, re, json, time, csv
from datetime import datetime, date
from playwright.sync_api import sync_playwright, TimeoutError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUTDIR = "output/爬虫结果"
os.makedirs(OUTDIR, exist_ok=True)

# ═══════════════════════════════
# 搜索关键词 — 覆盖全部机构类型
# ═══════════════════════════════
QUERIES = [
    # 高校
    '河北 大学 OR 学院 "拍卖机构" 比选 OR 遴选 OR 采购 公告',
    '河北 高校 "拍卖服务" OR "拍卖代理" 比选 OR 磋商 OR 询价 公告',
    '河北 site:edu.cn "拍卖" 比选 OR 遴选 公告',
    # 医院
    '河北 医院 "拍卖机构" 比选 OR 遴选 OR 采购 公告',
    '河北 医院 "拍卖服务" 磋商 OR 询比 公告',
    # 企业/国企
    '河北 国企 OR 集团 "拍卖机构" 比选 OR 遴选 OR 采购 公告',
    '河北 "选取拍卖机构" OR "拍卖服务机构" 比选 OR 招标 公告',
    # 通用（排除干扰）
    '河北 "拍卖机构" OR "拍卖代理" 比选 OR 遴选 OR 磋商 OR 询价 公告 -成交 -中标 -结果 -变更 -更正',
    # 公共资源平台
    '河北 公共资源交易中心 "拍卖" 公告 2026',
    # 具体城市
    '石家庄 OR 保定 OR 唐山 OR 邯郸 "拍卖机构" 比选 OR 采购 公告',
]

# ═══════════════════════════════
# 分析
# ═══════════════════════════════
P1_KW = ["拍卖机构比选", "拍卖代理机构比选", "拍卖机构遴选", "拍卖代理机构遴选",
         "拍卖服务机构", "选取拍卖机构", "拍卖服务采购", "拍卖机构采购"]
SKIP_KW = ["成交公告", "结果公告", "中标", "废标", "终止", "流标", "更正公告",
           "变更公告", "土地拍卖", "房产拍卖", "司法拍卖", "土地使用权拍卖"]

def is_auction(text):
    for kw in SKIP_KW:
        if kw in text:
            return False
    if "拍卖" not in text:
        return False
    for kw in P1_KW:
        if kw in text:
            return True
    # 含"拍卖"+"比选/遴选/磋商/询价/采购"
    if any(k in text for k in ["比选", "遴选", "磋商", "询价"]):
        return True
    # 含"拍卖机构"或"拍卖服务"
    if "拍卖机构" in text or "拍卖服务" in text:
        return True
    return False

def extract_info(text):
    now = datetime.now()
    deadlines = []
    for m in re.finditer(r'(\d{4})[年/-](\d{1,2})[月/-](\d{1,2})[日]?', text):
        try:
            d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), 23, 59)
            if d > now:
                deadlines.append(d)
        except: pass
    phones = list(set(re.findall(r'1[3-9]\d{9}', text) + re.findall(r'0\d{2,3}-\d{7,8}', text)))
    emails = list(set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)))
    contacts = list(set(re.findall(r'(?:联系人|项目联系人|经办人|被授权人)[：:]\s*(\S{2,6})', text)))
    return (
        max(deadlines).strftime("%Y-%m-%d") if deadlines else "未识别",
        "; ".join(phones[:5]), "; ".join(emails[:3]), "; ".join(contacts[:3])
    )

# ═══════════════════════════════
# 去重
# ═══════════════════════════════
SEEN_PATH = os.path.join(OUTDIR, "seen_urls.json")
def load_seen():
    if os.path.exists(SEEN_PATH):
        with open(SEEN_PATH) as f:
            return set(json.load(f).get("urls", []))
    return set()

def save_seen(seen):
    with open(SEEN_PATH, "w") as f:
        json.dump({"urls": list(seen), "updated": datetime.now().isoformat()}, f)

# ═══════════════════════════════
# 主流程
# ═══════════════════════════════
def search_bing(page, query):
    """用Playwright搜Bing，提取结果URL"""
    urls = set()
    try:
        q = query.replace(" ", "+")
        page.goto(f"https://www.bing.com/search?q={q}&setlang=zh-cn", wait_until="domcontentloaded", timeout=15000)
        time.sleep(1.5)
        results = page.evaluate("""() => {
            let links = [];
            // Bing: result titles are h2 > a
            document.querySelectorAll('h2 a[href], .b_title a[href], .b_caption a[href]').forEach(a => {
                let h = a.href;
                let t = (a.textContent || '').trim();
                if (h && t.length > 8 && h.startsWith('http')
                    && !h.includes('bing.com') && !h.includes('microsoft.com')
                    && !h.includes('go.microsoft.com')) {
                    links.push({title: t, href: h});
                }
            });
            if (links.length === 0) {
                // Fallback: grab all external links with enough text
                document.querySelectorAll('a[href]').forEach(a => {
                    let h = a.href;
                    let t = (a.textContent || '').trim();
                    if (h && t.length > 12 && h.startsWith('http')
                        && !h.includes('bing.com') && !h.includes('microsoft.com')) {
                        links.push({title: t, href: h});
                    }
                });
                // Dedup
                let seen = new Set();
                links = links.filter(l => { let k = l.href; if (seen.has(k)) return false; seen.add(k); return true; });
            }
            return links;
        }""")
        for r in results:
            if is_auction(r["title"]):
                urls.add(r["href"])
    except Exception as e:
        pass
    return urls

def verify_detail(page, url, title_hint=""):
    """打开详情页提取信息"""
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=12000)
        time.sleep(0.8)
        text = page.evaluate("() => (document.body || {}).innerText || ''")
        deadline, phone, email, contact = extract_info(text[:5000])
        # 已经过期的跳过
        if deadline != "未识别":
            try:
                dl = datetime.strptime(deadline, "%Y-%m-%d")
                if dl < datetime.now():
                    return None, "已过期"
            except: pass
        return {
            "deadline": deadline, "phone": phone, "email": email, "contact": contact,
            "title": title_hint, "url": url,
        }, "OK"
    except:
        return None, "页面不可达"

def run():
    print(f"拍卖公告搜索 — {datetime.now()}")
    seen = load_seen()
    all_results = []
    all_urls = set()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, locale="zh-CN")

        # Step 1: 搜索
        print(f"\n[1] 搜索 {len(QUERIES)} 个关键词...")
        for i, q in enumerate(QUERIES):
            urls = search_bing(page, q)
            new = urls - all_urls
            all_urls |= urls
            print(f"  [{i+1}] {q[:50]}... → {len(new)} 新链接")
            time.sleep(1)

        # 过滤已见过的
        fresh_urls = [u for u in all_urls if u not in seen]
        print(f"\n[2] 去重后: {len(fresh_urls)} 条待验证")

        # Step 2: 验证详情
        print(f"\n[3] 验证详情...")
        for i, url in enumerate(fresh_urls):
            result, status = verify_detail(page, url)
            if result:
                result["found_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
                all_results.append(result)
                seen.add(url)
                print(f"  [{status}] {result['title'][:60]}")
                print(f"       截止:{result['deadline']} 电话:{result['phone'][:30]}")
            time.sleep(1)

        browser.close()

    # Step 3: 保存
    save_seen(seen)
    all_results.sort(key=lambda x: x["deadline"])

    if all_results:
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        csv_path = os.path.join(OUTDIR, f"拍卖公告_{stamp}.csv")
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["title","url","deadline","phone","email","contact","found_at"])
            w.writeheader()
            w.writerows(all_results)
        json_path = os.path.join(OUTDIR, f"拍卖公告_{stamp}.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(all_results, f, ensure_ascii=False, indent=2)
        print(f"\n[4] 保存: {csv_path}")

    print(f"\n总计: {len(all_results)} 条进行中的拍卖公告")
    return all_results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--daily", action="store_true", help="定时任务模式")
    args = parser.parse_args()
    results = run()
    if args.daily and results:
        print(f"\n!!! 发现 {len(results)} 条新拍卖公告，请查看 !!!")
