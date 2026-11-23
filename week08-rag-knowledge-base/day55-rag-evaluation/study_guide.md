# Day 55｜1 月 16 日：RAG 评估（Recall@K、MRR 与 20 题评测集）

> **日期**：2027 年 1 月 16 日（周六）  
> **主题**：Recall@K、MRR、检索评估集构建、回答有据性（Groundedness / Faithfulness）与量化实验报告  
> **当天应掌握**：
> 1. 能清晰解释并独立编码实现 **Recall@K**、**Hit Rate@K** 和 **MRR** 等核心检索评估指标。
> 2. 能构建包含 20 道高质量问题的 RAG 评测集，用客观指标替代“凭主观感觉觉得还行”的拍脑袋判断。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习检索评估指标（Recall@K、Hit Rate@K、Precision@K、MRR）与生成评估维度（Faithfulness 有据性、Answer Relevance、Citation Accuracy）。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 编写 `eval_metrics.py` 实现指标计算与批量评测运行器；完善 `eval_questions_template.json`，构建覆盖多题型的 **20 题测试集**。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 在 20 题评测集上跑通至少两组方案对比（如 `Dense Only` vs `Hybrid RRF` 或不同 Chunk Size），记录每题检索命中情况与回答是否有据。 |
| **14:45–15:15** | 30 分钟 | 整理实验汇总数据与典型错题原因分析（为明天 Day 56 最终验收报告提供素材），写 `notes.md` 并 Git Commit。 |

---

## 核心知识精讲

### 1. 为什么 RAG 必须拆成“检索评估”和“生成评估”两层？

当用户觉得“RAG 回答错了”时，如果不分层评估，你根本不知道该改哪里：
- **情况 A（检索层故障）**：正确的论文段落压根没进 Top-K，LLM 巧妇难为无米之炊 → **该优化切分、Embedding、混合检索或重排**。
- **情况 B（生成层故障）**：正确的段落明明排在 Top-1，但 LLM 看漏了、算错了或无视原文自己胡编 → **该优化 Prompt、降低 Temperature、精简 Context 噪声或换更强的 LLM**。

因此，工程上必须先量化**检索层（Retrieval Metrics）**，再检查**生成层（Generation Groundedness）**。

### 2. 三大核心检索指标（面试手写高频题！）

假设某道测试题的标准相关切片集合为 $R$（非空，例如 `{"chunk_0007", "chunk_0012"}`），检索器返回的 Top-K 切片 ID 有序列表为 $P_K = [p_1, p_2, \dots, p_K]$（已去重）：

#### (1) Recall@K（召回率@K）——“该找的有没有找全？”
$$\text{Recall@K} = \frac{|P_K \cap R|}{|R|}$$
- **例子**：标准答案需要 2 个相关切片 `{"c2", "c5"}`，Top-3 返回 `["c1", "c2", "c9"]`，命中 1 个，则 $\text{Recall@3} = 1/2 = 0.50$。
- **为什么重要**：如果 Recall@K 很低，下游再强的 LLM 也不可能答全。

#### (2) Hit Rate@K（命中率@K）——“Top-K 里至少蒙中了一个吗？”
$$\text{Hit@K} = \begin{cases} 1, & \text{if } |P_K \cap R| > 0 \\ 0, & \text{otherwise} \end{cases}$$
- 当每道题只有 1 个标准相关切片时，`Hit@K` 与 `Recall@K` 数值完全相等；多切片问题中 `Hit@K >= Recall@K`。

#### (3) MRR（Mean Reciprocal Rank，平均倒数排名）——“第一个正确答案排在第几？”
对单道题，找到**第一个**出现在 $R$ 中的返回结果排名 $\text{rank} \in \{1, 2, \dots, K\}$：
$$\text{RR} = \begin{cases} \dfrac{1}{\text{rank}}, & \text{若命中} \\ 0, & \text{若 Top-K 内完全未命中} \end{cases}$$
对整个测试集（$Q$ 道可回答问题）取平均，即得到 **MRR**：
$$\text{MRR} = \frac{1}{|Q|} \sum_{q=1}^{|Q|} \text{RR}_q$$

```python
# 概念示例：直观感受 Recall@K 与 MRR 的差别
# 标准答案相关集合 R = {"chunk_B"}
# 系统 1 返回: ["chunk_B", "chunk_X", "chunk_Y"] -> Recall@3 = 1.0, RR = 1/1 = 1.00
# 系统 2 返回: ["chunk_X", "chunk_Y", "chunk_B"] -> Recall@3 = 1.0, RR = 1/3 = 0.33
# 两者 Recall@3 相同，但系统 1 明显排得更靠前，MRR 立刻暴露出排序质量差距！
```

> **边界注意**：**不可回答问题（Unanswerable / 陷阱题，标准相关切片为空 `[]`）不应计入 Recall@K 和 MRR 的分母**，而应单独统计**拒答准确率（Abstention Accuracy）**！

### 3. 生成层评估：回答是否“有据可依”（Faithfulness / Groundedness）？

在 20 题规模下，最务实、最准确的做法是**自动化脚本 + 人工逐题复核（或 LLM-as-a-Judge 辅助）**：
1. **Citation Format Check（自动检查）**：回答是否包含 `[1]` 等引用标记？引用编号是否都在 `1..len(citations)` 范围内？
2. **Faithfulness（忠实度 / 人工 0–1 判定）**：回答里的每一条事实与数字，是否都能在它引用的原文 Chunk 中找到直接支撑？有没有偷偷夹带原文没写的内容？
3. **Abstention Accuracy（拒答准确率）**：面对测试集中 2–3 道“知识库里根本没有答案”的题目，系统是否诚实拒答而没有胡编？

### 4. 如何设计一份高质量的 20 题 RAG 评测集？

千万不要 20 题全都是照抄论文原句的“送分题”！一份有说服力（能写进简历和评估报告）的 20 题评测集应当按题型分层：

| 题型分类 | 建议题量 | 设计要点 | 示例 |
|---|---:|---|---|
| **事实/数值查询（Factual）** | 6 题 | 考察精准数值、超参数、数据集规模 | ZuCo 2.0 共有多少名受试者和多少个唯一句子？ |
| **方法/原理理解（Conceptual）** | 5 题 | 用同义改写或中文提问英文论文，考察语义对齐 | 论文如何解决离散码本利用率过低的问题？ |
| **跨段/对比分析（Multi-hop / Comparison）** | 4 题 | 答案分散在两个不同章节或表格行中（考验多 Chunk Recall） | 对比 DeWave 与 NeuroBridge-LM 在码本利用率和 BLEU-1 上的差异 |
| **缩写/专有名词精确查询（Keyword-heavy）** | 2 题 | 专门用来检验 Dense vs Hybrid (BM25) 的差异 | Stage 1 InfoNCE 损失的温度系数 tau 和优化器学习率是多少？ |
| **库外不可回答题（Unanswerable）** | 3 题 | 论文中明确未提及的内容，专门检验防幻觉与拒答机制 | NeuroBridge-LM 在 fMRI 数据集上的推理延迟是多少毫秒？ |

---

## 动手练习说明

请打开本目录下的两个文件：
1. 评估指标与批量评测脚手架：[eval_metrics.py](./eval_metrics.py)
2. 20 题测试集模板：[eval_questions_template.json](./eval_questions_template.json)

### 第一步：完善 `eval_questions_template.json`（补满 20 题）

- 模板中已经提供了 4 道不同题型的规范示范题 + 16 个结构化占位槽位（`q05`–`q20`）。
- 请对照你 Day 50 生成的 `eeg_chunks.jsonl`（以及你额外加入知识库的 EEG 论文切片）：
  1. 填写每一题的 `question`、`category`、`expected_answer`、`expected_evidence_keywords`（用于自动辅助匹配相关切片）以及 `relevant_chunk_ids`（**根据你当前切分策略的实际 `chunk_id` 填写，或用关键词辅助标注后再人工复核确认**）。
  2. 确保总题数 `>= 20`，其中至少包含 **3 道 `unanswerable` 陷阱题**（`relevant_chunk_ids` 为空列表 `[]`）。
- 建议将填好的文件另存为 `eval_questions.json`（保留模板文件干净整洁）。

### 第二步：完成 `eval_metrics.py` 中的 `# TODO`

1. **`compute_recall_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float`**
   - 计算单题 Recall@K（注意对 `retrieved_ids[:k]` 去重保序；`relevant_ids` 为空时应由调用方跳过或抛出 `ValueError`）。
2. **`compute_hit_at_k(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float`**
   - Top-K 内至少命中一个返回 `1.0`，否则 `0.0`。
3. **`compute_reciprocal_rank(retrieved_ids: list[str], relevant_ids: set[str], k: int) -> float`**
   - 返回 Top-K 内第一个相关结果的倒数排名 `1.0 / rank`，未命中返回 `0.0`。
4. **`evaluate_retrieval_run(eval_items: list[dict], predictions: dict[str, list[str]], ks: tuple[int, ...] = (1, 3, 5)) -> dict[str, Any]`**
   - 在全部可回答题目上汇总计算 `Recall@1`、`Recall@3`、`Recall@5`、`Hit@3`、`MRR@5`，并记录每道题的逐题明细（特别是完全未命中的失败题目列表 `missed_questions`）。
5. **`evaluate_generation_grounding(...)`**
   - 批量运行你的 `RAGPipeline`（或接入 Hybrid Retriever 的升级版 Pipeline），统计：
     - 可回答题的引用覆盖率（是否输出合法 `[1]` 引用）
     - 不可回答题的拒答准确率（是否触发拒答关键词或 `is_grounded=False`）
     - 输出完整 JSON 评测明细文件 `output/eval_results.json`，方便你逐题人工复核忠实度并填入明天 Day 56 的正式评估报告！

### 运行验证

```bash
python week08-rag-knowledge-base/day55-rag-evaluation/eval_metrics.py
```

---

## 常见坑与排错指南

1. **换了 Chunk Size 后，原来写死的 `relevant_chunk_ids` 全部失效！**
   - **现象**：在 `chunk_size=500` 下标注的 `chunk_0007`，切到 `chunk_size=300` 后变成了 `chunk_0012`，算出来的 Recall 暴跌成 0。
   - **解决**：这是 RAG 评测中最经典的工程坑！有两种规范解法：
     1. 对比不同**检索策略**（Dense vs BM25 vs Hybrid vs Rerank）时，保持同一份切片，直接比对 `relevant_chunk_ids`；
     2. 对比不同**切分参数**（Chunk Size 300 vs 600 vs 1200）时，用 `expected_evidence_keywords`（例如核心短语 `"91.4%"`、`"EMA"`）动态判定某个新切片是否包含核心证据！脚手架里已经为你预留了 `expected_evidence_keywords` 字段。

2. **把不可回答题（`relevant_chunk_ids=[]`）混进 Recall/MRR 平均分**
   - **现象**：除以 `len(relevant_ids)` 时直接 `ZeroDivisionError`，或者把它们当 0 分拉低了真实检索指标。
   - **解决**：按 `answerable == True/False` 分开统计：检索指标只算可回答题，拒答准确率只算不可回答题。

3. **评测集与 Prompt 发生“过拟合”**
   - **现象**：所有问题都是照搬原文句子逐字复制的，Recall@1 虚高到 1.0，换个用户口语问法立刻崩盘。
   - **解决**：至少一半题目采用**同义改写、跨语言提问（中文问英文论文）或归纳型问法**。

4. **返回列表存在重复 `chunk_id` 导致 Recall@K 大于 1.0**
   - **解决**：在计算交集前将 `retrieved_ids[:k]` 去重（同时保持原有先后顺序以便正确计算 MRR）。

---

## 自测问答（不看资料能讲出来才算过）

1. 假设某道题有两个标准相关 Chunk `{A, B}`，检索器返回的 Top-5 是 `[X, B, Y, A, Z]`。请口算这道题的 `Recall@3`、`Recall@5`、`Hit@3` 和 `RR@5`。
2. 为什么不能只看 `Recall@5`，还要结合 `MRR` 一起评价检索系统？
3. 在评估不同 Chunk Size 的检索效果时，如果直接用写死的 `chunk_id` 做真值标签会遇到什么问题？你会怎么解决？
4. 如果你的 RAG 系统 `Recall@5 = 0.90`，但人工核查发现回答正确率只有 `0.60`，问题大概率出在哪个环节？你会怎么排查？

---

## 延伸阅读

- LlamaIndex 文档 — Evaluating RAG Systems：<https://docs.llamaindex.ai/en/stable/module_guides/evaluating/>
- Ragas 官方文档 — Retrieval & Generation Metrics：<https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/>
- 信息检索经典指标回顾（Precision@K, Recall@K, MRR, NDCG）：<https://www.evidentlyai.com/ranking-metrics/evaluating-recommender-systems>
