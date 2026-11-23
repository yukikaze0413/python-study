# 第 10 周：Agent Memory 与 MCP

> **阶段**：第四阶段｜Agent 框架与工程化  
> **日期**：2027.01.25 — 2027.01.31（Day 64 — Day 70）  
> **本周目标**：让 Agent 具备基本的任务状态保存、上下文管理和外部工具接入能力。

---

## 本周学习地图

在上一周（Week 9），你已经使用 LangGraph 构建了包含 Planner、Executor、Search 与 RAG 工具的 **Research Agent V1**。但 V1 还是一个"失忆且脆弱"的原型：程序重启状态就丢、对话轮数一多上下文就超限、外部工具硬编码在 Agent 仓库里难以复用、某个步骤网络抖动整条任务就前功尽弃。

本周将从工程化视角补齐生产级 Agent 的四大关键拼图：
1. **Memory 管理**：区分短期工作记忆与长期语义/情景记忆，实现基于 Token 预算的消息裁剪与摘要。
2. **Checkpoint 持久化**：基于 LangGraph Checkpointer 与 `thread_id`，做到进程重启后无缝续跑与时间回溯。
3. **MCP 标准化工具接入**：理解 Model Context Protocol（Host / Client / Server、Tools / Resources / Prompts），手写 MCP Server 并通过 MCP Client 动态发现和接入工具。
4. **任务恢复与 Research Agent V2**：结合持久化任务状态机、指数退避重试与人工确认（HITL），将 V1 升级为可持久化、可恢复、可扩展的 **Research Agent V2**。

> 💡 **求职同步提醒**（来自主计划第四节）：第 9–10 周起可以开始投递要求较基础的 AI Agent / LLM 应用开发实习岗位，把本周升级完成的 Research Agent V2 架构思路同步整理进项目笔记中。

---

## 每日学习目录

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日复盘 |
|---|---|---|---|---|---|
| Day 64 | 2027.01.25 | Agent Memory 基础 | [study_guide.md](./day64-agent-memory-basics/study_guide.md) | [memory_manager.py](./day64-agent-memory-basics/memory_manager.py) | [notes.md](./day64-agent-memory-basics/notes.md) |
| Day 65 | 2027.01.26 | LangGraph Checkpoint | [study_guide.md](./day65-langgraph-checkpoint/study_guide.md) | [checkpoint_lab.py](./day65-langgraph-checkpoint/checkpoint_lab.py) | [notes.md](./day65-langgraph-checkpoint/notes.md) |
| Day 66 | 2027.01.27 | MCP 基础（Server） | [study_guide.md](./day66-mcp-server-basics/study_guide.md) | [mcp_server.py](./day66-mcp-server-basics/mcp_server.py) | [notes.md](./day66-mcp-server-basics/notes.md) |
| Day 67 | 2027.01.28 | MCP Client 与 Agent 集成 | [study_guide.md](./day67-mcp-client-integration/study_guide.md) | [mcp_client.py](./day67-mcp-client-integration/mcp_client.py) | [notes.md](./day67-mcp-client-integration/notes.md) |
| Day 68 | 2027.01.29 | Agent 任务恢复与异常 | [study_guide.md](./day68-task-recovery-retries/study_guide.md) | [task_recovery.py](./day68-task-recovery-retries/task_recovery.py) | [notes.md](./day68-task-recovery-retries/notes.md) |
| Day 69 | 2027.01.30 | Research Agent V2 集成 | [study_guide.md](./day69-research-agent-v2/study_guide.md) | [research_agent_v2.py](./day69-research-agent-v2/research_agent_v2.py) | [notes.md](./day69-research-agent-v2/notes.md) |
| Day 70 | 2027.01.31 | 第十周验收 | [study_guide.md](./day70-week10-review/study_guide.md) | [acceptance_checklist.md](./day70-week10-review/acceptance_checklist.md) / [test_agent_v2.py](./day70-week10-review/test_agent_v2.py) | [notes.md](./day70-week10-review/notes.md) |

- 周日复盘总结：[week_review.md](./week_review.md)

---

## 推荐学习资料

- **MCP 官方文档**：https://modelcontextprotocol.io/
- **MCP Python SDK（含 FastMCP）**：https://github.com/modelcontextprotocol/python-sdk
- **LangGraph Persistence 官方文档**：https://docs.langchain.com/oss/python/langgraph/persistence
- **LangGraph Memory 指南**：https://docs.langchain.com/oss/python/langgraph/add-memory
- **LangGraph Human-in-the-loop 文档**：https://docs.langchain.com/oss/python/langgraph/interrupts
- **SQLite 官方文档（Python `sqlite3` 模块）**：https://docs.python.org/3/library/sqlite3.html

---

## 环境准备建议

本周练习建议在虚拟环境中安装以下依赖（Python 3.11+）：

```bash
pip install langgraph langgraph-checkpoint-sqlite langchain-core mcp pytest
# 可选：若接入 OpenAI 兼容模型与 Token 精确计数
pip install openai tiktoken
```

---

## 本周验收标准

周日（Day 70）验收时，以下 5 项必须全部独立达成：

- [ ] **能保存对话历史**：支持按会话保存、加载与 Token 预算裁剪多轮对话历史，且不会破坏系统提示词与 tool call/result 配对结构。
- [ ] **能持久化 Agent 状态**：使用 LangGraph Checkpointer（如 SQLite/PostgreSQL）结合 `thread_id` 保存图执行状态，进程重启后仍可读取。
- [ ] **能恢复中断任务**：无论是人工审核中断（HITL）还是工具执行异常中断，均能从中断点恢复执行，避免从头重复跑已完成步骤。
- [ ] **能创建并调用 MCP 工具**：能够独立编写 MCP Server（暴露 Tools/Resources/Prompts）并用 MCP Client 动态发现、调用工具并接入 Agent。
- [ ] **能解释 MCP 与普通 Function Calling 的区别**：能从协议层、解耦方式、跨客户端复用、发现机制与安全边界五个维度清晰口述对比。
