# Day 69｜1 月 30 日：Research Agent V2 集成

> **所属周次**：第 10 周 — Agent Memory 与 MCP  
> **学习日期**：2027.01.30（周六）  
> **当天应掌握**：
> - 能将 **Memory（短期历史与长期记忆）**、**LangGraph Checkpoint**、**MCP 外部工具** 与 **Human-in-the-Loop（人工确认）** 有机整合到一个统一的 **Research Agent V2** 中。
> - 理解依赖注入（Dependency Injection / Protocol）在 Agent 架构中的价值：让 State 保持纯数据可序列化，同时让外部 MCP 工具可替换、可测试。
> - 能绘制并清晰讲解 Research Agent V1 → V2 的架构演进。

---

## 一、今日时间安排

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 复盘 Week 9 的 Research Agent V1 局限性，明确 V2 架构分层与状态设计 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 独立完成 `research_agent_v2.py`：集成 Memory、SQLite Checkpoint、MCP 工具调用与 HITL 审核节点 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 完成端到端集成测试（多轮追问 + 中断审核恢复 + MCP 工具写入笔记 + 错误重试） |
| **14:45–15:15** | 30 分钟 | 更新项目架构文档（文字/Mermaid 图），填写 `notes.md` 并 Git Commit |

---

## 二、核心知识精讲

### 1. Research Agent V1 vs V2 架构升级全景

| 模块能力 | Research Agent V1（第 9 周） | Research Agent V2（第 10 周） |
|---|---|---|
| **对话与记忆** | 单次独立运行，不支持跨轮追问与用户偏好记忆 | 短期历史按 Token 预算裁剪 + 跨会话长期记忆注入 |
| **状态持久化** | 纯内存执行，程序退出或报错一切归零 | SQLite Checkpointer 按 `thread_id` 持久化每步快照 |
| **外部工具接入** | Python 函数硬编码在主仓库中 | 通过 **MCP Client** 动态发现并调用外部 MCP Server 工具 |
| **人工可控性（HITL）** | 一次性跑完，计划歪了也只能等结束 | Planner 生成计划后触发 `interrupt()`，人工确认/修改后再放行执行 |
| **异常与恢复** | 某步网络抖动整个任务白跑 | 工具调用带瞬时错误重试 + 中断后从 Checkpoint 续跑 |

---

### 2. Research Agent V2 工作流拓扑图

```text
                [用户输入 + user_id + thread_id]
                              |
                              v
                   +---------------------+
                   |  1. load_memory     |  <-- 读取长期记忆 + 裁剪短期对话历史
                   +----------+----------+
                              |
                              v
                   +---------------------+
                   |  2. planner         |  <-- 结合记忆与历史生成研究计划
                   +----------+----------+
                              |
                              v
                   +---------------------+
                   |  3. human_approval  |  <-- interrupt(): 暂停等待人工 approve/edit/reject
                   +----+------------+---+
                        |            |
              (reject)  |            | (approve / edit)
                        v            v
                +-------+---+  +-----+-------------------+
                | cancelled |  | 4. execute_mcp_tools    |  <-- 调 MCP Server (带瞬时重试)
                +-------+---+  +-----+-------------------+
                        |            |
                        |            v
                        |      +-----+-------------------+
                        |      | 5. synthesize_and_save  |  <-- 生成带来源引用报告 + 写记忆/笔记
                        |      +-----+-------------------+
                        |            |
                        +-----+------+
                              |
                              v
                            [END]
```

---

### 3. 关键架构设计：如何优雅地把 MCP Client 注入 LangGraph 节点？

新手集成 MCP + LangGraph 时最容易踩的坑，是把 `mcp_client` 塞进 `State` 字典里，结果 Checkpointer 序列化立即报错。

**正确工程模式：依赖注入（Closure / Factory + Protocol）**
1. 定义一个极简的接口协议 `ToolExecutorProtocol`（只要有 `call_tool(name, args)` 与 `list_tool_names()` 方法即可）。
2. 真实运行时传入包装了 Day 67 `ResearchMCPClient` 的适配器；单元测试/离线开发时传入 `MockMCPToolExecutor`。
3. 通过工厂函数 `build_research_agent_v2(tool_executor=..., memory_store=..., db_path=...)` 在闭包中把依赖绑定给各个节点，**`State` 中永远只存可序列化的纯数据**！

```python
# 概念示例：用 Protocol + 闭包工厂实现可测试的节点依赖注入
from typing import Any, Protocol


class ToolExecutorProtocol(Protocol):
    def list_tool_names(self) -> list[str]: ...
    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]: ...


def make_execute_node(tool_executor: ToolExecutorProtocol):
    """通过闭包注入外部工具执行器，确保 State 中不出现不可序列化对象。"""

    def execute_node(state: dict[str, Any]) -> dict[str, Any]:
        query = state["topic"]
        result = tool_executor.call_tool("search_local_papers", {"query": query, "max_results": 3})
        return {"tool_outputs": [result]}

    return execute_node
```

---

### 4. 审核修改（Edit）不只是二选一（Approve / Reject）

真实产品中的 HITL 往往支持三种人工决策：
- `{"action": "approve"}`：直接按当前 `plan` 执行；
- `{"action": "edit", "plan": ["自定义步骤1", "自定义步骤2"]}`：用户修改研究计划后继续执行；
- `{"action": "reject", "reason": "研究范围太大"}`：取消本次执行并记录原因。

通过条件边（`add_conditional_edges`）根据 `state["approval_status"]` 路由到 `"execute_tools"` 或 `"handle_rejection"`，图逻辑会非常清晰且易于维护。

---

## 三、动手练习说明

请打开本目录脚手架文件：[research_agent_v2.py](./research_agent_v2.py)，完成其中的所有 `# TODO:`。

### 依赖安装
```bash
pip install langgraph langgraph-checkpoint-sqlite mcp
```

### 练习目标
组装完整的 **Research Agent V2**：
1. **状态设计 (`ResearchAgentV2State`)**：保持纯数据可序列化（含 `user_id`, `topic`, `messages`, `recalled_memories`, `plan`, `approval_status`, `human_feedback`, `tool_outputs`, `final_report`, `citations`, `errors`）。
2. **工具执行适配层**：
   - 已提供 `ToolExecutorProtocol` 和离线可测的 `LocalFallbackToolExecutor` 骨架；
   - 实现 `MCPToolExecutorAdapter`（可选桥接 Day 67 的 `ResearchMCPClient`）与带瞬时重试的 `call_tool_with_retry()` 辅助函数。
3. **5 个核心图节点 + 条件路由**：
   - `load_memory_node`：读取用户长期记忆（可复用 Day 64 逻辑或内置轻量 JSON 存储）并记录当前用户消息；
   - `planner_node`：基于 `topic`、历史上下文与长期记忆生成可执行研究步骤（并结合可用工具列表）；
   - `human_approval_node`：调用 `interrupt(...)` 暂停等待人工决策，支持 `approve` / `edit` / `reject`；
   - `execute_tools_node`：调用 MCP 工具（`search_local_papers`、`get_paper_detail`），对瞬时异常执行有限次重试，收集带来源 `paper_id` 的证据；
   - `synthesize_node`：生成带来源引用的结构化 Markdown 研究报告，调用 `save_research_note` 存盘，并将本次研究主题沉淀回长期记忆与对话历史。
4. **编排与持久化 (`ResearchAgentV2App`)**：
   - 挂载 `SqliteSaver` Checkpointer；
   - 提供清晰的对外 API：`start_research(thread_id, user_id, topic)`、`resume_research(thread_id, decision)`、`get_status(thread_id)`。

### 运行与验证
```bash
# 默认离线/本地工具模式快速验证完整 V2 闭环
python research_agent_v2.py

# 接入 Day 66 真实 MCP Server 端到端验证（完成 MCPToolExecutorAdapter 后）
python research_agent_v2.py --use-mcp
```

---

## 四、常见坑与排错指南

1. **坑 1：在同步 LangGraph 节点里直接调用 `asyncio.run(...)` 触发 `RuntimeError: asyncio.run() cannot be called from a running event loop`**
   - **原因**：当外层本身已经在 FastAPI 或 `asyncio` 事件循环中运行时，内层再调用 `asyncio.run()` 会直接冲突。
   - **解决**：统一把图调用与节点改成异步（`async def node(...)` + `await graph.ainvoke(...)` + `AsyncSqliteSaver`），或者在纯同步 CLI 场景下集中管理独立线程/同步桥接。

2. **坑 2：条件边路由函数返回值与映射字典键名不匹配**
   - **现象**：报错 `KeyError` 或直接跳转到意外分支。
   - **解决**：给路由函数写明 `Literal["execute_tools", "handle_rejection"]` 返回类型，并在 `add_conditional_edges` 中显式写出所有合法分支映射。

3. **坑 3：多轮对话复用同一个 `thread_id` 时，旧任务的 `plan` 和 `approval_status` 残留在 State 里**
   - **现象**：第二轮提问时，因为上一轮的 `approval_status == "approved"` 还在 State 中，导致逻辑误判。
   - **解决**：每一轮新任务入口在 `planner_node` 或初始输入中显式重置轮次级字段（如 `approval_status = "pending"`, `final_report = ""`, `errors = []`），而只保留需要跨轮累积的字段（如 `messages`）。

4. **坑 4：研究报告没有严格附带来源引用，退化成普通聊天回答**
   - **原因**：`synthesize_node` 没有把工具返回的 `paper_id` / `title` / `year` 结构化传入汇总逻辑。
   - **解决**：在 State 中显式维护 `citations: list[dict]`，要求最终报告必须渲染“参考来源（Citations）”小节，为第 11 周做 Ragas 忠实度（Faithfulness）评估打好基础。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 请向面试官用 2 分钟介绍你的 **Research Agent V2** 整体架构：从用户发起研究请求到最终输出报告，数据依次经过哪些组件？
2. 为什么在 Research Agent V2 中要用“协议接口 + 依赖注入”来接入 MCP Client，而不是直接把 `mcp_client` 存进 `State`？
3. 如果用户在 `human_approval` 环节选择了 `edit` 修改研究计划，你的状态和图路由是如何保证后续 `execute_tools` 按修改后的新计划执行的？
4. 如果今天你的 Agent V2 要从本地 `SqliteSaver` 迁移到线上多副本 FastAPI 部署，哪些地方需要改？哪些业务代码几乎不用改？

---

## 六、延伸阅读

- LangGraph Conditional Edges 与分支路由：https://docs.langchain.com/oss/python/langgraph/graph-api
- LangGraph Command（同时更新 State 与跳转节点）：https://docs.langchain.com/oss/python/langgraph/use-graph-api#combine-control-flow-and-state-updates-with-command
- Python `typing.Protocol` 结构化子类型文档：https://docs.python.org/3/library/typing.html#typing.Protocol
