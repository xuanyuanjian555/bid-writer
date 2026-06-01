"""
关键词匹配 — 三级优先级过滤
"""
import re
from .config import (
    KEYWORDS_PRIORITY_1,
    KEYWORDS_PRIORITY_2,
    KEYWORDS_PRIORITY_3,
    EXCLUDE_KEYWORDS,
)


class KeywordMatcher:
    """公告标题/内容关键词匹配器"""

    @staticmethod
    def match_priority(title, content=""):
        """
        匹配关键词并返回优先级
        返回: (priority, matched_keyword)
          priority 0 = 不匹配
          priority 1 = 拍卖比选（自动报名）
          priority 2 = 拍卖相关（人工判断）
          priority 3 = 拍卖信息（参考）
        """
        text = f"{title} {content}"

        # 先检查排除词
        for ex in EXCLUDE_KEYWORDS:
            if all(kw in text for kw in ex.split()):
                return 0, None

        # P1: 精确匹配
        for kw in KEYWORDS_PRIORITY_1:
            if " " in kw:
                # 多词组合，全部匹配才算
                parts = kw.split()
                if all(p in text for p in parts):
                    return 1, kw
            else:
                if kw in text:
                    return 1, kw

        # P2: 拍卖+比选相关
        for kw in KEYWORDS_PRIORITY_2:
            if " " in kw:
                parts = kw.split()
                if all(p in text for p in parts):
                    return 2, kw
            else:
                if kw in text:
                    return 2, kw

        # P3: 含拍卖的一般公告
        for kw in KEYWORDS_PRIORITY_3:
            if " " in kw:
                parts = kw.split()
                if all(p in text for p in parts):
                    return 3, kw
            else:
                if kw in text:
                    return 3, kw

        return 0, None

    @staticmethod
    def extract_registration_info(text):
        """
        从公告全文提取报名相关段落
        返回包含报名信息的文本片段列表
        """
        from .config import REGISTRATION_KEYWORDS

        lines = text.split("\n")
        relevant_lines = []
        capture = False

        for i, line in enumerate(lines):
            line_stripped = line.strip()
            if not line_stripped:
                continue

            # 检测报名相关关键词行
            for rk in REGISTRATION_KEYWORDS:
                if rk in line_stripped:
                    capture = True
                    relevant_lines.append(line_stripped)
                    # 捕获后续几行
                    for j in range(i + 1, min(i + 8, len(lines))):
                        if lines[j].strip():
                            relevant_lines.append(lines[j].strip())
                    break

        return "\n".join(relevant_lines) if relevant_lines else ""
