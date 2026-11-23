# 第 9 周：LangGraph 与 Agent 工作流

- **阶段**：第四阶段：Agent 框架与工程化
- **日期**：2027.01.18 — 2027.01.24
- **本周目标**：掌握 LangGraph 的核心概念（Graph、Node、Edge、State、Conditional Edge、Checkpointer 与 Interrupt），能够独立构建 ReAct 与 Plan-and-Execute 工作流，并完成 **Research Agent V1**（支持任务规划、搜索、本地论文 RAG 检索、人工审核与带来源引用的研究报告生成）。
- **求职联动提示**（对照主计划第四部分）：第 9–10 周开始尝试投递要求较基础的 AI Agent / LLM 应用开发实习岗位，本周产出的 Research Agent V1 与架构图将直接成为后续简历项目的核心骨架。

---

## 环境与依赖准备

建议使用已有的 Python 3.10+ 虚拟环境，安装 LangGraph 及相关依赖：

```bash
pip install -U langgraph langchain-core langchain-openai pydantic python-dotenv
```

配置 `.env`（兼容 OpenAI 或 DeepSeek / 通义千问等 OpenAI 兼容接口）：

```env
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

> 提示：不要把 `.env` 提交到 Git！练习脚手架也支持在未接通在线模型时先用本地 Stub / Mock 验证图结构与状态流转。

---

## 推荐资料

- **主计划推荐**：
  - [LangGraph 官方文档概览](https://docs.langchain.com/oss/python/langgraph/overview)
- **核心专题官方参考**：
  - [LangGraph Graph API（State / Node / Edge）](https://docs.langchain.com/oss/python/langgraph/graph-api)
  - [LangGraph Workflows & Agents 设计模式](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
  - [LangGraph Persistence 与 Checkpointer](https://docs.langchain.com/oss/python/langgraph/persistence)
  - [LangGraph Interrupts（Human-in-the-loop）](https://docs.langchain.com/oss/python/langgraph/interrupts)
  - [LangChain Chat Models 与 Tool Calling](https://docs.langchain.com/oss/python/langchain/tools)

---

## 本周 7 天学习目录

| 天数 | 日期 | 主题 | 学习指南 | 动手练习脚手架 | 每日笔记 |
|---|---|---|---|---|---|
| Day 57 | 01/18 (一) | LangGraph 基础（Graph / Node / Edge / State） | [study_guide.md](day57-langgraph-basics/study_guide.md) | [exercise.py](day57-langgraph-basics/exercise.py) | [notes.md](day57-langgraph-basics/notes.md) |
| Day 58 | 01/19 (二) | 条件边与状态管理（Conditional Edge / Reducer） | [study_guide.md](day58-conditional-edges-state/study_guide.md) | [conditional_graph.py](day58-conditional-edges-state/conditional_graph.py) | [notes.md](day58-conditional-edges-state/notes.md) |
| Day 59 | 01/20 (三) | ReAct Agent（工具调用循环） | [study_guide.md](day59-react-agent/study_guide.md) | [react_agent.py](day59-react-agent/react_agent.py) | [notes.md](day59-react-agent/notes.md) |
| Day 60 | 01/21 (四) | Planner 与 Executor（任务分解与逐步执行） | [study_guide.md](day60-planner-executor/study_guide.md) | [planner_executor.py](day60-planner-executor/planner_executor.py) | [notes.md](day60-planner-executor/notes.md) |
| Day 61 | 01/22 (五) | Human-in-the-loop（Interrupt / Resume） | [study_guide.md](day61-human-in-the-loop/study_guide.md) | [hitl_agent.py](day61-human-in-the-loop/hitl_agent.py) | [notes.md](day61-human-in-the-loop/notes.md) |
| Day 62 | 01/23 (六) | Research Agent V1（完整研究工作流） | [study_guide.md](day62-research-agent-v1/study_guide.md) | [research_agent_v1.py](day62-research-agent-v1/research_agent_v1.py) | [notes.md](day62-research-agent-v1/notes.md) |
| Day 63 | 01/24 (日) | 第九周验收与架构图绘制 | [study_guide.md](day63-week9-review/study_guide.md) | [acceptance_checklist.md](day63-week9-review/acceptance_checklist.md) / [architecture_template.md](day63-week9-review/architecture_template.md) | [notes.md](day63-week9-review/notes.md) |

---

## 本周验收标准

对照主计划要求，周日验收时逐项打勾（详细复盘请填写 [week_review.md](week_review.md)）：

- [ ] 使用 LangGraph 构建核心 Agent 工作流（显式定义 `State`、`Node`、`Edge` 与 `Conditional Edge`）。
- [ ] 包含 **Planner**（任务拆解）和 **Executor**（按步骤执行与结果收集）模块。
- [ ] 能调用**搜索工具**和**本地论文 RAG** 检索资料。
- [ ] 能完成**多步骤任务**（支持循环推进与结束条件判断，可选加入 Human-in-the-loop 人工确认）。
- [ ] 能输出**有来源依据（带引用标注与参考来源列表）**的研究总结。
- [ ] 使用 5 个不同研究问题完成端到端测试，修复流程 Bug，并绘制完整的 Agent 架构图。
