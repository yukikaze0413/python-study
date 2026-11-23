# Day 65｜1 月 26 日：LangGraph Checkpoint

> **所属周次**：第 10 周 — Agent Memory 与 MCP  
> **学习日期**：2027.01.26（周二）  
> **当天应掌握**：
> - 理解 LangGraph 中 **Checkpoint**、**Thread (`thread_id`)** 与 **Superstep** 的核心概念。
> - 能使用持久化 Checkpointer（如 SQLite / PostgreSQL）保存并查询 Agent 执行状态。
> - 能实现任务中断（包括人工暂停或进程退出重启）后的断点续跑。

---

## 一、今日时间安排

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 阅读 LangGraph Persistence 官方文档，理解 Checkpoint、Thread ID 与状态持久化机制 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 独立完成 `checkpoint_lab.py`：配置 SQLite 持久化存储、状态快照查询与历史回溯 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 在工作流中加入中断点（`interrupt` / `Command(resume=...)`），实现中断后恢复执行 |
| **14:45–15:15** | 30 分钟 | 模拟“进程重启”（两次独立命令运行）验证持久化恢复；填写 `notes.md` 并 Git Commit |

---

## 二、核心知识精讲

### 1. 什么是 Checkpoint？为什么它是生产级 Agent 的基石？

在 LangGraph 中，图（Graph）的执行并不是黑盒一口气跑完，而是被切分为一个个离散的 **Superstep（超步）**。每完成一个 Superstep（例如某个节点执行完毕、状态经由 Reducer 更新后），**Checkpointer** 会自动将当前的图状态打包成一个不可变快照——这就是 **Checkpoint**。

有了 Checkpoint，你的 Agent 会自动获得四大生产能力：
1. **多轮短期记忆**：同一个 `thread_id` 下一次调用 `invoke()`，会自动从最新 Checkpoint 继续累积状态（如 `messages` 列表）。
2. **进程崩溃/重启恢复**：状态落在 SQLite / PostgreSQL 中，哪怕 FastAPI 容器重启，只要传入相同的 `thread_id`，就能无缝接着往下走。
3. **Human-in-the-Loop（人工介入）**：在敏感操作或研究计划审核处暂停（`interrupt()`），把状态存盘并释放线程资源；等几小时后用户点击确认，再用 `Command(resume=...)` 唤醒恢复。
4. **Time Travel（时间旅行与调试）**：可以通过 `get_state_history()` 查看每一步快照，甚至指定历史 `checkpoint_id` 从某一步分叉重跑。

---

### 2. 核心概念：`thread_id`、`checkpoint_id` 与 `StateSnapshot`

调用带 Checkpointer 的图时，必须通过 `config` 传入 `thread_id`：

```python
config = {"configurable": {"thread_id": "research-task-001"}}
```

- **`thread_id`**：标识一次独立的任务线程或对话会话。不同 `thread_id` 之间状态完全隔离。
- **`checkpoint_id`**：同一个 `thread_id` 内，每次 Superstep 落盘都会生成一个单调递增的唯一快照 ID。
- **`StateSnapshot`**：调用 `graph.get_state(config)` 返回的对象，最常用的几个字段：
  - `snapshot.values`：当前完整状态字典（State）。
  - `snapshot.next`：接下来将要执行的节点名元组（例如 `("executor",)`；如果任务已完全结束，则是空元组 `()`）。
  - `snapshot.config`：包含当前 `thread_id` 与 `checkpoint_id`。
  - `snapshot.tasks`：如果当前正处于 `interrupt()` 暂停状态，这里包含中断载荷（`interrupts`）。

---

### 3. Checkpointer 的三种常见选型

| Checkpointer | 安装包 | 持久化能力 | 适用场景 |
|---|---|---|---|
| `InMemorySaver`（旧名 `MemorySaver`） | `langgraph` 内置 | 仅存内存，进程退出即丢 | 单元测试、快速原型 |
| `SqliteSaver` / `AsyncSqliteSaver` | `langgraph-checkpoint-sqlite` | 写入本地 `.db` 文件，跨进程持久化 | 本地开发、单机部署、本周练习首选 |
| `PostgresSaver` / `AsyncPostgresSaver` | `langgraph-checkpoint-postgres` | 写入 PostgreSQL 数据库 | 生产多实例部署、与业务库统一运维 |

> ⚠️ **注意版本与用法**：使用 `SqliteSaver.from_conn_string("checkpoints.db")` 时，它返回的是一个**上下文管理器（context manager）**，推荐用 `with SqliteSaver.from_conn_string(...) as checkpointer:`，或者显式传入 `sqlite3.connect("checkpoints.db", check_same_thread=False)` 构造 `SqliteSaver(conn)`。

```python
# 概念示例：编译带 SQLite 持久化的 StateGraph 并跨实例读取状态
import sqlite3
from typing import Annotated, TypedDict
from operator import add
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver


class DemoState(TypedDict):
    notes: Annotated[list[str], add]


def step_one(state: DemoState) -> dict:
    return {"notes": ["step_one_done"]}


def build_demo_graph(db_path: str):
    builder = StateGraph(DemoState)
    builder.add_node("step_one", step_one)
    builder.add_edge(START, "step_one")
    builder.add_edge("step_one", END)

    conn = sqlite3.connect(db_path, check_same_thread=False)
    checkpointer = SqliteSaver(conn)
    return builder.compile(checkpointer=checkpointer), conn
```

---

### 4. 中断（Interrupt）与恢复（Resume）的正确姿势

在现代 LangGraph 中，推荐使用动态中断函数 `interrupt()` 搭配 `Command(resume=...)`：

```python
from langgraph.types import Command, interrupt


def review_plan_node(state: dict) -> dict:
    # 1. 第一次执行到这里时，图会暂停并把 payload 存盘，返回给调用方
    decision = interrupt(
        {
            "prompt": "请审核以下研究计划，输入 approve 或修改建议：",
            "plan": state["plan"],
        }
    )
    # 2. 恢复执行时，review_plan_node 会从头重新执行，但 interrupt() 会直接返回 resume 传入的值！
    return {"approved": decision == "approve", "human_feedback": str(decision)}
```

> ⚠️ **极其关键的机制**：当通过 `graph.invoke(Command(resume="approve"), config=config)` 恢复时，**包含 `interrupt()` 的那个节点会从第一行重新执行一次**，直到再次遇到 `interrupt()` 时直接拿到恢复值！  
> 因此，**绝对不要把不可幂等的副作用（如发邮件、扣费、重复调收费搜索 API）写在 `interrupt()` 语句之前**，而应该把它们放到审核通过后的下一个节点里。

---

## 三、动手练习说明

请打开本目录脚手架文件：[checkpoint_lab.py](./checkpoint_lab.py)，完成所有 `# TODO:`。

### 依赖安装
```bash
pip install langgraph langgraph-checkpoint-sqlite
```

### 练习任务
你将构建一个 3 步研究工作流（`plan_node` → `human_review_node` → `execute_node`），并使用 SQLite 持久化 Checkpoint：
1. **定义状态 (`ResearchCheckpointState`)**：包含 `topic`、`plan`、`approved`、`human_feedback`、`results`（使用 `Annotated[list[str], add]` 累加）、`final_report`。
2. **实现节点函数**：
   - `plan_node`：根据 `topic` 生成 3 条研究步骤写入 `plan`。
   - `human_review_node`：调用 `interrupt(...)` 暂停等待人工确认；收到恢复指令后写入 `approved` 与 `human_feedback`。
   - `execute_node`：若审核通过，则按 `plan` 模拟执行并生成 `results` 与 `final_report`；若拒绝，则记录取消信息。
3. **配置 SQLite Checkpointer (`build_persistent_graph`)**：使用 `SqliteSaver` 将状态持久化到指定 `.db` 文件。
4. **实现命令行两阶段重启测试**：
   - **进程 1（启动并中断）**：`python checkpoint_lab.py start --thread-id task-001 --topic "EEG Semantic Decoding"`  
     运行到 `human_review_node` 后自动暂停并打印中断信息，随后**进程退出**。
   - **进程 2（重启后查询状态）**：`python checkpoint_lab.py status --thread-id task-001`  
     重新连接同一个 SQLite 文件，读取 `get_state()` 与 `get_state_history()`，确认 `next` 指向 `human_review_node` 且 `plan` 完好无损。
   - **进程 3（重启后恢复执行）**：`python checkpoint_lab.py resume --thread-id task-001 --decision approve`  
     用 `Command(resume="approve")` 恢复执行，跑完 `execute_node` 并输出最终报告，再次验证 `plan_node` **没有被重复执行**！

---

## 四、常见坑与排错指南

1. **坑 1：忘记传 `configurable.thread_id`**
   - **现象**：报错 `ValueError: Checkpointer requires one or more of the following 'configurable' keys: thread_id`。
   - **解决**：编译图时只要传了 `checkpointer=...`，每次 `invoke` / `stream` / `get_state` 都必须传入 `config={"configurable": {"thread_id": "..."}}`。

2. **坑 2：状态对象无法被序列化（`TypeError: Object of type ... is not JSON/msgpack serializable`）**
   - **现象**：把数据库连接、HTTP Client、自定义不可序列化对象放进了 `State` 字典里，落盘 Checkpoint 时直接崩溃。
   - **解决**：`State` 中**只放纯数据**（字符串、数字、列表、字典、Pydantic BaseModel / dataclass）。工具客户端、数据库连接应通过依赖注入或闭包传递给节点，切勿放进 State。

3. **坑 3：`SqliteSaver` 在多线程环境下报 `SQLite objects created in a thread can only be used in that same thread`**
   - **现象**：结合 FastAPI 或异步线程调用同步 `SqliteSaver` 时抛线程检查异常。
   - **解决**：开发测试使用 `sqlite3.connect(db_path, check_same_thread=False)`；正式异步服务使用 `AsyncSqliteSaver` 或 `AsyncPostgresSaver`。

4. **坑 4：误以为 `interrupt()` 是“暂停在某一行代码”**
   - **现象**：在 `interrupt()` 之前打印日志或调用了一次 LLM，恢复后发现那段代码又跑了一遍。
   - **解决**：牢记 LangGraph 恢复是以**节点（Node）为单位重放**的！把前置耗时计算放在上一个节点，审核节点只负责调用 `interrupt()` 和读取返回值。

---

## 五、自测问答（不看资料能讲出来才算过）

1. LangGraph 中的 `thread_id` 和 `checkpoint_id` 分别代表什么？在多用户 Web 服务中应该如何生成和管理 `thread_id`？
2. 当一个带 `interrupt()` 的节点通过 `Command(resume=...)` 恢复执行时，为什么 `interrupt()` 之前的代码不要放有副作用的操作（比如发请求、写数据库）？
3. `InMemorySaver`、`SqliteSaver`、`PostgresSaver` 三者在什么阶段分别适用？如果进程被 `Ctrl+C` 或服务器重启，哪种能恢复？
4. 为什么不能把 `requests.Session`、数据库 `Connection` 或 MCP Client 实例放进 LangGraph 的 `State` 里？

---

## 六、延伸阅读

- LangGraph Persistence 官方文档：https://docs.langchain.com/oss/python/langgraph/persistence
- LangGraph Interrupts（HITL）官方文档：https://docs.langchain.com/oss/python/langgraph/interrupts
- LangGraph Time Travel 文档：https://docs.langchain.com/oss/python/langgraph/use-time-travel
- `langgraph-checkpoint-sqlite` PyPI：https://pypi.org/project/langgraph-checkpoint-sqlite/
