# Day 72｜2 月 2 日：RAG 评估

- **阶段**：第四阶段 · Agent 框架与工程化（第 11 周 · Day 2）
- **当天应掌握**：
  - 深入理解信息检索三大核心指标 **Recall@K**、**MRR（Mean Reciprocal Rank）**、**Precision@K** 的数学定义、业务含义及适用场景。
  - 能独立编写检索评估脚本，对本地论文知识库的 Top-K 召回结果进行量化评测，并自动记录检索失败案例。
  - 能输出结构化的检索评估表，区分“检索失败（Retrieval Failure）”与“生成失败（Generation Failure）”。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Recall@K、MRR、Precision@K 原理与 RAG 检索失败归因方法 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 完成 `retrieval_eval.py`，评估检索结果并自动记录检索失败案例（Failure Cases） |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 将脚手架接入你的本地论文知识库 Retriever，跑完整批查询并对比不同 K 值（如 K=3, 5, 10） |
| **14:45–15:15** | 30 分钟 | 输出 Markdown 格式的检索评估表，记录 `notes.md` 并完成 Git Commit |

---

## 核心知识精讲

### 1. 为什么要把 RAG 的“检索”与“生成”拆开评估？

当用户问一个论文细节问题，最终 Agent 答错了，可能有两种完全不同的根因：
- **检索失败**：正确的论文片段压根没进 Top-K，LLM 巧妇难为无米之炊（甚至被迫产生幻觉）。
- **生成失败**：正确的论文片段明明排在第 1 名送进了 Prompt，但 LLM 忽略了关键数字或总结错了。

如果不单独评估检索层，你可能会拼命改 System Prompt、换更贵的模型，结果只是因为 Chunk 切太碎或 Embedding 没召回目标段落，完全治标不治本。

### 2. 三大核心检索指标精确定义

设某条查询的**标准相关文档集合**为 $G$（Ground Truth，非空），检索器按相似度降序返回的**前 $K$ 个去重文档列表**为 $R_{1:K} = [d_1, d_2, \dots, d_K]$：

1. **Recall@K（召回率@K）** — “该找出来的相关论文，前 K 条找全了多少？”
   $$\text{Recall@K} = \frac{|R_{1:K} \cap G|}{|G|}$$
   - **关注点**：覆盖度（漏检有多严重）。对于跨论文对比任务（$|G| = 2$ 或 $3$），如果 Top-5 只召回 1 篇，Recall@5 = 0.5，Agent 就不可能做好对比。
   - **RAG 工程地位**：**通常最重要**，因为没进上下文的证据，后续重排和生成都无法挽救。

2. **Precision@K（精确率@K）** — “前 K 条结果里，有多少是真正相关的（噪音多不多）？”
   $$\text{Precision@K} = \frac{|R_{1:K} \cap G|}{K}$$
   - **关注点**：信噪比。如果盲目把 $K$ 从 3 调到 20，Recall 会上升，但 Precision 暴跌，不仅浪费大量输入 Token，还会引发 LLM 的 **Lost in the Middle** 干扰问题。
   - **小提醒**：当 $|G| = 1$ 且 $K = 5$ 时，Precision@5 的理论最大值只有 $1/5 = 0.20$，解读指标时必须结合 $|G|$ 大小来看！

3. **MRR（Mean Reciprocal Rank，平均倒数排名）** — “第一个真正相关的文档排在第几位？”
   - 对单条查询，找到 $R_{1:K}$ 中**第一个**属于 $G$ 的文档的位置 $\text{rank} \in \{1, 2, \dots, K\}$：
     $$\text{RR@K} = \begin{cases} \frac{1}{\text{rank}} & \text{若前 } K \text{ 条命中至少一篇相关文档} \\ 0 & \text{若前 } K \text{ 条全未命中} \end{cases}$$
   - 对所有有效查询取均值即得 **MRR@K**。
   - **关注点**：排序质量。排第 1 名得 1.0，第 2 名得 0.5，第 5 名只有 0.2。在单篇事实查询场景下，高 MRR 意味着最关键证据紧贴 Prompt 顶部，LLM 更容易准确提取。

4. **补充实用指标：Hit Rate@K（命中率）**
   - 前 $K$ 条只要命中至少 1 篇相关文档记为 `1`，否则记为 `0`。它是二值版“是否完全漏召回”的告警指标。

### 3. 概念示例：手工演算一组查询

假设 `expected = {"doc_B", "doc_D"}`（$|G|=2$），检索返回 `retrieved = ["doc_A", "doc_B", "doc_C", "doc_D", "doc_E"]`：

```python
# 概念演示：计算 K=3 时的命中集合与首命中位次（不含完整封装，完整实现请在 retrieval_eval.py 中完成）
expected = {"doc_B", "doc_D"}
retrieved_top3 = ["doc_A", "doc_B", "doc_C"]

hits = [doc for doc in retrieved_top3 if doc in expected]  # ["doc_B"]
recall_at_3 = len(hits) / len(expected)                  # 1 / 2 = 0.50
precision_at_3 = len(hits) / 3                           # 1 / 3 = 0.3333

# 第一个相关文档 "doc_B" 位于索引 1 -> rank = 2 -> RR = 1 / 2 = 0.50
first_rank = next((idx + 1 for idx, doc in enumerate(retrieved_top3) if doc in expected), None)
rr_at_3 = 1.0 / first_rank if first_rank is not None else 0.0
print(f"Recall@3={recall_at_3:.2f}, Precision@3={precision_at_3:.2f}, RR@3={rr_at_3:.2f}")
```

### 4. 如何分析检索失败案例（Failure Analysis）？

仅仅拿到 `Recall@5 = 0.72` 无法指导优化，你必须把未达到满召回（如 `Recall@K < 1.0`）的查询自动记录下来，并按常见根因分类：
- **术语/语言鸿沟**：用户用中文问“脑电语义解码”，论文原文全是英文 `"EEG Semantic Decoding"`，单靠较弱的 Embedding 或纯 BM25 失配。
- **切块过碎/上下文断裂（Chunking Issue）**：方法名在标题里，实验数据在两段之后的表格里，切块后检索不到关联段落。
- **同文档重复 Chunk 占满 Top-K**：一篇长论文的 5 个片段全占了 Top-5，把第二篇需要对比的论文挤出了窗口！
- **多跳/复合问题未改写（Query Decomposition）**：用户问“对比 A 和 B”，直接用整句做单次向量检索，向量偏向中间语义，导致 A 和 B 都没排进前列。

---

## 动手练习说明

打开本目录下的 **`retrieval_eval.py`**，完成以下核心模块：

1. **文档级去重 `deduplicate_preserve_order(doc_ids)`**：
   - 真实 RAG 检索返回的是 Chunk 列表，同一篇论文的多个 Chunk 可能重复出现。计算**文档级**指标时，必须保留原有排序并去重，避免把同一篇论文重复计入命中数导致 Recall 超过 1.0！
2. **四大单查询指标函数**：
   - `compute_recall_at_k(retrieved, relevant, k)`
   - `compute_precision_at_k(retrieved, relevant, k)`
   - `compute_reciprocal_rank(retrieved, relevant, k)`
   - `compute_hit_rate_at_k(retrieved, relevant, k)`
   - **边界约定**：若 `k <= 0` 应抛出 `ValueError`；若 `relevant` 为空集合（例如 Day 71 的 `boundary_unanswerable` 拒答类任务），在批量平均时应自动**跳过**（不参与检索指标分母，避免除零错误或人为拉低指标）并统计跳过的样本数。
3. **批量评估与失败案例日志 `evaluate_retrieval_dataset(...)`**：
   - 支持同时评估多个 K 值（如 `ks=(1, 3, 5)`）。
   - 自动筛选所有 `recall@primary_k < 1.0` 的样本，记录 `missing_doc_ids`（漏检文档）、`top_k_returned`（实际返回列表）并导出失败案例 JSON。
4. **Markdown 检索评估表导出 `format_markdown_table(...)`**：
   - 将多组 K 值的指标汇总表与失败案例清单输出为规范的 Markdown 表格，可直接粘贴进 Day 76 的 Evaluation Report 和你的项目 README。

---

## 常见坑与排错指南

1. **坑 1：Chunk 级结果没去重，算出 `Recall@5 = 1.5`！**
   - **原因**：论文 `paper_01` 有 3 个 Chunk 进入 Top-5，`expected = {"paper_01", "paper_02"}`，直接遍历计数得到 `3 / 2 = 1.5`。
   - **解决**：计算文档级 Recall/Precision 前，先按首次出现顺序对 `doc_id` 去重（或在明确标注为 Chunk-level 评估时使用 `chunk_id` 作为真值）。
2. **坑 2：把“无答案拒答题”（`expected_doc_ids = []`）混入 Recall 计算**
   - **原因**：分母 `len(relevant) == 0` 触发 `ZeroDivisionError`，或者强行计 `0.0` 拉低整体 Recall。
   - **解决**：检索评估只对 `len(expected_doc_ids) > 0` 的可回答样本计算 Recall/MRR/Precision；拒答题应在检索层单独观察“最高相似度得分是否低于阈值”。
3. **坑 3：Precision@K 的分母用了 `len(retrieved)` 还是 `K`？**
   - **分析**：标准定义分母为 `K`（因为系统承诺评估 Top-K 槽位质量）；只有当知识库总文档数小于 `K` 时才需特别说明。本练习统一使用 `K` 作为标准分母。
4. **坑 4：只看平均指标，不看具体错题**
   - **解决**：每次调整 Chunk Size、加 Reranker 或开启 Hybrid Search（BM25 + Vector）后，除了看整体 Recall@5 是否上涨，更要核对失败案例列表里原来漏检的题有没有被捞回来。

---

## 自测问答（不看资料能讲出来才算过）

1. 当 $|G| = 1$（只有 1 篇标准答案论文）时，把 $K$ 从 3 增加到 10，Recall@K、Precision@K 和 MRR@K 分别会怎么变化（上升、下降还是不变）？
2. Recall@5 很高（0.95）但 MRR 很低（0.35），这说明检索器存在什么问题？应该优先用什么技术手段优化（提示：Reranker）？
3. 为什么在 RAG 系统里，同一篇论文的多个 Chunk 霸占 Top-5 会损害跨论文对比任务的效果？工程上怎么缓解？
4. 在面试中，面试官问“你怎么判断 RAG 效果差是检索的问题还是大模型生成的问题”，你会怎么分步排查？

---

## 延伸阅读

- [Ragas 官方文档：Context Recall 与 Context Precision](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/)
- [Information Retrieval Metrics Explained (Precision@K, Recall@K, MRR, NDCG)](https://www.pinecone.io/learn/offline-evaluation/)
- [Langfuse RAG Evaluation Guide](https://langfuse.com/docs/evaluation/overview)
