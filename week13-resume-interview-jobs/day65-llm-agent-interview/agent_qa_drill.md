# Day 65（第 13 周）动手练习：LLM 与 Agent 面试核心对比与问答演练

> **练习要求与目标**：
> 1. 先不翻看笔记，用自己的语言补全**第一部分对比表**、**第二部分端到端架构图**和**第三部分 10 道高频题的口述提纲**；
> 2. 每道题控制在 3–5 个核心要点，口述时长控制在 **1.5–2 分钟**内，遵循 **“核心结论 → 技术原理 → Research Agent 落地实践 → 监控指标/兜底方案”** 的结构；
> 3. 完成后结合自己的 Capstone 代码核对每项架构决策是否能自圆其说。

---

## LLM & Agent 面试核心指标与工程防线速查表（答题维度提示）

### 1. RAG & Agent 常用评估指标体系

| 评估阶段 | 核心指标 | 关注问题（面试可用来量化项目效果） |
|---|---|---|
| **检索层（Retrieval）** | `Recall@K`、`Precision@K`、`MRR`、`NDCG` | 相关证据有没有被召回？最关键的文档排得够不够靠前？ |
| **生成与可信度（Generation）** | `Faithfulness`（忠实度）、`Answer Relevance`、`Citation Coverage`、`Hallucination Rate` | 答案是否严格基于检索证据？有无捏造引用 `[S9]` 或数值张冠李戴？ |
| **Agent 轨迹（Trajectory）** | `Tool Call Accuracy`、`Step Efficiency`、`Task Completion Rate` | 工具选对了吗？入参合法吗？有没有无效绕路或死循环？ |
| **线上 SLA 与成本（Production）** | `TTFT`（首字延迟）、`E2E Latency (P50/P95)`、`Token Cost / Task`、`Fallback Rate` | 用户等多久看到第一个字？单次研究花多少钱？外部工具降级比例多高？ |

### 2. 生产级 Agent 稳定性与质量关键词清单

- **输出约束**：Structured Output / JSON Schema / Pydantic 校验 + 修复重试（Validation Retry）
- **调度容错**：单工具超时（`asyncio.wait_for`）+ 指数退避重试 + 备选工具降级 + 最大步数/连续失败熔断
- **状态持久**：LangGraph Checkpointer / 数据库 `task_steps` 幂等 Upsert + 断点恢复（Resume）
- **质量闸门**：后置引用校验器（Verifier）+ Langfuse 全链路 Trace（Prompt / Tool / Token / Cost）

---

## 第一部分：核心概念横向对比（TODO）

请补全下表，明确 5 项核心技术的定位、典型痛点与适用边界：

| 技术 / 概念 | 一句话定义 | 解决什么问题 | 局限性 / 注意事项 | 在 Research Agent 中的应用 |
|---|---|---|---|---|
| Prompt Engineering | TODO | TODO | TODO | TODO |
| Function Calling | TODO | TODO | TODO | TODO |
| RAG | TODO | TODO | TODO | TODO |
| LangGraph | TODO | TODO | TODO | TODO |
| MCP | TODO | TODO | TODO | TODO |

---

## 第二部分：画出一个基础 Agent 的完整架构（TODO）

请在下方用 ASCII / Mermaid 画出（或按分层列出）一个生产可用的 Research Agent 架构，至少覆盖：
- **入口层**：FastAPI（异步任务受理、SSE/轮询查询、Pydantic 契约）
- **编排层**：LangGraph State + Nodes + Conditional Edges + Checkpointer
- **模型层**：LLM + Structured Output + 模型路由/降级
- **能力层**：Tools / Local RAG（Hybrid + Rerank） / MCP Server（ArXiv 等）
- **存储层**：PostgreSQL（任务/步骤/报告）+ Redis（缓存/限流/队列）+ Vector DB
- **可观测层**：结构化日志 + Langfuse Trace + 后置引用核验器

```text
TODO: 在此写出你的端到端 Agent 架构图与数据流向（标明同步/异步流向与异常降级路径）
```

---

## 第三部分：10 道 LLM & Agent 面试高频问答演练（TODO）

### 1. 请通俗解释 Token、Embedding 和 Context Window，以及它们如何影响系统成本和效果？
- *考察焦点 / 追问提示*：中英文分词倍率差异与计费（Input vs Output Token 单价不同）；Embedding 语义向量维度与余弦相似度；长上下文带来的 Lost-in-the-Middle 效应、KV Cache 与延迟/成本上升。
- **TODO**：

### 2. Function Calling 底层是如何工作的？如果模型生成的参数 JSON 格式非法或缺少必填字段，后端怎么兜底？
- *考察焦点 / 追问提示*：模型本身**不直接执行工具**，而是按 Tool Schema 输出结构化调用意图（`tool_name` + `arguments`），由宿主后端校验并执行后以 `tool` 消息回灌；兜底策略：Structured Output / Pydantic 校验 → 将报错摘要回传模型做有限次自修复重试 → 兜底默认工具或降级失败状态。
- **TODO**：

### 3. 既然大模型上下文窗口越来越长，为什么还要做 RAG？
- *考察焦点 / 追问提示*：从**成本（Token 费用）**、**延迟（TTFT）**、**注意力稀释（Lost-in-the-Middle）**、**知识规模与实时更新（百万文档/私有数据权限隔离）**以及**精准引用溯源（定位到具体 Chunk/页码）**五个维度对比。
- **TODO**：

### 4. RAG 系统检索召回率低、或者答非所问，你会从哪些环节逐一排查和优化？
- *考察焦点 / 追问提示*：按链路分层排查——① 数据清洗与 Chunk 切分（大小/重叠/语义边界/表格公式）；② Query 改写/扩展/多路分解；③ 检索策略（BM25 + 向量混合检索 Hybrid Search + RRF 融合 + 元数据过滤）；④ 精排（Cross-Encoder Reranker + 分数阈值裁剪）；⑤ Prompt 注入与上下文去重。
- **TODO**：

### 5. 如何保证 RAG/Agent 生成的研究报告不瞎编（降低幻觉），并让结论可追溯？
- *考察焦点 / 追问提示*：生成前（高质量检索 + 拒答提示“证据不足直接声明”）、生成中（强制行内 `[S1]` 编号约束）、生成后（确定性后置引用核验器检查幻觉 ID、无依据断言与数值张冠李戴 + 必要时触发 Rewrite / 降级标注 `is_trustworthy=False`）。
- **TODO**：

### 6. 你怎么评估一个 RAG 或 Agent 系统的好坏？离线评估指标和线上监控指标分别看什么？
- *考察焦点 / 追问提示*：离线构建黄金评测集（Golden Dataset）+ 检索指标（Recall@K / MRR）+ LLM-as-a-Judge / RAGAS（Faithfulness / Context Relevance）+ 回归测试；线上依托 Langfuse 追踪延迟、Token 成本、工具报错率、降级率与用户反馈。
- **TODO**：

### 7. LangGraph 中的 State、Node、Conditional Edge、Checkpointer 分别起什么作用？断点恢复是如何实现的？
- *考察焦点 / 追问提示*：有向图状态机建模（Reducer 更新 State）、节点职责隔离、条件边决定循环/反思/结束；Checkpointer 按 `thread_id` 每步落盘状态快照（PostgreSQL），中断后结合幂等步骤记录跳过已完成步骤续跑。
- **TODO**：

### 8. Function Calling、RAG、MCP 三者有什么区别和联系？什么时候值得引入 MCP？
- *考察焦点 / 追问提示*：Function Calling 是“模型表达调用意图的协议机制”，RAG 是“知识检索增强范式”，MCP 是“AI 应用与外部工具/数据源之间的标准化解耦协议（USB-C 类比）”；多 Agent 复用同一外部能力、跨生态工具集成或需要独立进程权限隔离时值得引入 MCP，单项目简单内部函数则不必过度设计。
- **TODO**：

### 9. 如果一个 Agent 在线上执行时陷入工具调用死循环，或者某外部 API 突然超时，你的系统如何防止雪崩和 Token 失控？
- *考察焦点 / 追问提示*：四层防线——① 单次调用硬超时 + 仅对瞬时错误做有上限的指数退避重试；② 备选工具降级（如 ArXiv 429 切 Web Search）；③ Workflow 级熔断（`max_iterations` 最大步数 + `max_consecutive_failures` 连续失败熔断 + Token/Budget 上限）；④ 重复工具+同参数循环检测。
- **TODO**：

### 10. 如何降低一个多步骤 Agent 系统的端到端延迟（Latency）和调用成本（Cost）？
- *考察焦点 / 追问提示*：模型分层路由（小模型做意图/分类/改写，强模型做核心规划与综合）、独立子任务并发执行（`asyncio.gather` + `Semaphore`）、Prompt Caching 与语义/工具结果缓存（Redis）、SSE 流式输出优化体感 TTFT、精简 Context 与裁剪冗余工具定义。
- **TODO**：

---

## 演练自检
- [ ] 能不看资料完整对比 Function Calling、RAG、MCP 的区别与协作方式
- [ ] 能流畅讲清一个基础 Agent 的完整架构和异常处理机制
- [ ] 能结合具体指标（如 Recall@K、Faithfulness、TTFT、Token 成本）回答评估问题
- [ ] 每道题都能自然关联到自己 Research Agent Capstone 的设计细节
