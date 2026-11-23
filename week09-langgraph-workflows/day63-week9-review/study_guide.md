# Day 63｜1 月 24 日：第九周验收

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

今天的动手任务分为两份结构化验收文档，请逐项完成并把修复后的代码同步到 [../day62-research-agent-v1/research_agent_v1.py](../day62-research-agent-v1/research_agent_v1.py)：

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
