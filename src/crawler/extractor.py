"""
信息提取器 — 从公告详细页提取联系人、电话、邮箱等
"""
import re


def extract_contact(text):
    """
    从文本中提取联系信息
    返回: dict {phone, email, contact_name, address, original_link}
    """
    info = {
        "phone": [],
        "email": [],
        "contact_name": [],
        "address": None,
    }

    # ── 提取手机号 ──
    phones = re.findall(r'1[3-9]\d{9}', text)
    info["phone"].extend(phones)
    # 带分隔符的手机号 (130-5123-8215, 130 5123 8215)
    dashed = re.findall(r'1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}', text)
    for p in dashed:
        clean = p.replace('-', '').replace(' ', '')
        if clean not in info["phone"]:
            info["phone"].append(clean)

    # ── 提取座机号 ──
    landlines = re.findall(r'0\d{2,3}[-\s]?\d{7,8}', text)
    info["phone"].extend(landlines)

    # ── 提取邮箱 ──
    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    info["email"].extend(emails)

    # ── 提取联系人（带标签的） ──
    contact_patterns = [
        r'(?:联系人|项目联系人|经办人|被授权人)[：:]\s*(\S{2,4})',
        r'(?:联\s*系\s*人|项\s*目\s*联\s*系\s*人)[：:]\s*(\S{2,4})',
    ]
    for pat in contact_patterns:
        contacts = re.findall(pat, text)
        info["contact_name"].extend(contacts)

    # ── 提取带标签的电话 ──
    labeled_phone_patterns = [
        r'(?:联系电话|联系人电话|电话|联系方式|咨询电话|手机)[：:]\s*(\d{3,4}[-]?\d{6,8}(?:[-]\d{1,6})?)',
        r'(?:联系电话|联系人电话|电话|联系方式|咨询电话|手机)[：:]\s*(1[3-9]\d{9})',
    ]
    for pat in labeled_phone_patterns:
        labeled_phones = re.findall(pat, text)
        for p in labeled_phones:
            if p not in info["phone"]:
                info["phone"].append(p)

    # ── 提取地址 ──
    addr_patterns = [
        r'(?:地点|地址|提交地点|比选地点|开标地点)[：:]\s*(.{5,50}?)(?:[。；\n]|$)',
        r'(?:河北省石家庄市.{3,40}?(?:号|楼|层|室))',
    ]
    for pat in addr_patterns:
        match = re.search(pat, text)
        if match:
            info["address"] = match.group(1) if match.lastindex else match.group(0)
            break

    # ── 去重 ──
    info["phone"] = list(dict.fromkeys(info["phone"]))
    info["email"] = list(dict.fromkeys(info["email"]))
    info["contact_name"] = list(dict.fromkeys(info["contact_name"]))

    return info


def extract_registration_method(text):
    """
    提取报名方式描述
    返回: dict {method, file_method, file_price, required_docs, deadline, file_start, file_end}
    """
    result = {
        "method": None,        # 报名方式: 邮件/现场/线上
        "file_method": None,   # 文件获取方式: 现场购买/网上下载/邮件发送
        "file_price": None,    # 文件售价
        "file_start": None,    # 文件获取开始时间
        "file_end": None,      # 文件获取截止时间
        "required_docs": [],   # 需要提交的文件
        "deadline": None,      # 投标/响应截止时间
    }

    # ── 文件获取方式（优先级最高，最细致） ──
    if "现场购买" in text or "现场获取" in text or "现场发售" in text:
        result["file_method"] = "现场购买"
    elif "网上下载" in text or "线上获取" in text or "自行下载" in text:
        result["file_method"] = "网上下载"
    elif "邮件发送" in text or "邮件获取" in text or "邮箱获取" in text:
        result["file_method"] = "邮件发送"
    elif re.search(r'(?:获取方式|文件获取).*?([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', text):
        result["file_method"] = "邮件发送"

    # ── 文件售价 ──
    price_match = re.search(r'(?:售价|文件费|标书费|询比文件售价)[：:]\s*(\d+)\s*元', text)
    if price_match:
        result["file_price"] = f"{price_match.group(1)}元"
    else:
        price_match = re.search(r'(?:每套|每份)\s*(\d+)\s*元', text)
        if price_match:
            result["file_price"] = f"{price_match.group(1)}元"

    # ── 文件获取时间窗口 ──
    time_patterns = [
        r'(?:获取时间|发售时间|文件获取时间|招标文件获取时间)[：:]\s*(\d{4}[年/-]\d{1,2}[月/-]\d{1,2}[日]?\s*.*?(?:至|到|-)\s*.*?(\d{4}[年/-]\d{1,2}[月/-]\d{1,2}[日]?))',
        r'(?:获取时间|发售时间)[：:].*?(\d{4}[年/-]\d{1,2}[月/-]\d{1,2}[日]?).*?(?:至|到|-).*?(\d{4}[年/-]\d{1,2}[月/-]\d{1,2}[日]?)',
    ]
    for pat in time_patterns:
        match = re.search(pat, text)
        if match:
            result["file_start"] = match.group(1)[:16]
            if match.lastindex and match.lastindex >= 2:
                result["file_end"] = match.group(2)[:16]
            break

    # ── 报名方式 ──
    if re.search(r'(?:报名方式|获取办法).*?([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', text):
        result["method"] = "邮件报名"
    elif "现场报名" in text:
        result["method"] = "现场报名"
    elif "网上报名" in text or "线上报名" in text:
        result["method"] = "在线报名"

    # ── 需要的文件 ──
    doc_keywords = ["营业执照", "税务登记证", "组织机构代码证", "法定代表人授权委托书",
                    "被授权人身份证", "拍卖经营批准证书", "身份证"]
    for doc in doc_keywords:
        if doc in text:
            result["required_docs"].append(doc)

    # ── 投标/响应截止日期 ──
    deadline_patterns = [
        r'(?:截止时间|递交截止时间|响应文件截止|报名截止|开标时间)[：:]\s*(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?\s*\d{0,2}[：:时]?\d{0,2})',
        r'(\d{4}年\d{1,2}月\d{1,2}日\s*\d{1,2}[：:时]\d{2})',
    ]
    for pat in deadline_patterns:
        match = re.search(pat, text)
        if match:
            result["deadline"] = match.group(1) if match.lastindex else match.group(0)
            break

    return result


def extract_all(text, url):
    """
    从公告全文一次性提取所有信息
    返回: Announcement dict
    """
    contact = extract_contact(text)
    registration = extract_registration_method(text)

    return {
        "url": url,
        "phone": "; ".join(contact["phone"]),
        "email": "; ".join(contact["email"]),
        "contact_name": "; ".join(contact["contact_name"]),
        "address": contact["address"],
        "registration_method": registration["method"] or "",
        "file_method": registration["file_method"] or "",
        "file_price": registration["file_price"] or "",
        "file_start": registration["file_start"] or "",
        "file_end": registration["file_end"] or "",
        "required_docs": "; ".join(registration["required_docs"]),
        "deadline": registration["deadline"] or "",
    }
