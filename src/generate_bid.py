#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
拍卖公司投标书生成器
用法: python generate_bid.py <比选文件.docx> [输出文件名.docx]
"""

import sys
import os
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# ═══════════════════════════════════════════
# 公司信息（可修改）
# ═══════════════════════════════════════════
COMPANY = {
    "name": "河北玖贸拍卖有限公司",
    "credit_code": "91130108MA7M8K3G8M",
    "legal_rep": "周天舜",
    "legal_rep_gender": "男",
    "legal_rep_age": "38",
    "legal_rep_title": "总经理",
    "address": "河北省石家庄市长安区和平东路209号荣盛华府东区商务中心A塔酒店综合楼1011",
    "company_type": "有限责任公司",
    "founded": "2022年03月28日",
    "capital": "伍佰万元整",
    "total_staff": "20",
    "professional_staff": "5",
    "contact": "于瑾",
    "contact_phone": "18633093143",
    "contact_id": "130105198505040327",
    "contact_gender": "女",
    "contact_age": "41",
    "contact_title": "办公室经理",
    "business_scope": "许可项目：拍卖业务。(依法须经批准的项目，经相关部门批准后方可开展经营活动，具体经营项目以相关部门批准文件或许可证件为准)",
    "in_shijiazhuang": True,
    "property_type": "租赁",
}


class BidGenerator:
    def __init__(self, output_path="投标书.docx"):
        self.doc = Document()
        self.output_path = output_path
        self._setup_page()

    def _setup_page(self):
        for section in self.doc.sections:
            section.top_margin = Cm(2.54)
            section.bottom_margin = Cm(2.54)
            section.left_margin = Cm(3.18)
            section.right_margin = Cm(3.18)
        style = self.doc.styles['Normal']
        style.font.name = '宋体'
        style.font.size = Pt(12)
        style.paragraph_format.line_spacing = 1.5

    def heading(self, text, level=1):
        h = self.doc.add_heading(text, level=level)
        for run in h.runs:
            run.font.color.rgb = RGBColor(0, 0, 0)
            run.font.name = '黑体'
        return h

    def para(self, text, bold=False, align=None, size=12, indent=False):
        p = self.doc.add_paragraph()
        run = p.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)
        run.font.name = '宋体'
        if align is not None:
            p.alignment = align
        if indent:
            p.paragraph_format.first_line_indent = Pt(24)
        return p

    def placeholder(self, label):
        """红色占位符，提醒需要手动填写"""
        p = self.doc.add_paragraph()
        run = p.add_run(f'【{label}】')
        run.bold = True
        run.font.size = Pt(12)
        run.font.name = '宋体'
        run.font.color.rgb = RGBColor(180, 0, 0)
        return p

    def image_placeholder(self, label):
        """证照图片占位"""
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f'[ {label} ]')
        run.font.size = Pt(14)
        run.font.name = '宋体'
        run.font.color.rgb = RGBColor(128, 128, 128)

    # ═══════════════════════════════════════
    # COVER
    # ═══════════════════════════════════════
    def generate_cover(self):
        self.para('', size=12)
        self.para('【比选人全称】资产评估机构和拍卖机构比选',
                  bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=18)
        self.para('', size=12)
        self.para('', size=12)
        self.para('比 选 申 请 书',
                  bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=24)
        self.para('', size=12)
        self.para('', size=12)
        self.para(f'比选申请人：{COMPANY["name"]}（全称并加盖单位公章）',
                  align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.para('', size=12)
        self.para('法定代表人：（盖章或签字）',
                  align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.para('', size=12)
        self.para('申请类别：□ 资产评估机构  ☑ 拍卖机构',
                  align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.para('', size=12)
        # 日期 - 当前日期
        from datetime import date
        today = date.today()
        self.para(f'日 期：{today.year}年{today.month}月{today.day}日',
                  align=WD_ALIGN_PARAGRAPH.CENTER, size=14)
        self.doc.add_page_break()

    # ═══════════════════════════════════════
    # TABLE OF CONTENTS
    # ═══════════════════════════════════════
    def generate_toc(self):
        self.heading('目 录', level=1)
        toc = [
            '一、资格审查资料',
            '二、法定代表人身份证明及委托书',
            '三、服务收费标准承诺函',
            '四、拟投入人员情况',
            '五、同类业绩及证明材料',
            '六、场地与设施条件及证明材料',
            '七、内部制度建设情况',
            '八、服务方案及服务承诺',
            '九、执业合规情况说明',
            '十、比选申请人认为需要提供的其他资料',
        ]
        for item in toc:
            self.para(item, size=12)
        self.para('注：申请书应编制页码，页码与目录对应准确。', size=10)
        self.doc.add_page_break()

    # ═══════════════════════════════════════
    # 一、资格审查资料
    # ═══════════════════════════════════════
    def generate_section1(self):
        self.heading('一、资格审查资料', level=1)
        self.heading('（一）申请机构基本情况表', level=2)
        self.para(f'机构名称：{COMPANY["name"]}　　统一社会信用代码：{COMPANY["credit_code"]}', size=11)
        self.para(f'法定代表人：{COMPANY["legal_rep"]}　　注册地址：{COMPANY["address"]}', size=11)
        self.para(f'机构性质：☑ {COMPANY["company_type"]}　　□合伙企业　　□其他', size=11)
        self.para(f'成立时间：{COMPANY["founded"]}　　注册资金：{COMPANY["capital"]}', size=11)
        self.para(f'从业总人数：{COMPANY["total_staff"]}　　专职执业人数：{COMPANY["professional_staff"]}', size=11)
        self.para(f'申请类别：□ 资产评估机构　　☑ 拍卖机构', size=11)
        self.para(f'联系人：{COMPANY["contact"]}　　联系电话：{COMPANY["contact_phone"]}', size=11)
        self.para(f'主营范围：{COMPANY["business_scope"]}', size=11)
        self.para(f'注册地是否在石家庄市内五区及正定县：☑ 是　　□ 否', size=11)
        self.para(f'场地性质：□ 自购　　☑ {COMPANY["property_type"]}', size=11)

        self.heading('（二）资质证明材料', level=2)
        self.para('1. 营业执照复印件', bold=True)
        self.image_placeholder('请在此处粘贴营业执照复印件（加盖公章）')
        self.doc.add_page_break()
        self.para('2. 专项资质证明材料', bold=True)
        self.para('拍卖经营批准证书复印件')
        self.image_placeholder('请在此处粘贴拍卖经营批准证书复印件（加盖公章）')
        self.doc.add_page_break()
        self.para('3. 满足比选文件资格条件要求的其他证明材料', bold=True)
        self.para('（根据比选文件要求补充）')
        self.doc.add_page_break()

        self.heading('（三）相关承诺函', level=2)

        # 承诺函1
        self.heading('1. 具有健全的财务会计制度、依法缴纳税收和社会保障资金的承诺函', level=3)
        self.para(f'致：【比选人名称】', indent=True)
        self.para(f'{COMPANY["name"]}（以下简称"我方"），统一社会信用代码：{COMPANY["credit_code"]}，注册地址：{COMPANY["address"]}，法定代表人：{COMPANY["legal_rep"]}，系依法注册设立、合法经营的拍卖企业，持有有效的拍卖经营相关资质，严格按照《中华人民共和国拍卖法》等相关法律法规开展经营活动。为郑重申明我方在财务会计、税收及社会保障资金缴纳方面的合规性，我方自愿作出如下承诺：', indent=True)
        self.para('一、我方具有健全的财务会计制度', bold=True, indent=True)
        self.para('我方严格遵循《中华人民共和国会计法》《企业会计准则》等国家相关法律法规及行业规范，建立了完整、规范、健全的财务会计管理制度，涵盖财务核算、账簿设置、凭证管理、资金管理、财务监督等各个环节，确保财务工作的合法性、规范性和真实性。我方配备了专业的财务会计人员，所有财务人员均具备相应的从业资质，保证财务会计资料的真实、准确、完整，能够清晰反映我方的经营状况、财务收支情况及资产负债情况，主动接受财政、审计等相关部门的监督检查。同时，结合拍卖行业经营特点，建立了针对性的财务管控机制，规范拍卖佣金收取、款项结算等流程，保障资金流向清晰可查，防范财务风险。', indent=True)
        self.para('二、我方依法缴纳税收', bold=True, indent=True)
        self.para('我方深刻认识到依法纳税是企业应尽的社会责任和法定义务，严格遵守《中华人民共和国税收征收管理法》《中华人民共和国增值税暂行条例》《中华人民共和国企业所得税法》等各项税收法律法规及相关政策规定，自觉接受税务机关的管理、监督和检查。我方建立了完善的税务管理体系，严格按照规定的期限和内容，如实进行纳税申报，准确计算应纳税额，按时、足额缴纳各项税款，绝不发生偷税、漏税、抗税、骗税等违法违规行为。我方过往经营期间纳税记录良好，无税务违法违规记录。', indent=True)
        self.para('三、我方依法缴纳社会保障资金', bold=True, indent=True)
        self.para('我方高度重视员工社会保障权益，严格遵守《中华人民共和国社会保险法》等国家及地方社会保障相关法律法规和政策规定，依法为全体在职员工办理社会保险登记手续。我方严格按照国家和地方规定的缴费基数、缴费比例，如实申报员工工资收入情况，按时、足额缴纳各项社会保险费。我方建立了健全的社会保险缴纳管理制度，积极配合社会保险经办机构的审核、稽核等工作，切实保障员工的合法权益。我方过往社保缴纳记录良好，无违反社会保障相关法律法规的行为。', indent=True)
        self.para('四、责任承诺', bold=True, indent=True)
        self.para('我方郑重承诺，上述关于健全财务会计制度、依法缴纳税收和社会保障资金的表述均真实、准确、完整，不存在任何虚假陈述、隐瞒或遗漏。若经查实，我方存在违反上述承诺的行为，自愿承担由此产生的一切法律责任、经济损失及相应的行政处罚，同时愿意承担因此给接收方造成的全部损失。本承诺函自加盖我方公章、法定代表人或授权代表签字之日起生效。', indent=True)
        self.para('')
        self.para(f'承诺方（盖章）：{COMPANY["name"]}')
        self.para(f'日期：【年】年【月】月【日】日')
        self.doc.add_page_break()

        # 承诺函2
        self.heading('2. 未处于禁止从业处罚期、无重大违法失信记录的承诺函', level=3)
        self.para(f'致：【比选人名称】', indent=True)
        self.para(f'{COMPANY["name"]}（以下简称"我方"），统一社会信用代码：{COMPANY["credit_code"]}，注册地址：{COMPANY["address"]}，法定代表人：{COMPANY["legal_rep"]}，系依法注册设立、合法经营的拍卖企业，持有有效拍卖经营资质。现就未处于禁止从业处罚期、无重大违法失信记录作出如下承诺：', indent=True)
        self.para('一、未处于禁止从业处罚期', bold=True, indent=True)
        self.para(f'我方自{COMPANY["founded"]}成立至今，严格遵守拍卖行业监管规定及市场准入规则，未被各级市场监管、商务、财政等行政主管部门处以吊销拍卖经营资质、责令停业整顿、禁止开展拍卖业务等行政处罚；未被列入拍卖行业黑名单或市场禁入名单，当前及承诺期内均未处于任何禁止从业、限制从业的处罚期限内。', indent=True)
        self.para('二、无重大违法记录', bold=True, indent=True)
        self.para('我方承诺，自成立以来及本承诺函签署之日前三年内，在中华人民共和国境内经营活动中，无任何重大违法记录：无因违反《中华人民共和国拍卖法》《税收征收管理法》《社会保险法》等法律法规受到重大行政处罚的记录；无涉及商业贿赂、欺诈、串通拍卖等严重违法违规经营行为。', indent=True)
        self.para('三、无重大失信记录', bold=True, indent=True)
        self.para('我方始终恪守诚信经营原则，信用状况良好：未被人民法院列入失信被执行人名单；未被市场监管部门列入经营异常名录、严重违法失信企业名单；未被税务部门列入重大税收违法案件当事人名单；未被政府采购、公共资源交易监管部门列入严重违法失信行为记录名单。', indent=True)
        self.para('四、责任承诺', bold=True, indent=True)
        self.para('我方郑重确认，上述承诺内容真实、准确、完整，无任何虚假陈述、隐瞒或遗漏。若经查实我方存在违反本承诺的行为，自愿承担由此产生的全部法律责任、经济损失及行政处罚。', indent=True)
        self.para('')
        self.para(f'承诺方（盖章）：{COMPANY["name"]}')
        self.para(f'日期：【年】年【月】月【日】日')
        self.doc.add_page_break()

        # 承诺函3
        self.heading('3. 无关联关系、不串通投标的廉洁承诺函', level=3)
        self.para(f'致：【比选人名称】', indent=True)
        self.para(f'{COMPANY["name"]}（以下简称"我方"），统一社会信用代码：{COMPANY["credit_code"]}，承诺如下：', indent=True)
        self.para('一、无关联关系承诺', bold=True, indent=True)
        self.para('1. 我方与本次比选项目的比选人、代理机构，以及参与本次活动的其他申请人之间，不存在任何可能影响公平竞争的关联关系，包括但不限于股权关联、亲属关联、管理关联、合作关联等。', indent=True)
        self.para('2. 我方的法定代表人、控股股东、主要管理人员，与上述单位的相关负责人、工作人员无夫妻关系、直系血亲关系、三代以内旁系血亲关系或其他可能影响公平竞争的亲属关系、利益关联关系。', indent=True)
        self.para('3. 我方未与其他参与本次活动的主体共享经营场所、财务账户、人员团队，未存在共同出资、联合经营等可能影响独立申请、竞买决策的关联情形。', indent=True)
        self.para('二、不串通投标承诺', bold=True, indent=True)
        self.para('1. 我方严格遵守投标、拍卖相关法律法规及项目相关规定，秉持公平竞争原则，独立编制申请文件，不与任何其他申请人相互串通。', indent=True)
        self.para('2. 不向比选人、代理机构及其相关工作人员行贿，不提供回扣、宴请、礼品、礼金及其他不正当利益。', indent=True)
        self.para('3. 不伪造、变造申请相关资料，不提供虚假资质、虚假业绩、虚假证明文件。', indent=True)
        self.para('三、廉洁自律与责任承诺', bold=True, indent=True)
        self.para('我方严格加强内部管理，规范员工行为。若经查实，我方存在关联关系未如实披露、串通投标或其他不正当竞争行为，自愿接受相关法律法规的处罚。', indent=True)
        self.para('')
        self.para(f'承诺方（盖章）：{COMPANY["name"]}')
        self.para(f'日期：【年】年【月】月【日】日')
        self.doc.add_page_break()

    # ═══════════════════════════════════════
    # 二、法定代表人身份证明及委托书
    # ═══════════════════════════════════════
    def generate_section2(self):
        self.heading('二、法定代表人身份证明及委托书', level=1)
        self.heading('（一）法定代表人身份证明', level=2)
        self.para(f'单位名称：{COMPANY["name"]}')
        self.para(f'单位性质：{COMPANY["company_type"]}')
        self.para(f'地  址：{COMPANY["address"]}')
        self.para(f'成立时间：{COMPANY["founded"]}')
        self.para('经营期限：【起始日期】至【终止日期/无固定期限】')
        self.para(f'姓  名：{COMPANY["legal_rep"]}　　性别：{COMPANY["legal_rep_gender"]}　　年龄：{COMPANY["legal_rep_age"]}　　职务：{COMPANY["legal_rep_title"]}')
        self.para(f'系{COMPANY["name"]}的法定代表人。')
        self.para('特此证明。')
        self.para('')
        self.image_placeholder('法定代表人身份证正反面复印件粘贴处')
        self.para('')
        self.para(f'代理机构：{COMPANY["name"]}（盖章）')
        self.para(f'日  期：【年】年【月】月【日】日')
        self.para('注：法定代表人递交申请书时，请携带本证明及身份证原件，以备核验。', size=10)
        self.doc.add_page_break()

        self.heading('（二）法定代表人授权委托书', level=2)
        self.para(f'本授权委托书声明：我{COMPANY["legal_rep"]}系{COMPANY["name"]}的法定代表人，现授权委托{COMPANY["name"]}的{COMPANY["contact"]}为我公司签署【比选人名称】拍卖机构比选申请书的法定代表人授权委托代理人，我承认代理人全权代表我所签署本比选申请书的内容。', indent=True)
        self.para('代理人无转委托权，特此委托。', indent=True)
        self.para(f'代理人：{COMPANY["contact"]}　　（签字）　　性别：{COMPANY["contact_gender"]}　　年龄：{COMPANY["contact_age"]}')
        self.para(f'身份证号码：{COMPANY["contact_id"]}　　职务：{COMPANY["contact_title"]}')
        self.para('')
        self.image_placeholder('被授权人身份证正反面复印件粘贴处')
        self.para('')
        self.para(f'代理机构：{COMPANY["name"]}（盖章）')
        self.para(f'法定代表人：（印章或签字）')
        self.para(f'日  期：【年】年【月】月【日】日')
        self.para('注：授权代理人递交申请书时，请携带本证明及身份证原件，以备核验。', size=10)
        self.doc.add_page_break()

    # ═══════════════════════════════════════
    # 九、执业合规情况说明 (先生成这个，因为内容固定)
    # ═══════════════════════════════════════
    def generate_section9(self):
        self.heading('九、执业合规情况说明', level=1)
        self.para(f'为严格落实拍卖行业监管要求，强化企业合规经营意识，规范执业行为，{COMPANY["name"]}（以下简称"公司"）严格依据《中华人民共和国拍卖法》《拍卖管理办法》及相关法律法规、行业规范，对公司执业合规情况进行全面梳理，现将具体情况说明如下：', indent=True)

        self.heading('（一）企业基本信息及资质合规情况', level=2)
        self.para(f'公司成立于{COMPANY["founded"]}，注册地址为{COMPANY["address"]}，实际经营地址与注册地址一致，不存在地址异常情况。公司注册资本{COMPANY["capital"]}，企业类型为{COMPANY["company_type"]}，统一社会信用代码为{COMPANY["credit_code"]}。', indent=True)
        self.para('公司已依法取得《拍卖经营批准证书》，证书在有效期内，已按要求完成年度核验，不存在证书过期、被暂扣、吊销或未按规定变更的情形。公司严格按照批准的经营范围开展拍卖业务，无超范围经营、出租、擅自转让拍卖经营权等违规行为。截至目前，经营状态为正常开业，未被市场监管部门纳入经营异常名录、严重违法失信企业名单，无重大违法违规记录。', indent=True)

        self.heading('（二）从业人员管理合规情况', level=2)
        self.para('公司严格执行拍卖从业人员执业资格管理制度：', indent=True)
        self.para('1. 拍卖师管理：公司聘任的注册拍卖师均已通过全国统一考试，取得《中华人民共和国拍卖师执业资格证书》，并在中国拍卖行业协会完成注册备案，执业证书均在有效期内。拍卖师严格遵守《拍卖师执业行为规范》，仅在本公司注册执业，无兼职、出借执业资格证书等违规行为。', indent=True)
        self.para('2. 从业人员资质：公司拍卖从业人员均已取得相应的拍卖从业人员资格证书。新入职员工均按要求完成不少于40课时的岗前合规培训，培训记录完整存档；定期组织在岗员工开展合规培训及政策学习。', indent=True)
        self.para('3. 岗位设置：公司设立独立的合规管理岗位，负责全流程合规审查、风险防控及从业人员合规培训；法务、财务、业务等岗位分工明确、相互分离。', indent=True)

        self.heading('（三）拍卖业务全流程合规情况', level=2)
        self.para('公司严格按照法律法规及行业规范，建立"委托—审核—公告—展示—竞买—拍卖—成交—归档"全链条合规管理制度，确保每一个环节合法合规、公开透明。', indent=True)
        self.para('1. 委托环节合规：所有拍卖标的均由委托人提供合法有效的权属证明、身份证明及相关授权文件，公司建立"业务部门初审+法务部门复核"的双审核机制。所有委托关系均签订书面委托合同，合同要素完整。', indent=True)
        self.para('2. 公告与展示环节合规：拍卖公告内容真实、准确、完整，通过报纸媒体、中国拍卖行业协会拍卖信息发布平台同步发布，发布时间均早于拍卖日7日。拍卖标的展示时长不少于2日。', indent=True)
        self.para('3. 竞买与拍卖环节合规：严格核查竞买人身份信息，保证金均通过公司对公账户收取。拍卖师严格按照拍卖规则及执业规范操作，拍卖过程全程录音录像，录像资料按规定保存不少于3年。', indent=True)
        self.para('4. 成交与归档环节合规：所有成交项目均当场签署《成交确认书》，确认书内容完整。佣金收取严格按照委托合同约定及行业标准执行。拍卖业务结束后，及时将相关资料整理归档。', indent=True)

        self.heading('（四）后续合规工作规划', level=2)
        self.para('一是持续加强法律法规及行业规范学习；二是进一步完善合规管理制度；三是常态化开展自查自纠工作；四是积极配合行业主管部门的监督管理；五是加强行业自律，维护拍卖行业秩序。', indent=True)
        self.para('')
        self.para(f'综上，{COMPANY["name"]}自成立以来，始终将合规经营作为核心经营理念，严格遵守相关法律法规及行业规范，执业合规情况良好。')
        self.para(f'承诺单位：{COMPANY["name"]}')
        self.para(f'日期：【年】年【月】月【日】日')
        self.doc.add_page_break()

    # ═══════════════════════════════════════
    # BUILD ALL
    # ═══════════════════════════════════════
    def generate_all(self):
        self.generate_cover()
        self.generate_toc()
        self.generate_section1()
        self.generate_section2()

        # 三、服务收费标准承诺函
        self.heading('三、服务收费标准承诺函', level=1)
        self.para('我方郑重承诺，本次比选申请的服务收费严格遵守国家相关法律法规及行业规范，具体标准如下：', indent=True)
        self.para('拍卖服务费：参照国家拍卖行业收费规范执行，按拍卖成交金额的约定比例向买受人收取，如国家政策调整，按最新标准执行。', indent=True)
        self.para('我方承诺不超标准收费、不乱收费，不向【比选人名称】收取任何未约定的额外费用。', indent=True)
        self.para('')
        self.para(f'申请机构：{COMPANY["name"]}（全称并加盖公章）')
        self.para('法定代表人：（签字或盖章）')
        self.para(f'日期：【年】年【月】月【日】日')
        self.doc.add_page_break()

        # 四、拟投入人员情况
        self.heading('四、拟投入人员情况', level=1)
        self.placeholder('请填入拟投入团队人员表（姓名/年龄/学历/职称/职位/工作年限/联系电话）')
        self.para('要求：', bold=True)
        self.para('1. 团队人员不少于5人，其中执业拍卖师不少于2人')
        self.para('2. 项目经理具有5年以上高校/行政事业单位国有资产拍卖项目经验')
        self.para('3. 须附人员执业资质证书、行业协会登记截图、近6个月在本单位缴纳社保的证明材料')
        self.para('4. 排序第一位人员为拟负责本项目的项目经理，未经学校书面许可不得更换')
        self.image_placeholder('请在此粘贴：拍卖从业人员技能考核合格证书')
        self.image_placeholder('请在此粘贴：拍卖师注册证书（每人一页）')
        self.image_placeholder('请在此粘贴：近6个月社保缴纳证明')
        self.image_placeholder('请在此粘贴：行业协会登记截图')
        self.doc.add_page_break()

        # 五、同类业绩及证明材料
        self.heading('五、同类业绩及证明材料', level=1)
        self.placeholder('请填入近3年（自【起始日期】至今）河北省内高校、行政事业单位国有资产拍卖项目业绩表')
        self.para('要求：每提供一个项目得2分，满分20分。须提供项目委托协议、拍卖公告、成交确认书，加盖公章。', indent=True)
        self.image_placeholder('请在此粘贴：各项目委托协议、拍卖公告、成交确认书截图')
        self.doc.add_page_break()

        # 六、场地与设施条件及证明材料
        self.heading('六、场地与设施条件及证明材料', level=1)
        self.placeholder('办公场所产权证明或租赁合同')
        self.placeholder('办公场所现场照片')
        self.para('注：在石家庄市市内五区及正定县有固定办公场所的，得6分；设有本地化服务团队，能2小时内响应学校现场服务需求的，得4分。', size=10)
        self.doc.add_page_break()

        # 七、内部制度建设情况
        self.heading('七、内部制度建设情况', level=1)
        self.heading('（一）拍卖业务管理制度', level=2)
        self.para('公司制定了拍卖业务管理制度，明确了业务全流程管理要求，涵盖委托受理、标的审核、拍卖公告、标的展示、竞买登记、拍卖会实施、价款结算、标的交付等各个环节：', indent=True)
        self.para('1. 委托受理阶段，要求严格核实委托人身份证明、标的所有权或处分权证明，签订规范的书面委托拍卖合同；')
        self.para('2. 标的审核阶段，联合法务部门对标的权属、瑕疵等进行全面核查；')
        self.para('3. 拍卖公告阶段，明确公告发布时间（拍卖日七日前）、发布渠道，确保公告载明关键内容；')
        self.para('4. 标的展示阶段，明确展示时间不少于两日，如实披露标的瑕疵；')
        self.para('5. 竞买登记阶段，审核竞买人资格，严禁恶意串通行为；')
        self.para('6. 拍卖会实施阶段，由具备资质的拍卖师主持，严格执行拍卖规则；')
        self.para('7. 价款结算与标的交付阶段，明确结算时限、方式，规范标的交接流程。')
        self.para('同时，制度明确了各岗位人员职责，建立业务复核机制，要求关键环节实行双人复核、留痕记录。', indent=True)

        self.heading('（二）现场组织管理制度', level=2)
        self.para('公司制定了现场组织管理制度，明确现场组织架构及人员职责，设立现场总负责人、拍卖师、记录员、安保人员、接待人员等岗位。制度对现场布置进行了明确规范，合理划分竞价区域、成交区域、公告区域、观众席区、后勤保障区，设置清晰的标识系统。同时，制定了现场突发事件应急预案，确保拍卖会顺利开展。', indent=True)

        self.heading('（三）档案管理制度', level=2)
        self.para('公司制定了档案管理制度，明确档案归档范围涵盖拍卖业务全流程相关资料。档案保管方面，设立专用档案室，建立档案分级分类管理机制，实行电子档案与纸质档案双轨管理，建立"本地备份+异地灾备"机制，定期开展备份。档案利用方面，明确利用权限和审批流程。', indent=True)

        self.heading('（四）保密制度', level=2)
        self.para('公司制定了严格的保密制度，明确保密范围重点包括：拍卖标的底价、委托人及竞买人个人信息、联系方式、竞价记录、成交价格等业务核心数据。要求全体员工签订保密协议，涉密文件由专人保管，严禁私自复制、传播。建立信息安全监测机制，系统操作日志自动记录，日志留存时间不少于6个月。', indent=True)

        self.heading('（五）质疑投诉处理制度', level=2)
        self.para('公司制定了质疑投诉处理制度，坚持"公平公正、及时高效、实事求是"的原则。制度明确了质疑投诉的受理范围、受理渠道和处理流程，建立了质疑投诉处理台账，定期对质疑投诉处理情况进行汇总分析，查找存在的问题，优化拍卖流程和管理制度。', indent=True)

        self.heading('（六）廉洁从业制度', level=2)
        self.para('公司制定了廉洁从业制度，要求全体员工自觉践行廉洁诚信的职业操守。严禁员工利用职务之便索取、收受不正当利益；严禁与委托人、竞买人恶意串通；严禁弄虚作假、徇私舞弊。设立廉洁监督举报渠道，将廉洁从业情况纳入员工绩效考核。', indent=True)

        self.heading('（七）制度建设总结', level=2)
        self.para('目前，公司六大核心内部制度已基本完善，覆盖了拍卖业务全流程及内部管理关键环节。下一步，公司将立足自身发展需求，持续优化完善内部制度体系，强化制度执行力，进一步提升公司规范化管理水平。', indent=True)
        self.para('')
        self.para(f'承诺单位（盖章）：{COMPANY["name"]}')
        self.para(f'日期：【年】年【月】月【日】日')
        self.doc.add_page_break()

        # 八、服务方案及服务承诺
        self.heading('八、服务方案及服务承诺', level=1)
        self.placeholder('请根据具体项目需求定制服务方案。以下为标准框架：')

        self.heading('（一）项目整体服务方案', level=2)
        self.para('1. 项目概况：为【比选人名称】提供国有资产处置全品类拍卖服务，涵盖标的尽调、备案公告、宣传招商、现场/线上竞价、成交结算、档案移交等全流程，严格遵循相关法律法规。', indent=True)
        self.para('2. 服务目标：合规零风险、价值最大化、高效低耗时、服务零投诉。', indent=True)

        self.heading('（二）核心服务流程', level=2)
        self.para('1. 委托受理阶段（1-2个工作日）：对接比选人，现场勘查标的，签订《拍卖委托合同》。')
        self.para('2. 备案与公告阶段（3-7个工作日）：备案，编制拍卖公告，多渠道发布。')
        self.para('3. 招商与预展阶段（公告期内）：定向招商，标的预展，报名审核。')
        self.para('4. 竞价实施阶段（1个工作日）：注册拍卖师主持，全程录音录像。')
        self.para('5. 结算与交割阶段（成交后3-5个工作日）：款项结算，标的交割。')
        self.para('6. 档案移交阶段（交割后2个工作日）：整理全套拍卖资料移交校方归档。')

        self.heading('（三）质量控制措施', level=2)
        self.para('全流程合规管控（双人复核+全程留痕）、团队质量管控（持证上岗+责任到人+考核机制）、标的与招商质量管控（尽调精准+定价合理+招商充分）、竞价现场管控（规则透明+秩序维护+公正监督）。', indent=True)

        self.heading('（四）响应时效承诺', level=2)
        self.para('工作日1小时内响应咨询；校方提供资料后24小时内完成审核；校方提出问题后2小时内响应，24小时内给出解决方案。紧急项目启动绿色通道，全流程时限压缩50%。', indent=True)

        self.heading('（五）应急保障方案', level=2)
        self.para('针对招商不足、竞价异常、标的瑕疵、政策变动、突发状况等常见风险，制定了分级应急处理措施。成立专项应急小组，24小时待命，1小时内响应，3小时内制定处理方案并执行。', indent=True)

        self.heading('（六）档案管理方案', level=2)
        self.para('遵循"一案一档、纸质+电子双存档"原则。项目完成后2个工作日内提交全套档案，双方签署《档案移交确认书》。', indent=True)

        self.heading('（七）服务承诺', level=2)
        self.para('包括合规承诺、专业承诺、时效承诺、透明承诺、保密承诺、售后承诺。', indent=True)

        self.heading('（八）廉洁从业承诺', level=2)
        self.para('公司郑重作出廉洁从业承诺：严格遵守国家法律法规、行业自律规定及校方廉洁要求，坚守廉洁底线。若违反本廉洁承诺，自愿接受终止合作、追究违约责任的处理。', indent=True)
        self.para('')
        self.para(f'承诺单位（盖章）：{COMPANY["name"]}')
        self.para(f'日期：【年】年【月】月【日】日')
        self.doc.add_page_break()

        # 九
        self.generate_section9()

        # 十
        self.heading('十、比选申请人认为需要提供的其他材料', level=1)
        self.placeholder('如有其他需要补充的材料，请在此处添加。')

        # ── SAVE ──
        os.makedirs(os.path.dirname(self.output_path) or '.', exist_ok=True)
        self.doc.save(self.output_path)
        print(f'投标书模板已生成: {self.output_path}')
        print(f'文件大小: {os.path.getsize(self.output_path) / 1024:.1f} KB')


if __name__ == '__main__':
    output = sys.argv[1] if len(sys.argv) > 1 else 'output/投标书模板.docx'
    gen = BidGenerator(output)
    gen.generate_all()
