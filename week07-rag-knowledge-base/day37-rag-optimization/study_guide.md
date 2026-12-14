# Day 37｜1 月 14 日：RAG 优化：切分调优、Hybrid Search 与 Rerank

> **日期**：2027 年 1 月 15 日（周五）  
> **主题**：Chunk Size、Overlap、Metadata Filtering、Hybrid Search（BM25 + Dense + RRF）、Reranker 重排序  
> **当天应掌握**：
> 1. 理解 RAG 检索质量究竟受到哪些核心因素影响（不是盲目调参，而是对症下药）。
> 2. 能够搭建对比实验，量化观察不同切分参数、元数据过滤、混合检索与重排对检索排名的真实影响。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Chunk Size / Overlap 的权衡规律、Metadata Filtering（预过滤 vs 后过滤）以及常见检索失败原因分类。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 学习 Hybrid Search（BM25 稀疏检索 + Dense 稠密向量检索 + RRF 融合算法）与 Reranker（Cross-Encoder vs Bi-Encoder 原理），完成 `rag_tuning.py`。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 在 EEG 论文语料上运行参数与策略对照实验（不同 Chunk Size、Pure Vector vs Hybrid、加/不加 Rerank）。 |
| **14:45–15:15** | 30 分钟 | 整理并记录不同策略在具体查询上的检索排名差异（为明天 Day 55 量化评估做准备），写 `notes.md` 并 Git Commit。 |

---

## 核心知识精讲

### 1. Chunk Size 与 Overlap 如何影响检索？

切分参数本质上是在 **“语义精准度”** 和 **“上下文完整性”** 之间做权衡：

| 参数配置 | 优点 | 缺点 / 典型故障 |
|---|---|---|
| 过小（如 150 字符） | 向量主题极纯，短事实查询匹配高 | 丢失主语/条件（如实验数字脱离了模型名），跨句问题召回残缺 |
| 适中（如 400–800 字符，Overlap 10%–20%） | 大多数技术文档与论文的甜点区间 | 复杂长表格或推导可能仍会被拆成两块 |
| 过大（如 2000 字符） | 上下文非常完整 | 单向量信息过载导致“语义稀释”，相关句被周围无关内容淹没，且浪费 LLM Token |

**经验法则**：
- 学术论文/技术文档常见起点：`chunk_size = 500–800` 字符（或 256–512 tokens），`overlap = 10%–20%`。
- **绝对不要凭感觉拍脑袋定死参数**，而是用同一组测试题跑对照实验（这就是你今天要写的实验脚手架！）。

### 2. Metadata Filtering（元数据过滤）

当知识库里有几十篇论文（例如 2022 的 EEG-to-Text、2023 的 DeWave、2025 的 NeuroBridge-LM）时，如果用户问：“NeuroBridge-LM 的局限性是什么？”，纯向量检索可能会把其他论文的 Limitations 也混进 Top-5。

通过 Metadata 过滤（`where={"source": "eeg_decoding_overview.txt", "section": "6. Limitations and Ethical Considerations"}`），可以直接把候选空间缩小一个数量级：
- **Pre-filtering（预过滤）**：先按条件筛文档，再在子集里做向量相似度排序（保证返回满 `top_k` 条，主流向量库如 Chroma/pgvector 支持）。
- **Post-filtering（后过滤）**：先查全库 Top-K，再按条件过滤（容易出现“查了 Top-5 过滤完只剩 0 条”的惨剧，除非先扩大召回如 Top-30 再过滤）。

### 3. 为什么纯向量检索不够？Hybrid Search（混合检索）

纯向量检索（Dense Retrieval）擅长**同义改写、跨语言语义匹配**（“脑电伪迹” ↔ “ocular blink artifacts”），但在以下场景有明显盲区：
- **精确专有名词、模型缩写、版本号、公式符号**：例如查 `"InfoNCE tau = 0.07"`、`"ZuCo 2.0"`、`"K = 1024"`、`"VQ-VAE"`。
- **罕见领域术语**：通用 Embedding 模型训练语料里出现很少的词，向量区分度较差。

而经典的词法检索算法 **BM25**（基于词频 TF、逆文档频率 IDF 与文档长度归一化）恰恰极其擅长精确关键词命中！

于是工业界最标准的方案诞生了：**Hybrid Search（BM25 稀疏检索 + 向量稠密检索）**。

#### 两路结果如何融合？RRF（Reciprocal Rank Fusion，倒数排名融合）

BM25 的得分范围可能是 `[0, 25]`，而余弦相似度在 `[-1, 1]`，直接相加量纲不统一。**RRF** 巧妙地只使用两路结果的**排名（Rank）**来融合，完全不依赖原始分数量纲：

$$\text{RRF\_Score}(d) = \sum_{r \in \{\text{dense}, \text{bm25}\}} \frac{1}{k + \text{rank}_r(d)}$$

其中平滑常数通常取 $k = 60$（论文经验值）。

```python
# 概念示例：RRF 融合直觉
# 假设文档 A 在向量检索排第 1，在 BM25 排第 4；文档 B 在向量排第 2，在 BM25 排第 2：
k = 60
score_A = 1 / (k + 1) + 1 / (k + 4)  # 0.01639 + 0.01563 = 0.03202
score_B = 1 / (k + 2) + 1 / (k + 2)  # 0.01613 + 0.01613 = 0.03226
# 两路都靠前的文档 B 胜出！只在一边偶然高分、另一边垫底的噪声会被压下去。
```

### 4. Reranker（重排序）：为什么“先粗排、后精排”效果更好？

理解面试最高频考点——**Bi-Encoder vs Cross-Encoder**：

```text
【一阶段：召回 / 粗排 (Bi-Encoder / Embedding)】
Query ──▶ Encoder ──▶ 向量 q ──┐
                               ├── 余弦相似度 (极快，可提前离线算好所有文档向量！)
Doc   ──▶ Encoder ──▶ 向量 d ──┘
缺点：Query 和 Doc 在编码阶段“互不见面”，丢失细粒度词级交互。

【二阶段：重排 / 精排 (Cross-Encoder Reranker 或 LLM Reranker)】
[Query + SEP + Doc] ──▶ 联合输入 Transformer ──▶ 细粒度注意力交互 ──▶ 相关性打分 0~1
优点：精度显著高于 Bi-Encoder！
缺点：无法提前离线计算，只能对粗排召回的 Top-15~30 候选做精排，最后挑出 Top-3~5 送给 LLM。
```

常见的 Reranker 实现方式：
1. **专用 Cross-Encoder API / 模型**：如 `BAAI/bge-reranker-v2-m3`、Cohere Rerank、Jina Reranker（速度快、便宜、专门为排序训练）。
2. **LLM-as-Reranker（轻量替代）**：在没有专门 Rerank API 时，可以把粗排 Top-10 片段编号后发给轻量 LLM（如 `gpt-4o-mini`），让它以 JSON 返回相关性评分并重排。今天脚手架支持你轻松实现这一方案或对接真实 Rerank API！

---

## 动手练习说明

请打开本目录下的脚手架文件：[rag_tuning.py](./rag_tuning.py)。

### 依赖安装

```bash
pip install rank-bm25
```

### 你需要完成的功能（对应 `rag_tuning.py` 中的 `# TODO`）

1. **`tokenize_for_bm25(text: str) -> list[str]`**
   - 实现兼顾英文和中文的基础分词器：英文转小写并按字母数字/连字符切词，中文可按单字（unigram）或 `jieba` 切分，保证中英文查询都能触发 BM25 命中。
2. **`BM25Retriever`**
   - 封装 `rank_bm25.BM25Okapi`，实现 `search(query: str, top_k: int = 10) -> list[ScoredChunk]`。
3. **`reciprocal_rank_fusion(ranked_lists: list[list[ScoredChunk]], k: int = 60, top_k: int = 5) -> list[ScoredChunk]`**
   - 实现标准 RRF 融合算法：对每一路召回列表按 1-based rank 累加 `1.0 / (k + rank)`，合并相同 `chunk_id` 的得分，按融合总分降序返回前 `top_k` 个结果。
4. **`SimpleLLMReranker.rerank(self, query: str, candidates: list[ScoredChunk], top_k: int = 3) -> list[ScoredChunk]`**（或对接 BGE/Cohere Rerank API）
   - 对粗排候选列表（如 Top-8）重新进行精细相关性打分（0–10 分），按新分数降序截断为 Top-K。
   - 同时提供一个基于关键词+原始分数的离线启发式 `KeywordBoostReranker` 方便你在不耗 Token 的情况下先验证整个对比实验框架。
5. **`compare_chunk_configs(...)` 与 `compare_retrieval_strategies(...)`**
   - **实验 A（切分参数对比）**：对比 `(chunk_size=300, overlap=50)`、`(chunk_size=600, overlap=100)`、`(chunk_size=1200, overlap=150)` 三组配置在同一组查询上的 Top-3 召回差异。
   - **实验 B（检索策略对比）**：对比 `Dense Only`、`BM25 Only`、`Hybrid (Dense + BM25 via RRF)`、`Hybrid + Rerank` 四种策略在**专有名词/数值查询**（如 `tau = 0.07`、`18.4M`）和**语义改写查询**上的 Top-3 排名变化，并打印清晰对照表。

### 运行验证

```bash
python week07-rag-knowledge-base/day37-rag-optimization/rag_tuning.py
```

---

## 常见坑与排错指南

1. **中文文本直接 `text.split()` 喂给 BM25 导致完全搜不到**
   - **现象**：英文文档能命中，一搜中文句子 BM25 全是 0 分。
   - **原因**：中文词与词之间没有空格，`split()` 把一整句话当成了一个超长 Token。
   - **解决**：用正则把英文单词和中文单字分别提取出来（如 `re.findall(r"[a-z0-9_.-]+|[\u4e00-\u9fff]", text.lower())`），或引入 `jieba`。

2. **RRF 融合时用 0-based 排名与 1-based 排名混用，或重复文档未去重**
   - **解决**：统一按 `enumerate(ranked_list, start=1)` 累加，并以 `chunk_id` 作为字典 Key 合并得分。

3. **Reranker 候选集传太多导致延迟飙升**
   - **现象**：把 Top-100 全扔给 Cross-Encoder / LLM Reranker，单次查询耗时 6 秒。
   - **解决**：工程常规配比是“粗排召回 Top-15~20 → 精排截断 Top-3~5”，在延迟和精度间取得最佳平衡。

4. **只看 1 个例子的感觉就宣布“新策略更好”**
   - **现象**：调小 Chunk Size 后第 1 题变好了，却没发现第 2、3 题变差了。
   - **解决**：任何优化都必须用多题批测说话——明天 Day 55 我们就用 20 题测试集 + Recall@K / MRR 来正式量化！

---

## 自测问答（不看资料能讲出来才算过）

1. 纯向量检索（Dense）和 BM25（Sparse）各自最擅长哪类查询？各有什么短板？
2. 为什么 Hybrid Search 常用 RRF 而不是把 BM25 分数和余弦相似度直接相加？请写出 RRF 公式。
3. 请解释 Bi-Encoder（Embedding）和 Cross-Encoder（Reranker）的本质架构区别，为什么不能直接用 Cross-Encoder 搜索全库 100 万篇文档？
4. 如果你发现很多实验数据类问题在回答时总是缺少实验条件或表格表头，你应该优先从哪几个方向优化（切分、过滤、还是重排）？

---

## 延伸阅读

- rank-bm25 仓库：<https://github.com/dorianbrown/rank_bm25>
- LlamaIndex 文档 — Retrievers, Hybrid Search & Node Postprocessors (Rerank)：<https://docs.llamaindex.ai/en/stable/module_guides/querying/node_postprocessors/>
- Hugging Face — BGE-Reranker-v2-M3 模型说明：<https://huggingface.co/BAAI/bge-reranker-v2-m3>
- Cormack et al. (2009) RRF 原论文简介：<https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf>
