"""
历史标书数据管理 — 上传、检索、索引管理
"""

import os
import sys

import streamlit as st

# Add parent to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rag_store import get_rag_store, HISTORICAL_DIR, INDEX_DIR

st.set_page_config(page_title="数据管理", page_icon="📊", layout="wide")

st.title("历史标书数据管理")
st.caption("管理历史中标标书库，提升 AI 标书生成质量。数据越多，生成效果越好。")

# ── Init ──────────────────────────────────────────────────────────────────

store = get_rag_store()

# Refresh state keys
if "upload_status" not in st.session_state:
    st.session_state.upload_status = ""

# ── Status cards ──────────────────────────────────────────────────────────

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("已索引段落", store.count())
with col2:
    sources = store.list_sources()
    st.metric("数据源文件", len(sources))
with col3:
    st.metric("数据目录", "历史标书/")
with col4:
    st.metric("检索引擎", "BM25 + jieba")

st.divider()

# ── Tab layout ─────────────────────────────────────────────────────────────

tab1, tab2, tab3 = st.tabs(["上传标书数据", "检索测试", "数据管理"])

# ── Tab 1: Upload ──────────────────────────────────────────────────────────

with tab1:
    st.subheader("上传历史中标标书")

    st.info(
        "**支持格式**：TXT 纯文本文件（.txt）\n\n"
        "**建议内容**：过往中标的完整标书文档，包括投标函、资质证明、业绩清单、服务方案、报价等全部章节。\n\n"
        "**隐私说明**：所有数据存储在本地，不会上传到任何云端服务。"
    )

    col_a, col_b = st.columns([2, 1])

    with col_a:
        uploaded_files = st.file_uploader(
            "选择 .txt 文件上传",
            type=["txt"],
            accept_multiple_files=True,
            help="可一次性选择多个文件",
            label_visibility="collapsed",
        )

        if uploaded_files:
            if st.button("开始索引", type="primary", use_container_width=True):
                saved_count = 0
                for file in uploaded_files:
                    # Save to historical dir
                    filepath = os.path.join(HISTORICAL_DIR, file.name)
                    content = file.read().decode("utf-8")
                    with open(filepath, "w", encoding="utf-8") as f:
                        f.write(content)
                    saved_count += 1

                # Index the new files
                indexed = store.index_directory()
                st.success(f"保存了 {saved_count} 个文件，新增索引 {indexed} 个段落")
                st.rerun()

    with col_b:
        st.subheader("或直接粘贴文本")
        manual_text = st.text_area(
            "历史标书内容",
            height=250,
            placeholder="在此粘贴过往中标标书的全文内容...",
            label_visibility="collapsed",
        )
        source_name = st.text_input("数据标识", value="", placeholder="如：2023年河北大学中标标书")
        if st.button("添加此文本", use_container_width=True) and manual_text.strip():
            count = store.index_text(manual_text, source_name or "手动输入")
            st.success(f"已添加 {count} 个段落到索引库")
            st.rerun()

# ── Tab 2: Search test ─────────────────────────────────────────────────────

with tab2:
    st.subheader("检索测试")

    if store.count() == 0:
        st.warning("暂无数据，请先上传历史标书")
    else:
        search_query = st.text_input(
            "输入招标要求关键词",
            value="",
            placeholder="如：拍卖服务方案 人员配置 业绩要求",
        )

        if search_query:
            results = store.search(search_query, n_results=10)
            if results:
                st.success(f"找到 {len(results)} 个相关段落")
                for i, r in enumerate(results, 1):
                    with st.expander(
                        f"[匹配度 {r['score']:.0%}] {r['section_title']} — {r['source_file']}",
                        expanded=(i == 1),
                    ):
                        st.text(r["content"][:2000])
                        if len(r["content"]) > 2000:
                            st.caption(f"... (共 {len(r['content'])} 字符，仅显示前 2000)")
            else:
                st.info("未找到匹配段落，请尝试其他关键词")

# ── Tab 3: Data management ──────────────────────────────────────────────────

with tab3:
    st.subheader("已索引的数据源")

    sources = store.list_sources()
    if not sources:
        st.info("暂无数据")
    else:
        for src in sources:
            col_a, col_b = st.columns([4, 1])
            with col_a:
                st.text(f"• {src}")
            with col_b:
                if st.button("删除", key=f"del_{src}"):
                    store.remove_source(src)
                    # Also delete the file if it exists
                    filepath = os.path.join(HISTORICAL_DIR, src)
                    if os.path.exists(filepath):
                        os.remove(filepath)
                    st.success(f"已删除 {src}")
                    st.rerun()

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("重建全部索引", use_container_width=True, disabled=store.count() == 0):
            store.clear()
            count = store.index_directory()
            st.success(f"已重建索引，共 {count} 个段落")
            st.rerun()
    with col_b:
        if st.button("清空全部数据", use_container_width=True, type="secondary", disabled=store.count() == 0):
            store.clear()
            # Also remove files
            for f in os.listdir(HISTORICAL_DIR):
                if f.endswith((".txt", ".md")):
                    os.remove(os.path.join(HISTORICAL_DIR, f))
            st.success("已清空全部数据")
            st.rerun()

# ── Footer ──────────────────────────────────────────────────────────────────

st.divider()
st.caption(f"索引存储位置: {INDEX_DIR} | 原始文件: {HISTORICAL_DIR}")
