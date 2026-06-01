"""
Document chunker for bid documents — splits historical bids into semantic sections
for RAG retrieval. Uses section headers and paragraph breaks as boundaries.
"""

import re

# Common section headers in Chinese auction bid documents
SECTION_PATTERNS = [
    r"^第[一二三四五六七八九十\d]+[章节条款]\b",
    r"^\d+[\.\、\)）]\s*",
    r"^[（(]\d+[）)]\s*",
    r"^(投标|技术|商务|报价|资格|业绩|人员|服务|实施|培训|售后|验收|付款|保密|违约|争议)",
    r"^(一|二|三|四|五|六|七|八|九|十)[\.\、\)）]",
]


def chunk_by_sections(text: str, min_chunk_size: int = 100, max_chunk_size: int = 3000) -> list[dict]:
    """Split bid document into sections based on headers and paragraphs.

    Returns list of dicts: {content, section_title, chunk_index}
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    chunks: list[dict] = []
    current_section = "前言"
    current_lines: list[str] = []
    chunk_index = 0

    for line in lines:
        line_stripped = line.strip()
        if not line_stripped:
            if current_lines:
                current_lines.append("")
            continue

        # Detect section header
        is_header = any(re.match(pat, line_stripped) for pat in SECTION_PATTERNS)

        if is_header and len(current_lines) > min_chunk_size:
            # Save current chunk and start new section
            content = "\n".join(current_lines).strip()
            if len(content) >= min_chunk_size:
                chunks.append({
                    "content": content,
                    "section_title": current_section,
                    "chunk_index": chunk_index,
                })
                chunk_index += 1
            current_lines = [line_stripped]
            current_section = line_stripped[:80]
        else:
            current_lines.append(line_stripped)

    # Don't forget the last chunk
    content = "\n".join(current_lines).strip()
    if len(content) >= min_chunk_size:
        chunks.append({
            "content": content,
            "section_title": current_section,
            "chunk_index": chunk_index,
        })

    # Merge small adjacent chunks with same section
    merged = _merge_small_chunks(chunks, min_chunk_size)

    # Split oversized chunks
    result = []
    for chunk in merged:
        if len(chunk["content"]) > max_chunk_size:
            result.extend(_split_long_chunk(chunk, max_chunk_size))
        else:
            result.append(chunk)

    # Re-index
    for i, chunk in enumerate(result):
        chunk["chunk_index"] = i

    return result


def _merge_small_chunks(chunks: list[dict], min_size: int) -> list[dict]:
    """Merge adjacent chunks below min_size into previous chunk."""
    if not chunks:
        return chunks

    merged = [chunks[0]]
    for chunk in chunks[1:]:
        if len(merged[-1]["content"]) < min_size:
            merged[-1]["content"] += "\n" + chunk["content"]
            merged[-1]["section_title"] = merged[-1]["section_title"] or chunk["section_title"]
        else:
            merged.append(chunk)
    return merged


def _split_long_chunk(chunk: dict, max_size: int) -> list[dict]:
    """Split an oversized chunk at paragraph boundaries."""
    paragraphs = [p.strip() for p in chunk["content"].split("\n\n") if p.strip()]
    result = []
    buffer = []
    current_size = 0

    for para in paragraphs:
        if current_size + len(para) > max_size and buffer:
            result.append({
                "content": "\n\n".join(buffer),
                "section_title": chunk["section_title"],
                "chunk_index": -1,
            })
            buffer = [para]
            current_size = len(para)
        else:
            buffer.append(para)
            current_size += len(para)

    if buffer:
        result.append({
            "content": "\n\n".join(buffer),
            "section_title": chunk["section_title"],
            "chunk_index": -1,
        })

    return result or [chunk]


def chunk_file(file_path: str) -> list[dict]:
    """Read a bid document file and chunk it into sections."""
    with open(file_path, "r", encoding="utf-8") as f:
        text = f.read()
    return chunk_by_sections(text)
