# Day 58｜1 月 19 日：条件边与状态管理

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 理解并掌握 `Conditional Edge`（条件边）的路由机制，能根据当前 `State` 动态决定下一个执行节点。
> - 掌握 `State` 的两种更新语义：**默认覆盖（Overwrite）**与 **Reducer 归约/累加（`Annotated[T, reducer]`）**。
> - 能独立设计多分支条件路由工作流，并验证不同任务类型的分支路径与状态追踪记录。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 学习 `Conditional Edge`、`Annotated` Reducer 与流程分支原理 | 区分覆盖更新与累加更新，理解路由函数返回类型 |
| **10:15–12:15** | 设计条件执行逻辑，处理不同任务类型（搜索、计算、总结、兜底） | 明确状态字段、路由规则与汇合节点设计 |
| **14:00–14:45** | 完成 [conditional_graph.py](conditional_graph.py) 条件路由工作流 | 支持多分支路由、执行日志累加与重试/兜底 |
| **14:45–15:15** | 测试全部任务分支与异常输入，打印 Mermaid 图并记录 [notes.md](notes.md) | 确认每条路径可达且状态更新符合预期 |

---

## 核心知识精讲

### 1. State 更新语义：覆盖 vs Reducer

在 Day 57 中，节点返回一个字典 `{"step_count": 2}` 会直接**覆盖**旧值。但在 Agent 工作流中，很多字段（例如消息历史 `messages`、执行轨迹 `logs`、收集到的检索资料 `documents`）不能覆盖，而是需要**追加合并**。

LangGraph 使用 Python 标准库的 `typing.Annotated` 为字段指定 **Reducer 函数**：

```python
import operator
from typing import Annotated, TypedDict


def merge_unique_tags(existing: list[str], new: list[str]) -> list[str]:
    """自定义 Reducer：合并并保序去重。"""
    return list(dict.fromkeys([*existing, *new]))


class DemoState(TypedDict):
    # 默认行为：覆盖更新（后写入覆盖先写入）
    current_status: str
    # 内置 operator.add：列表拼接追加，而不是覆盖
    logs: Annotated[list[str], operator.add]
    # 自定义 Reducer：精细控制合并策略
    tags: Annotated[list[str], merge_unique_tags]
```

> **关键细节**：当某字段使用 `operator.add` 作为 Reducer 时，节点只需返回**新增元素的列表**，例如 `return {"logs": ["进入分类节点"]}`，LangGraph 会自动执行 `old_logs + ["进入分类节点"]`。如果误把整个 `state["logs"] + [...]` 返回，日志就会成倍重复！

### 2. Conditional Edge（条件边）

普通边是静态的（A 永远指向 B）；**条件边**在节点 A 执行完之后，先调用一个**路由函数（Router Function）**检查当前 `State`，再根据返回值跳转到对应目标节点。

定义条件边的两种推荐写法：

1. **显式映射表（最清晰，推荐）**：
   ```python
   builder.add_conditional_edges(
       source="classify",
       path=route_by_intent,
       path_map={
           "calc": "calc_node",
           "search": "search_node",
           "unknown": "fallback_node",
       },
   )
   ```
2. **使用 `Literal[...]` 类型标注**（当路由函数返回值与节点名完全一致时，可省略 `path_map`，且 Mermaid 绘图依然能识别所有分支）：
   ```python
   from typing import Literal

   def route_next(state: DemoState) -> Literal["calc_node", "search_node", "__end__"]:
       ...
   ```

> **原则**：**路由函数只做纯判断，不修改 State！** 如果既想更新状态又想路由，先把状态更新放在前置节点，或者使用 LangGraph 的 `Command(update=..., goto=...)`（第 61 天也会见到 `Command`）。初学者优先把“计算/分类节点”和“纯路由函数”分开，结构最易测试。

### 3. 概念演示代码（工单优先级路由）

```python
import operator
from typing import Annotated, Literal, TypedDict
from langgraph.graph import END, START, StateGraph


class TicketState(TypedDict):
    content: str
    priority: str
    trace: Annotated[list[str], operator.add]
    reply: str


def triage_node(state: TicketState) -> dict:
    text = state["content"].lower()
    priority = "high" if ("紧急" in text or "崩溃" in text) else "normal"
    return {"priority": priority, "trace": [f"triage -> {priority}"]}


def route_ticket(state: TicketState) -> Literal["urgent_handler", "normal_handler"]:
    return "urgent_handler" if state["priority"] == "high" else "normal_handler"


def urgent_handler(state: TicketState) -> dict:
    return {
        "reply": "[高优] 已立即触发告警并指派值班工程师。",
        "trace": ["urgent_handler"],
    }


def normal_handler(state: TicketState) -> dict:
    return {
        "reply": "[普通] 已登记工单，将在 24 小时内回复。",
        "trace": ["normal_handler"],
    }


builder = StateGraph(TicketState)
builder.add_node("triage", triage_node)
builder.add_node("urgent_handler", urgent_handler)
builder.add_node("normal_handler", normal_handler)

builder.add_edge(START, "triage")
builder.add_conditional_edges("triage", route_ticket)
builder.add_edge("urgent_handler", END)
builder.add_edge("normal_handler", END)

ticket_app = builder.compile()
```

### 4. 分支汇合（Fan-in）与循环控制

- **分支汇合**：多个条件分支（如 `search_node`、`calc_node`、`summarize_node`）可以在执行完后统一连到同一个下游汇总节点（如 `format_response`），避免重复写格式化逻辑。
- **循环保护**：当条件边可能指回上游节点（例如“质量不达标则重试”）时，务必在 `State` 中维护 `retry_count` 并在路由函数中设置上限，同时也可在调用时传 `config={"recursion_limit": 25}` 双重兜底。

---

## 动手练习说明

打开并完成 [conditional_graph.py](conditional_graph.py)，构建一个**多任务条件路由工作流**，根据用户输入自动分发到不同处理分支，并记录完整的状态流转轨迹：

1. **状态定义 `RouterState`**：
   - `user_input: str`：原始请求
   - `task_type: Literal["search", "calculate", "summarize", "unknown"]`：分类结果（覆盖语义）
   - `raw_result: str`：各业务分支产出的原始结果（覆盖语义）
   - `final_output: str`：统一格式化节点产出的最终输出
   - `trace: Annotated[list[str], operator.add]`：使用 Reducer **自动累加**的执行轨迹日志
2. **节点实现**：
   - `classify_node`：根据规则（你也可以扩展为调用 LLM）识别任务类型：
     - 包含算术表达式或“计算 / 等于 / 求和”等关键词 → `"calculate"`
     - 包含“搜索 / 调研 / 最新 / 论文 / 查找”等关键词 → `"search"`
     - 包含“总结 / 概括 / 提炼”等关键词 → `"summarize"`
     - 其他或空输入 → `"unknown"`
     - 同时向 `trace` 追加 `"classify:{task_type}"`
   - `calculate_node`：安全提取并计算简单四则运算表达式（注意：禁止对不可信字符串直接裸用 `eval`，可使用 `ast` 或限定白名单字符校验），写入 `raw_result` 与 `trace`。
   - `search_node`：模拟检索返回 2 条与输入相关的参考线索，写入 `raw_result` 与 `trace`。
   - `summarize_node`：对输入文本做简短要点提炼，写入 `raw_result` 与 `trace`。
   - `fallback_node`：友好提示支持的任务类型与示例，写入 `raw_result` 与 `trace`。
   - `format_response_node`（汇合节点）：统一拼装包含任务类型、结果正文和执行轨迹步数的 `final_output`，并追加 `trace`。
3. **条件路由函数 `route_by_task_type(state)`**：
   - 根据 `state["task_type"]` 返回对应下游节点名（配合 `path_map` 或 `Literal`）。
4. **编排图拓扑**：
   - `START -> classify --(conditional)--> {calculate | search | summarize | fallback} -> format_response -> END`
5. **测试全部 4 条分支**：
   - 运行脚本验证搜索、计算、总结、兜底 4 种输入都能进入正确分支，且 `trace` 按顺序记录了 3 个节点（`classify -> 业务节点 -> format_response`），没有被覆盖也没有重复。

---

## 常见坑与排错指南

1. **在 `Annotated[list[str], operator.add]` 字段上返回 `state["trace"] + ["new"]`**
   - **现象**：每经过一个节点，日志条数指数增长（1 → 3 → 7）。
   - **排错**：Reducer 已经负责把旧列表与新列表相加，节点只需返回**增量** `{"trace": ["new"]}`。

2. **条件边路由函数的返回值不在 `path_map` / 节点名集合中**
   - **现象**：运行时报错 `KeyError` 或 `ValueError: Found edge starting at unknown node`。
   - **排错**：明确使用 `Literal[...]` 返回类型，并在 `add_conditional_edges` 中显式写出 `path_map`，所有可能返回值必须有对应目标节点（包括异常兜底分支）。

3. **在路由函数里偷偷修改 `state`**
   - **现象**：看似改了字段，但下游节点拿到的还是旧值，调试极其困惑。
   - **排错**：条件边的 `path` 函数返回值仅用于路由决策，LangGraph 不会持久化你在路由函数里对 `state` 的任何修改。状态变更必须放在 Node 中。

4. **Mermaid 图画不出条件边分支**
   - **现象**：调用 `draw_mermaid()` 时分支丢失或指向不明。
   - **排错**：如果省略了 `path_map`，必须给路由函数加上精确的 `Literal["node_a", "node_b"]` 返回类型标注，或者显式传入 `path_map` 字典。

---

## 自测问答（不看资料能讲出来才算过）

1. 默认覆盖更新和 `Annotated[list[str], operator.add]` 更新在节点返回值写法上有什么本质区别？
2. 为什么 LangGraph 建议把“任务分类（写 State）”和“条件路由（读 State 决策）”拆成节点 + 路由函数，而不是在路由函数里顺便写 State？
3. 如果条件边构成了一个循环（例如校验失败回到生成节点），该如何防止 Agent 陷入死循环？
4. 在 Research Agent 中，你能想到哪 3 个典型场景需要用到条件边？

---

## 延伸阅读

- [LangGraph Graph API：Reducers 与 State 更新](https://docs.langchain.com/oss/python/langgraph/graph-api#reducers)
- [LangGraph Graph API：Conditional Edges](https://docs.langchain.com/oss/python/langgraph/graph-api#conditional-edges)
- [Python `operator` 模块文档](https://docs.python.org/3/library/operator.html)
