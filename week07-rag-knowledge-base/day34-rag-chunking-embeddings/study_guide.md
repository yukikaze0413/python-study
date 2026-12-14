# Day 34｜1 月 11 日：RAG 原理、文档切分与 Embedding 相似度

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 50｜1 月 11 日：RAG 基本原理与文档切分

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
python week07-rag-knowledge-base/day34-rag-chunking-embeddings/chunker.py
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

---

## 模块 2：Day 51｜1 月 12 日：Embedding 与语义相似度

> **日期**：2027 年 1 月 12 日（周二）  
> **主题**：Embedding、向量空间、语义相似度、Cosine Similarity 与向量维度  
> **当天应掌握**：
> 1. 理解一段自然语言文本是如何被映射为高维浮点向量（Embedding）的。
> 2. 能调用 Embedding 模型 API 为论文切片生成向量，并独立计算余弦相似度完成基础相似文本检索。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Embedding 本质、向量空间、语义相似度（对比关键词匹配与语义匹配）、向量维度与归一化概念。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 学习调用 OpenAI 兼容的 Embedding API、手写 Cosine Similarity 与向量矩阵相似度搜索，完成 `embeddings_lab.py`。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 读取 Day 50 的论文切片，为所有文本块批量生成 Embedding 并缓存到本地（避免重复花钱调 API）。 |
| **14:45–15:15** | 30 分钟 | 构造 5–8 个中英文查询测试相似文本检索，观察语义召回效果与边界，写 `notes.md` 并 Git Commit。 |

---

## 核心知识精讲

### 1. 什么是 Embedding？为什么它能表达“语义”？

传统的关键词搜索（如 SQL `LIKE '%EEG%'`）只能做字面匹配：如果论文里写的是 `"electroencephalography"` 或 `"scalp brain signals"`，搜 `"脑电信号"` 或 `"EEG"` 就会漏掉。

**Embedding（嵌入向量）** 是由深度学习模型（如 `text-embedding-3-small`、`BGE-M3`、`Qwen3-Embedding`）生成的固定长度浮点数组，例如长度 `d = 1536` 或 `1024`：

```text
"non-invasive scalp EEG decoding"  ──▶  [0.0142, -0.0831, 0.0495, ..., 0.0217]  (1536 维)
"无创头皮脑电信号解码"              ──▶  [0.0158, -0.0794, 0.0510, ..., 0.0198]  (距离很近!)
"今天晚饭吃红烧肉还是番茄炒蛋"       ──▶  [-0.0621, 0.0412, -0.0913, ..., -0.033] (距离很远!)
```

在训练阶段，Embedding 模型通过海量“语义相近句对”的对比学习（Contrastive Learning，就像昨天示例论文里的 InfoNCE 损失！），把**意思相近的文本拉近，意思无关的文本推远**。于是，语义相似度就被转化成了高维向量空间里的几何距离问题。

### 2. 三种常见距离 / 相似度度量

给定两个 $d$ 维向量 $\mathbf{a}, \mathbf{b} \in \mathbb{R}^d$：

1. **余弦相似度（Cosine Similarity）——文本检索最常用**：
   $$\text{cosine}(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a} \cdot \mathbf{b}}{\|\mathbf{a}\|_2 \, \|\mathbf{b}\|_2} \in [-1, 1]$$
   - 只关心两个向量的**方向夹角**，不受向量模长影响。值越接近 `1` 表示越相似，`0` 表示正交（无关），`-1` 表示语义相反。
   - **重要技巧**：如果向量已经做了 L2 归一化（$\|\mathbf{a}\|_2 = \|\mathbf{b}\|_2 = 1$），那么**余弦相似度严格等于点积 $\mathbf{a} \cdot \mathbf{b}$**，计算速度大幅提升！
2. **欧氏距离（Euclidean / L2 Distance）**：
   $$d_{L2}(\mathbf{a}, \mathbf{b}) = \|\mathbf{a} - \mathbf{b}\|_2$$
   - 越小越相似。对于单位向量，有恒等式 $\|\mathbf{a}-\mathbf{b}\|_2^2 = 2 - 2\cos(\mathbf{a}, \mathbf{b})$，排序结果与余弦相似度完全一致。
3. **点积（Dot Product / Inner Product）**：
   $$\mathbf{a} \cdot \mathbf{b} = \sum_{i=1}^{d} a_i b_i$$
   - 当模型输出已归一化（如 OpenAI `text-embedding-3-*` 默认返回单位向量）时，点积即余弦相似度。

```python
import numpy as np

# 概念示例：验证归一化后的点积 == 余弦相似度
v1 = np.array([3.0, 4.0])
v2 = np.array([6.0, 8.0])  # 与 v1 同方向，但长度是 2 倍

cos_sim = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
print(f"Cosine similarity: {cos_sim:.4f}")  # 1.0000（方向完全一致）
```

### 3. 向量维度（Dimension）与模型选择

| 常见 Embedding 模型 | 典型维度 | 特点与适用场景 |
|---|---:|---|
| OpenAI `text-embedding-3-small` | 1536（支持降维如 512） | 便宜、中英文表现均衡，API 接入极简 |
| OpenAI `text-embedding-3-large` | 3072 | 精度更高，存储和内存占用翻倍 |
| `BAAI/bge-m3`（开源 / 硅基流动 / 阿里云等 API） | 1024 | 极强多语言能力（中英跨语检索优秀），支持长文本 |
| 智谱 `embedding-3` / 通义 `text-embedding-v3` | 1024 / 2048 | 国内直连稳定，兼容 OpenAI SDK 协议 |

**黄金法则（千万别踩的坑）**：
- **入库（Indexing）和查询（Querying）必须使用完全相同的 Embedding 模型和相同的维度！** 不同模型的向量空间互不兼容，混用算出来的相似度毫无意义。
- 批量调用 API 时要注意**单次请求的条数上限与 Token 上限**（通常每批 16–64 条切片），并做好结果缓存，避免每次调试代码都重新向量化浪费 Token。

### 4. 用 NumPy 批量计算矩阵余弦相似度

当有 $N$ 个论文切片向量构成矩阵 $M \in \mathbb{R}^{N \times d}$，用户查询向量为 $q \in \mathbb{R}^{d}$ 时，不要用低效的 Python `for` 循环逐一计算，直接用 NumPy 矩阵向量乘法一步算出全部得分：

```python
import numpy as np

# 概念示例：矩阵批量余弦相似度
# matrix 形状: (N, d), query 形状: (d,)
def demo_batch_cosine(query: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    q_norm = query / (np.linalg.norm(query) + 1e-12)
    m_norms = matrix / (np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-12)
    return m_norms @ q_norm  # 返回形状 (N,) 的相似度数组
```

---

## 动手练习说明

请打开本目录下的脚手架文件：[embeddings_lab.py](./embeddings_lab.py)。

### 准备工作

在项目根目录的 `.env` 文件中配置你的 OpenAI 兼容 Embedding 接口（支持 OpenAI、DeepSeek 兼容代理、SiliconFlow、DashScope 等任意兼容协议）：

```env
EMBEDDING_API_KEY=你的_api_key
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=text-embedding-3-small
```

> 若暂时没有配置好 API Key，脚手架内置了一个 `MockHashEmbedder` 供你先验证数学逻辑和程序流程，**但今天的实战任务必须接通真实 Embedding API**（Hash 向量没有真正的语义理解能力）。

### 你需要完成的功能（对应 `embeddings_lab.py` 中的 `# TODO`）

1. **`cosine_similarity(vec_a: list[float] | np.ndarray, vec_b: list[float] | np.ndarray) -> float`**
   - 手写单个向量的余弦相似度计算，注意处理**零向量**（范数为 0 时抛出 `ValueError` 或安全返回 `0.0`）以及**维度不一致**（必须抛出 `ValueError`）。
2. **`OpenAIEmbedder.embed_texts(self, texts: list[str], batch_size: int = 32) -> list[list[float]]`**
   - 使用 `openai.OpenAI(api_key=..., base_url=...)` 客户端，按 `batch_size` 分批调用 `client.embeddings.create(model=..., input=batch)`。
   - 保持返回列表与输入 `texts` 严格一一对应，遇到空列表直接返回 `[]`。
   - 打印（或记录）返回向量的维度，校验每个向量维度一致。
3. **`load_chunks_from_jsonl(jsonl_path: Path) -> list[dict]` & `save_embeddings_cache(...)` / `load_embeddings_cache(...)`**
   - 读取 Day 50 生成的 `eeg_chunks.jsonl`，将生成的向量与 `chunk_id`、模型名称、维度一起缓存到本地文件（`.json` 或 `.npz`），下次运行命中缓存时免去重复调 API。
4. **`search_similar_chunks(query: str, chunks: list[dict], embeddings: np.ndarray, embedder: BaseEmbedder, top_k: int = 3) -> list[SearchResult]`**
   - 将 `query` 转为向量，使用矩阵运算批量计算与 `embeddings` 的余弦相似度，按分数**从高到低**排序，返回 Top-K 的 `SearchResult`。
5. **跨语言与语义改写测试**
   - 用英文论文切片，尝试用**中文问题**（如：“这篇论文如何防止码本坍塌 codebook collapse？”、“NeuroBridge-LM 在 ZuCo 2.0 上的 BLEU-1 分数是多少？”）和**同义改写英文问题**检索，观察真实 Embedding 模型的跨语语义对齐能力。

### 运行验证

```bash
python week07-rag-knowledge-base/day34-rag-chunking-embeddings/embeddings_lab.py
```

---

## 常见坑与排错指南

1. **混用不同 Embedding 模型的缓存文件**
   - **现象**：切换了 Embedding 模型（比如从 `bge-m3` 换成 `text-embedding-3-small`），运行时报错 `ValueError: shapes (25,1024) and (1536,) not aligned`。
   - **解决**：在缓存文件中同时保存 `model_name` 和 `dimension`，加载缓存前检查是否与当前配置匹配，不匹配则重新生成。

2. **输入包含空字符串 `""` 导致 Embedding API 返回 400 Bad Request**
   - **现象**：部分 API 提供商拒绝空字符串或纯空白字符串作为 `input`。
   - **解决**：在调用 `embed_texts` 前先过滤或校验空文本，并用 `text.replace("\n", " ").strip()` 做轻量预处理。

3. **忘记处理零向量导致 `NaN` 污染排序**
   - **现象**：相似度里出现 `nan`，结果排序完全错乱（`np.argsort` 把 `nan` 排在最末尾，取倒序时 `nan` 反而变成 Top-1！）。
   - **解决**：分母加保护判断，或对零范数显式报错/置零。

4. **把相似度分数的绝对阈值写死（如硬编码 `score > 0.8`）**
   - **现象**：换一个 Embedding 模型后发现所有得分都在 `0.45–0.65` 之间，导致检索返回空结果。
   - **解决**：不同 Embedding 模型的余弦相似度分布区间差异很大（例如 `text-embedding-3-small` 常见相关分在 0.4–0.7，而某些 BGE 模型在 0.6–0.85），必须先在自己的验证集上观察分布再决定阈值。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么在文本相似度检索中通常使用余弦相似度（Cosine Similarity）而不是直接比较向量元素之差？
2. 如果所有向量都做了 L2 归一化（单位向量），余弦相似度、点积和欧氏距离之间有什么数学关系？
3. 为什么在线查询（Query）和离线入库（Document）绝对不能使用两个不同的 Embedding 模型？
4. 当知识库里有 100 万个 1536 维 `float32` 向量时，光存这些原始向量大约需要多少 GB 内存？为什么暴力扫描（Brute-force）这时会变慢？（为明天 Day 52 向量数据库做铺垫！）

---

## 延伸阅读

- OpenAI 官方文档 — Embeddings：<https://platform.openai.com/docs/guides/embeddings>
- Hugging Face — MTEB（Massive Text Embedding Benchmark）排行榜：<https://huggingface.co/spaces/mteb/leaderboard>
- Hugging Face Learn — Semantic Search 章节：<https://huggingface.co/learn/nlp-course/chapter5/6>
