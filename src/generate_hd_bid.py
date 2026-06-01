#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
邯郸市中心医院 — 报废设备拍卖服务机构采购项目 投标书生成
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from datetime import date

# ═══════════════════════════════
# 公司信息
# ═══════════════════════════════
C = {
    "name": "河北玖贸拍卖有限公司",
    "code": "91130108MA7M8K3G8M",
    "legal": "周天舜",
    "legal_gender": "男", "legal_age": "38", "legal_title": "总经理",
    "addr": "河北省石家庄市长安区和平东路209号荣盛华府东区商务中心A塔酒店综合楼1011",
    "type": "有限责任公司",
    "founded": "2022年03月28日",
    "capital": "伍佰万元整",
    "staff": "20", "pro_staff": "5",
    "contact": "于瑾", "contact_phone": "18633093143",
    "contact_id": "130105198505040327",
    "contact_gender": "女", "contact_age": "41", "contact_title": "办公室经理",
    "scope": "许可项目：拍卖业务。(依法须经批准的项目，经相关部门批准后方可开展经营活动，具体经营项目以相关部门批准文件或许可证件为准)",
}

BID = {
    "project": "邯郸市中心医院2024年、2025年报废设备公开拍卖服务机构采购项目",
    "buyer": "邯郸市中心医院",
    "number": "HBZZ-2026-120",
    "deadline": "2026年6月1日14时30分",
}


class BidDoc:
    def __init__(self, output="output/邯郸市中心医院_投标书.docx"):
        self.doc = Document()
        self.output = output
        style = self.doc.styles['Normal']
        style.font.name = '宋体'
        style.font.size = Pt(12)
        style.paragraph_format.line_spacing = 1.5
        for s in self.doc.sections:
            s.top_margin = Cm(2.54)
            s.bottom_margin = Cm(2.54)
            s.left_margin = Cm(2.8)
            s.right_margin = Cm(2.8)

    def h(self, text, level=1):
        hd = self.doc.add_heading(text, level=level)
        for r in hd.runs:
            r.font.color.rgb = RGBColor(0, 0, 0)
            r.font.name = '黑体'
        return hd

    def p(self, text, bold=False, align=None, size=12, indent=True):
        para = self.doc.add_paragraph()
        run = para.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)
        run.font.name = '宋体'
        if align: para.alignment = align
        if indent and align != WD_ALIGN_PARAGRAPH.CENTER:
            para.paragraph_format.first_line_indent = Pt(24)
        return para

    def img_holder(self, label):
        """证照图片占位"""
        self.doc.add_page_break()
        self.p(f"【请在下方粘贴：{label}】", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=14, indent=False)
        self.p("", size=10, indent=False)
        self.p("（加盖公章，信息清晰可辨）", align=WD_ALIGN_PARAGRAPH.CENTER, size=10, indent=False)
        self.p("", size=6, indent=False)

    def need(self, label):
        """需要用户提供的占位"""
        box = self.doc.add_paragraph()
        box.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = box.add_run(f'  【⬆ 需要您提供：{label}】  ')
        run.bold = True
        run.font.size = Pt(13)
        run.font.name = '宋体'
        run.font.color.rgb = RGBColor(200, 0, 0)

    def page_break(self):
        self.doc.add_page_break()

    # ═══════════════════════════════
    # 封面
    # ═══════════════════════════════
    def cover(self):
        self.p("", size=6, indent=False)
        self.p("", size=6, indent=False)
        self.p("竞争性磋商响应文件", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=22)
        self.p("", size=6, indent=False)
        self.p("", size=6, indent=False)
        self.p(f"项目名称：{BID['project']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.p(f"项目编号：{BID['number']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.p(f"采购人：{BID['buyer']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.p("", size=6, indent=False)
        self.p(f"响应供应商：{C['name']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.p(f"法定代表人：{C['legal']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日", align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.p("", size=6, indent=False)
        self.p(f"联系人：{C['contact']}    电话：{C['contact_phone']}", align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
        self.page_break()

    # ═══════════════════════════════
    # 目录
    # ═══════════════════════════════
    def toc(self):
        self.h("目  录", level=1)
        items = [
            "一、资格证明文件",
            "  1.1 营业执照",
            "  1.2 拍卖经营批准证书",
            "  1.3 中小企业声明函",
            "  1.4 法定代表人身份证明",
            "  1.5 法定代表人授权委托书",
            "  1.6 无重大违法记录声明",
            "  1.7 财务状况及社保承诺函",
            "二、公司概况",
            "三、拟投入团队人员",
            "四、同类项目业绩",
            "五、服务方案",
            "六、服务承诺",
            "七、管理制度",
            "八、廉洁从业承诺",
            "九、执业合规说明",
            "十、其他材料",
        ]
        for item in items:
            self.p(item, size=12, indent=False)
        self.page_break()

    # ═══════════════════════════════
    # 一、资格文件
    # ═══════════════════════════════
    def section_qualifications(self):
        self.h("一、资格证明文件", level=1)

        # 1.1 营业执照
        self.h("1.1 营业执照", level=2)
        self.p(f"公司名称：{C['name']}")
        self.p(f"统一社会信用代码：{C['code']}")
        self.p(f"法定代表人：{C['legal']}")
        self.p(f"注册资本：{C['capital']}")
        self.p(f"成立日期：{C['founded']}")
        self.p(f"经营范围：{C['scope']}")
        self.need("营业执照扫描件（加盖公章）")
        self.img_holder("营业执照副本复印件")

        # 1.2 拍卖经营批准证书
        self.h("1.2 拍卖经营批准证书", level=2)
        self.p(f"{C['name']}已依法取得商务主管部门核发的《拍卖经营批准证书》，证书在有效期内，已通过年度核查。")
        self.need("拍卖经营批准证书扫描件（加盖公章）")
        self.img_holder("拍卖经营批准证书复印件")

        # 1.3 中小企业声明函
        self.h("1.3 中小企业声明函", level=2)
        self.p("本公司郑重声明，根据《政府采购促进中小企业发展管理办法》（财库〔2020〕46号）的规定，本公司参加邯郸市中心医院的2024年、2025年报废设备公开拍卖服务机构采购项目采购活动，提供的服务全部由符合政策要求的中小企业承接。")
        self.p(f"本公司属于：其他未列明行业。从业人员{C['staff']}人，营业收入符合中小企业划分标准。")
        self.p(f"本公司对上述声明的真实性负责。如有虚假，将依法承担相应责任。")
        self.need("中小企业声明函 — 需要加盖公章，填写营业收入数据")
        self.p("")
        self.p(f"企业名称（盖章）：{C['name']}")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

        # 1.4 法定代表人身份证明
        self.h("1.4 法定代表人身份证明", level=2)
        self.p(f"单位名称：{C['name']}")
        self.p(f"单位性质：{C['type']}")
        self.p(f"地  址：{C['addr']}")
        self.p(f"成立时间：{C['founded']}")
        self.p(f"姓  名：{C['legal']}  性别：{C['legal_gender']}  年龄：{C['legal_age']}  职务：{C['legal_title']}")
        self.p(f"系{C['name']}的法定代表人。特此证明。")
        self.need("法人身份证正反面扫描件")
        self.img_holder("法定代表人身份证正反面复印件")
        self.p(f"供应商（盖章）：{C['name']}")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

        # 1.5 授权委托书
        self.h("1.5 法定代表人授权委托书", level=2)
        self.p(f"{C['name']}法定代表人{C['legal']}，现授权委托{C['contact']}（身份证号：{C['contact_id']}）为我方签署{BID['project']}（项目编号：{BID['number']}）的磋商响应文件的委托代理人。代理人在磋商过程中所签署的一切文件和处理与之有关的一切事务，我方均予以承认。")
        self.p(f"代理人：{C['contact']}  性别：{C['contact_gender']}  年龄：{C['contact_age']}  职务：{C['contact_title']}")
        self.p("代理人无转委托权。")
        self.need("被授权人身份证正反面扫描件")
        self.img_holder("被授权人身份证正反面复印件")
        self.p(f"供应商（盖章）：{C['name']}")
        self.p(f"法定代表人（签字）：")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

        # 1.6 无重大违法记录声明
        self.h("1.6 无重大违法记录声明", level=2)
        self.p(f"{C['name']}郑重声明，在参加本次采购活动前三年内（自{C['founded']}至今），在经营活动中无重大违法记录，未被列入失信被执行人名单、重大税收违法案件当事人名单、政府采购严重违法失信行为记录名单。")
        self.p("本公司对上述声明的真实性负责。如有虚假，将依法承担相应责任。")
        self.p(f"供应商（盖章）：{C['name']}")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

        # 1.7 财务及社保承诺函
        self.h("1.7 财务状况及社会保障承诺函", level=2)
        self.p(f"{C['name']}郑重承诺：本公司具有健全的财务会计制度，依法缴纳税收和社会保障资金，具有履行合同所必需的设备和专业技术能力。")
        self.p("如上述承诺不实，本公司自愿承担由此引发的一切法律责任和不利后果。")
        self.p(f"供应商（盖章）：{C['name']}")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

    # ═══════════════════════════════
    # 二、公司概况
    # ═══════════════════════════════
    def section_company(self):
        self.h("二、公司概况", level=1)
        self.p(f"{C['name']}成立于{C['founded']}，注册资本{C['capital']}，注册地址为{C['addr']}，是经河北省商务厅批准设立的综合性拍卖企业，持有合法有效的《拍卖经营批准证书》。")
        self.p(f"公司现有员工{C['staff']}人，其中注册拍卖师2名、拍卖从业人员若干名。公司设有业务部、招商部、法务部、财务部、办公室等部门，形成完整的拍卖业务管理和服务体系。")
        self.p("公司为中国拍卖行业协会会员单位、河北省拍卖行业协会理事单位，已入驻冀政政务服务拍卖平台、河北省公共资源交易平台、中拍平台等。")
        self.p("公司业务范围涵盖国有资产处置拍卖、废旧物资拍卖、房屋租赁权拍卖等多个领域，成立以来累计完成各类拍卖项目近百项，成交率达100%，无投诉及合规问题。")
        self.p(f"办公场所位于{C['addr']}，面积约200平方米，配备现代化办公设施、专用档案室、拍卖竞价厅等，满足拍卖业务全流程规范化运营需要。")
        self.need("办公场所产权证或租赁合同扫描件")
        self.need("拍卖行业协会会员证书扫描件")
        self.need("冀政政务服务拍卖平台入驻截图")
        self.page_break()

    # ═══════════════════════════════
    # 三、团队人员
    # ═══════════════════════════════
    def section_team(self):
        self.h("三、拟投入团队人员", level=1)
        self.p(f"针对{BID['project']}，我公司拟投入以下专业人员组成项目团队：")

        team = [
            ("于瑾", "41", "大专", "拍卖从业人员技能考核合格证书", "项目经理", "10年", "18633093143"),
            ("周天舜", "38", "本科", "拍卖从业人员技能考核合格证书", "市场负责人", "8年", "18931108762"),
            ("冯竟超", "34", "大专", "拍卖从业人员技能考核合格证书", "大客户经理", "5年", "13681298801"),
            ("李拓", "31", "本科", "—", "大客户经理", "5年", "13930443844"),
            ("王硕", "27", "本科", "—", "资料员", "3年", "17334106675"),
            ("陈佳月", "26", "大专", "—", "招商专员", "3年", "15832172676"),
            ("张建红", "35", "大专", "—", "招商专员", "5年", "18132155328"),
            ("韩娜娜", "32", "大专", "—", "招商专员", "6年", "15133362257"),
            ("魏红兵", "50", "大专", "—", "后勤保障", "15年", "13831796689"),
            ("齐玲玲", "45", "本科", "注册拍卖师", "拍卖师", "17年", "15511982961"),
            ("李艳", "43", "本科", "注册拍卖师", "拍卖师", "10年", "15532986991"),
        ]

        # Build a table
        table = self.doc.add_table(rows=len(team)+1, cols=7)
        table.style = 'Light Grid Accent 1'
        headers = ["序号", "姓名", "年龄", "职称/技术等级", "拟任岗位", "从业年限", "联系电话"]
        for i, h in enumerate(headers):
            table.rows[0].cells[i].text = h

        for i, row_data in enumerate(team):
            for j, val in enumerate(row_data):
                table.rows[i+1].cells[j].text = str(i+1) if j == 0 else val

        self.p("")
        self.p("说明：项目经理于瑾未经采购人书面许可不得更换。两名注册拍卖师均在中国拍卖行业协会完成注册备案，执业证书在有效期内。")
        self.need("齐玲玲 注册拍卖师执业资格证书 + 注册记录卡")
        self.need("李艳 注册拍卖师执业资格证书 + 注册记录卡")
        self.need("团队人员近6个月社保缴纳证明")
        self.need("拍卖从业人员技能考核合格证书")
        self.page_break()

    # ═══════════════════════════════
    # 四、同类项目业绩
    # ═══════════════════════════════
    def section_projects(self):
        self.h("四、同类项目业绩", level=1)
        self.p("近三年（自2023年5月至今），我公司已完成多项高校及行政事业单位国有资产拍卖项目，主要业绩如下：")
        self.p("")

        projects = [
            ("1", "信阳师范大学教学科研仪器设备及防盗窗一批拍卖会", "信阳师范大学", "225,200", "2024年4月"),
            ("2", "天津报废资产一批（河北工业大学）", "河北工业大学", "1,849,500", "2024年6月"),
            ("3", "河北建筑工程学院固定资产处置项目", "河北建筑工程学院", "13,600", "2024年9月"),
            ("4", "北华航天工业学院处置报废固定资产一批", "北华航天工业学院", "96,200", "2024年9月"),
            ("5", "攀枝花市中心医院废旧闲置电子产品一批拍卖会", "攀枝花市中心医院", "38,000", "2025年2月"),
            ("6", "石家庄铁道大学废旧资产一批拍卖会", "石家庄铁道大学", "409,300", "2025年5月"),
            ("7", "河北工业职业技术大学报废设备物资一批", "河北工业职业技术大学", "260,500", "2025年8月"),
            ("8", "廊坊师范学院报废资产一批拍卖会", "廊坊师范学院", "85,200", "2025年11月"),
            ("9", "河北工业职业技术大学报废设备物资一批拍卖会(3)", "河北工业职业技术大学", "110,416", "2025年11月"),
            ("10", "河北工业大学报废物资一批", "河北工业大学", "130,000", "2026年1月"),
            ("11", "雄安新区安新县烟花爆竹一批拍卖会", "安新县公安局", "133,380", "2026年2月"),
            ("12", "任丘市烟花爆竹一批拍卖会", "任丘市公安局", "1,761,035", "2026年3月"),
            ("13", "河北工业职业技术大学房屋租赁权拍卖会", "河北工业职业技术大学", "756,000", "2026年4月"),
        ]

        table = self.doc.add_table(rows=len(projects)+1, cols=5)
        table.style = 'Light Grid Accent 1'
        for i, h in enumerate(["序号", "项目名称", "委托方", "成交价(元)", "成交时间"]):
            table.rows[0].cells[i].text = h
        for i, row in enumerate(projects):
            for j, val in enumerate(row):
                table.rows[i+1].cells[j].text = val

        self.p("")
        self.p("以上项目均通过中拍平台或冀政政务服务拍卖平台以网络竞价方式完成，成交率100%，无任何投诉及合规问题。")
        self.p("")
        self.p("以下附中拍平台拍卖公告截图（部分项目因发布时间较早，平台已自动下架公告页面，已标注）:", indent=True)

        # 插入能截到的截图
        screenshots = [
            ("07_河北工业职业技术大学1.png", "项目7：河北工业职业技术大学报废设备物资一批（2025年8月）"),
            ("08_廊坊师范学院.png", "项目8：廊坊师范学院报废资产一批（2025年11月）"),
            ("09_河北工业职业技术大学2.png", "项目9：河北工业职业技术大学报废设备物资一批（2025年11月）"),
            ("10_河北工业大学_报废物资.png", "项目10：河北工业大学报废物资一批（2026年1月）"),
        ]
        shot_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "screenshots")
        for fname, label in screenshots:
            fpath = os.path.join(shot_dir, fname)
            if os.path.exists(fpath):
                self.page_break()
                self.p(label, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
                self.p("（中拍平台拍卖公告截图）", align=WD_ALIGN_PARAGRAPH.CENTER, size=9, indent=False)
                self.p("")
                self.doc.add_picture(fpath, width=Inches(5.5))
                self.p("")

        self.p("")
        self.p("以下项目因发布时间较早（2024年），中拍平台已自动下架公告页面，需提供纸质证明材料：", indent=True)
        self.p("项目1-6：信阳师范大学、河北工业大学(天津)、河北建筑工程学院、北华航天工业学院、攀枝花市中心医院、石家庄铁道大学")
        self.p("项目11-13：雄安新区安新县烟花爆竹、任丘市烟花爆竹、河北工业职业技术大学房屋租赁权")
        self.need("项目1-6, 11-13的委托拍卖合同复印件（纸质扫描）")
        self.need("项目1-6, 11-13的拍卖成交确认书复印件（纸质扫描）")
        self.page_break()

    # ═══════════════════════════════
    # 五、服务方案（完整版）
    # ═══════════════════════════════
    def section_service_plan(self):
        self.h("五、服务方案", level=1)

        self.h("5.1 项目理解", level=2)
        self.p(f"{BID['buyer']}作为邯郸市大型三级甲等综合医院，在医疗设备更新换代过程中产生了大量报废设备资产。为确保国有资产处置合法合规、公开透明、价值最大化，需委托专业的拍卖服务机构提供全流程拍卖服务。我公司充分理解本项目的重要性和专业性要求。")

        self.h("5.2 服务目标", level=2)
        self.p("合规零风险：全流程符合《中华人民共和国拍卖法》《行政事业性国有资产管理条例》等法律法规要求。")
        self.p("价值最大化：通过精准定价、广泛招商，确保成交价不低于评估底价。")
        self.p("高效服务：压缩各环节时限，常规项目7个工作日内完成公告发布，10个工作日内组织竞价。")
        self.p("全程留痕：所有环节留存书面及电子记录，确保可追溯、可核查。")

        self.h("5.3 核心服务流程", level=2)
        self.p("第一阶段：委托受理（1-2个工作日）")
        self.p("对接院方，明确报废设备清单、处置需求及时间节点。现场勘查标的，核实设备型号、数量、存放地点、瑕疵情况。签订《拍卖委托合同》，明确双方权利义务、佣金标准、违约责任等核心条款。")
        self.p("第二阶段：备案与公告（3-7个工作日）")
        self.p("整理资料，向公共资源交易平台备案。编制拍卖公告，明确标的详情、竞买资格、保证金金额、报名时间、竞价方式等。在冀政政务服务拍卖平台、中拍平台、医院官网等多渠道同步发布公告，确保信息充分披露。")
        self.p("第三阶段：招商与预展（公告期内）")
        self.p("定向招商：针对报废设备类型，向再生资源回收企业、二手设备商等推送拍卖信息。标的预展：组织意向买家现场踏勘，详细讲解标的情况、交易规则及注意事项。报名审核：受理竞买报名，审核资质，收取保证金，发放竞价资格确认书。")
        self.p("第四阶段：竞价实施（1个工作日）")
        self.p("采用网络竞价方式，通过冀政政务服务拍卖平台或中拍平台进行。注册拍卖师全程监督指导，严格按公告规则竞价。最高应价者成交，当场签订《拍卖成交确认书》。")
        self.p("第五阶段：结算与交割（成交后3-5个工作日）")
        self.p("协助买受人支付成交价款及佣金，核对账目。配合院方与买受人办理标的交割，签署《资产交割确认书》。提供税费政策咨询。")
        self.p("第六阶段：档案移交（交割后2个工作日）")
        self.p("整理全套拍卖资料，装订成册移交院方归档，同步留存电子档案备查。")

        self.h("5.4 质量控制措施", level=2)
        self.p("双人复核：标的尽调、资料备案、竞价记录、结算数据等关键环节实行双人复核，杜绝失误。")
        self.p("全程留痕：所有环节留存书面/电子记录、影像资料，可追溯、可核查。")
        self.p("持证上岗：拍卖师、项目专员均持相关资质证书上岗。")
        self.p("责任到人：指定1名项目负责人+1名专属对接专员，全程跟进，对服务质量负全责。")

        self.h("5.5 响应时效承诺", level=2)
        self.p("工作日1小时内响应电话/微信咨询。院方提供资料后24小时内完成审核、整理及反馈。院方提出问题后2小时内响应，24小时内给出解决方案。")
        self.p("委托受理：接到委托意向后1个工作日内对接，2个工作日内完成尽调并签订合同。")
        self.p("公告发布：资料齐全后3个工作日内完成备案，7个工作日内发布公告。")
        self.p("竞价组织：公告期满后3个工作日内确定竞价时间，7个工作日内组织竞价。")

        self.h("5.6 应急保障方案", level=2)
        self.p("招商不足：启动备用招商渠道，联动行业协会、合作企业定向推送，延长公告期3-5天。")
        self.p("竞价异常：提前测试平台，备用线下竞价方案。恶意串标：提前核查竞买人关联关系，发现串标立即取消资格。")
        self.p("标的瑕疵：若交割时发现未披露瑕疵，立即暂停交割，与院方、买受人协商解决。")
        self.p("成立专项应急小组，由公司总经理任组长，24小时待命，1小时内响应。")
        self.page_break()

    # ═══════════════════════════════
    # 六、服务承诺
    # ═══════════════════════════════
    def section_commitments(self):
        self.h("六、服务承诺", level=1)
        self.p("一、合规承诺：严格遵守《中华人民共和国拍卖法》《行政事业性国有资产管理条例》等法律法规及院方规章制度，确保拍卖活动合法合规，无任何法律风险。")
        self.p("二、专业承诺：配备专业团队，持证上岗，精准尽调、合理定价、广泛招商、公正竞价，确保成交率100%，力争成交价不低于评估底价。")
        self.p("三、时效承诺：严格遵守响应时效及关键节点时限，不拖延、不推诿。")
        self.p("四、透明承诺：全流程公开透明、全程留痕、可追溯可核查。主动向院方反馈项目进展，接受全程监督。")
        self.p("五、保密承诺：对院方提供的所有资料、标的底价、竞买人信息、成交价格等严格保密，服务结束后永久保密。")
        self.p("六、售后承诺：项目完成后提供免费售后咨询服务，协助院方处理后续交割、税费、档案查阅等问题。")
        self.p("七、廉洁承诺：不接受院方工作人员、竞买人的礼品、礼金、宴请等不正当利益。不与竞买人恶意串通。不泄露标的相关保密信息。")
        self.p(f"承诺单位（盖章）：{C['name']}")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

    # ═══════════════════════════════
    # 七、管理制度
    # ═══════════════════════════════
    def section_management(self):
        self.h("七、内部管理制度", level=1)

        self.h("7.1 拍卖业务管理制度", level=2)
        self.p("公司制定了完善的拍卖业务管理制度，明确了业务全流程管理要求，涵盖委托受理、标的审核、拍卖公告、标的展示、竞买登记、拍卖会实施、价款结算、标的交付等各个环节。各岗位人员职责明确，建立业务复核机制，要求关键环节实行双人复核、留痕记录，确保业务操作合规可控，有效防范业务开展过程中的法律风险和经营风险，保障各方合法权益。")

        self.h("7.2 现场组织管理制度", level=2)
        self.p("公司制定了现场组织管理制度，明确现场组织架构及人员职责，设立现场总负责人、拍卖师、记录员、安保人员、接待人员等岗位。根据拍卖标的类型和规模，合理划分竞价区域、成交区域、公告区域、观众席区、后勤保障区，设置清晰的标识系统。制定了现场突发事件应急预案，针对人员突发疾病、设备故障、恶意扰乱秩序等情况，明确处置流程和责任人员。")

        self.h("7.3 档案管理制度", level=2)
        self.p("公司制定了档案管理制度，明确档案归档范围涵盖拍卖业务全流程相关资料。设立专用档案室，实行电子档案与纸质档案双轨管理，建立本地备份+异地灾备机制，定期开展备份。档案保管期限：国有资产拍卖档案永久保管。档案利用方面，明确利用权限和审批流程。")

        self.h("7.4 保密制度", level=2)
        self.p("公司制定了严格的保密制度，明确保密范围包括拍卖标的底价、委托人及竞买人个人信息、竞价记录、成交价格等业务核心数据。要求全体员工签订保密协议，涉密文件由专人保管，严禁私自复制、传播。建立信息安全监测机制，系统操作日志自动记录，日志留存时间不少于6个月。")

        self.h("7.5 质疑投诉处理制度", level=2)
        self.p("公司制定了质疑投诉处理制度，坚持公平公正、及时高效、实事求是的原则。明确了质疑投诉的受理范围、受理渠道和处理流程。建立了质疑投诉处理台账，定期对质疑投诉处理情况进行汇总分析，不断优化拍卖流程和管理制度。")

        self.h("7.6 廉洁从业制度", level=2)
        self.p("公司制定了廉洁从业制度，要求全体员工自觉践行廉洁诚信的职业操守。严禁员工利用职务之便索取、收受不正当利益；严禁与委托人、竞买人恶意串通；严禁弄虚作假、徇私舞弊。设立廉洁监督举报渠道，将廉洁从业情况纳入员工绩效考核。")
        self.p(f"承诺单位（盖章）：{C['name']}")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

    # ═══════════════════════════════
    # 八、廉洁从业承诺
    # ═══════════════════════════════
    def section_integrity(self):
        self.h("八、廉洁从业承诺书", level=1)
        self.p(f"为规范拍卖服务行为，维护{BID['buyer']}利益及行业风气，{C['name']}郑重作出以下廉洁从业承诺：")
        self.p("一、严格遵守国家法律法规、行业自律规定及院方廉洁要求，坚守廉洁底线。")
        self.p("二、不接受院方工作人员、竞买人、中介机构的礼品、礼金、消费卡、有价证券等财物。")
        self.p("三、不与竞买人恶意串通，不泄露标的底价、竞价规则、保密信息。")
        self.p("四、不向院方工作人员行贿、回扣、提成等不正当利益。")
        self.p("五、公开收费标准、服务内容、操作流程，不违规收费、变相收费。")
        self.p("六、主动接受院方、纪检监察部门、行业协会及社会公众的监督。若违反本廉洁承诺，自愿接受终止合作、追究违约责任的处理。")
        self.p(f"承诺单位（盖章）：{C['name']}")
        self.p(f"法定代表人（签字）：")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

    # ═══════════════════════════════
    # 九、执业合规说明
    # ═══════════════════════════════
    def section_compliance(self):
        self.h("九、执业合规情况说明", level=1)
        self.p(f"{C['name']}自{C['founded']}成立以来，严格依据《中华人民共和国拍卖法》《拍卖管理办法》及相关法律法规、行业规范开展经营活动。")
        self.p("公司已依法取得《拍卖经营批准证书》，证书在有效期内，已按要求完成年度核验，不存在证书过期、被暂扣、吊销或未按规定变更的情形。公司严格按照批准的经营范围开展拍卖业务，无超范围经营、出租、擅自转让拍卖经营权等违规行为。")
        self.p("注册拍卖师均已通过全国统一考试，取得执业资格证书，并在中国拍卖行业协会完成注册备案，执业证书均在有效期内。拍卖师仅在本公司注册执业，无兼职、出借执业资格证书等违规行为。")
        self.p("公司建立委托—审核—公告—展示—竞买—拍卖—成交—归档全链条合规管理制度，每一个环节均合法合规、公开透明。")
        self.p("截至目前，经营状态为正常开业，未被市场监管部门纳入经营异常名录、严重违法失信企业名单，无重大违法违规记录，执业合规情况良好。")
        self.p(f"承诺单位（盖章）：{C['name']}")
        self.p(f"日期：{date.today().year}年{date.today().month}月{date.today().day}日")
        self.page_break()

    # ═══════════════════════════════
    # 十、其他
    # ═══════════════════════════════
    def section_other(self):
        self.h("十、其他材料", level=1)
        self.p("（根据采购文件要求，如有其他需要补充的证明材料，请在此处添加。）", indent=True)
        self.page_break()

    # ═══════════════════════════════
    # 汇总
    # ═══════════════════════════════
    def build_all(self):
        self.cover()
        self.toc()
        self.section_qualifications()
        self.section_company()
        self.section_team()
        self.section_projects()
        self.section_service_plan()
        self.section_commitments()
        self.section_management()
        self.section_integrity()
        self.section_compliance()
        self.section_other()
        os.makedirs(os.path.dirname(self.output), exist_ok=True)
        self.doc.save(self.output)
        print(f"标书已生成: {self.output}")
        print(f"文件大小: {os.path.getsize(self.output)/1024:.1f} KB")


if __name__ == "__main__":
    b = BidDoc()
    b.build_all()
