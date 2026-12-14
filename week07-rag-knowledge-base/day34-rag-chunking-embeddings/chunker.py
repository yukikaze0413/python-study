"""Day 34（第 7 周）动手练习：文档加载与文本切分（Document Loader & Chunker）。

================================================================================
一、学习目标与业务背景
================================================================================
RAG（检索增强生成）系统的上限很大程度取决于数据入库前的文档清洗与切分质量（Garbage
In, Garbage Out）。直接按固定字数硬切会切断句子、表格甚至公式，丢失章节上下文。
本练习实现论文文档的完整预处理流水线：原始文本清洗（修复 PDF 断词连字符）-> 按二级
标题结构化拆章节 -> 递归分隔符语义切分（带 Overlap 重叠窗口）-> 附加可追溯元数据并
导出 JSONL，为本节后续 Embedding 向量化（`embeddings_lab.py`）和 Day 35 向量入库提供数据底座。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖安装：
   - 核心纯文本流程：仅需 Python 3.10+ 标准库，无需安装第三方包或 API Key。
   - 进阶 PDF 加载（可选，仅实现 `load_pdf_document` 时需要）：
       pip install pypdf
2. 前置数据：
   本目录下 `sample_papers/eeg_decoding_overview.txt` 已提供示例论文文本。
3. 运行命令（在当前目录执行）：
       python chunker.py
   运行成功后将自动生成 `output/eeg_chunks.jsonl`，供后续 `embeddings_lab.py` 与 Day 35 复用。

================================================================================
三、任务清单
================================================================================
1. 实现 `clean_text()`：统一换行符、修复 PDF 断词连字符、清理行首尾空白并压缩多余空行。
2. 实现 `load_text_document()`：UTF-8 读取文本文件、提取标题并封装 `RawDocument`。
3. （可选进阶）实现 `load_pdf_document()`：使用 `pypdf.PdfReader` 按页提取 PDF 文本。
4. 实现 `split_by_sections()`：用多行正则识别 `## ` 二级标题，拆分为 `(section_name, body)` 列表。
5. 实现 `recursive_chunk_text()`：带参数校验、多级分隔符回退与 Overlap 滑动重叠的递归切分器。
6. 实现 `chunk_document()`：串联章节拆分与递归切分，生成全局唯一 `chunk_id` 与完整 `metadata`。
7. 实现 `save_chunks_to_jsonl()`：将切片列表按 UTF-8 JSONL 格式落盘。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `re.sub(pattern: str, repl: str | Callable, string: str, count: int = 0, flags: int = 0) -> str`
   - 参数说明：
     * `pattern` (`str`): 正则表达式模式（建议用原始字符串 `r"..."`）。
     * `repl` (`str`): 替换模板，可用 `r"\\1\\2"` 引用捕获组。
     * `flags` (`int`): 常用 `re.MULTILINE`（使 `^`/`$` 匹配每行首尾）。
   - 典型用法：
     * 修复断词：`re.sub(r"([A-Za-z])-\\n([A-Za-z])", r"\\1\\2", text)`（将 `"decod-\\ning"` 还原为 `"decoding"`）
     * 压缩空行：`re.sub(r"\\n{3,}", "\\n\\n", text)`（保留段落边界 `"\\n\\n"`）

2. `re.compile(pattern: str, flags: int = 0) -> re.Pattern` 与 `pattern.finditer(string: str)`
   - 参数说明：`re.compile(r"^##\\s+(.+)$", re.MULTILINE)` 编译多行标题正则。
   - `finditer(text)` 返回 `re.Match` 迭代器，每个匹配对象提供：
     * `m.start()` / `m.end()`: 标题在全文中的起止字符索引（用于切片前后章节正文！）。
     * `m.group(1)`: 捕获的纯章节标题文本（不含 `## `）。

3. `pathlib.Path` 文件读写与路径属性
   - `file_path.exists()` / `file_path.is_file()`：检查文件存在性。
   - `file_path.read_text(encoding="utf-8") -> str`：**Windows 必传 `encoding="utf-8"`**，避免 GBK 解码报错。
   - `file_path.stem`（无后缀文件名，如 `"eeg_decoding_overview"`）、`file_path.name`（含后缀文件名）、`file_path.suffix`（如 `".txt"`）。
   - `output_path.parent.mkdir(parents=True, exist_ok=True)`：写文件前自动创建输出目录。
   - `output_path.open("w", encoding="utf-8")`：以 UTF-8 覆盖写入 JSONL。

4. `dataclasses.asdict(obj)` 与 `json.dumps(obj, *, ensure_ascii: bool = True) -> str`
   - 典型用法：`json.dumps(asdict(chunk), ensure_ascii=False)` 将 `DocumentChunk` 转为单行保留中文的 JSON 字符串。

5. `pypdf.PdfReader(stream_or_path)`（可选第三方库，建议在 `load_pdf_document` 内局部导入）
   - 核心属性与方法：
     * `reader.pages`：页对象序列，`len(reader.pages)` 即总页数。
     * `page.extract_text() -> str`：提取单页文本（扫描版空白页可能返回 `None` 或 `""`，建议写 `page.extract_text() or ""`）。

6. `str.split(sep)` / `str.splitlines()` / `str.strip()` / `str.join(iterable)`
   - 切分与合并时注意：用某个分隔符 `sep` split 后重新合并，应通过 `sep.join(...)` 恢复语义边界，
     且递归硬切步长必须为 `step = chunk_size - chunk_overlap`（因已校验 `chunk_overlap < chunk_size`，
     保证 `step >= 1`，绝不会陷入死循环！）。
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
    """基础文本清洗：统一换行符、修复 PDF 断词连字符、清理行首尾空白并压缩多余空行。

    Args:
        raw_text (str): 原始提取的文档文本字符串（可能含 Windows `\\r\\n`、断词连字符与多余空白）。

    Returns:
        str: 清洗后的干净文本；保留段落分隔的双换行 `'\\n\\n'`，首尾无多余空白。

    实现步骤与边界条件：
        1. 将 `'\\r\\n'` 和 `'\\r'` 统一替换为 `'\\n'`。
        2. 使用正则 `re.sub(r"([A-Za-z])-\\n([A-Za-z])", r"\\1\\2", text)` 修复跨行英文断词连字符
           （如 `"decod-\\ning"` -> `"decoding"`，同时不误伤普通列表项 `"- item"`）。
        3. 按行拆分并对每行调用 `.strip()` 去除首尾多余空格（空行经 `.strip()` 后仍为 `""`，保留段落边界）。
        4. 用 `'\\n'.join(lines)` 重新拼接，再通过 `re.sub(r"\\n{3,}", "\\n\\n", text)` 将 3 个及以上连续换行压缩为 `'\\n\\n'`。
        5. 对整段结果调用 `.strip()` 返回（空文本输入返回 `""`）。
    """
    # TODO: 实现基础清洗逻辑
    # 提示：
    # 1. 将 '\r\n' 和 '\r' 统一替换为 '\n'
    # 2. 修复 PDF 常见断词连字符：例如 "decod-\ning" -> "decoding"
    # 3. 去除每行首尾多余空白，但保留空行作为段落边界
    # 4. 将连续 3 个及以上换行符压缩为 '\n\n'
    raise NotImplementedError("请在 clean_text 中实现文本清洗逻辑")


def load_text_document(file_path: Path) -> RawDocument:
    """加载纯文本 / Markdown 格式的论文文件，返回清洗后的 RawDocument。

    Args:
        file_path (Path): 文本文件路径（兼容 `Path` 对象或可转为 `Path` 的路径）。

    Returns:
        RawDocument: 包含 `doc_id`、`title`、`content`、`metadata` 的文档对象。
            其中 `metadata` 至少包含：
            - `"source"` (`str`): 文件名（如 `file_path.name`）
            - `"file_type"` (`str`): 文件类型（如 `file_path.suffix.lstrip(".") or "txt"`）
            - `"char_count"` (`int`): 清洗后正文总字符数 `len(cleaned_content)`

    Raises:
        FileNotFoundError: 当 `file_path` 不存在或不是文件时抛出。

    实现步骤与边界条件：
        1. `path = Path(file_path)`，若 `not path.is_file()` 则 `raise FileNotFoundError(f"文件不存在: {path}")`。
        2. 使用 `path.read_text(encoding="utf-8")` 读取原文，并调用 `clean_text()` 清洗。
        3. 提取标题：读取清洗后第一个非空行，若以 `"# "` 或 `"Title:"` 开头则去掉前缀作为 `title`，
           否则回退为 `path.stem`（文档为空时同样回退为 `path.stem`）。
        4. 组装 `RawDocument(doc_id=path.stem, title=title, content=cleaned, metadata={...})` 返回。
    """
    # TODO: 实现文本文件加载
    # 提示：
    # 1. 检查文件是否存在（不存在抛出 FileNotFoundError）
    # 2. 使用 encoding="utf-8" 读取全文，并调用 clean_text 清洗
    # 3. 尝试从第一行提取标题（例如去掉开头的 "# "），否则回退为 file_path.stem
    # 4. 组装 RawDocument 返回，doc_id 可使用 file_path.stem
    raise NotImplementedError("请在 load_text_document 中实现文本读取")


def load_pdf_document(file_path: Path) -> RawDocument:
    """（进阶推荐）使用 pypdf 加载 PDF 论文，按页提取文本并保留页码标记。

    Args:
        file_path (Path): 本地 PDF 文件路径。

    Returns:
        RawDocument: 清洗后的文档对象，`metadata` 中除 `source`/`file_type`/`char_count` 外，
            还应包含 `"total_pages"` (`int`)。

    Raises:
        FileNotFoundError: 当 PDF 文件不存在时抛出。
        ImportError: 当运行环境尚未安装 `pypdf` 时抛出（函数内延迟导入，不影响纯文本练习）。

    实现步骤与边界条件：
        1. 检查 `file_path.is_file()`，不存在抛出 `FileNotFoundError`。
        2. 在函数内执行 `from pypdf import PdfReader` 并创建 `reader = PdfReader(str(file_path))`。
        3. 用 `enumerate(reader.pages, start=1)` 遍历每一页，提取 `page.extract_text() or ""`，
           并在非空页文本前加上 `f"[Page {page_num}]\\n"` 标记，再用 `"\\n\\n"` 拼接。
        4. 调用 `clean_text()` 清洗并封装 `RawDocument`（`metadata["total_pages"] = len(reader.pages)`）。
    """
    # TODO: 可选实现 PDF 加载（需先 pip install pypdf）
    # 提示：
    # 1. 在函数内导入 `from pypdf import PdfReader`，避免未安装时阻塞纯文本流程
    # 2. 遍历 reader.pages，可在每页前加上标记（如 f"\n\n[Page {page_num}]\n"）
    # 3. 调用 clean_text 清洗后返回 RawDocument
    raise NotImplementedError("如需测试本地 PDF 论文，请实现 load_pdf_document")


def split_by_sections(text: str) -> list[tuple[str, str]]:
    """根据 Markdown 二级标题（如 '## 1. Introduction'）将文档拆分为有序章节列表。

    Args:
        text (str): 清洗后的文档全文。

    Returns:
        list[tuple[str, str]]: 有序章节列表，每个元素为 `(section_name, section_body)`：
            - 若文档不含任何 `^## ` 二级标题且非空，返回 `[("Full Document", text.strip())]`；
            - 若输入为空或纯空白，返回 `[]`；
            - 第一个二级标题之前若存在非空内容（如论文标题/作者信息），归类为 `("Header", header_text)`。

    实现步骤与边界条件：
        1. 若 `not text.strip()`，返回 `[]`。
        2. 使用 `pattern = re.compile(r"^##\\s+(.+)$", re.MULTILINE)` 查找全部匹配 `matches = list(pattern.finditer(text))`。
        3. 若 `not matches`，返回 `[("Full Document", text.strip())]`。
        4. 检查 `text[:matches[0].start()].strip()`，非空则加入 `("Header", ...)`。
        5. 遍历 `matches` 中第 `i` 个标题：章节名为 `matches[i].group(1).strip()`，
           正文范围为 `matches[i].end()` 到 `matches[i + 1].start()`（最后一段到 `len(text)`）；
           仅保留 `body.strip()` 非空的章节。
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
    """基于递归分隔符的文本切分器，优先在自然语义边界断开并保留相邻块重叠。

    Args:
        text (str): 待切分的文本（通常是一个章节的正文）。
        chunk_size (int, optional): 单个切片的目标最大字符数，必须 `> 0`，默认 `500`。
        chunk_overlap (int, optional): 相邻切片之间的目标重叠字符数，必须满足 `0 <= chunk_overlap < chunk_size`，默认 `80`。
        separators (tuple[str, ...], optional): 按从粗到细优先级排列的分隔符元组，
            默认为 `("\\n\\n", "\\n", ". ", "。", " ")`。

    Returns:
        list[str]: 切分后的非空字符串列表（每条均已 `.strip()`）；当输入为空或纯空白时返回 `[]`。

    Raises:
        ValueError: 当 `chunk_size <= 0`、`chunk_overlap < 0` 或 `chunk_overlap >= chunk_size` 时抛出。

    实现步骤与边界条件：
        1. **参数校验**（必须在空文本判断之前执行，确保非法参数一定报错！）：
           若 `chunk_size <= 0` 或 `chunk_overlap < 0` 或 `chunk_overlap >= chunk_size`，`raise ValueError(...)`。
        2. 清洗 `cleaned = text.strip()`；若为空返回 `[]`；若 `len(cleaned) <= chunk_size`，直接返回 `[cleaned]`。
        3. 从 `separators` 中查找第一个在 `cleaned` 中出现的分隔符 `sep` 及剩余低优先级分隔符 `rest_seps`：
           - 若找不到任何分隔符（已无自然边界可切），执行**滑动窗口硬切**：
             步长 `step = chunk_size - chunk_overlap`（必然 `>= 1`），依次切出 `cleaned[i : i + chunk_size]`。
        4. 用选中的 `sep` 拆分为小片段（过滤空片段），若某个单一片段长度本身仍 `> chunk_size`，
           则用 `rest_seps` 递归切分该超长片段后再参与拼接。
        5. 逐步合并小片段形成 `current_chunk`：当加入下一片段会超出 `chunk_size` 时，先保存当前块，
           再取当前块末尾约 `chunk_overlap` 字符（或保留末尾若干片段）作为下一块的起始重叠前缀；
           确保最终返回列表无空串且不会死循环。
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
    """将 RawDocument 切分为带有全局唯一 ID 与完整可追溯 Metadata 的 DocumentChunk 列表。

    Args:
        doc (RawDocument): `load_text_document()` 或 `load_pdf_document()` 返回的原始文档。
        chunk_size (int, optional): 单块最大字符数，默认 `500`。
        chunk_overlap (int, optional): 相邻块重叠字符数，默认 `80`。

    Returns:
        list[DocumentChunk]: 按文档原始顺序排列的切片列表。每个 `DocumentChunk` 的 `metadata` 至少包含：
            - `"source"` (`str`): 来自 `doc.metadata.get("source", doc.doc_id)`
            - `"doc_id"` (`str`): `doc.doc_id`
            - `"title"` (`str`): `doc.title`
            - `"section"` (`str`): 所属二级标题章节名（用于后续 Day 35/36 元数据过滤与引用标注！）
            - `"chunk_index"` (`int`): 文档内从 `0` 开始的全局顺序编号
            - `"char_count"` (`int`): 本切片文本字符数 `len(chunk_text)`

    Raises:
        ValueError: 若 `chunk_size` / `chunk_overlap` 不合法，由内部 `recursive_chunk_text()` 抛出。

    实现步骤与边界条件：
        1. 调用 `sections = split_by_sections(doc.content)`。
        2. 维护全局计数器 `chunk_index = 0`，遍历每个 `(section_name, section_body)`：
           - 调用 `pieces = recursive_chunk_text(section_body, chunk_size=chunk_size, chunk_overlap=chunk_overlap)`；
           - 对每个 `piece`，生成唯一 ID `f"{doc.doc_id}::chunk_{chunk_index:04d}"`；
           - 组装 `DocumentChunk` 并递增 `chunk_index`。
        3. 返回所有生成的 `DocumentChunk`（保证 `chunk_id` 全局唯一且无重复）。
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
    """将 DocumentChunk 列表持久化为 JSONL 文件（每行一个 JSON 对象），供后续向量化与入库复用。

    Args:
        chunks (list[DocumentChunk]): 待保存的文档切片列表。
        output_path (Path): 输出文件路径（如 `output/eeg_chunks.jsonl`）。

    Returns:
        None

    Raises:
        OSError: 当目标路径无写权限时抛出（父目录不存在时需自动创建）。

    实现步骤与边界条件：
        1. `output_path.parent.mkdir(parents=True, exist_ok=True)` 确保输出目录存在。
        2. 使用 `with output_path.open("w", encoding="utf-8") as f:` 逐条写入
           `json.dumps(asdict(chunk), ensure_ascii=False) + "\\n"`。
    """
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
