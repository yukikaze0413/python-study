# Research Agent V1 架构设计文档（模板）

> **使用说明**：请根据你实际完成的 `research_agent_v1.py`（以及可选的 HITL 审核模块）核对并完善本文档中的 Mermaid 架构图、State 字段表与节点契约表。完成后可直接复制到你的 GitHub 仓库 `README.md` 作为项目核心文档！

---

## 一、系统总体架构图（Mermaid Starter）

> TODO：对照运行 `app.get_graph().draw_mermaid()` 的结果，调整下方节点名称与边标签，确保**图文与代码 100% 一致**。

```mermaid
flowchart TD
    User(["用户输入研究主题"]) --> Start(("START"))
    Start --> Planner["Planner 节点\n(Structured Output 拆解 3~5 步计划)"]

    %% 可选：如果你在 V1 中已集成 Day 61 的人工审核，保留此节点；否则可标注为可选开关
    Planner --> HumanReview{"Human-in-the-loop\n人工审核计划 (可选)"}
    HumanReview -->|"reject (拒绝)"| Cancel["Cancel 节点\n安全终止并记录原因"]
    Cancel --> EndNode(("END"))

    HumanReview -->|"approve / edit / 跳过"| Dispatcher["Dispatcher 调度节点\n检查 current_step_index"]

    Dispatcher -->|"tool_type == web_search"| WebSearch["Web Search 节点\n调用外部搜索工具"]
    Dispatcher -->|"tool_type == paper_rag"| PaperRAG["Paper RAG 节点\n检索本地论文知识库"]
    Dispatcher -->|"全部步骤完成 / 达步数上限"| Synthesizer["Synthesizer 节点\n证据去重 + 生成带引用报告"]

    WebSearch -->|"追加 EvidenceItem & index + 1"| Dispatcher
    PaperRAG -->|"追加 EvidenceItem & index + 1"| Dispatcher

    Synthesizer --> CitationCheck["引用一致性校验\nvalidate_citations()"]
    CitationCheck --> EndNode

    %% 持久化与外部能力标注
    Checkpointer[("Checkpointer\nV1: MemorySaver\nV2: PostgresSaver")] -. "保存/恢复状态快照 (thread_id)" .-> HumanReview
    PaperDB[("本地论文知识库\nEmbeddings / Chunks")] -. "Top-K 切片 + 元数据" .-> PaperRAG
    SearchAPI[("外部搜索 API\nWeb Corpus / Tavily")] -. "网页摘要 + URL" .-> WebSearch
```

---

## 二、核心 State Schema 说明

> TODO：核对并补充你代码中 `ResearchAgentState` 的每个字段。

| 字段名 | 类型 | 更新语义（覆盖 / Reducer） | 负责写入的节点 | 作用说明 |
|---|---|---|---|---|
| `topic` | `str` | 覆盖（初始输入） | 外部输入 | 用户原始研究主题 |
| `plan` | `list[dict]` | 覆盖 | `planner` / `human_review` | 序列化后的研究步骤列表 |
| `current_step_index` | `int` | 覆盖 | `planner` / `web_search` / `paper_rag` | 当前执行到的步骤游标（从 0 开始） |
| `evidences` | `Annotated[list[EvidenceItem], operator.add]` | Reducer 累加 | `web_search` / `paper_rag` | 统一格式证据池（含 `source_id` 与来源定位） |
| `step_notes` | `Annotated[list[str], operator.add]` | Reducer 累加 | 各执行节点 | 执行轨迹日志，便于观测与排错 |
| `final_report` | `str` | 覆盖 | `synthesizer` / `cancel` | 最终 Markdown 研究报告 |
| `citation_check_passed` | `bool` | 覆盖 | `synthesizer` | 行内引用与证据池一致性校验结果 |

---

## 三、节点输入输出契约表

> TODO：填写每个节点实际读取的 State 字段、写入的局部更新字段以及失败兜底策略。

| 节点名称 | 读取字段 | 返回更新字段 | 失败/边界处理策略 |
|---|---|---|---|
| `planner` | `topic` | `plan`, `current_step_index`, `step_notes` | （TODO：例如结构化输出失败时的兜底计划） |
| `human_review`（可选） | `topic`, `plan` | `approval_status`, `plan`, `reviewer_note` | （TODO：拒绝时走 cancel，禁止包在宽泛 try/except 中） |
| `web_search` | `plan`, `current_step_index` | `evidences`, `step_notes`, `current_step_index` | （TODO：检索为空或超时时返回空证据并推进索引） |
| `paper_rag` | `plan`, `current_step_index` | `evidences`, `step_notes`, `current_step_index` | （TODO：无命中切片时记录日志不崩溃） |
| `synthesizer` | `topic`, `evidences`, `step_notes` | `final_report`, `citation_check_passed` | （TODO：证据池为空时明确声明资料不足，禁止捏造引用） |

---

## 四、演进路线（V1 → V2 最终项目）

- **V1（第 9 周已完成）**：LangGraph 多步骤状态机 + Planner/Executor + Web Search & Paper RAG + 引用校验 + 内存级 HITL。
- **V2（第 10–12 周规划）**：
  - 接入 FastAPI 异步任务 API（创建任务、查询状态、提交人工审批恢复）；
  - Checkpointer 从 `MemorySaver` 升级为 PostgreSQL 持久化 + Redis 缓存；
  - 接入 MCP 外部工具协议与真实论文向量检索库；
  - 接入 Langfuse Trace 成本/延迟监控与 30+ 评测集自动评估；
  - Docker Compose 编排并部署至 Linux VPS。

---

## 五、面试 3 连问自备答稿（TODO：用自己的话写一遍）

1. **为什么不用单次 Prompt 或简单 Chain，而选择 LangGraph？**
   - 我的回答：
2. **你如何保证 Research Agent 生成的报告“有来源依据”而不胡编引用？**
   - 我的回答：
3. **Human-in-the-loop 中断后恢复，底层是怎么找到上次执行状态的？为什么不能把 Planner 和 `interrupt()` 放在同一个节点？**
   - 我的回答：
