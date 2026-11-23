# Day 50｜1 月 11 日：RAG 基本原理与文档切分

> **日期**：2027 年 1 月 11 日（周一）  
> **主题**：RAG 架构原理、外部知识库的价值、文档解析、Chunking 与 Metadata  
> **当天应掌握**：
> 1. 能清晰解释 RAG（Retrieval-Augmented Generation）的基本工作流程（离线入库 + 在线检索生成）。
> 2. 能把论文 PDF 或纯文本解析并切分成带有完整 Metadata 的文本块（Chunk）。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 RAG 基本架构、Retrieval 与 Generation 分工、理解为什么需要外部知识库（对比 Fine-tuning 与长上下文）。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 学习文档加载（TXT / PDF）、文本切分策略（固定长度、递归分隔符、段落/章节切分）、Chunk 与 Metadata 设计，完成 `chunker.py` 编码。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 用 `chunker.py` 读取示例论文 `sample_papers/eeg_decoding_overview.txt`（并尝试扩展到一篇真实 EEG 论文 PDF），调试边界情况与切片质量。 |
| **14:45–15:15** | 30 分钟 | 用自己的话画出并总结 RAG 流程，填写 `notes.md`，完成今日 Git Commit。 |

---

## 核心知识精讲

### 1. 为什么需要外部知识库？RAG 解决什么问题？

通用大语言模型（LLM）存在三个天然短板：
1. **知识截止（Knowledge Cutoff）**：模型参数中只记住训练截止日期前的公开信息，不知道你上周刚下载的新论文或公司内部文档。
2. **领域盲区与幻觉（Hallucination）**：面对细分专业问题（例如某篇 2025 年 EEG 语义解码论文里的具体 BLEU-1 分数或受试者数量），模型很容易“一本正经地胡说八道”。
3. **数据隐私与更新成本**：微调（Fine-tuning）成本高、周期长，且难以做到按权限隔离和实时删改知识；直接把几十篇论文全塞进 Prompt（Long Context）则会带来高昂的 Token 费用、高延迟以及“中间丢失（Lost in the Middle）”效应。

**RAG（Retrieval-Augmented Generation，检索增强生成）** 的核心思想非常朴素：**像开卷考试一样，先从外部资料库里“翻书找到最相关的几段原文”，再把这几段原文连同问题一起交给 LLM 组织答案。**

### 2. RAG 的两条核心链路

工程上，RAG 永远由两条解耦的流水线组成：

```text
【离线入库链路 Indexing Pipeline】
原始文档(PDF/TXT/MD) ──▶ 解析清洗(Load & Clean) ──▶ 文本切分(Chunking + Metadata)
                                                        │
                                                        ▼
                                            向量化(Embedding) ──▶ 写入向量库(Vector DB)

【在线问答链路 Querying Pipeline】
用户提问(Query) ──▶ Query 向量化 ──▶ 向量库 Top-K 检索(Retrieval) ──▶ 组装上下文(Context)
                                                                            │
                                                                            ▼
                                                           Prompt + Context ──▶ LLM 生成带引用回答(Generation)
```

- **Retrieval（检索）负责“找得全、找得准”**：把百万字的知识库压缩成最相关的 3–5 个文本块。
- **Generation（生成）负责“读得懂、写得好、有依据”**：严格依据检索到的证据综合归纳，并标注出处。

> **工程直觉**：80% 的 RAG 效果问题出在前半段（文档解析脏、切分破坏语义、检索没召回），而不是换一个更贵的 LLM 就能解决的——“Garbage in, garbage out”。

### 3. 文档加载（Document Loading）与清洗

学术论文常见格式是 **PDF**（双栏排版、页眉页脚、连字符断词 `decod-\ning`、公式乱码、参考文献列表）和 **TXT/Markdown**。

在 Python 中常用的轻量级 PDF 解析库是 `pypdf` 或 `pymupdf`（`fitz`）：

```python
from pathlib import Path

# 概念示例：使用 pypdf 逐页提取文本（需 pip install pypdf）
def demo_load_pdf_pages(pdf_path: Path) -> list[dict]:
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    pages = []
    for idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        # 轻量清洗：修复 PDF 常见连字符断行，规范多余空行
        text = text.replace("-\n", "").strip()
        pages.append({"page": idx, "text": text})
    return pages
```

**清洗原则**：
- 保留段落结构（`\n\n`）和章节标题（`## 3. Methodology`），它们是最好的语义边界。
- 去除无意义的连续空格、页眉页脚重复文本、纯空白页。
- 警惕过度清洗：不要把所有换行粗暴替换成空字符串，否则英文单词会粘连在一起（`decodingwith`）。

### 4. 文本切分（Chunking）的核心概念

为什么要切分？
1. Embedding 模型有输入长度上限（常见 512 / 8192 tokens），且文本越长，单一向量需要压缩的语义越杂，检索精度反而下降。
2. 切得太小（如 50 字符），会丢失上下文（例如只剩“该方法提升了 4.2%”，却不知道“该方法”指谁）。
3. 切得太大（如 4000 字符），夹杂大量无关噪声，占满 LLM 上下文窗口。

常见的三种切分思路：
- **固定字符滑窗（Fixed-size Sliding Window）**：每 `chunk_size` 个字符切一块，相邻块重叠 `chunk_overlap` 个字符。实现简单，但容易在句子中间硬生生切断。
- **递归字符切分（Recursive Character Splitting）**：按优先级尝试分隔符列表 `["\n\n", "\n", "。", ". ", " ", ""]`——先按段落切，段落太长再按句子切，实在不行才按字符切，同时保持 `overlap`。这是目前最经典、性价比最高的通用策略。
- **结构感知切分（Section-aware Splitting）**：针对论文按 `Abstract / Introduction / Method / Experiments` 章节先分组，再在章节内部切分，天然保留章节标题到 Metadata 中。

```python
# 概念示例：展示滑动窗口重叠（Overlap）的直观效果
text = "ABCDEFGHIJ"
chunk_size, overlap = 4, 1
step = chunk_size - overlap  # step = 3，必须 > 0，否则死循环！
windows = [text[i : i + chunk_size] for i in range(0, len(text), step)]
# 结果: ['ABCD', 'DEFG', 'GHIJ', 'J'] -> 实际工程中需处理尾部短块避免重复
```

### 5. Metadata（元数据）为什么至关重要？

Chunk 不应该只是一个裸字符串 `str`，而应该是一个结构化对象（`dataclass` 或 `Pydantic` 模型）：

```python
from dataclasses import dataclass, field
from typing import Any

@dataclass
class DocumentChunk:
    chunk_id: str          # 全局唯一 ID，例如 "eeg_decoding_overview::chunk_0003"
    text: str              # 切片正文
    metadata: dict[str, Any] = field(default_factory=dict)
    # 推荐 metadata 字段:
    # - source: 文件名 (如 "eeg_decoding_overview.txt")
    # - title: 论文标题
    # - section: 所属章节 (如 "3. Methodology")
    # - page: 页码 (PDF 场景)
    # - chunk_index: 在文档中的顺序号
    # - char_count: 字符数
```

Metadata 的三大作用：
1. **来源引用（Citation）**：Day 53 生成回答时，告诉用户“结论来自《xxx》第 4 页 / Methodology 章节”。
2. **精准过滤（Metadata Filtering）**：Day 54 可以实现“只在 2024 年以后的论文的 Experiments 章节中检索”。
3. **可观测与排错（Eval & Debug）**：Day 55 计算 Recall@K 时，用 `chunk_id` 精确判定检索是否命中了目标切片。

---

## 动手练习说明

请打开本目录下的两个文件：
1. 示例论文：[sample_papers/eeg_decoding_overview.txt](./sample_papers/eeg_decoding_overview.txt)（一篇模拟真实结构的 EEG 语义解码综述/研究论文，包含标题、作者、摘要、方法、实验表格与局限性分析）。
2. 练习脚手架：[chunker.py](./chunker.py)

### 你需要完成的功能（对应 `chunker.py` 中的 `# TODO`）

1. **`load_text_document(file_path: Path) -> RawDocument`**
   - 读取 UTF-8 文本文件，清洗多余空白行但保留段落分隔（`\n\n`），自动提取首行标题（若存在）和基础元数据（`source`、`file_type`）。
2. **`load_pdf_document(file_path: Path) -> RawDocument`（加分/推荐完成）**
   - 使用 `pypdf` 读取本地任意一篇真实 EEG 论文 PDF（可从 arXiv 下载，例如搜索 *EEG-to-Text* 或 *DeWave*），按页抽取文本并记录页码信息。
3. **`split_by_sections(text: str) -> list[tuple[str, str]]`**
   - 识别示例论文中的章节标题（如 `## 1. Introduction`、`## 3. Methodology` 等），返回 `[(section_name, section_body), ...]`；若文档没有任何章节标题，则返回 `[("Full Document", text)]`。
4. **`recursive_chunk_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]`**
   - 实现递归分隔符切分，优先按段落 `"\n\n"`、换行 `"\n"`、句号 `". "` / `"。"` 切分，确保每个切片长度尽量不超过 `chunk_size`，且相邻切片之间保留约 `chunk_overlap` 的上下文重叠。
   - **边界条件检查**：
     - `chunk_size <= 0` 或 `chunk_overlap < 0` 或 `chunk_overlap >= chunk_size` 时应抛出 `ValueError`。
     - 空文本或纯空白文本应返回空列表 `[]`。
     - 文本长度小于 `chunk_size` 时应直接返回 `[text.strip()]`，不产生冗余切片。
5. **`chunk_document(doc: RawDocument, chunk_size: int = 500, chunk_overlap: int = 80) -> list[DocumentChunk]`**
   - 串联章节划分与文本切分，为每个切片生成唯一 `chunk_id` 与完整 `metadata`（`source`、`title`、`section`、`chunk_index`、`char_count`）。
6. **`save_chunks_to_jsonl(chunks: list[DocumentChunk], output_path: Path) -> None`**
   - 将切片保存为 `.jsonl` 文件（每行一个 JSON 对象），方便 Day 51 和 Day 52 直接复用！

### 运行验证

```bash
python week08-rag-knowledge-base/day50-rag-fundamentals/chunker.py
```

完成后，终端应能打印切片总数、最小/平均/最大字符长度、每个章节对应的切片数量，以及前 2 个切片的完整预览（含 `chunk_id` 和 `metadata`）。

---

## 常见坑与排错指南

1. **`chunk_overlap >= chunk_size` 导致死循环或内存爆炸**
   - **现象**：运行切分脚本后卡死不动，内存占用一路飙升。
   - **原因**：滑窗步长 `step = chunk_size - chunk_overlap <= 0`，指针永远不前进。
   - **解决**：函数入口第一时间做参数校验 `if chunk_overlap >= chunk_size: raise ValueError(...)`。

2. **PDF 抽取文本出现乱码或单词粘连**
   - **现象**：双栏论文左右两栏文字混在同一行，或英文单词缺少空格。
   - **原因**：不同 PDF 渲染器对文本块排序策略不同。
   - **解决**：对比 `pypdf` 与 `pymupdf`（`page.get_text("blocks")` 按坐标排序），在清洗阶段处理连字符断行 `-\n`。

3. **Windows 下读取文件报 `UnicodeDecodeError: 'gbk' codec can't decode byte`**
   - **现象**：`open(path)` 未指定编码时，Windows 默认使用 GBK 读取 UTF-8 论文文本报错。
   - **解决**：所有文本读写一律显式传参 `encoding="utf-8"`。

4. **切分后丢失章节归属，导致检索结果“无头无尾”**
   - **现象**：实验数据表格或一段公式被单独切出，既不知道属于哪篇论文，也不知道是 Baseline 还是 Proposed Method。
   - **解决**：在 `metadata` 中保留 `title` 和 `section`，甚至可以在写入 Embedding 文本时给切片头部拼接轻量前缀（如 `[Section: 4. Experiments]\n`）。

---

## 自测问答（不看资料能讲出来才算过）

1. 用 3 句话向非技术人员解释：什么是 RAG？它和直接微调（Fine-tuning）大模型有什么区别？
2. RAG 为什么要做“文本切分（Chunking）”，而不是把整篇论文直接生成一个向量？
3. `chunk_overlap`（重叠窗口）的作用是什么？如果设置得过大（例如占 `chunk_size` 的 60%）会有什么副作用？
4. 在学术论文 RAG 系统中，你认为每个 Chunk 至少应该附带哪 4 个 Metadata 字段？它们分别在后续哪个环节发挥作用？

---

## 延伸阅读

- LlamaIndex 文档 — Loading & Node Parsing：<https://docs.llamaindex.ai/en/stable/module_guides/loading/>
- pypdf 官方文档（提取文本与布局模式）：<https://pypdf.readthedocs.io/en/stable/user/extract-text.html>
- PyMuPDF (fitz) 官方文档：<https://pymupdf.readthedocs.io/en/latest/the-basics.html>
- ChunkViz（可视化观察不同切分策略效果的工具思路参考）：<https://chunkviz.up.railway.app/>
