# Day 43｜1 月 22 日：Research Agent V1 组装与架构验收

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 62｜1 月 23 日：Research Agent V1

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 能够独立设计端到端 **Research Agent V1** 的 StateGraph 架构与清晰的数据契约。
> - 将本周所学的 **Planner、Executor、Search 工具、本地论文 RAG、条件循环与（可选）HITL 人工确认** 整合为完整主工作流。
> - 实现**带来源依据（Citation-grounded）**的研究报告生成，确保论点可追溯到具体搜索结果或论文片段。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 设计 Research Agent V1 整体架构、State Schema 与节点边界（参考主计划最终项目需求） | 确定节点职责、来源引用格式 `[WEB-xx]` / `[PAPER-xx]` |
| **10:15–12:15** | 串接：用户输入主题 → Planner 拆解 → Executor 分发（Search + Paper RAG）→ Synthesizer 生成带引用总结 | 明确每条证据的统一数据结构 `EvidenceItem` |
| **14:00–14:45** | 完成 [research_agent_v1.py](research_agent_v1.py) 主工作流代码 | 跑通端到端研究任务并支持开关式人工审核 |
| **14:45–15:15** | 用“基于预训练语言模型的 EEG Semantic Decoding 研究进展”等主题完整测试，记录 [notes.md](notes.md) | 核对引用编号与参考来源列表一一对应 |

---

## 核心知识精讲

### 1. Research Agent V1 架构蓝图

对照主计划“三、Research Agent 最终项目要求”，V1 版本聚焦于**把核心 Agent 工作流彻底跑通、跑稳**（第 10 周再给它套上 FastAPI、PostgreSQL、Redis 和 MCP）：

```
START
  │
  ▼
planner ──(生成结构化研究计划 steps)──▶ [可选: human_review]
                                                │
                                        (批准/跳过审核)
                                                ▼
                                        step_dispatcher (Executor)
                                           ╱         ╲
                                  (search步骤)     (rag步骤)
                                        ╱               ╲
                                  web_search         paper_rag
                                        ╲               ╱
                                         ▼             ▼
                                         advance_step (索引+1)
                                           ╱         ╲
                                  (还有剩余步骤)     (全部完成)
                                        ╱               ╲
                              回到 step_dispatcher    synthesizer ──▶ END
```

> **设计亮点**：你既可以把 `web_search` 与 `paper_rag` 做成独立图节点（通过条件边路由，图结构最直观），也可以在 `executor_node` 内部根据 `step["tool_hint"]` 分发工具。今天脚手架采用**清晰的多节点条件分发架构**，这样 `draw_mermaid()` 生成的架构图一眼就能看出 Search、RAG、Executor 循环和 Synthesizer 的分工！

### 2. 统一的证据模型（让引用不乱套的核心秘诀）

很多初学者做出来的 Research Agent 最大问题是**引用乱编（Citation Hallucination）**：正文里写了 `[3]`，参考文献里根本没有 `[3]`，或者张冠李戴。

工程上最有效的解法是定义**统一的证据结构 `EvidenceItem`**，给每条检索结果分配确定性的 `source_id`：

```python
from typing import Literal, TypedDict


class EvidenceItem(TypedDict):
    source_id: str                       # 例如 "WEB-01" 或 "PAPER-02"
    source_type: Literal["web", "paper"] # 区分外部搜索 vs 本地论文 RAG
    title: str                           # 网页标题或论文标题
    locator: str                         # URL 或 论文文件名/章节/chunk_id
    snippet: str                         # 精炼摘录内容
    step_id: int                         # 由哪一步计划触发收集
```

有了 `EvidenceItem` 后：
1. `search_node` 和 `rag_node` 产出的数据格式完全统一，直接用 `Annotated[list[EvidenceItem], operator.add]` 追加进 `State["evidences"]`；
2. `synthesizer_node` 把去重后的 `evidences` 编号列表作为上下文发给 LLM，并要求：**“只能引用上下文中存在的 `[source_id]`，文末自动列出全部被引用来源”**；
3. 还可以写一个 10 行的**引用校验函数**，用正则检查最终报告中出现的所有 `[WEB-\d+]` / `[PAPER-\d+]` 是否真的存在于 `evidences` 中！

### 3. 本地论文 RAG 与外部搜索的分工

- **外部搜索（Search Tool）**：覆盖最新进展、综述博客、开源仓库、行业动态（时效性强，广度大）。
- **本地论文知识库（Paper RAG）**：覆盖你本地切块索引的经典/专业 PDF 论文（深度高、细节准确、包含实验指标与数据集数字，例如 ZuCo、EEG-To-Text、DeWave 等）。
- 两者结合后，Synthesizer 能够同时给出“宏观趋势（Web）+ 论文方法与数据细节（Paper RAG）”的立体调研报告。

> 提示：今天脚手架内置了一套带真实研究背景的 **EEG Semantic Decoding + Agent/RAG 本地论文切片语料** 和轻量词袋/TF 相似度检索器，保证你无需额外启动向量库也能先跑通端到端流程；如果你在第 7–8 周已经搭建了 Chroma / FAISS / pgvector 本地论文 RAG，**强烈鼓励把 `paper_rag_retrieve()` 替换成你自己的向量检索函数！**

---

## 动手练习说明

打开并完成 [research_agent_v1.py](research_agent_v1.py)，组装完整的 **Research Agent V1** 主工作流：

1. **检查并理解共享状态 `ResearchAgentState`**：
   - `topic: str`：用户研究主题
   - `require_approval: bool`：是否开启人工计划审核（默认 `False` 方便一键批测，设为 `True` 可触发 Day 61 的 `interrupt()`）
   - `plan: list[dict[str, Any]]`：Planner 生成的结构化步骤（含 `step_id`, `title`, `query`, `tool_type`）
   - `current_step_index: int`
   - `evidences: Annotated[list[EvidenceItem], operator.add]`：跨步骤累加的证据池
   - `step_notes: Annotated[list[str], operator.add]`：每步执行简要日志
   - `final_report: str`：带 `[WEB-xx]` / `[PAPER-xx]` 行内引用与参考文献列表的 Markdown 报告
2. **完成核心组件与节点**：
   - `web_search_retrieve(query, step_id)` 与 `paper_rag_retrieve(query, step_id)`：
     - 基于脚手架内置语料（或你自己的真实搜索/向量库）计算相关性得分，返回 Top-K `EvidenceItem`（带确定性 `source_id`、`title`、`locator`、`snippet`）。
   - `planner_node(state)`：
     - 将研究主题拆解为 3–4 步，确保**既包含 `web_search` 步骤也包含 `paper_rag` 步骤**，并把 `current_step_index` 置为 0。
   - `route_step_tool(state)`：
     - 检查是否还有未执行步骤；若全部完成跳转 `"synthesizer"`；否则根据当前步骤的 `tool_type` 路由到 `"web_search"` 或 `"paper_rag"`。
   - `web_search_node(state)` & `paper_rag_node(state)`：
     - 执行对应检索，将结果追加到 `evidences`，记录 `step_notes`，并将 `current_step_index` 加 1。
   - `synthesizer_node(state)`：
     - 对 `evidences` 按 `source_id` 去重；
     - 若配置了 `OPENAI_API_KEY`，调用 LLM 基于 `evidences` 撰写结构化调研报告（强约束行内引用 `[source_id]`）；未配置时使用结构化报告生成器拼接带行内引用和“参考来源”章节的 Markdown 报告；
     - 调用 `validate_citations(report, evidences)` 验证报告中的引用编号全部真实存在！
3. **测试主计划标杆题目**：
   - 运行题目：`帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展。`
   - 核查：Planner 生成了多步计划、同时调用了 Search 和 Paper RAG、收集到了多条带 `source_id` 的证据、最终报告包含行内引用与参考来源清单且通过引用一致性校验。

---

## 常见坑与排错指南

1. **同一份论文片段在不同步骤被反复检索，导致参考来源出现重复条目**
   - **现象**：参考文献列表里 `[PAPER-01]` 出现 3 次。
   - **排错**：在 `synthesizer_node` 中按 `source_id`（或 `locator`）去重，只把去重后的证据池送给模型。

2. **检索结果为空时，模型开始自由发挥编造论文和引用**
   - **现象**：输入一个本地语料里没有的冷门主题，报告里却凭空冒出 `[PAPER-99]`。
   - **排错**：在 Synthesizer Prompt 中明确要求“如果某子问题没有检索到证据，必须如实写明‘未检索到足够资料’，严禁编造来源”；并用 `validate_citations()` 做后置程序校验。

3. **步骤路由条件写反，跳过最后一步或陷入死循环**
   - **现象**：3 步计划只执行了 2 步，或者第 3 步完事后索引越界报错。
   - **排错**：画清楚索引边界——3 步计划的合法索引是 `0, 1, 2`；判断条件为 `if current_step_index >= len(plan): return "synthesizer"`，在每个工具节点结束时递增 `current_step_index + 1`。

4. **把长文本直接打印到控制台或塞进 LLM 上下文导致超长**
   - **现象**：接入真实网页/PDF 后单次请求超过模型上下文窗口或响应极慢。
   - **排错**：在工具层就做好 `snippet` 长度截断（例如单条最多 400–600 字符）并限制 Top-K（如 `top_k=3`）。

---

## 自测问答（不看资料能讲出来才算过）

1. 在 Research Agent V1 中，为什么要给 Search 和 Paper RAG 设计统一的 `EvidenceItem` 数据结构？
2. 如何在工程上尽可能减少综述报告里的“虚假引用（Citation Hallucination）”？请说出至少 2 条措施（Prompt 层 + 代码层）。
3. 如果某一步 `paper_rag` 检索返回 0 条结果，理想情况下工作流应该如何优雅降级（例如自动回退到 `web_search` 或在报告中声明证据不足）？
4. 目前的 V1 是同步单步串行执行的，如果未来想让互不依赖的“搜索步骤”和“论文 RAG 步骤”并行执行以降低延迟，LangGraph 中可以用什么机制实现？

---

## 延伸阅读

- [LangGraph Workflows & Agents 最佳实践](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Map-Reduce / Send 并行分支（进阶预览）](https://docs.langchain.com/oss/python/langgraph/graph-api#send)

---

## 模块 2：Day 63｜1 月 24 日：第九周验收

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 对 Research Agent V1 的 `State` 定义与 `Graph` 拓扑进行工程级代码审查（Code Review）。
> - 使用 **5 个不同领域/难度的研究问题**进行系统性端到端测试，暴露并修复边界情况与流程 Bug。
> - 完成一份可直接放入项目 `README.md` 与面试展示的 **Agent 架构图与数据流说明**，并完成第 9 周复盘。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 检查 `State` 和 `Graph`：逐项排查字段语义、Reducer、边界条件与序列化兼容性 | 完成 [acceptance_checklist.md](acceptance_checklist.md) 第一部分审查 |
| **10:15–12:15** | 用 **5 个不同研究问题**测试 Research Agent V1（含 EEG Semantic Decoding、RAG 评估、跨领域、冷门/空检索与复杂多步问题） | 完整填写 5 组实测记录表 |
| **14:00–14:45** | 修复测试中发现的流程问题（如空检索降级、引用缺失、计划步数异常、去重问题） | 复测全部 5 题通过并提交 Git |
| **14:45–15:15** | 补全 [architecture_template.md](architecture_template.md) 绘制 Agent 架构图，并填写 [../week_review.md](../week_review.md) 与 [notes.md](notes.md) | 产出可展示架构文档与完整周复盘 |

---

## 核心知识精讲

### 1. 如何做一次专业的 Agent Graph & State 审查？

验收不是“跑通一个 Happy Path 就结束”，而是像后端工程师上线前做 Checklist 那样，逐项排查以下 5 个维度：

1. **状态最小化与序列化检查**：
   - `State` 里有没有存不可序列化的对象（如数据库连接、LLM Client 实例、打开的文件句柄）？——这些应该通过闭包/依赖注入传给节点，绝不要塞进 `State`，否则下周换 `PostgresSaver` 会直接序列化失败！
   - 每个字段的更新语义（覆盖 vs Reducer）是否明确且一致？
2. **图拓扑与终止性保证**：
   - 所有条件边是否都覆盖了全部可能分支（包括异常/兜底）？
   - 所有环路（Cycle）是否都有**显式终止条件 + 最大步数硬上限 + `recursion_limit`** 三重保险？
3. **工具容错与空结果降级**：
   - 当 Web Search 超时、API 限流或 Paper RAG 返回 0 条文档时，Agent 是直接崩溃，还是记录降级信息并继续完成报告？
4. **可观测性（Observability）**：
   - 通过 `stream(mode="updates")` 或 `step_notes` 是否能清晰复盘每一步调用了什么工具、查到了几条证据、耗费了多少步？
5. **证据与引用真实性**：
   - 最终报告的每个引用编号都能在参考来源列表中找到原文位置吗？有没有捏造来源？

### 2. 如何设计覆盖面广的 5 个验收测试题？

不要拿 5 个一模一样的题敷衍测试！好的 5 题验收集应该覆盖 5 种典型场景：
1. **核心标杆题（主计划指定）**：`帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展。`（同时命中 Web + 本地论文库，验证端到端最佳效果）
2. **工程技术调研题**：`调研企业级 RAG 系统中混合检索与 RAGAS 评估指标的最佳实践。`（验证跨主题计划拆解与双源检索）
3. **框架对比题**：`对比 LangGraph 状态机与传统线性 Chain 在构建多步 Agent 时的优缺点。`（验证偏 Web 检索为主时的表现）
4. **冷门/证据不足边界题**：`调研 2030 年火星量子通信协议的标准草案。`（验证零命中或弱命中时**不编造虚假引用**，如实声明资料不足！）
5. **复杂多维度/模糊需求题**：`请帮我系统调研一下大模型的最新技术。`（验证范围过宽时 Planner 的收敛能力，或触发 HITL 人工审核修改计划）

### 3. 如何画一张面试官一眼看懂的 Agent 架构图？

一张优秀的工程架构图（Mermaid `flowchart TD`）应当层次分明：
- **输入层**：用户研究主题 + 可选人工审核指令；
- **编排层（LangGraph StateGraph）**：清晰标出普通边（实线 `-->`）与条件边（带条件标签 `-->|条件|`）、环路箭头与 Checkpointer 持久化位置；
- **能力/工具层**：LLM（Structured Output / Synthesis）、Web Search Tool、本地 Paper RAG 检索器；
- **输出层**：带行内引用标注与参考来源清单的 Markdown 研究报告 + 引用校验器。

---

## 动手练习说明

今天的动手任务分为两份结构化验收文档，请逐项完成并把修复后的代码同步到 [../day43-research-agent-v1-review/research_agent_v1.py](../day43-research-agent-v1-review/research_agent_v1.py)：

1. **完成 [acceptance_checklist.md](acceptance_checklist.md)**：
   - 勾选 State & Graph 代码审查清单；
   - 实跑 5 个研究问题并填写真实测试结果（计划步数、调用工具、证据数、引用校验是否通过、发现的问题）；
   - 记录修复的 Bug 与回归验证结果。
2. **完成 [architecture_template.md](architecture_template.md)**：
   - 补全并微调 Mermaid 流程图，使其与你实际实现的 `Research Agent V1` 代码完全一致（可对比 `app.get_graph().draw_mermaid()` 的输出）；
   - 填完 State Schema 表、节点输入输出契约表，以及 3 个高频面试追问的个人作答。
3. **完成周复盘 [../week_review.md](../week_review.md)**：
   - 汇总本周 GitHub 提交次数、练习完成数、遗留问题和第 10 周衔接待办。

---

## 常见坑与排错指南

1. **架构图画得和实际代码脱节**
   - **现象**：图里画了 `human_review` 和 `rerank`，代码里压根没写，面试一追问代码细节直接露馅。
   - **排错**：以代码为准！先运行 `app.get_graph().draw_mermaid()` 导出真实拓扑，再在其基础上美化分组与中文注释，注明哪些是“V1 已实现”、哪些是“V2（第 10 周）规划”。

2. **只测命中语料的题目，没测“查不到资料”的边界题**
   - **现象**：遇到知识库没有的问题时，模型硬编 3 篇不存在的论文和链接。
   - **排错**：务必运行第 4 个冷门边界题，验证 `evidences == []` 时 `synthesizer_node` 与 `validate_citations` 都能正确处理，输出“未检索到足够依据”而非崩溃或造假。

3. **修复一个 Bug 后没有回归测试前面通过的用例**
   - **现象**：为了修冷门题改了 Prompt 或校验逻辑，结果把标杆题 EEG Semantic Decoding 的引用格式搞坏了。
   - **排错**：把 5 个测试题写成一个小循环批量回归运行（下周你会把它正式升级成 `pytest` 自动化测试套件）。

---

## 自测问答（不看资料能讲出来才算过）

1. 如果面试官让你用 2 分钟介绍你做的 **Research Agent V1**，你会按什么顺序讲（痛点 → 架构图 → 状态流转 → 工具与 RAG 协作 → 防幻觉与容错机制）？
2. 本周验收标准中的 5 条要求，你分别通过哪个模块和哪段代码满足？
3. 当前 Research Agent V1 距离主计划的“最终项目验收”（API、PostgreSQL 持久化、Redis 缓存、MCP、30+ 测试任务、Langfuse 评估、Docker 部署）还差哪些模块？你计划在第 10–12 周如何分步补齐？

---

## 延伸阅读

- [Mermaid Flowchart 官方语法指南](https://mermaid.js.org/syntax/flowchart.html)
- [LangGraph Visualization（导出 Mermaid / PNG 架构图）](https://docs.langchain.com/oss/python/langgraph/graph-api#visualization)
