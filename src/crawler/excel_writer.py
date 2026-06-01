"""
Excel 输出 — 将抓取结果写入 Excel 文件
"""
import os
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    openpyxl = None


# 表头
HEADERS = [
    "序号", "优先级", "匹配关键词",
    "公告标题", "发布平台", "发布单位",
    "发布日期", "公告链接",
    "联系人", "联系电话", "联系邮箱",
    "报名方式", "报名截止时间",
    "地址", "备注",
]

# 优先级颜色
PRIORITY_COLORS = {
    1: PatternFill(start_color="FF6B6B", end_color="FF6B6B", fill_type="solid"),  # 红色 - 马上报名
    2: PatternFill(start_color="FFD93D", end_color="FFD93D", fill_type="solid"),  # 黄色 - 人工判断
    3: PatternFill(start_color="6BCB77", end_color="6BCB77", fill_type="solid"),  # 绿色 - 参考
}


class ExcelWriter:
    """写入抓取结果到 Excel"""

    def __init__(self, output_dir=None):
        if openpyxl is None:
            raise ImportError("请安装 openpyxl: pip install openpyxl")

        self.output_dir = output_dir or "output"
        os.makedirs(self.output_dir, exist_ok=True)

    def write(self, announcements, filename=None):
        """写入公告列表到 Excel"""
        if not filename:
            filename = f"招标信息_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"

        filepath = os.path.join(self.output_dir, filename)

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "招标公告"

        # ── 表头 ──
        header_font = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
        header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for col, header in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_align

        # ── 数据行 ──
        data_font = Font(name="微软雅黑", size=10)
        data_align = Alignment(vertical="center", wrap_text=True)
        link_font = Font(name="微软雅黑", size=10, color="0563C1", underline="single")

        for i, ann in enumerate(announcements, 1):
            row = i + 1
            values = [
                i,  # 序号
                ann.get("priority", 0),
                ann.get("matched_keyword", ""),
                ann.get("title", ""),
                ann.get("platform", ""),
                ann.get("publisher", ""),
                ann.get("date", ""),
                ann.get("url", ""),
                ann.get("contact_name", ""),
                ann.get("phone", ""),
                ann.get("email", ""),
                ann.get("registration_method", ""),
                ann.get("deadline", ""),
                ann.get("address", ""),
                ann.get("notes", ""),
            ]

            for col, value in enumerate(values, 1):
                cell = ws.cell(row=row, column=col, value=value)
                cell.font = data_font
                cell.alignment = data_align

            # 链接列高亮
            if ann.get("url"):
                ws.cell(row=row, column=8).font = link_font

            # 优先级行着色
            priority = ann.get("priority", 0)
            if priority in PRIORITY_COLORS:
                ws.cell(row=row, column=2).fill = PRIORITY_COLORS[priority]

        # ── 列宽 ──
        col_widths = [6, 8, 18, 40, 16, 20, 14, 45, 10, 18, 22, 10, 18, 30, 20]
        for col, width in enumerate(col_widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = width

        # ── 冻结首行 ──
        ws.freeze_panes = "A2"

        # ── 自动筛选 ──
        ws.auto_filter.ref = f"A1:O{len(announcements) + 1}"

        # ── 摘要统计行 ──
        summary_row = len(announcements) + 3
        ws.cell(row=summary_row, column=1, value="统计").font = Font(name="微软雅黑", size=10, bold=True)
        ws.cell(row=summary_row + 1, column=1, value=f"P1(自动报名): {sum(1 for a in announcements if a.get('priority')==1)}").font = data_font
        ws.cell(row=summary_row + 2, column=1, value=f"P2(人工判断): {sum(1 for a in announcements if a.get('priority')==2)}").font = data_font
        ws.cell(row=summary_row + 3, column=1, value=f"P3(参考信息): {sum(1 for a in announcements if a.get('priority')==3)}").font = data_font
        ws.cell(row=summary_row + 4, column=1, value=f"总计: {len(announcements)}").font = Font(name="微软雅黑", size=10, bold=True)

        wb.save(filepath)
        print(f"Excel 已保存: {filepath}")
        return filepath
