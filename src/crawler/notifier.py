"""
通知推送 — 飞书/钉钉/企业微信
"""
import json
import logging
import requests

logger = logging.getLogger(__name__)


class Notifier:
    """推送通知基类"""

    def __init__(self):
        self._webhook_url = None

    def send(self, title, content):
        raise NotImplementedError


class FeishuNotifier(Notifier):
    """飞书机器人通知"""

    def __init__(self, webhook_url):
        super().__init__()
        self.webhook_url = webhook_url

    def send(self, title, content):
        """发送飞书消息"""
        payload = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                    "template": "red" if "P1" in title else "yellow"
                },
                "elements": [
                    {"tag": "div", "text": {"tag": "lark_md", "content": content}}
                ]
            }
        }

        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=10)
            if resp.status_code == 200:
                logger.info("飞书通知发送成功")
                return True
            else:
                logger.warning(f"飞书通知失败: {resp.text}")
        except Exception as e:
            logger.error(f"飞书通知异常: {e}")
        return False

    def send_announcement(self, announcement):
        """发送单条公告通知"""
        priority_emoji = {1: "🔴", 2: "🟡", 3: "🟢"}
        emoji = priority_emoji.get(announcement.get("priority", 0), "⚪")

        content = (
            f"**{announcement['title']}**\n\n"
            f"发布平台：{announcement.get('platform', 'N/A')}\n"
            f"发布单位：{announcement.get('publisher', 'N/A')}\n"
            f"发布日期：{announcement.get('date', 'N/A')}\n"
            f"联系人：{announcement.get('contact_name', 'N/A')}\n"
            f"电话：{announcement.get('phone', 'N/A')}\n"
            f"邮箱：{announcement.get('email', 'N/A')}\n"
            f"报名方式：{announcement.get('registration_method', 'N/A')}\n"
            f"报名截止：{announcement.get('deadline', 'N/A')}\n"
            f"\n[查看原文]({announcement.get('url', '')})"
        )

        return self.send(
            f"{emoji} [{announcement.get('priority', '?')}级] {announcement.get('title', '新公告')[:50]}",
            content
        )


class DingTalkNotifier(Notifier):
    """钉钉机器人通知"""

    def __init__(self, webhook_url):
        super().__init__()
        self.webhook_url = webhook_url

    def send(self, title, content):
        payload = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": f"## {title}\n\n{content}"
            }
        }

        try:
            resp = requests.post(self.webhook_url, json=payload, timeout=10)
            if resp.status_code == 200:
                logger.info("钉钉通知发送成功")
                return True
        except Exception as e:
            logger.error(f"钉钉通知异常: {e}")
        return False

    def send_announcement(self, announcement):
        priority_emoji = {1: "🔴", 2: "🟡", 3: "🟢"}
        emoji = priority_emoji.get(announcement.get("priority", 0), "⚪")

        content = (
            f"{emoji} **{announcement['title']}**\n\n"
            f"- 平台：{announcement.get('platform', 'N/A')}\n"
            f"- 单位：{announcement.get('publisher', 'N/A')}\n"
            f"- 日期：{announcement.get('date', 'N/A')}\n"
            f"- 联系人：{announcement.get('contact_name', 'N/A')}\n"
            f"- 电话：{announcement.get('phone', 'N/A')}\n"
            f"- 邮箱：{announcement.get('email', 'N/A')}\n"
            f"- 报名截止：{announcement.get('deadline', 'N/A')}\n"
            f"\n[查看原文]({announcement.get('url', '')})"
        )

        return self.send(
            f"[{announcement.get('priority', '?')}级] {announcement.get('title', '新公告')[:50]}",
            content
        )
