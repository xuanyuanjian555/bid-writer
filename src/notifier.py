"""
Notification module — sends bid monitoring alerts via email, WeChat Work,
DingTalk, or Feishu webhooks.
"""

import json
import smtplib
from dataclasses import dataclass
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Optional

import requests


@dataclass
class EmailConfig:
    smtp_host: str = "smtp.qq.com"
    smtp_port: int = 587
    sender_email: str = ""
    sender_password: str = ""  # SMTP authorization code
    receiver_emails: list[str] = None

    def __post_init__(self):
        if self.receiver_emails is None:
            self.receiver_emails = []


@dataclass
class WebhookConfig:
    url: str = ""
    bot_type: str = "feishu"  # "feishu", "dingtalk", "wecom"


# ── Email notification ────────────────────────────────────────────────────


def send_email(
    config: EmailConfig,
    subject: str,
    body_html: str,
) -> bool:
    """Send an HTML email notification."""
    if not config.sender_email or not config.receiver_emails:
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = config.sender_email
        msg["To"] = ", ".join(config.receiver_emails)
        msg.attach(MIMEText(body_html, "html", "utf-8"))

        with smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=30) as server:
            server.starttls()
            server.login(config.sender_email, config.sender_password)
            server.sendmail(config.sender_email, config.receiver_emails, msg.as_string())

        return True
    except Exception as e:
        print(f"Email send failed: {e}")
        return False


# ── Webhook notifications ──────────────────────────────────────────────────


def send_feishu(webhook_url: str, title: str, content: str) -> bool:
    """Send notification via Feishu (Lark) webhook."""
    try:
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "blue",
                },
                "elements": [
                    {"tag": "div", "text": {"tag": "lark_md", "content": content}},
                ],
            },
        }
        resp = requests.post(webhook_url, json=payload, timeout=15)
        return resp.status_code == 200
    except Exception as e:
        print(f"Feishu send failed: {e}")
        return False


def send_dingtalk(webhook_url: str, title: str, content: str) -> bool:
    """Send notification via DingTalk webhook."""
    try:
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": f"## {title}\n\n{content}",
            },
        }
        resp = requests.post(webhook_url, json=payload, timeout=15)
        return resp.status_code == 200
    except Exception as e:
        print(f"DingTalk send failed: {e}")
        return False


def send_wecom(webhook_url: str, title: str, content: str) -> bool:
    """Send notification via WeChat Work (企业微信) webhook."""
    try:
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "content": f"## {title}\n\n{content}",
            },
        }
        resp = requests.post(webhook_url, json=payload, timeout=15)
        return resp.status_code == 200
    except Exception as e:
        print(f"WeChat Work send failed: {e}")
        return False


def send_webhook(config: WebhookConfig, title: str, content: str) -> bool:
    """Dispatch to the appropriate webhook sender."""
    senders = {
        "feishu": send_feishu,
        "dingtalk": send_dingtalk,
        "wecom": send_wecom,
    }
    sender = senders.get(config.bot_type)
    if sender:
        return sender(config.url, title, content)
    return False


# ── Bid announcement formatters ────────────────────────────────────────────


def format_bid_alert(announcements: list, max_items: int = 10) -> tuple[str, str, str]:
    """Format bid announcements into alert title, HTML body, and Markdown body."""
    if not announcements:
        return "无新招标信息", "", ""

    today = datetime.now().strftime("%Y-%m-%d")
    title = f"拍卖招标监控日报 — {today}（{len(announcements)} 条新公告）"

    lines_html = ["<h3>今日新发现的拍卖代理机构比选公告：</h3>", "<ol>"]
    lines_md = []

    for i, ann in enumerate(announcements[:max_items], 1):
        lines_html.append(
            f'<li><strong>{ann.title}</strong><br>'
            f'平台：{ann.source_platform} | 日期：{ann.publish_date}<br>'
            f'采购单位：{ann.buyer or "未识别"} | '
            f'联系人：{ann.contact_person or "未识别"}<br>'
            f'<a href="{ann.url}">查看原文</a></li><br>'
        )
        lines_md.append(
            f"{i}. **{ann.title}**\n"
            f"   - 平台：{ann.source_platform}\n"
            f"   - 日期：{ann.publish_date}\n"
            f"   - 采购单位：{ann.buyer or '未识别'}\n"
            f"   - [查看原文]({ann.url})\n"
        )

    lines_html.append("</ol>")
    if len(announcements) > max_items:
        lines_html.append(
            f"<p><em>（仅显示前{max_items}条，完整列表见附件Excel）</em></p>"
        )

    return title, "\n".join(lines_html), "\n".join(lines_md)
