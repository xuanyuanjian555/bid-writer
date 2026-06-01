"""
智能调度器 — 根据平台类型、历史产出、工作时间自适应调整抓取频率
"""

# ═══════════════════════════════════════════
# 自适应调度规则
# ═══════════════════════════════════════════
# 原则:
# 1. 工作时间密集、非工作时间稀疏
# 2. 有产出就加密、无产出就降频
# 3. 政府类平台只在工作日爬
# 4. 列表页先看有没有新条目，有才进详情
# 5. 需要登录的一律跳过

from datetime import datetime, time
from collections import defaultdict
import json
import os

class SmartScheduler:
    """自适应调度器"""

    def __init__(self, state_file="crawler_state.json"):
        self.state_file = state_file
        self.state = self._load_state()

    def _load_state(self):
        """加载历史状态"""
        if os.path.exists(self.state_file):
            with open(self.state_file, "r", encoding="utf-8") as f:
                return json.load(f)
        return {
            "platform_stats": {},      # 每个平台的统计数据
            "last_run": {},            # 上次抓取时间
            "total_found": 0,
            "started_at": datetime.now().isoformat(),
        }

    def save_state(self):
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    def now(self):
        return datetime.now()

    # ── 时间判断 ──
    def is_work_day(self):
        """是否工作日（周一到周五）"""
        return self.now().weekday() < 5

    def is_work_hour(self):
        """是否工作时间（8:00-18:00）"""
        h = self.now().hour
        return 8 <= h < 18

    def is_peak_hour(self):
        """是否公告发布高峰时段（9:00-11:00, 14:00-17:00）"""
        h = self.now().hour
        return (9 <= h < 11) or (14 <= h < 17)

    # ── 平台分类 ──
    PLATFORM_CATEGORIES = {
        # 政府类 — 工作日工作时间更新
        "government": {
            "include": ["政府采购", "公共资源交易", "政务公开", "政务服务"],
            "base_interval": 2,       # 基础间隔(小时)
            "peak_interval": 1,       # 高峰期间隔
            "off_peak_interval": 4,   # 非工作时间
            "weekend": False,         # 周末不跑
        },
        # 行业协会/专业平台 — 偶尔更新
        "industry": {
            "include": ["行业协会", "拍卖平台"],
            "base_interval": 4,
            "peak_interval": 2,
            "off_peak_interval": 8,
            "weekend": True,
        },
        # 高校官网 — 发布频率低，集中在工作日白天
        "university": {
            "include": ["高校官网"],
            "base_interval": 3,
            "peak_interval": 2,
            "off_peak_interval": 12,
            "weekend": False,
        },
        # 聚合平台 — 实时更新
        "aggregator": {
            "include": ["招标投标", "招标聚合", "电子招标"],
            "base_interval": 2,
            "peak_interval": 1,
            "off_peak_interval": 6,
            "weekend": True,
        },
    }

    def classify_platform(self, platform_type):
        """根据类型判断平台类别"""
        for cat_name, cat_info in self.PLATFORM_CATEGORIES.items():
            for keyword in cat_info["include"]:
                if keyword in platform_type:
                    return cat_name
        return "industry"  # 默认

    def should_crawl(self, platform_name, platform_type):
        """
        判断是否应该抓取该平台
        返回: (should_crawl: bool, reason: str)
        """
        cat = self.classify_platform(platform_type)
        rules = self.PLATFORM_CATEGORIES[cat]

        # 1. 周末检查
        if not self.is_work_day() and not rules["weekend"]:
            # 但如果有历史产出，周末也跑一次
            stats = self.state["platform_stats"].get(platform_name, {})
            if stats.get("total_found", 0) == 0:
                return False, "周末且历史无产出，跳过"

        # 2. 时间段计算间隔
        if self.is_peak_hour():
            interval = rules["peak_interval"]
        elif self.is_work_hour():
            interval = rules["base_interval"]
        else:
            interval = rules["off_peak_interval"]

        # 3. 根据历史产出调整间隔
        stats = self.state["platform_stats"].get(platform_name, {})
        hit_rate = stats.get("hits_per_run", 0)

        if hit_rate > 3:
            interval = max(0.5, interval * 0.5)   # 高产平台，加密到半小时
        elif hit_rate > 1:
            interval = max(1, interval * 0.7)      # 有产出，适当加密
        elif hit_rate == 0 and stats.get("runs", 0) > 10:
            interval = min(24, interval * 3)        # 长期无产出，拉长间隔

        # 4. 检查上次运行时间
        last = self.state["last_run"].get(platform_name)
        if last:
            last_time = datetime.fromisoformat(last)
            elapsed = (self.now() - last_time).total_seconds() / 3600
            if elapsed < interval:
                return False, f"距上次运行仅{elapsed:.1f}小时({interval}h间隔)"

        return True, f"间隔{interval}h (类别:{cat})"

    def record_result(self, platform_name, found_count, errors=0):
        """记录抓取结果，用于自适应调整"""
        stats = self.state["platform_stats"].setdefault(platform_name, {
            "total_found": 0,
            "runs": 0,
            "hits_per_run": 0,
            "errors": 0,
            "last_found": None,
        })

        stats["runs"] += 1
        stats["total_found"] += found_count
        stats["errors"] += errors
        stats["hits_per_run"] = stats["total_found"] / max(stats["runs"], 1)

        if found_count > 0:
            stats["last_found"] = self.now().isoformat()

        self.state["last_run"][platform_name] = self.now().isoformat()
        self.state["total_found"] = sum(
            s["total_found"] for s in self.state["platform_stats"].values()
        )

    def get_report(self):
        """生成统计报告"""
        lines = ["\n📊 抓取统计报告", "=" * 50]
        for name, stats in sorted(
            self.state["platform_stats"].items(),
            key=lambda x: x[1]["total_found"],
            reverse=True,
        ):
            bar = "█" * min(20, stats["total_found"])
            lines.append(
                f"  {name[:20]:<20} 产出:{stats['total_found']:>4}条 "
                f"命中率:{stats['hits_per_run']:.1f}/次  {bar}"
            )
        lines.append(f"\n  总计: {self.state['total_found']} 条")
        return "\n".join(lines)


# ═══════════════════════════════════════════
# 拍卖行业工作流理解
# ═══════════════════════════════════════════
"""
拍卖公司获取客户的完整路径:

【路径A — 主动比选/招标(我们监控的目标)】
  高校/医院/国企需要处置国有资产
    → 在官网/公共平台发布"拍卖代理机构比选/遴选/竞争性磋商"公告
    → 拍卖公司看到公告 → 准备资质文件 → 报名
    → 参加比选 → 入围/中标 → 获得委托

【路径B — 被动委托(关系驱动)】
  单位有资产处置需求 → 内部推荐或熟人介绍拍卖公司 → 直接委托

【路径C — 平台入驻(被动接单)】
  拍卖公司在冀政服/中拍平台入驻 → 单位在平台发布拍卖需求
    → 平台匹配拍卖公司 → 接单

我们爬虫聚焦路径A — 这是可自动化且有明确ROI的路径。

关键认知:
1. "比选"不等于"招标" — 比选更简单，通常只需提交申请书+资质
2. 公告发布窗口 — 大部分在周二到周四的9:00-11:00发布
3. 报名窗口短 — 通常只有3-5个工作日，必须快速响应
4. 高校公告集中在: 国资处网站 > 校园网主页 > 公共平台
5. 医院公告: 更依赖招标代理公司发布，而非自己官网
6. 国企公告: 在公共资源交易平台 + 自家官网同时发
7. 拍卖比选公告不会出现在"中国政府采购网" — 比选不是政府采购
8. 最关键的来源: 高校国资处网站 + 公共资源交易平台 + 招标投标平台

所以我们的策略应该是:
  - 高频: 已证实有产出的高校 + 河北省公共资源交易中心 + hebeieb
  - 中频: 其他高校 + 中拍平台 + 冀政服
  - 低频: 聚合平台 + 军队采购
  - 跳过: 需要登录的、纯商业招标平台的付费内容
"""
