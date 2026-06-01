#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
八爪鱼导出数据处理管道
输入: 八爪鱼导出的CSV
输出: 过滤后的活跃招标信息Excel
核心逻辑:
  1. 读取八爪鱼CSV
  2. 提取公告里的截止日期/报名截止时间
  3. 过滤已过期的 → 只保留"进行中"
  4. 去重（已见过的URL不再收录）
  5. 关键词匹配 → 三级优先级
  6. 提取联系人/电话/邮箱
  7. 输出Excel + 推送通知
"""

import sys, os, re, json, csv
from datetime import datetime, date
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    print("pip install openpyxl")
    sys.exit(1)

# ═══════════════════════════════════════
# 日期提取规则
# ═══════════════════════════════════════
DEADLINE_PATTERNS = [
    # 报名截止
    r'报名截止(?:时间|日期)?[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{0,2}:?\d{0,2})',
    r'报名时间[：:].*?至\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
    # 比选文件获取截止
    r'(?:比选|询比|磋商)文件(?:获取|发售)截止[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
    r'文件获取时间[：:].*?至\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
    # 投标/响应文件截止
    r'(?:递交截止|响应截止|投标截止|提交截止)(?:时间|日期)?[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{0,2}:?\d{0,2})',
    r'(?:开标|比选)(?:时间|日期)[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)',
    # 自由日期（公告里的一般日期）
    r'(\d{4}年\d{1,2}月\d{1,2}[日]?\s*\d{0,2}[:：]\d{2})',
]

# 关键词配置
KEYWORDS_P1 = [
    "拍卖代理机构比选", "拍卖代理机构遴选", "拍卖机构比选", "拍卖机构遴选",
    "拍卖服务机构采购", "抽签选定拍卖代理", "拍卖中介服务采购预告",
]
KEYWORDS_P2 = [
    "拍卖 比选", "拍卖 竞争性磋商", "拍卖 招标", "拍卖服务 采购",
    "国有资产 拍卖机构", "处置 拍卖 比选", "房屋租赁权拍卖 比选",
]
EXCLUDE_KW = ["成交公告", "结果公告", "中标公告", "土地拍卖", "房产拍卖", "司法拍卖", "车辆拍卖", "艺术品拍卖"]


def extract_deadline(text):
    """从公告文本中提取截止日期"""
    if not text:
        return None

    for pat in DEADLINE_PATTERNS:
        m = re.search(pat, text)
        if m:
            date_str = m.group(1)
            # 尝试多种日期格式
            for fmt in [
                "%Y年%m月%d日 %H:%M", "%Y年%m月%d日%H:%M",
                "%Y年%m月%d日", "%Y-%m-%d %H:%M", "%Y-%m-%d",
                "%Y/%m/%d %H:%M", "%Y/%m/%d",
            ]:
                try:
                    return datetime.strptime(date_str.strip(), fmt).date()
                except ValueError:
                    continue
    return None


def is_expired(deadline_date, buffer_days=0):
    """判断是否已过期（可加缓冲天数）"""
    if deadline_date is None:
        return False  # 无法判断的保留，人工确认
    return deadline_date < date.today() - date.resolution * buffer_days


def is_excluded(title):
    """检查标题是否应该排除"""
    for kw in EXCLUDE_KW:
        if kw in title:
            return True
    return False


def match_priority(title):
    """关键词匹配 → 优先级"""
    for kw in KEYWORDS_P1:
        if " " in kw:
            parts = kw.split()
            if all(p in title for p in parts):
                return 1, kw
        elif kw in title:
            return 1, kw

    for kw in KEYWORDS_P2:
        if " " in kw:
            parts = kw.split()
            if all(p in title for p in parts):
                return 2, kw
        elif kw in title:
            return 2, kw

    return 3, "含拍卖相关信息"


def extract_contacts(text):
    """提取联系信息"""
    result = {"phone": [], "email": [], "contact": []}

    if not text:
        return result

    # 手机号
    phones = re.findall(r'1[3-9]\d{9}', text)
    result["phone"].extend(phones)

    # 座机
    landlines = re.findall(r'0\d{2,3}-\d{7,8}', text)
    result["phone"].extend(landlines)

    # 邮箱
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    result["email"].extend(emails)

    # 联系人
    contacts = re.findall(r'(?:联系人|项目联系人|经办人)[：:]\s*(\S{2,4})', text)
    result["contact"].extend(contacts)

    # 去重
    for k in result:
        result[k] = list(dict.fromkeys(result[k]))

    return result


# ═══════════════════════════════════════
# 去重数据库（基于文件记录）
# ═══════════════════════════════════════
class DedupDB:
    """简单文件去重，记录已见过的URL"""

    def __init__(self, db_path="output/seen_urls.json"):
        self.db_path = db_path
        self.seen = self._load()

    def _load(self):
        if os.path.exists(self.db_path):
            with open(self.db_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return set(data.get("urls", []))
        return set()

    def save(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        with open(self.db_path, "w", encoding="utf-8") as f:
            json.dump({"urls": list(self.seen), "updated": datetime.now().isoformat()}, f, ensure_ascii=False)

    def is_new(self, url):
        return url not in self.seen

    def mark_seen(self, url):
        self.seen.add(url)

    def mark_batch(self, urls):
        self.seen.update(urls)


# ═══════════════════════════════════════
# 主处理管道
# ═══════════════════════════════════════
def process_csv(input_csv, output_dir="output/爬虫结果"):
    """处理八爪鱼导出的CSV"""
    os.makedirs(output_dir, exist_ok=True)

    rows = []
    with open(input_csv, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    print(f"读取 {len(rows)} 条原始记录")

    dedup = DedupDB()
    results = []
    expired_count = 0
    dup_count = 0
    excluded_count = 0

    for row in rows:
        title = row.get("标题", row.get("title", row.get("公告标题", "")))
        url = row.get("链接", row.get("url", row.get("公告链接", row.get("原文链接", ""))))
        full_text = row.get("内容", row.get("content", row.get("全文", "")))
        pub_date = row.get("发布日期", row.get("date", row.get("发布时间", "")))
        source = row.get("来源", row.get("source", row.get("平台", "")))

        # ── 1. 排除判断 ──
        if is_excluded(title):
            excluded_count += 1
            continue

        # ── 2. 去重 ──
        if url and not dedup.is_new(url):
            dup_count += 1
            continue

        # ── 3. 日期过滤 ──
        text_to_search = f"{title} {full_text}"
        deadline = extract_deadline(text_to_search)
        if deadline and is_expired(deadline):
            expired_count += 1
            continue

        # ── 4. 关键词匹配 ──
        priority, matched_kw = match_priority(f"{title} {full_text}")

        # ── 5. 提取联系方式 ──
        contacts = extract_contacts(full_text)

        results.append({
            "title": title,
            "url": url,
            "source": source,
            "pub_date": pub_date,
            "deadline": str(deadline) if deadline else "未识别",
            "priority": priority,
            "matched_kw": matched_kw,
            "phone": "; ".join(contacts["phone"]),
            "email": "; ".join(contacts["email"]),
            "contact": "; ".join(contacts["contact"]),
            "status": "进行中" if not deadline else ("已过期" if is_expired(deadline) else "进行中"),
        })

        if url:
            dedup.mark_seen(url)

    dedup.save()

    # ── 排序：优先级 > 截止日期 ──
    results.sort(key=lambda x: (x["priority"], str(x.get("deadline", "9999"))))

    print(f"过滤结果:")
    print(f"  排除(成交/土地等): {excluded_count} 条")
    print(f"  去重: {dup_count} 条")
    print(f"  已过期: {expired_count} 条")
    print(f"  有效公告: {len(results)} 条")

    # ── 输出Excel ──
    if results:
        write_excel(results, os.path.join(output_dir, f"招标信息_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"))

    return results


def write_excel(results, filepath):
    """写入Excel"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "招标公告"

    headers = ["序号", "优先级", "状态", "匹配关键词",
               "公告标题", "来源平台", "发布日期", "截止日期",
               "联系人", "电话", "邮箱", "原文链接"]

    # 表头样式
    hfont = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
    hfill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
    dfont = Font(name="微软雅黑", size=10)

    for col, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=col, value=h)
        c.font = hfont
        c.fill = hfill
        c.alignment = Alignment(horizontal="center", vertical="center")

    # 优先级颜色
    pcolors = {
        1: PatternFill(start_color="FF6B6B", end_color="FF6B6B", fill_type="solid"),
        2: PatternFill(start_color="FFD93D", end_color="FFD93D", fill_type="solid"),
        3: PatternFill(start_color="6BCB77", end_color="6BCB77", fill_type="solid"),
    }

    for i, r in enumerate(results, 1):
        vals = [i, r["priority"], r["status"], r["matched_kw"],
                r["title"], r["source"], r["pub_date"], r["deadline"],
                r["contact"], r["phone"], r["email"], r["url"]]
        for col, val in enumerate(vals, 1):
            c = ws.cell(row=i + 1, column=col, value=val)
            c.font = dfont
            c.alignment = Alignment(vertical="center", wrap_text=(col >= 4))
            if r["priority"] in pcolors:
                ws.cell(row=i + 1, column=2).fill = pcolors[r["priority"]]

    # 列宽
    for col, w in enumerate([5, 6, 8, 15, 40, 16, 12, 14, 8, 18, 22, 45], 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = w

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:L{len(results) + 1}"

    # 统计行
    sr = len(results) + 3
    ws.cell(row=sr, column=1, value="统计").font = Font(name="微软雅黑", size=10, bold=True)
    p1 = sum(1 for r in results if r["priority"] == 1)
    p2 = sum(1 for r in results if r["priority"] == 2)
    p3 = sum(1 for r in results if r["priority"] == 3)
    active = sum(1 for r in results if r["status"] == "进行中")
    ws.cell(row=sr + 1, column=1, value=f"P1(自动报名): {p1}").font = dfont
    ws.cell(row=sr + 2, column=1, value=f"P2(人工判断): {p2}").font = dfont
    ws.cell(row=sr + 3, column=1, value=f"P3(参考信息): {p3}").font = dfont
    ws.cell(row=sr + 4, column=1, value=f"进行中: {active} / 总计: {len(results)}").font = Font(name="微软雅黑", size=10, bold=True)

    wb.save(filepath)
    print(f"Excel已保存: {filepath}")


# ═══════════════════════════════════════
# 命令行
# ═══════════════════════════════════════
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python process_bids.py <八爪鱼导出文件.csv>")
        print("示例: python process_bids.py output/raw/bazhuayu_export.csv")
        sys.exit(1)

    process_csv(sys.argv[1])
