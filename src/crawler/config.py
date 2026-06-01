"""
爬虫配置 — 经过WebSearch验证的监控平台列表
"""

# ═══════════════════════════════════════════
# 监控平台（已验证URL）
# ═══════════════════════════════════════════
PLATFORMS = [
    # ── 国家/省级政府采购平台 ──
    {
        "name": "中国政府采购网",
        "url": "http://www.ccgp.gov.cn/",
        "search_url": "http://www.ccgp.gov.cn/cggg/dfgg/",
        "detail_pattern": "http://www.ccgp.gov.cn/cggg/dfgg/{type}/{date}/{id}.htm",
        "type": "政府采购",
        "region": "全国",
        "note": "有数据接口规范v1.0，/cggg/dfgg/ 可浏览各省公告",
    },
    {
        "name": "河北省政府采购网",
        "url": "http://www.ccgp-hebei.gov.cn/",
        "search_url": "http://www.ccgp-hebei.gov.cn/province/cggg/",
        "type": "政府采购",
        "region": "河北省",
    },

    # ── 公共资源交易平台 ──
    {
        "name": "河北省公共资源交易中心",
        "url": "http://ggzy.hebei.gov.cn/",
        "search_url": "http://ggzy.hebei.gov.cn/hbjyzx/jydt/001002/001002004/",
        "detail_pattern": "http://ggzy.hebei.gov.cn/hbjyzx/jydt/001002/001002004/001002004001/{date}/{id}.html",
        "type": "公共资源交易",
        "region": "河北省",
        "note": "主体库注册: publicservice.hebpr.gov.cn",
    },
    {
        "name": "石家庄市公共资源交易中心",
        "url": "http://sjz.hebpr.gov.cn/",
        "search_url": "http://sjz.hebpr.gov.cn/jyxx/",
        "type": "公共资源交易",
        "region": "石家庄市",
    },

    # ── 招标投标平台 ──
    {
        "name": "河北省招标投标公共服务平台",
        "url": "http://www.hebeieb.com/",
        "search_url": "http://www.hebeieb.com/infogk/",
        "detail_pattern": "http://www.hebeieb.com/infogk/detail.do?categoryid=101103&infoid={id}",
        "type": "招标投标",
        "region": "河北省",
    },
    {
        "name": "中国招标投标公共服务平台",
        "url": "https://www.cebpubservice.com/",
        "search_url": "https://www.cebpubservice.com/search/",
        "type": "招标投标",
        "region": "全国",
    },

    # ── 拍卖专业平台 ──
    {
        "name": "中拍平台",
        "url": "https://paimai.caa123.org.cn/",
        "search_url": "https://paimai.caa123.org.cn/pages/notice/notice_list.html",
        "detail_pattern": "https://paimai.caa123.org.cn/pages/notice/item.html?id={id}",
        "type": "拍卖平台",
        "region": "全国",
        "note": "中国拍卖行业协会官方平台，AJAX分页",
    },
    {
        "name": "冀政政务服务拍卖平台",
        "url": "http://www.jizheng.org.cn/",
        "search_url": "http://www.jizheng.org.cn/TPBidder-cs/tbrweb/index",
        "type": "拍卖平台",
        "region": "河北省",
        "note": "2026年3月起使用河北省公共资源交易中心主体库账号登录",
    },
    {
        "name": "河北省拍卖行业协会",
        "url": "http://www.hebaa.cn/",
        "search_url": "http://www.hebaa.cn/newslist.html",
        "detail_pattern": "http://www.hebaa.cn/newsdetail-{id}.html",
        "type": "行业协会",
        "region": "河北省",
        "note": "发布冀政政务服务平台相关通知及行业公告",
    },

    # ── 军队采购 ──
    {
        "name": "军队采购网",
        "url": "http://www.plap.cn/",
        "search_url": "http://www.plap.cn/index/search.html",
        "type": "军队采购",
        "region": "全国",
        "note": "部队医院招标，用HTTP不用HTTPS",
    },

    # ── 政务公开 ──
    {
        "name": "河北省政务服务网",
        "url": "http://szj.hebei.gov.cn/",
        "search_url": "http://szj.hebei.gov.cn/zwgk/002003/002003002/catalogue.html",
        "type": "政务公开",
        "region": "河北省",
    },

    # ── 行业/招标聚合平台 ──
    {
        "name": "中国招标与采购网",
        "url": "https://www.zbytb.com/",
        "search_url": "https://www.zbytb.com/s-zb-{keyword}.html",
        "type": "招标聚合",
        "region": "全国",
    },
    {
        "name": "千里马招标网",
        "url": "https://www.qianlima.com/",
        "search_url": "https://www.qianlima.com/",
        "type": "招标聚合",
        "region": "全国",
        "note": "需带搜索参数访问",
    },
    {
        "name": "招采进宝电子招标投标交易平台",
        "url": "https://china.zcjb.com.cn/",
        "search_url": "https://china.zcjb.com.cn/cms/china/webfile/detail/index.html",
        "type": "电子招标",
        "region": "全国",
        "note": "河北科技工程职业技术大学等项目在此发布",
    },
]

# ═══════════════════════════════════════════
# 高校官网模式（逐校爬取）
# ═══════════════════════════════════════════
# 公告通常发布在：国资处 / 后勤管理处 / 校园网公告栏
UNIVERSITY_URL_PATTERNS = [
    # 国资处（国有资产管理处）
    "/gzc/",
    "/gzc/index.htm",
    "/gzc/col/{id}/",
    # 后勤管理处
    "/hqjgz/",
    "/hqsgc/",
    # 校园网公告
    "/info/{dept}/{article}.htm",
    "/tzgg/",  # 通知公告
    "/index/tzgg/",
    # 招标采购
    "/zbcg/",
    "/zbgg/",
    "/cggg/",
]

# 已知发布过拍卖比选公告的河北高校（已验证）：
VERIFIED_UNIVERSITIES = [
    {
        "name": "石家庄职业技术学院",
        "url": "https://www.sjzpt.edu.cn/",
        "announce_url": "https://www.sjzpt.edu.cn/info/1051/10458.htm",
        "type": "高职高专",
    },
    {
        "name": "河北中医药大学",
        "url": "https://www.hebcm.edu.cn/",
        "announce_url": "https://gzc.hebcm.edu.cn/col/1587620860881/2025/10/29/1761706464185.html",
        "type": "本科",
    },
    {
        "name": "河北科技工程职业技术大学",
        "url": "https://www.hevute.edu.cn/",
        "announce_url": "https://www.hevute.edu.cn/hqsbc/ztbgg/zbgg_10wyx/02a554bb58384f80892dbde1b2fde7ca.htm",
        "type": "本科",
    },
    {
        "name": "河北机电职业技术学院",
        "url": "https://hbjd.edu.cn/",
        "announce_url": "https://hbjd.edu.cn/info/1711/112611.htm",
        "type": "高职高专",
    },
    {
        "name": "河北水利电力学院",
        "url": "https://www.hbwe.edu.cn/",
        "announce_url": "https://www.hbwe.edu.cn/info/1261/57381.htm",
        "type": "本科",
    },
    {
        "name": "河北科技师范学院",
        "url": "https://www.hevttc.edu.cn/",
        "announce_url": "https://hqjgz.hevttc.edu.cn/info/1043/2286.htm",
        "type": "本科",
    },
    {
        "name": "河北地质大学",
        "url": "https://www.hgu.edu.cn/",
        "announce_url": "http://xiaoyou.hgu.edu.cn/jjh/article/6711",
        "type": "本科",
    },
]

# ═══════════════════════════════════════════
# 关键词规则
# ═══════════════════════════════════════════
KEYWORDS_PRIORITY_1 = [
    "拍卖代理机构比选",
    "拍卖中介服务采购预告",
    "拍卖服务机构采购",
    "抽签选定拍卖代理机构",
    "拍卖机构比选公告",
    "拍卖代理机构遴选",
    "拍卖机构遴选",
    "拍卖机构入围",
]

KEYWORDS_PRIORITY_2 = [
    "拍卖 比选",
    "拍卖 竞争性磋商",
    "拍卖 招标",
    "拍卖服务 采购",
    "资产拍卖 代理",
    "国有资产 拍卖机构",
    "处置 拍卖 比选",
    "房屋租赁权拍卖 比选",
    "固定资产竞拍服务 比选",
]

KEYWORDS_PRIORITY_3 = [
    "拍卖公告",
    "拍卖预告",
    "拍卖成交",
    "资产处置 拍卖",
    "报废资产 拍卖",
    "废旧物资 拍卖",
    "国有资产 拍卖",
    "国有资产处置",
]

EXCLUDE_KEYWORDS = [
    "土地拍卖", "房产拍卖", "司法拍卖",
    "艺术品拍卖", "车辆拍卖", "股权拍卖",
    "成交公告",  # 只看公告不看成交
]

# ═══════════════════════════════════════════
# 信息提取规则
# ═══════════════════════════════════════════
REGISTRATION_KEYWORDS = [
    "报名方式", "报名时间", "获取办法",
    "比选文件获取", "报名资料", "报名材料",
    "报名时需", "递交报名", "比选文件发售",
    "文件获取方式", "比选文件售价", "询比文件发售",
]

# ═══════════════════════════════════════════
# 爬虫设置
# ═══════════════════════════════════════════
REQUEST_DELAY = 2
MAX_RETRIES = 3
TIMEOUT = 30
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
CRAWL_INTERVAL_HOURS = 6  # 每6小时爬一次
