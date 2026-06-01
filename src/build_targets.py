#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
构建河北省目标机构数据源清单
生成: output/河北省目标机构数据源清单.xlsx
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
except ImportError:
    print("请先安装: pip install openpyxl")
    sys.exit(1)

# ═══════════════════════════════════════
# 河北省本科院校（63所公办本科 + 部分民办）
# ═══════════════════════════════════════
UNIVERSITIES = [
    # ── 石家庄 ──
    {"name": "河北师范大学", "city": "石家庄", "type": "公办本科", "url": "http://www.hebtu.edu.cn/"},
    {"name": "河北科技大学", "city": "石家庄", "type": "公办本科", "url": "http://www.hebust.edu.cn/"},
    {"name": "河北医科大学", "city": "石家庄", "type": "公办本科", "url": "http://www.hebmu.edu.cn/"},
    {"name": "河北经贸大学", "city": "石家庄", "type": "公办本科", "url": "https://www.hueb.edu.cn/"},
    {"name": "河北地质大学", "city": "石家庄", "type": "公办本科", "url": "https://www.hgu.edu.cn/"},
    {"name": "石家庄铁道大学", "city": "石家庄", "type": "公办本科", "url": "http://www.stdu.edu.cn/"},
    {"name": "河北中医药大学", "city": "石家庄", "type": "公办本科", "url": "http://www.hebcm.edu.cn/"},
    {"name": "石家庄学院", "city": "石家庄", "type": "公办本科", "url": "http://www.sjzc.edu.cn/"},
    {"name": "河北体育学院", "city": "石家庄", "type": "公办本科", "url": "http://www.hepec.edu.cn/"},
    {"name": "河北工业职业技术大学", "city": "石家庄", "type": "职业本科", "url": "https://www.hbcit.edu.cn/"},
    {"name": "石家庄职业技术学院", "city": "石家庄", "type": "高职高专", "url": "https://www.sjzpt.edu.cn/"},
    {"name": "河北化工医药职业技术学院", "city": "石家庄", "type": "高职高专", "url": "http://www.hebcpc.cn/"},
    {"name": "河北交通职业技术学院", "city": "石家庄", "type": "高职高专", "url": "http://www.hejtxy.edu.cn/"},
    {"name": "河北政法职业学院", "city": "石家庄", "type": "高职高专", "url": "http://www.helc.edu.cn/"},
    {"name": "石家庄信息工程职业学院", "city": "石家庄", "type": "高职高专", "url": "http://www.sjziei.com/"},
    {"name": "石家庄邮电职业技术学院", "city": "石家庄", "type": "高职高专", "url": "http://www.sptc.cn/"},
    {"name": "河北传媒学院", "city": "石家庄", "type": "民办本科", "url": "http://www.hebic.cn/"},
    {"name": "河北工程技术学院", "city": "石家庄", "type": "民办本科", "url": "http://www.hbfsh.com/"},
    {"name": "河北外国语学院", "city": "石家庄", "type": "民办本科", "url": "http://www.hbwy.com.cn/"},
    {"name": "河北美术学院", "city": "石家庄", "type": "民办本科", "url": "http://www.hbafa.com/"},

    # ── 保定 ──
    {"name": "河北大学", "city": "保定", "type": "公办本科", "url": "http://www.hbu.edu.cn/"},
    {"name": "河北农业大学", "city": "保定", "type": "公办本科", "url": "http://www.hebau.edu.cn/"},
    {"name": "河北金融学院", "city": "保定", "type": "公办本科", "url": "https://www.hbfu.edu.cn/"},
    {"name": "保定学院", "city": "保定", "type": "公办本科", "url": "http://www.bdu.edu.cn/"},
    {"name": "中央司法警官学院", "city": "保定", "type": "公办本科(部属)", "url": "http://www.cicp.edu.cn/"},
    {"name": "保定电力职业技术学院", "city": "保定", "type": "高职高专", "url": "http://www.bddy.cn/"},
    {"name": "河北软件职业技术学院", "city": "保定", "type": "高职高专", "url": "http://www.hbsi.edu.cn/"},
    {"name": "河北科技学院", "city": "保定", "type": "民办本科", "url": "https://www.hbkjxy.edu.cn/"},
    {"name": "保定理工学院", "city": "保定", "type": "民办本科", "url": "http://www.cuggw.com/"},

    # ── 唐山 ──
    {"name": "华北理工大学", "city": "唐山", "type": "公办本科", "url": "http://www.ncst.edu.cn/"},
    {"name": "唐山师范学院", "city": "唐山", "type": "公办本科", "url": "http://www.tstc.edu.cn/"},
    {"name": "唐山学院", "city": "唐山", "type": "公办本科", "url": "https://www.tsc.edu.cn/"},
    {"name": "唐山工业职业技术大学", "city": "唐山", "type": "职业本科", "url": "http://www.tsgzy.edu.cn/"},
    {"name": "河北能源职业技术学院", "city": "唐山", "type": "高职高专", "url": "http://www.hbnyxy.cn/"},
    {"name": "唐山职业技术学院", "city": "唐山", "type": "高职高专", "url": "http://www.tsvtc.com/"},

    # ── 秦皇岛 ──
    {"name": "燕山大学", "city": "秦皇岛", "type": "公办本科", "url": "http://www.ysu.edu.cn/"},
    {"name": "河北科技师范学院", "city": "秦皇岛", "type": "公办本科", "url": "http://www.hevttc.edu.cn/"},
    {"name": "河北环境工程学院", "city": "秦皇岛", "type": "公办本科", "url": "https://www.hebuee.edu.cn/"},
    {"name": "东北大学秦皇岛分校", "city": "秦皇岛", "type": "公办本科(985分校)", "url": "http://www.neuq.edu.cn/"},
    {"name": "河北建材职业技术学院", "city": "秦皇岛", "type": "高职高专", "url": "http://www.hbjcxy.com/"},

    # ── 邯郸 ──
    {"name": "河北工程大学", "city": "邯郸", "type": "公办本科", "url": "http://www.hebeu.edu.cn/"},
    {"name": "邯郸学院", "city": "邯郸", "type": "公办本科", "url": "http://www.hdc.edu.cn/"},
    {"name": "河北司法警官职业学院", "city": "邯郸", "type": "高职高专", "url": "http://www.hebsfjy.com/"},
    {"name": "邯郸职业技术学院", "city": "邯郸", "type": "高职高专", "url": "http://www.hdvtc.edu.cn/"},

    # ── 邢台 ──
    {"name": "邢台学院", "city": "邢台", "type": "公办本科", "url": "http://www.xttc.edu.cn/"},
    {"name": "河北科技工程职业技术大学", "city": "邢台", "type": "职业本科", "url": "https://www.hevute.edu.cn/"},
    {"name": "邢台医学院", "city": "邢台", "type": "公办本科", "url": "https://www.xtmc.edu.cn/"},
    {"name": "河北机电职业技术学院", "city": "邢台", "type": "高职高专", "url": "https://hbjd.edu.cn/"},
    {"name": "邢台医学高等专科学校", "city": "邢台", "type": "高职高专", "url": "https://www.xtmc.edu.cn/"},

    # ── 廊坊 ──
    {"name": "廊坊师范学院", "city": "廊坊", "type": "公办本科", "url": "https://www.lfnu.edu.cn/"},
    {"name": "北华航天工业学院", "city": "廊坊", "type": "公办本科", "url": "http://www.nciae.edu.cn/"},
    {"name": "华北科技学院", "city": "廊坊", "type": "公办本科(部属)", "url": "https://www.ncist.edu.cn/"},
    {"name": "中国人民警察大学", "city": "廊坊", "type": "公办本科(部属)", "url": "https://www.cppu.edu.cn/"},
    {"name": "防灾科技学院", "city": "廊坊", "type": "公办本科(部属)", "url": "https://www.cidp.edu.cn/"},
    {"name": "河北东方学院", "city": "廊坊", "type": "民办本科", "url": "https://www.hbdfxy.cn/"},
    {"name": "燕京理工学院", "city": "廊坊", "type": "民办本科", "url": "https://www.yit.edu.cn/"},
    {"name": "廊坊职业技术学院", "city": "廊坊", "type": "高职高专", "url": "http://www.lfvtc.com/"},

    # ── 沧州 ──
    {"name": "河北水利电力学院", "city": "沧州", "type": "公办本科", "url": "http://www.hbwe.edu.cn/"},
    {"name": "沧州师范学院", "city": "沧州", "type": "公办本科", "url": "http://www.caztc.edu.cn/"},
    {"name": "沧州交通学院", "city": "沧州", "type": "民办本科", "url": "https://www.czjtu.edu.cn/"},
    {"name": "沧州医学高等专科学校", "city": "沧州", "type": "高职高专", "url": "http://www.czmc.cn/"},
    {"name": "沧州职业技术学院", "city": "沧州", "type": "高职高专", "url": "http://www.czvtc.cn/"},

    # ── 承德 ──
    {"name": "承德医学院", "city": "承德", "type": "公办本科", "url": "http://www.cdmc.edu.cn/"},
    {"name": "河北民族师范学院", "city": "承德", "type": "公办本科", "url": "http://www.hbun.edu.cn/"},
    {"name": "河北石油职业技术大学", "city": "承德", "type": "职业本科", "url": "https://www.hebpu.edu.cn/"},
    {"name": "承德护理职业学院", "city": "承德", "type": "高职高专", "url": "http://www.cdni.cn/"},

    # ── 张家口 ──
    {"name": "河北建筑工程学院", "city": "张家口", "type": "公办本科", "url": "http://www.hebiace.edu.cn/"},
    {"name": "河北北方学院", "city": "张家口", "type": "公办本科", "url": "http://www.hebeinu.edu.cn/"},
    {"name": "张家口学院", "city": "张家口", "type": "公办本科", "url": "http://www.zjku.edu.cn/"},
    {"name": "张家口职业技术学院", "city": "张家口", "type": "高职高专", "url": "http://www.zhz.cn/"},

    # ── 衡水 ──
    {"name": "衡水学院", "city": "衡水", "type": "公办本科", "url": "http://www.hsnc.edu.cn/"},
    {"name": "衡水职业技术学院", "city": "衡水", "type": "高职高专", "url": "http://www.hsvtc.cn/"},

    # ── 天津(省属) ──
    {"name": "河北工业大学", "city": "天津(省属)", "type": "211/公办本科", "url": "https://www.hebut.edu.cn/"},
]

# ═══════════════════════════════════════
# 河北省三甲医院 + 大型医院
# ═══════════════════════════════════════
HOSPITALS = [
    # ── 石家庄 ──
    {"name": "河北医科大学第一医院", "city": "石家庄", "type": "三甲综合", "url": "www.jyyy.com.cn"},
    {"name": "河北医科大学第二医院", "city": "石家庄", "type": "三甲综合", "url": "www.hb2h.com"},
    {"name": "河北医科大学第三医院", "city": "石家庄", "type": "三甲综合", "url": "www.hb3h.com"},
    {"name": "河北医科大学第四医院(省肿瘤医院)", "city": "石家庄", "type": "三甲综合", "url": "www.hbydsy.com"},
    {"name": "河北省人民医院", "city": "石家庄", "type": "三甲综合", "url": "www.hbpphosp.cn"},
    {"name": "石家庄市人民医院", "city": "石家庄", "type": "三甲综合", "url": "www.sjzsdyyy.com"},
    {"name": "石家庄市第三医院", "city": "石家庄", "type": "三甲综合", "url": "www.sjzsdsyy.com"},
    {"name": "河北省中医院", "city": "石家庄", "type": "三甲中医", "url": "www.hbszyy.com"},
    {"name": "石家庄市中医院", "city": "石家庄", "type": "三甲中医", "url": "www.sjzzyy.com"},
    {"name": "河北省儿童医院", "city": "石家庄", "type": "三甲专科", "url": "www.hbpch.com"},
    {"name": "河北省胸科医院", "city": "石家庄", "type": "三甲专科", "url": "www.hbsxkyy.com"},
    {"name": "石家庄市第四医院(妇产医院)", "city": "石家庄", "type": "三甲专科", "url": "www.sjzfcyy.com"},
    {"name": "河北医科大学口腔医院", "city": "石家庄", "type": "三甲专科", "url": "hbydkq.com"},
    {"name": "河北省精神卫生中心(省六院)", "city": "保定/石家庄", "type": "三甲专科", "url": "www.hbsjsws.com"},
    {"name": "石家庄市第五医院", "city": "石家庄", "type": "三级专科", "url": "sjzd5yy.com"},
    {"name": "河北省老年病医院", "city": "石家庄", "type": "三级综合", "url": "hbslnyy.com"},
    {"name": "河北以岭医院", "city": "石家庄", "type": "三甲中西医结合", "url": "www.ylyy.org"},

    # ── 唐山 ──
    {"name": "唐山市工人医院", "city": "唐山", "type": "三甲综合", "url": "www.tsgryy.cn"},
    {"name": "华北理工大学附属医院", "city": "唐山", "type": "三甲综合", "url": "www.myfy.com.cn"},
    {"name": "唐山市人民医院", "city": "唐山", "type": "三甲综合", "url": "www.tsrmyy.cn"},
    {"name": "开滦总医院", "city": "唐山", "type": "三甲综合", "url": "www.kailuanzy.com"},
    {"name": "唐山市第二医院(骨科医院)", "city": "唐山", "type": "三甲专科", "url": "www.tsdeyy.com"},
    {"name": "唐山市中医医院", "city": "唐山", "type": "三甲中医", "url": "www.tsszyy.com"},
    {"name": "唐山市妇幼保健院", "city": "唐山", "type": "三甲专科", "url": "www.tsfybjy.com"},

    # ── 保定 ──
    {"name": "保定市第一中心医院", "city": "保定", "type": "三甲综合", "url": "www.bddhospital.com.cn"},
    {"name": "河北大学附属医院", "city": "保定", "type": "三甲综合", "url": "www.hdfy.com.cn"},
    {"name": "保定市第二医院", "city": "保定", "type": "三甲综合", "url": "www.bd2y.com"},
    {"name": "保定市第一中医院", "city": "保定", "type": "三甲中医", "url": "www.bdsdyzyy.com"},
    {"name": "保定市妇幼保健院", "city": "保定", "type": "三甲专科", "url": "www.bdsfybjy.com"},
    {"name": "涿州市医院", "city": "保定(涿州)", "type": "三甲综合", "url": "http://www.zzshospital.cn"},

    # ── 邯郸 ──
    {"name": "邯郸市中心医院", "city": "邯郸", "type": "三甲综合", "url": "www.hdzxyy.com"},
    {"name": "邯郸市第一医院", "city": "邯郸", "type": "三甲综合", "url": "www.hdsdyyy.com"},
    {"name": "河北工程大学附属医院", "city": "邯郸", "type": "三甲综合", "url": "www.hbsfy.com.cn"},
    {"name": "邯郸市中医院", "city": "邯郸", "type": "三甲中医", "url": "www.hdzyy.com"},
    # 华北医疗峰峰总医院 — 无独立官网，删

    # ── 沧州 ──
    {"name": "沧州市中心医院", "city": "沧州", "type": "三甲综合", "url": "www.cz96120.com"},
    {"name": "沧州市人民医院", "city": "沧州", "type": "三甲综合", "url": "www.czrmyy.com"},
    {"name": "河北省沧州中西医结合医院", "city": "沧州", "type": "三甲中西医结合", "url": "www.cz96130.com"},

    # ── 张家口 ──
    {"name": "河北北方学院附属第一医院", "city": "张家口", "type": "三甲综合", "url": "www.hbbfyfy.com.cn"},
    {"name": "张家口市第一医院", "city": "张家口", "type": "三甲综合", "url": "www.zjkdyyy.com"},

    # ── 承德 ──
    {"name": "承德医学院附属医院", "city": "承德", "type": "三甲综合", "url": "www.cyfy.cn"},
    {"name": "承德市中心医院", "city": "承德", "type": "三甲综合", "url": "www.cdszxyy.com"},
    {"name": "承德市中医院", "city": "承德", "type": "三甲中医", "url": "www.cdszyy.com"},

    # ── 秦皇岛 ──
    {"name": "秦皇岛市第一医院", "city": "秦皇岛", "type": "三甲综合", "url": "www.qhdsdyyy.com.cn"},
    {"name": "秦皇岛市第二医院", "city": "秦皇岛", "type": "三级综合", "url": "www.qhdsdeyy.com"},
    {"name": "秦皇岛市妇幼保健院", "city": "秦皇岛", "type": "三甲专科", "url": "www.qhdfy.com.cn"},
    {"name": "秦皇岛市中医医院", "city": "秦皇岛", "type": "三甲中医", "url": "www.qhdszyy.com"},

    # ── 廊坊 ──
    {"name": "廊坊市人民医院", "city": "廊坊", "type": "三甲综合", "url": "www.lfrmyy.com"},
    {"name": "河北中石油中心医院", "city": "廊坊", "type": "三甲综合", "url": "www.cnpcch.com.cn"},
    {"name": "廊坊市中医医院", "city": "廊坊", "type": "三甲中医", "url": "www.lfzyy.com"},

    # ── 邢台 ──
    {"name": "邢台市人民医院", "city": "邢台", "type": "三甲综合", "url": "www.xtrmyy.cn"},
    {"name": "河北省眼科医院", "city": "邢台", "type": "三甲专科", "url": "www.hbsykyy.com"},
    {"name": "邢台市第三医院", "city": "邢台", "type": "三甲综合", "url": "www.xtsdsyy.com"},

    # ── 衡水 ──
    {"name": "哈励逊国际和平医院(衡水市人民医院)", "city": "衡水", "type": "三甲综合", "url": "www.hsrmyy.com"},
    {"name": "衡水市中医医院", "city": "衡水", "type": "三甲中医", "url": "www.hsszyyy.com"},
    {"name": "衡水市第二人民医院", "city": "衡水", "type": "三级综合", "url": "www.hsdeyy.com"},
]

# ═══════════════════════════════════════
# 省属国企 + 驻冀央企
# ═══════════════════════════════════════
ENTERPRISES = [
    # ── 钢铁/矿业/能源 ──
    {"name": "河钢集团有限公司", "city": "石家庄", "type": "省属国企", "url": "https://www.hbisco.com/"},
    {"name": "开滦(集团)有限责任公司", "city": "唐山", "type": "省属国企", "url": "http://www.kailuan.com.cn/"},
    {"name": "冀中能源集团有限责任公司", "city": "邢台", "type": "省属国企", "url": "http://www.jznyjt.com/"},
    {"name": "唐山三友集团有限公司", "city": "唐山", "type": "省属国企", "url": "http://www.sanyou-group.com.cn/"},
    {"name": "河北地矿集团有限公司", "city": "石家庄", "type": "省属国企", "url": "https://www.hbdkjt.cn/"},

    # ── 交通/港口/机场 ──
    {"name": "河北港口集团有限公司", "city": "秦皇岛", "type": "省属国企", "url": "http://www.porthebei.com/"},
    {"name": "河北高速公路集团有限公司", "city": "石家庄", "type": "省属国企", "url": "https://www.hbgs.com.cn/"},
    {"name": "河北交通投资集团有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hbjtkg.com/"},
    {"name": "河北机场管理集团有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hebeiairport.com/"},

    # ── 建设/工程 ──
    {"name": "河北建设投资集团有限责任公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hbcci.com/"},
    {"name": "河北建工集团有限责任公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hbjgjt.com/"},
    {"name": "河北水利发展集团有限公司", "city": "石家庄", "type": "省属国企", "url": "https://www.hbsfjt.cn/"},

    # ── 商贸/物流/粮食 ──
    {"name": "河北省物流产业集团有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hbwljt.com/"},
    {"name": "河北省粮食产业集团有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hblsjt.com/"},

    # ── 金融/投资 ──
    {"name": "河北省国有资产控股运营有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hebsk.com/"},
    # 融投、再担保 — 金融类企业，无公开采购网站，已删除

    # ── 文旅/服务 ──
    {"name": "河北旅游投资集团股份有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hbctic.com/"},
    {"name": "河北招标集团有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hebeibidding.com/"},
    {"name": "河北省地理信息集团有限公司", "city": "石家庄", "type": "省属国企", "url": "http://www.hebdxjt.com/"},

    # ── 驻冀央企（部分） ──
    {"name": "中国雄安集团有限公司", "city": "雄安新区", "type": "省属重点", "url": "https://www.chinaxiongan.com.cn/"},
    {"name": "国家电网河北省电力公司", "city": "石家庄", "type": "驻冀央企", "url": "http://www.he.sgcc.com.cn/"},
    {"name": "中国石油天然气管道局(廊坊)", "city": "廊坊", "type": "驻冀央企", "url": "http://www.cpplb.com/"},
    {"name": "中国中车唐山公司", "city": "唐山", "type": "驻冀央企", "url": "http://www.crrcgc.cc/ts"},
    {"name": "华北制药集团", "city": "石家庄", "type": "省属国企", "url": "http://www.ncpc.com/"},
]


def generate_excel():
    """生成数据源清单 Excel"""
    wb = openpyxl.Workbook()

    header_font = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
    data_font = Font(name="微软雅黑", size=10)
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    def write_sheet(ws, title, data, category):
        ws.title = title
        headers = ["序号", "机构名称", "所在城市", "机构类型", "官网URL", "公告页URL", "备注"]

        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border

        for i, item in enumerate(data, 1):
            row_data = [
                i, item["name"], item["city"], item.get("type", category),
                item["url"], "", item.get("note", "")
            ]
            for col, val in enumerate(row_data, 1):
                cell = ws.cell(row=i + 1, column=col, value=val)
                cell.font = data_font
                cell.border = thin_border
                cell.alignment = Alignment(vertical="center", wrap_text=(col >= 5))

        # 列宽
        widths = [6, 35, 12, 18, 35, 35, 15]
        for col, w in enumerate(widths, 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = w

        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:G{len(data) + 1}"

    # 三个Sheet
    write_sheet(wb.active, "高校", UNIVERSITIES, "高校")
    ws_h = wb.create_sheet()
    write_sheet(ws_h, "三甲医院", HOSPITALS, "医院")
    ws_e = wb.create_sheet()
    write_sheet(ws_e, "省属国企及央企", ENTERPRISES, "企业")

    # 第四个Sheet: 公共平台
    from crawler.config import PLATFORMS
    ws_p = wb.create_sheet()
    write_sheet(ws_p, "公共招标平台", [
        {"name": p["name"], "city": p["region"], "type": p["type"], "url": p["url"]}
        for p in PLATFORMS
    ], "平台")

    outdir = "output/爬虫结果"
    os.makedirs(outdir, exist_ok=True)
    filepath = os.path.join(outdir, "河北省目标机构数据源清单.xlsx")
    wb.save(filepath)
    print(f"数据源清单已生成: {filepath}")
    print(f"  高校: {len(UNIVERSITIES)} 所")
    print(f"  三甲医院: {len(HOSPITALS)} 家")
    print(f"  省属国企及央企: {len(ENTERPRISES)} 家")
    print(f"  公共招标平台: {len(PLATFORMS)} 个")
    print(f"  总计机构: {len(UNIVERSITIES) + len(HOSPITALS) + len(ENTERPRISES)} 个")
    return filepath


if __name__ == "__main__":
    generate_excel()
