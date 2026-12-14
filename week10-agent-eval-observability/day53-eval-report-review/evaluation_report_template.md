# Research Agent 评估报告（Evaluation Report）

> 本报告基于 **30 个结构化研究任务** 对 Research Agent 进行端到端定量与定性评估，全面呈现检索质量、回答忠实度、引用准确性、可观测链路、成本与延迟，以及真实失败案例与优化方向。

---

## 1. 实验配置（Experiment Setup）

| 配置项 | 当前值（V1 基线） |
|---|---|
| 评测日期 | 2027-02-06 |
| 代码版本（Git Commit） | `<填写 commit hash>` |
| 核心 LLM 模型 | `<例如 gpt-4o-mini / deepseek-chat>` |
| 裁判模型（LLM-as-a-Judge） | `<例如 gpt-4o (temperature=0)>` |
| Embedding / 向量检索方案 | `<例如 text-embedding-3-small + pgvector / Chroma, Top-K=5>` |
| 本地论文知识库规模 | `<例如 15 篇 PDF，共 420 个 Chunks>` |
| 测试集规模与版本 | `30 个研究任务（eval_dataset_30.json v1.0）` |
| 可观测平台 | `Langfuse（全链路 Trace / Span / Generation）` |

---

## 2. 核心指标总览（Executive Summary）

| 评估维度 | 指标名称 | V1 基线结果 | 目标阈值 | 是否达标 |
|---|---|---:|---:|:---:|
| **端到端任务** | 总体通过率（Pass@1） | `__/30 (__%)` | ≥ 80% | |
| **RAG 检索** | Recall@5 | `__` | ≥ 0.85 | |
| **RAG 检索** | MRR@5 | `__` | ≥ 0.75 | |
| **RAG 检索** | Precision@5 | `__` | ≥ 0.40 | |
| **回答质量** | Answer Relevance 均分（1–5） | `__ / 5` | ≥ 4.2 | |
| **回答质量** | Faithfulness 均分（1–5） | `__ / 5` | ≥ 4.3 | |
| **回答质量** | Correctness 均分（1–5） | `__ / 5` | ≥ 4.0 | |
| **引用核查** | Citation Precision（合法引用率） | `__%` | ≥ 95% | |
| **成本与性能** | 单任务平均 Token 消耗 | `__` | — | — |
| **成本与性能** | 单任务平均预估成本（USD / CNY） | `$__ / ¥__` | ≤ $0.02 | |
| **成本与性能** | 平均延迟 / P50 / P95（秒） | `__s / __s / __s` | P95 ≤ 30s | |

---

## 3. 分任务类别表现拆解

| 任务类别 | 任务数 | 通过数 | 通过率 | 平均耗时（s） | 平均成本（USD） | 主要短板观察 |
|---|---:|---:|---:|---:|---:|---|
| `single_paper_fact`（单篇事实） | 6 | | % | | $ | |
| `cross_paper_compare`（跨论文对比） | 8 | | % | | $ | |
| `tool_search_hybrid`（本地+外部混合） | 6 | | % | | $ | |
| `deep_synthesis`（深度研究报告） | 5 | | % | | $ | |
| `boundary_unanswerable`（边界拒答） | 5 | | % | | $ | |
| **总计 / 平均** | **30** | | **%** | | **$** | |

---

## 4. 失败类型归因统计（Error Taxonomy）

共失败 `__` 个任务，按根因分类如下：

| 失败类型 | 次数 | 占总失败比例 | 典型表现 |
|---|---:|---:|---|
| `retrieval_miss`（检索漏召回） | | % | 关键对比论文未进入 Top-5 |
| `hallucination`（事实幻觉） | | % | 回答包含检索上下文未提及的指标/结论 |
| `invalid_or_missing_citation`（引用伪造或缺失） | | % | 引用了未检索 ID 或关键结论无来源 |
| `tool_error_or_timeout`（工具超时/调用异常） | | % | 外部搜索超时或工具参数错误 |
| `incomplete_synthesis`（归纳不完整） | | % | 复杂研究问题遗漏指定对比维度 |
| `failed_abstention`（边界题未诚实拒答） | | % | 知识库无相关信息时强行猜测作答 |

---

## 5. 典型失败案例深度解剖（Case Study）

### 案例 1：`T___`（失败类型：`retrieval_miss`）
- **用户问题**：
- **Langfuse Trace 定位**：在 `tool:rag_search` Span 中观察到 Top-5 被单篇论文的 4 个 Chunk 占满，导致目标论文未召回。
- **Agent 实际表现**：
- **改进措施**：对检索结果按 `doc_id` 限制每篇最多取 2 个 Chunk（MMR 多样性去重），并引入 Cross-Encoder Reranker。

### 案例 2：`T___`（失败类型：`hallucination` / `invalid_citation`）
- **用户问题**：
- **Langfuse Trace 定位**：`synthesizer_llm` 收到的上下文无此数值，但模型凭预训练先验补全了数据。
- **改进措施**：在 Synthesizer Prompt 中增加严格约束（仅允许引用传入 Context ID，缺失数据必须明示），并在输出前增加确定性引用核查重试。

### 案例 3：`T___`（失败类型：`tool_error_or_timeout` 或 `failed_abstention`）
- **用户问题**：
- **Langfuse Trace 定位**：
- **改进措施**：

---

## 6. 可观测性与成本/延迟瓶颈分析

- **Langfuse 全链路 Trace 展示**：`<!-- 可在此插入你的 Langfuse Trace 截图路径，如 ./assets/langfuse_trace.png -->`
- **最耗时步骤 Top 2**：
  1. `<例如 synthesizer_llm：占总耗时 48%>`
  2. `<例如 tool:web_search：占总耗时 29%>`
- **最耗费 Token 节点**：`<例如多轮循环后的 synthesizer_llm 输入上下文占总输入 Token 的 65%>`

---

## 7. 下一版优化路线（V1 → V2 计划）

1. **[高优先级 · 提检索]**：启用 Hybrid Search（BM25 + Dense Vector）与 Rerank，目标将 Recall@5 提升至 ≥ 0.90。
2. **[高优先级 · 降幻觉]**：加入引用存在性自动校验节点（Citation Guard），发现非法引用自动触发一次轻量修正。
3. **[中优先级 · 降延迟/成本]**：将 `rag_search` 与 `web_search` 改为 `asyncio.gather` 并行执行；Planner 节点降级为轻量模型，预计 P95 延迟降低 25%+、单任务成本降低 30%+。
