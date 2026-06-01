#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
每日监控脚本 — 直接扫公告列表页，不走搜索引擎
只找拍卖机构比选/遴选/采购公告
用法: python monitor.py         # 单次运行
      python monitor.py --daily # 定时任务(有新公告才输出)
"""
import sys, os, re, json, time, csv
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Optional notification support
try:
    from notifier import (
        EmailConfig, WebhookConfig, send_email, send_webhook, format_bid_alert,
    )
    HAS_NOTIFIER = True
except ImportError:
    HAS_NOTIFIER = False

OUTDIR = "output/爬虫结果"
os.makedirs(OUTDIR, exist_ok=True)

# ═══════════════════════════════
# 监控目标 — 已知可访问的公告列表页
# ═══════════════════════════════
TARGETS = [
    # 河北省公共资源交易大厅（拍卖公告列表）
    {
        "name": "河北省公共资源-拍卖公告",
        "url": "http://szj.hebei.gov.cn/hbjyzx/jydt/001002/001002004/",
        "link_filter": "a[href*='001002004001']",
    },
    # 河北省公共资源交易大厅（全省汇总）
    {
        "name": "河北省公共资源-交易大厅",
        "url": "http://szj.hebei.gov.cn/hbggfwpt/jydt/salesPlat.html",
        "link_filter": "a[href*='jydt/003001']",
    },
    # 河北招标投标公共服务平台
    {
        "name": "河北招标投标平台",
        "url": "http://www.hebeieb.com/",
        "link_filter": "a[href*='detail.do'], a[href*='infogk']",
    },
    # 中拍平台
    {
        "name": "中拍平台",
        "url": "https://paimai.caa123.org.cn/pages/notice/notice_list.html",
        "link_filter": "a[href*='notice/item'], a[href*='notice/notice']",
    },
    # 河北产权市场
    {
        "name": "河北产权市场",
        "url": "https://www.hebaee.cn/",
        "link_filter": "a[href*='projectDetail'], a[href*='project']",
    },
]

# ═══════════════════════════════
# 只匹配拍卖比选/遴选/采购
# ═══════════════════════════════
AUCTION_KW = [
    "拍卖机构", "拍卖代理", "拍卖服务", "选取拍卖",
    "拍卖 比选", "拍卖 遴选", "拍卖 磋商", "拍卖 询价",
    "拍卖 采购", "拍卖 招标",
]
SKIP_KW = ["成交", "中标", "结果", "废标", "终止", "流标",
           "更正", "变更", "土地", "房产", "司法"]

def is_auction(text):
    for kw in SKIP_KW:
        if kw in text:
            return False
    if "拍卖" not in text:
        return False
    for kw in AUCTION_KW:
        if " " in kw:
            if all(k in text for k in kw.split()):
                return True
        elif kw in text:
            return True
    return False

def extract_info(text):
    now = datetime.now()
    deadlines = []
    for m in re.finditer(r'(\d{4})[年/-](\d{1,2})[月/-](\d{1,2})[日]?', text):
        try:
            d = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), 23, 59)
            if d > now: deadlines.append(d)
        except: pass
    phones = list(set(re.findall(r'1[3-9]\d{9}', text) + re.findall(r'0\d{2,3}-\d{7,8}', text)))
    emails = list(set(re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)))
    contacts = list(set(re.findall(r'(?:联系人|项目联系人|经办人)[：:]\s*(\S{2,6})', text)))
    return (
        max(deadlines).strftime("%Y-%m-%d") if deadlines else "?",
        "; ".join(phones[:5]), "; ".join(emails[:3]), "; ".join(contacts[:3])
    )

# ═══════════════════════════════
# 去重
# ═══════════════════════════════
SEEN_PATH = os.path.join(OUTDIR, "seen_urls.json")
def load_seen():
    if os.path.exists(SEEN_PATH):
        with open(SEEN_PATH) as f: return set(json.load(f).get("urls", []))
    return set()

def save_seen(s):
    os.makedirs(OUTDIR, exist_ok=True)
    with open(SEEN_PATH, "w") as f: json.dump({"urls": list(s), "updated": datetime.now().isoformat()}, f)

# ═══════════════════════════════
# 主流程
# ═══════════════════════════════
def run():
    print(f"拍卖公告监控 — {datetime.now()}")
    seen = load_seen()
    results = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--no-sandbox",
            "--disable-blink-features=AutomationControlled"])
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            viewport={"width": 1920, "height": 1080}, locale="zh-CN")
        page = context.new_page()

        for t in TARGETS:
            name, url, sel = t["name"], t["url"], t["link_filter"]
            print(f"\n  {name}")
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
            except TimeoutError:
                try:
                    page.goto(url, wait_until="load", timeout=10000)
                except:
                    print(f"    [超时]")
                    continue
            except Exception as e:
                print(f"    [不可达] {type(e).__name__}")
                continue
            time.sleep(2)

            links = page.evaluate(f"""(sel) => {{
                let r = [];
                try {{
                    document.querySelectorAll(sel).forEach(a => {{
                        let h = a.href || '';
                        let t = (a.textContent || '').trim();
                        if (h && t.length > 6) r.push({{title: t, href: h}});
                    }});
                }} catch(e) {{}}
                if (r.length === 0) {{
                    document.querySelectorAll('a[href]').forEach(a => {{
                        let h = a.href; let t = a.textContent.trim();
                        if (h && t.length > 6 && h.startsWith('http')) r.push({{title: t, href: h}});
                    }});
                }}
                return r;
            }}""", sel)

            # 过滤拍卖相关
            auction = []
            for l in links:
                if not is_auction(l["title"]):
                    continue
                if l["href"] not in seen:
                    auction.append(l)

            print(f"    拍卖相关: {len(auction)} 条新公告")

            # 验证详情
            for l in auction[:10]:
                try:
                    page.goto(l["href"], wait_until="domcontentloaded", timeout=10000)
                    time.sleep(0.8)
                    text = page.evaluate("() => (document.body || {}).innerText || ''")
                    dl, ph, em, ct = extract_info(text[:5000])
                    # 跳过已过期
                    if dl != "?":
                        try:
                            if datetime.strptime(dl, "%Y-%m-%d") < datetime.now():
                                print(f"      [过期] {l['title'][:50]}")
                                seen.add(l["href"])
                                continue
                        except: pass

                    results.append({
                        "source": name, "title": l["title"][:120], "url": l["href"],
                        "deadline": dl, "phone": ph, "email": em, "contact": ct,
                        "found_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    })
                    seen.add(l["href"])
                    print(f"      [进行中] {l['title'][:50]} 截止:{dl}")
                except Exception as e:
                    pass
                time.sleep(0.5)

        browser.close()

    save_seen(seen)
    results.sort(key=lambda x: x["deadline"])

    if results:
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        csv_path = os.path.join(OUTDIR, f"拍卖公告_{stamp}.csv")
        with open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["source","title","url","deadline","phone","email","contact","found_at"])
            w.writeheader(); w.writerows(results)
        json_path = csv_path.replace(".csv", ".json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\n!! {len(results)} 条新拍卖公告 -> {csv_path}")

        # Send notifications if configured
        if HAS_NOTIFIER:
            _send_alerts(results)
    else:
        print(f"\n本轮无新拍卖公告")

    return results


def _send_alerts(results: list[dict]):
    """Send notifications about new announcements via configured channels."""
    # Check for webhook config in data directory
    config_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "data", "notify_config.json"
    )
    if not os.path.exists(config_path):
        return

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception:
        return

    # Build alert content
    lines_md = []
    for i, r in enumerate(results[:10], 1):
        lines_md.append(
            f"{i}. **{r['title'][:60]}**\n"
            f"   - 来源：{r['source']}\n"
            f"   - 截止：{r['deadline']}\n"
            f"   - 电话：{r.get('phone', '未识别')}\n"
            f"   - [查看详情]({r['url']})\n"
        )

    today = datetime.now().strftime("%Y-%m-%d")
    title = f"拍卖比选公告日报 — {today}（{len(results)} 条）"
    content_md = "\n".join(lines_md)

    # Send via webhook (Feishu/DingTalk/WeChat)
    webhook_url = config.get("webhook_url", "")
    bot_type = config.get("bot_type", "feishu")
    if webhook_url:
        try:
            send_webhook(WebhookConfig(url=webhook_url, bot_type=bot_type), title, content_md)
            print("  [通知] Webhook 已发送")
        except Exception as e:
            print(f"  [通知失败] {e}")

    # Send via email
    email_cfg = config.get("email", {})
    if email_cfg.get("sender_email"):
        try:
            send_email(
                EmailConfig(
                    smtp_host=email_cfg.get("smtp_host", "smtp.qq.com"),
                    smtp_port=email_cfg.get("smtp_port", 587),
                    sender_email=email_cfg["sender_email"],
                    sender_password=email_cfg.get("sender_password", ""),
                    receiver_emails=email_cfg.get("receiver_emails", []),
                ),
                title,
                content_md.replace("\n", "<br>"),
            )
            print("  [通知] 邮件已发送")
        except Exception as e:
            print(f"  [邮件失败] {e}")


if __name__ == "__main__":
    run()
