"""
通知测试页面 — 预览公告内容，发送测试邮件验证无误后再开通正式通知。
"""

import json
import os
import sys

import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from notifier import (
    EmailConfig,
    WebhookConfig,
    send_email,
    send_webhook,
    format_bid_alert,
)

st.set_page_config(page_title="通知测试", page_icon="📬", layout="wide")

st.title("通知测试")
st.caption("预览通知内容 + 发送测试邮件验证。确认无误后再关闭测试模式。")

# ── Load config ──────────────────────────────────────────────────────────

CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "data", "notify_config.json"
)


def load_config() -> dict:
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_config(cfg: dict):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=4)


config = load_config()

# ── Sidebar: Config status ───────────────────────────────────────────────

with st.sidebar:
    st.header("配置状态")

    test_mode = config.get("test_mode", True)
    if test_mode:
        st.warning("当前：测试模式")
        st.caption(f"测试邮箱：{config.get('test_email', '未设置')}")
    else:
        st.success("当前：正式模式")

    st.divider()

    st.subheader("SMTP 配置")
    email_cfg = config.get("email", {})
    st.text(f"服务器: {email_cfg.get('smtp_host', '未设置')}")
    st.text(f"发件人: {email_cfg.get('sender_email', '未设置')}")
    receivers = email_cfg.get("receiver_emails", [])
    st.text(f"收件人: {', '.join(receivers) if receivers else '未设置'}")

    st.divider()

    st.subheader("Webhook 配置")
    webhook_url = config.get("webhook_url", "")
    if webhook_url:
        st.success(f"已配置 ({config.get('bot_type', '')})")
    else:
        st.caption("未配置")

# ── Main: Test scenarios ─────────────────────────────────────────────────

tab1, tab2, tab3 = st.tabs(["预览通知内容", "发送测试邮件", "通知配置"])

# ── Tab 1: Preview ──────────────────────────────────────────────────────

with tab1:
    st.subheader("预览通知内容")

    st.caption("下方展示的是监控到新公告后你会收到的通知格式。确认标题、排版、链接格式无误。")

    # Generate sample announcements for preview

    sample_announcements = [
        type("Ann", (), {
            "title": "河北师范大学2025年拍卖代理机构比选公告",
            "source_platform": "河北省政府采购网",
            "publish_date": "2025-06-15",
            "buyer": "河北师范大学",
            "contact_person": "张老师",
            "contact_phone": "0311-12345678",
            "url": "http://www.ccgp-hebei.gov.cn/example1",
        })(),
        type("Ann", (), {
            "title": "石家庄市人民医院拍卖服务机构采购项目竞争性磋商公告",
            "source_platform": "中国政府采购网",
            "publish_date": "2025-06-14",
            "buyer": "石家庄市人民医院",
            "contact_person": "李主任",
            "contact_phone": "0311-87654321",
            "url": "http://www.ccgp.gov.cn/example2",
        })(),
        type("Ann", (), {
            "title": "燕山大学废旧物资拍卖代理机构遴选公告",
            "source_platform": "河北招标投标公共服务平台",
            "publish_date": "2025-06-13",
            "buyer": "燕山大学",
            "contact_person": "王老师",
            "contact_phone": "0335-1234567",
            "url": "http://www.hebeieb.com/example3",
        })(),
    ]

    title, body_html, body_md = format_bid_alert(sample_announcements)

    st.markdown(f"### 通知标题：{title}")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("邮件预览（HTML）")
        st.html(body_html)

    with col2:
        st.subheader("消息预览（飞书/钉钉/企微）")
        st.code(body_md, language="markdown")

# ── Tab 2: Send test ─────────────────────────────────────────────────────

with tab2:
    st.subheader("发送测试邮件")

    st.info(
        "点击下方按钮，将发送一封测试通知邮件到你的测试邮箱。\n\n"
        "**发送内容**：与上述预览一致的示例公告通知。\n\n"
        "发送后请检查：\n"
        "1. 邮件是否收到（含垃圾箱）\n"
        "2. 标题和正文格式是否正确\n"
        "3. 链接能否正常打开\n"
        "4. 中文是否有乱码"
    )

    test_email = config.get("test_email", "")

    if not test_email:
        st.warning("请先在「通知配置」标签页设置测试邮箱")
    elif not email_cfg.get("sender_email"):
        st.warning("请在「通知配置」标签页设置发件邮箱 SMTP 信息")
    else:
        col_a, col_b = st.columns(2)

        with col_a:
            st.text_input("测试收件邮箱", value=test_email, disabled=True)

        with col_b:
            st.text_input("发件邮箱", value=email_cfg.get("sender_email", ""), disabled=True)

        if st.button("发送测试邮件", type="primary", use_container_width=True):
            with st.spinner("发送中..."):
                test_cfg = EmailConfig(
                    smtp_host=email_cfg.get("smtp_host", "smtp.qq.com"),
                    smtp_port=email_cfg.get("smtp_port", 587),
                    sender_email=email_cfg["sender_email"],
                    sender_password=email_cfg.get("sender_password", ""),
                    receiver_emails=[test_email],
                )

                success = send_email(test_cfg, title, body_html)

                if success:
                    st.success(f"测试邮件已发送到 {test_email}，请查收")
                    st.caption("如未收到，请检查垃圾箱或 SMTP 配置")
                else:
                    st.error(
                        "发送失败，可能原因：\n"
                        "1. SMTP 服务器地址或端口错误\n"
                        "2. 发件邮箱密码/授权码错误（QQ邮箱需使用授权码，不是登录密码）\n"
                        "3. 网络问题无法连接 SMTP 服务器"
                    )

# ── Tab 3: Config ───────────────────────────────────────────────────────

with tab3:
    st.subheader("通知配置")

    st.caption("修改后点击保存，配置会持久化到 data/notify_config.json")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("测试模式")

        new_test_mode = st.checkbox(
            "启用测试模式",
            value=config.get("test_mode", True),
            help="开启后所有通知只发到测试邮箱，不会发给正式收件人",
        )

        new_test_email = st.text_input(
            "测试邮箱",
            value=config.get("test_email", ""),
            placeholder="your-email@qq.com",
        )

    with col2:
        st.subheader("SMTP 邮箱配置")

        new_smtp_host = st.text_input(
            "SMTP 服务器",
            value=email_cfg.get("smtp_host", "smtp.qq.com"),
        )
        new_smtp_port = st.number_input(
            "SMTP 端口",
            value=email_cfg.get("smtp_port", 587),
            min_value=25, max_value=995,
        )
        new_sender = st.text_input(
            "发件邮箱",
            value=email_cfg.get("sender_email", ""),
            placeholder="your-email@qq.com",
        )
        new_password = st.text_input(
            "邮箱授权码",
            value=email_cfg.get("sender_password", ""),
            type="password",
            help="QQ邮箱：设置→账户→POP3/SMTP服务→生成授权码",
        )

    st.divider()
    st.subheader("Webhook 通知（飞书/钉钉/企微）")

    col_a, col_b = st.columns([3, 1])
    with col_a:
        new_webhook = st.text_input(
            "Webhook URL",
            value=config.get("webhook_url", ""),
            placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/...",
        )
    with col_b:
        new_bot_type = st.selectbox(
            "平台",
            options=["feishu", "dingtalk", "wecom"],
            index=["feishu", "dingtalk", "wecom"].index(config.get("bot_type", "feishu")),
        )

    st.divider()

    if st.button("保存配置", type="primary", use_container_width=True):
        new_config = {
            "test_mode": new_test_mode,
            "test_email": new_test_email,
            "webhook_url": new_webhook,
            "bot_type": new_bot_type,
            "email": {
                "smtp_host": new_smtp_host,
                "smtp_port": new_smtp_port,
                "sender_email": new_sender,
                "sender_password": new_password,
                "receiver_emails": [new_test_email] if new_test_mode else [],
            },
        }
        save_config(new_config)
        st.success("配置已保存！")
        st.rerun()

# ── Footer ───────────────────────────────────────────────────────────────

st.divider()
st.caption(f"配置文件: {CONFIG_PATH}")
