"""
拍卖标书生成系统 — Streamlit 原型
用于河北省拍卖公司自动化撰写投标标书
"""

import io
from datetime import datetime

import streamlit as st
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

from llm_client import create_client, BID_SYSTEM_PROMPT, DEFAULT_BASE_URL, DEFAULT_MODEL
from pdf_parser import extract_text, extract_requirements, extract_key_info
from rag_store import get_rag_store
from validator import validate_bid, format_validation_report

# ── Page config ──────────────────────────────────────────────────────────

st.set_page_config(
    page_title="拍卖标书生成系统",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("拍卖标书生成系统")
st.caption("上传招标文件 PDF → 自动解析要求 → AI 生成标书 → 导出 Word 文档")

# ── Sidebar: API Configuration ───────────────────────────────────────────

with st.sidebar:
    st.header("API 配置")

    if "api_key" not in st.session_state:
        st.session_state.api_key = st.secrets.get("DEEPSEEK_API_KEY", "") if hasattr(st, "secrets") else ""
    if "base_url" not in st.session_state:
        st.session_state.base_url = DEFAULT_BASE_URL
    if "model" not in st.session_state:
        st.session_state.model = DEFAULT_MODEL

    if st.session_state.api_key:
        st.success("API Key 已配置")
    else:
        api_key = st.text_input(
            "DeepSeek API Key",
            type="password",
            value=st.session_state.api_key,
            placeholder="sk-xxxxxxxxxxxxxxxx",
            help="在 platform.deepseek.com 注册获取 API Key",
        )
        if api_key:
            st.session_state.api_key = api_key

    base_url = st.text_input(
        "Base URL",
        value=st.session_state.base_url,
        help="API 接口地址，默认使用 DeepSeek",
    )
    st.session_state.base_url = base_url

    model = st.selectbox(
        "模型",
        options=["deepseek-v4-pro", "deepseek-chat", "deepseek-reasoner"],
        index=0,
        help="选择使用的 AI 模型",
    )
    st.session_state.model = model

    st.divider()

    # Company info for bid writing
    st.header("公司信息（标书抬头）")
    company_name = st.text_input("公司全称", value="", placeholder="如：XX拍卖有限公司")
    legal_person = st.text_input("法定代表人", value="", placeholder="法人姓名")
    contact_person = st.text_input("项目联系人", value="", placeholder="联系人姓名")
    contact_phone = st.text_input("联系电话", value="", placeholder="手机号")

    st.divider()

    # RAG status
    st.header("历史数据检索 (RAG)")
    use_rag = st.checkbox("启用历史标书参考", value=True,
                          help="检索历史中标标书中相似段落，作为 AI 生成的参考，提升质量")
    rag_store = get_rag_store()
    rag_count = rag_store.count()
    if rag_count > 0:
        st.success(f"已索引 {rag_count} 个标书段落")
    else:
        st.warning("暂无历史数据，请先上传历史标书")

    st.divider()

    if st.button("保存配置", use_container_width=True):
        st.success("配置已保存！")

    st.divider()
    st.caption(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

# ── Main: Step-by-step workflow ──────────────────────────────────────────

# Initialize session state
if "pdf_text" not in st.session_state:
    st.session_state.pdf_text = ""
if "requirements" not in st.session_state:
    st.session_state.requirements = []
if "key_info" not in st.session_state:
    st.session_state.key_info = {}
if "bid_content" not in st.session_state:
    st.session_state.bid_content = ""
if "generating" not in st.session_state:
    st.session_state.generating = False

# ── Step 1: Upload PDF ───────────────────────────────────────────────────

st.header("第一步：上传招标文件")
st.caption("支持 PDF 格式，将自动提取文本内容和关键要求")

uploaded_file = st.file_uploader(
    "拖拽或点击上传招标文件 PDF",
    type=["pdf"],
    help="上传拍卖机构比选/遴选/采购相关的招标公告或招标文件",
    label_visibility="collapsed",
)

if uploaded_file is not None:
    col1, col2 = st.columns(2)

    with col1:
        if st.button("解析招标文件", type="primary", use_container_width=True):
            with st.spinner("正在解析 PDF..."):
                file_bytes = uploaded_file.read()
                doc = extract_text(file_bytes)

                st.session_state.pdf_text = doc.raw_text
                st.session_state.requirements = extract_requirements(doc.raw_text)
                st.session_state.key_info = extract_key_info(doc.raw_text)

                st.success(f"解析完成！共 {doc.page_count} 页，识别 {len(st.session_state.requirements)} 条关键要求")

    with col2:
        if st.button("清除并重新上传", use_container_width=True):
            st.session_state.pdf_text = ""
            st.session_state.requirements = []
            st.session_state.key_info = {}
            st.session_state.bid_content = ""
            st.rerun()

# ── Step 2: Show extracted content ───────────────────────────────────────

if st.session_state.pdf_text:
    st.divider()
    st.header("第二步：确认招标信息")

    tab1, tab2, tab3 = st.tabs(["关键信息", "资格要求", "全文预览"])

    with tab1:
        if st.session_state.key_info:
            info = st.session_state.key_info
            cols = st.columns(4)
            fields = [
                ("项目名称", info.get("project_name", "未识别")),
                ("截止时间", info.get("deadline", "未识别")),
                ("采购单位", info.get("buyer", "未识别")),
                ("联系方式", info.get("contact", "未识别")),
            ]
            for col, (label, value) in zip(cols, fields):
                with col:
                    st.metric(label=label, value=value)
        else:
            st.info("未识别到关键信息，请查看全文预览手动确认")

    with tab2:
        if st.session_state.requirements:
            for i, req in enumerate(st.session_state.requirements, 1):
                st.text(f"{i}. {req}")
        else:
            st.info("未识别到明确的资格要求条目")

    with tab3:
        with st.expander("查看全文", expanded=False):
            st.text_area(
                "招标文件全文",
                value=st.session_state.pdf_text,
                height=400,
                label_visibility="collapsed",
            )

# ── Step 3: Generate bid ─────────────────────────────────────────────────

if st.session_state.pdf_text:
    st.divider()
    st.header("第三步：生成标书")

    col1, col2, col3 = st.columns(3)

    with col1:
        bid_type = st.selectbox(
            "标书类型",
            options=["技术标书 + 商务标书（完整版）", "技术标书", "商务标书", "投标函 + 资质文件"],
            index=0,
        )

    with col2:
        tone_style = st.selectbox(
            "语言风格",
            options=["正式商务（推荐）", "精简扼要", "详尽完整"],
            index=0,
        )

    with col3:
        generate_btn = st.button(
            "生成标书",
            type="primary",
            use_container_width=True,
            disabled=st.session_state.generating or not st.session_state.api_key,
        )

    if not st.session_state.api_key:
        st.warning("请在左侧边栏填写 DeepSeek API Key")

    if generate_btn:
        st.session_state.generating = True
        # Rerun so the disabled state takes effect before the long call
        st.rerun()

# ── Handle generation (after rerun with generating=True) ──────────────────

if st.session_state.generating and st.session_state.api_key:
    with st.spinner("AI 正在撰写标书，请稍候..."):

        # Build RAG reference sections
        rag_sections = ""
        if use_rag and rag_store.count() > 0:
            query = " ".join(st.session_state.requirements[:5]) if st.session_state.requirements else st.session_state.pdf_text[:500]
            rag_results = rag_store.search(query, n_results=5)
            if rag_results:
                rag_sections = "\n\n## 历史中标标书参考（请参考以下段落风格和结构，但必须根据本次招标要求调整内容）\n\n"
                for i, r in enumerate(rag_results, 1):
                    rag_sections += f"### 参考段落 {i}（来源：{r['section_title']}，相关度：{r['score']:.0%}）\n{r['content'][:2000]}\n\n"

        user_prompt = f"""请根据以下招标文件内容，撰写一份{bid_type}。

## 投标公司信息
- 公司全称：{company_name or '（请填写公司全称）'}
- 法定代表人：{legal_person or '（请填写）'}
- 项目联系人：{contact_person or '（请填写）'}
- 联系电话：{contact_phone or '（请填写）'}

## 语言风格
{tone_style}

## 招标文件全文内容
{st.session_state.pdf_text[:30000]}

## 已识别的关键要求
{chr(10).join(f'{i}. {r}' for i, r in enumerate(st.session_state.requirements, 1)) if st.session_state.requirements else '（未自动识别，请从全文提取）'}

{rag_sections}
请严格按照上述招标要求撰写标书，逐条响应每一条资格要求，确保数据准确无误。
"""

        try:
            client = create_client(
                api_key=st.session_state.api_key,
                base_url=st.session_state.base_url,
            )

            response = client.messages.create(
                model=st.session_state.model,
                max_tokens=8192,
                system=BID_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_prompt}],
            )

            st.session_state.bid_content = response.content[0].text
            st.session_state.generating = False
            st.rerun()

        except Exception as e:
            st.session_state.generating = False
            st.error(f"生成失败：{str(e)}")

# ── Step 4: Preview and download ─────────────────────────────────────────

if st.session_state.bid_content:
    st.divider()
    st.header("第四步：预览与导出")
    st.success("标书生成完成！请在下方预览，确认无误后下载 Word 文档。")

    # ── Validation report ──────────────────────────────────────────────

    issues = validate_bid(
        st.session_state.bid_content,
        company_name=company_name,
    )
    report = format_validation_report(issues)

    error_count = len([i for i in issues if i.severity == "error"])
    warn_count = len([i for i in issues if i.severity == "warning"])

    if error_count > 0:
        st.error(f"自动校验发现 {error_count} 个错误，{warn_count} 个警告")
    elif warn_count > 0:
        st.warning(f"自动校验发现 {warn_count} 个警告")
    else:
        st.success("自动校验通过，未发现明显问题")

    with st.expander("查看校验详情", expanded=(error_count > 0)):
        st.markdown(report)

    # Warning reminder
    st.warning(
        "**重要提醒**：AI 生成内容仅供参考，请务必逐字逐句核对以下内容：\n\n"
        "- 公司名称、法人姓名、联系方式\n"
        "- 证书编号（拍卖经营批准证书、营业执照号等）\n"
        "- 业绩合同金额、日期\n"
        "- 报价金额大小写\n"
        "- 是否符合招标文件格式要求\n\n"
        "**确认无误后方可盖章提交！**"
    )

    # Preview
    with st.expander("标书内容预览", expanded=True):
        st.markdown(st.session_state.bid_content)

    # Download buttons
    col1, col2 = st.columns(2)

    with col1:
        # Generate Word document
        doc = Document()
        style = doc.styles["Normal"]
        font = style.font
        font.name = "宋体"
        font.size = Pt(12)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.space_after = Pt(6)

        title = doc.add_heading("投标文件", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        for paragraph_text in st.session_state.bid_content.split("\n"):
            paragraph_text = paragraph_text.strip()
            if not paragraph_text:
                continue
            if paragraph_text.startswith("# "):
                doc.add_heading(paragraph_text[2:], level=1)
            elif paragraph_text.startswith("## "):
                doc.add_heading(paragraph_text[3:], level=2)
            elif paragraph_text.startswith("### "):
                doc.add_heading(paragraph_text[4:], level=3)
            else:
                p = doc.add_paragraph(paragraph_text)
                p.paragraph_format.first_line_indent = Cm(0.74)

        doc_buffer = io.BytesIO()
        doc.save(doc_buffer)
        doc_buffer.seek(0)

        st.download_button(
            label="下载 Word 文档 (.docx)",
            data=doc_buffer,
            file_name=f"投标文件_{company_name or 'output'}_{datetime.now().strftime('%Y%m%d_%H%M')}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
        )

    with col2:
        # Download raw text
        st.download_button(
            label="下载纯文本 (.txt)",
            data=st.session_state.bid_content.encode("utf-8"),
            file_name=f"投标文件_{company_name or 'output'}_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True,
        )

    st.divider()

    # Quick actions
    st.subheader("快速操作")
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("重新生成（调整参数后重试）", use_container_width=True):
            st.session_state.bid_content = ""
            st.rerun()
    with col_b:
        if st.button("开始新的标书（清除全部）", use_container_width=True):
            for key in ["pdf_text", "requirements", "key_info", "bid_content", "generating"]:
                st.session_state[key] = "" if key != "requirements" else [] if key != "key_info" else {} if key != "generating" else False
            st.rerun()

# ── Footer ───────────────────────────────────────────────────────────────

st.divider()
st.caption(
    "拍卖标书生成系统 v0.1 | "
    "AI 生成内容仅供参考，请务必人工核对后使用 | "
    f"模型: {st.session_state.model}"
)
