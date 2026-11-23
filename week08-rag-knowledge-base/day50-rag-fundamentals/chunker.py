"""Day 50 练习脚手架：文档加载与文本切分（Document Loader & Chunker）。

运行方式：
    python chunker.py

完成所有 TODO 后，本脚本将：
1. 读取示例 EEG 论文文本（并支持扩展读取 PDF）；
2. 按章节与递归分隔符切分为带完整 Metadata 的 DocumentChunk；
3. 输出切片统计信息，并将结果保存为 chunks.jsonl 供后续 Day 51/52 复用。
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class RawDocument:
    """加载后的原始文档对象。"""

    doc_id: str
    title: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentChunk:
    """切分后的文档块，包含正文与可追溯元数据。"""

    chunk_id: str
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


def clean_text(raw_text: str) -> str:
    """基础文本清洗：统一换行符、修复连字符断词、压缩多余空行。

    Args:
        raw_text: 原始提取文本。

    Returns:
        清洗后的文本（保留段落空行 '\\n\\n'）。
    """
    # TODO: 实现基础清洗逻辑
    # 提示：
    # 1. 将 '\r\n' 和 '\r' 统一替换为 '\n'
    # 2. 修复 PDF 常见断词连字符：例如 "decod-\ning" -> "decoding"
    # 3. 去除每行首尾多余空白，但保留空行作为段落边界
    # 4. 将连续 3 个及以上换行符压缩为 '\n\n'
    raise NotImplementedError("请在 clean_text 中实现文本清洗逻辑")


def load_text_document(file_path: Path) -> RawDocument:
    """加载纯文本 / Markdown 格式的论文文件。

    Args:
        file_path: 文本文件路径。

    Returns:
        RawDocument 实例，metadata 中至少包含 source、file_type、char_count。
    """
    # TODO: 实现文本文件加载
    # 提示：
    # 1. 检查文件是否存在（不存在抛出 FileNotFoundError）
    # 2. 使用 encoding="utf-8" 读取全文，并调用 clean_text 清洗
    # 3. 尝试从第一行提取标题（例如去掉开头的 "# "），否则回退为 file_path.stem
    # 4. 组装 RawDocument 返回，doc_id 可使用 file_path.stem
    raise NotImplementedError("请在 load_text_document 中实现文本读取")


def load_pdf_document(file_path: Path) -> RawDocument:
    """（进阶推荐）使用 pypdf 加载 PDF 论文，按页提取文本。

    Args:
        file_path: PDF 文件路径。

    Returns:
        RawDocument 实例，metadata 中应记录 total_pages。
    """
    # TODO: 可选实现 PDF 加载（需先 pip install pypdf）
    # 提示：
    # 1. 在函数内导入 `from pypdf import PdfReader`，避免未安装时阻塞纯文本流程
    # 2. 遍历 reader.pages，可在每页前加上标记（如 f"\n\n[Page {page_num}]\n"）
    # 3. 调用 clean_text 清洗后返回 RawDocument
    raise NotImplementedError("如需测试本地 PDF 论文，请实现 load_pdf_document")


def split_by_sections(text: str) -> list[tuple[str, str]]:
    """根据二级标题（如 '## 1. Introduction'）将文档拆分为多个章节。

    Args:
        text: 清洗后的文档全文。

    Returns:
        列表，每个元素为 (section_name, section_body)。
        如果文档中不包含 '## ' 标题，则返回 [("Full Document", text.strip())]。
    """
    # TODO: 实现按章节拆分逻辑
    # 提示：
    # 1. 可以使用正则 `re.compile(r"^##\s+(.+)$", re.MULTILINE)` 查找所有二级标题
    # 2. 标题之前的内容（如论文标题、作者、元数据头）可归类为 "Header"
    # 3. 注意过滤掉空章节（strip() 后为空字符串的不保留）
    raise NotImplementedError("请在 split_by_sections 中实现章节切分")


def recursive_chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 80,
    separators: tuple[str, ...] = ("\n\n", "\n", ". ", "。", " "),
) -> list[str]:
    """基于递归分隔符的文本切分器，尽量在自然语义边界断开并保留重叠。

    Args:
        text: 待切分的文本（通常是一个章节的正文）。
        chunk_size: 单个 Chunk 的目标最大字符数（必须 > 0）。
        chunk_overlap: 相邻 Chunk 之间的目标重叠字符数（0 <= overlap < chunk_size）。
        separators: 按优先级排列的分隔符元组。

    Returns:
        切分后的非空字符串列表。

    Raises:
        ValueError: 参数不合法时抛出。
    """
    # TODO: 实现参数校验与递归切分逻辑
    # 提示：
    # 1. 先校验 chunk_size > 0 且 0 <= chunk_overlap < chunk_size
    # 2. 对 text.strip() 做空值判断；若 len(text) <= chunk_size，直接返回 [text]
    # 3. 从 separators 中找到第一个在 text 中存在的分隔符，将文本 split 成小片段
    # 4. 将小片段逐步合并，直到再加下一个片段会超过 chunk_size：
    #    - 若某个单一片段本身就 > chunk_size，用剩余 separators 递归切分（若无剩余则硬切）
    #    - 切出一个完整 chunk 后，将当前 chunk 末尾约 chunk_overlap 长度的内容作为下一块的起始重叠
    # 5. 确保结果中不含空字符串，且不会陷入死循环
    raise NotImplementedError("请在 recursive_chunk_text 中实现递归切分")


def chunk_document(
    doc: RawDocument,
    chunk_size: int = 500,
    chunk_overlap: int = 80,
) -> list[DocumentChunk]:
    """将 RawDocument 转换为带有完整 Metadata 的 DocumentChunk 列表。

    Args:
        doc: 原始文档。
        chunk_size: 单块最大字符数。
        chunk_overlap: 重叠字符数。

    Returns:
        DocumentChunk 列表。
    """
    # TODO: 串联 split_by_sections 与 recursive_chunk_text
    # 提示：
    # 1. 调用 split_by_sections(doc.content)
    # 2. 对每个 (section_name, section_body) 调用 recursive_chunk_text(...)
    # 3. 为每个切片分配全局递增的 chunk_index（从 0 开始）
    #    chunk_id 格式示例：f"{doc.doc_id}::chunk_{chunk_index:04d}"
    # 4. metadata 至少包含：source, doc_id, title, section, chunk_index, char_count
    raise NotImplementedError("请在 chunk_document 中组装 DocumentChunk 列表")


def save_chunks_to_jsonl(chunks: list[DocumentChunk], output_path: Path) -> None:
    """将切片列表保存为 JSONL 文件（每行一条 JSON），便于后续向量化复用。"""
    # TODO: 实现 JSONL 写入
    # 提示：
    # 1. 确保父目录存在：output_path.parent.mkdir(parents=True, exist_ok=True)
    # 2. 使用 encoding="utf-8" 写入，每行用 json.dumps(asdict(chunk), ensure_ascii=False)
    raise NotImplementedError("请在 save_chunks_to_jsonl 中实现保存逻辑")


def print_chunk_summary(chunks: list[DocumentChunk]) -> None:
    """打印切片统计报告与前两条样本预览（已提供，无需修改）。"""
    if not chunks:
        print("未生成任何切片。")
        return

    lengths = [len(c.text) for c in chunks]
    sections: dict[str, int] = {}
    for c in chunks:
        sec = str(c.metadata.get("section", "Unknown"))
        sections[sec] = sections.get(sec, 0) + 1

    print("=" * 60)
    print(f"总切片数: {len(chunks)}")
    print(
        f"字符长度统计: min={min(lengths)}, avg={sum(lengths) / len(lengths):.1f}, max={max(lengths)}"
    )
    print("各章节切片分布:")
    for sec, cnt in sections.items():
        print(f"  - {sec}: {cnt} chunks")
    print("=" * 60)

    for sample in chunks[:2]:
        print(f"\n[{sample.chunk_id}] metadata={sample.metadata}")
        print(sample.text[:240] + ("..." if len(sample.text) > 240 else ""))


def _run_self_checks() -> None:
    """基础边界测试，验证核心函数行为是否符合预期。"""
    sample_path = Path(__file__).parent / "sample_papers" / "eeg_decoding_overview.txt"
    doc = load_text_document(sample_path)
    assert doc.content, "加载的文档正文不能为空"
    assert "source" in doc.metadata, "metadata 中应包含 source"

    # 测试参数非法时的异常处理
    try:
        recursive_chunk_text("hello world", chunk_size=100, chunk_overlap=100)
        raise AssertionError("当 chunk_overlap >= chunk_size 时应抛出 ValueError")
    except ValueError:
        pass

    assert recursive_chunk_text("   ", chunk_size=100, chunk_overlap=20) == []

    chunks = chunk_document(doc, chunk_size=500, chunk_overlap=80)
    assert len(chunks) >= 5, "示例论文在 chunk_size=500 时应至少切出 5 个切片"
    assert len({c.chunk_id for c in chunks}) == len(chunks), "chunk_id 必须全局唯一"

    print_chunk_summary(chunks)

    output_file = Path(__file__).parent / "output" / "eeg_chunks.jsonl"
    save_chunks_to_jsonl(chunks, output_file)
    print(f"\n已成功保存切片到: {output_file}")


if __name__ == "__main__":
    _run_self_checks()
