# Day 39｜1 月 18 日：LangGraph 基础、状态管理与条件路由

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 57｜1 月 18 日：LangGraph 基础

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 理解 LangGraph 的四个核心概念：`Graph`、`Node`、`Edge`、`State`。
> - 理解节点之间如何通过共享 `State` 和“局部更新（Partial Update）”传递数据。
> - 能独立编写、编译并运行一个两节点 LangGraph 工作流，并讲清整个执行流程。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 阅读 LangGraph 官方 Overview 与 Graph API，掌握 `Graph`、`Node`、`Edge`、`State` | 画出四者关系图，理解局部状态更新 |
| **10:15–12:15** | 创建第一个 LangGraph，实验节点间数据传递、`invoke()` 与 `stream()` 的区别 | 跑通最小 Demo 并观察每步状态快照 |
| **14:00–14:45** | 完成 [exercise.py](exercise.py) 中的两节点文本处理工作流 | 通过全部断言与流式输出检查 |
| **14:45–15:15** | 总结 Graph 执行流程，打印 Mermaid 图并记录 [notes.md](notes.md) | 形成可复述的执行流程图与 Git Commit |

---

## 核心知识精讲

### 1. 为什么需要 LangGraph？

在之前的学习中，我们写过简单的“调用 LLM → 解析结果”脚本，甚至手写过 `for/while` 循环。但一旦进入真实 Agent 场景（多步规划、失败重试、工具调用循环、人工暂停审核、断点恢复），单纯的线性管道（Chain）或裸写循环会很快失控。

**LangGraph** 的核心思想是把 Agent 建模为一个**有状态的图（Stateful Graph）**——本质上是一个可控的有限状态机（FSM）+ 持久化消息传递引擎：
- 每一步的输入和输出都显式沉淀在共享的 `State` 中；
- 节点之间通过边（静态边或条件边）流转，**支持环路（Cycles）**；
- 图编译后天生支持流式观察（`stream`）、检查点（Checkpointer）和人工中断（Interrupt）。

### 2. 四大核心概念

1. **State（状态）**：
   - 图的“共享黑板”，通常是 `TypedDict`（或 Pydantic `BaseModel` / `dataclass`）。
   - 所有节点都会读取当前完整的 `State`，并在执行完毕后返回**只包含本次要修改字段的字典（Partial Update）**。
   - 默认情况下，没有指定 Reducer 的字段会被**新值覆盖**（明天会深入学习 Reducer 累加语义）。

2. **Node（节点）**：
   - 普通的 Python 函数（支持同步 `def` 和异步 `async def`），签名通常为 `def my_node(state: MyState) -> dict:`。
   - 每个节点只做一件事（单一职责），比如“清洗文本”、“调用 LLM 生成摘要”、“调用检索工具”。

3. **Edge（边）**：
   - 定义执行顺序。普通边（Normal Edge）表示“A 执行完后，无条件执行 B”。
   - LangGraph 提供两个特殊虚拟节点：`START`（图入口）和 `END`（图出口）。

4. **Graph（图）**：
   - 使用 `StateGraph(MyState)` 注册节点与边，最后调用 `graph = builder.compile()` 编译为可执行的 `CompiledStateGraph`。
   - 编译后主要通过两种方式调用：
     - `graph.invoke(initial_state)`：一次性跑完，返回最终 `State`。
     - `graph.stream(initial_state, stream_mode="updates")`：逐步产出每个节点返回的增量更新，调试必备！

### 3. 概念演示代码（最小可运行示例）

> 注意：下面是概念演示（字符串问候流水线），帮助你理解 API 用法，与今天练习题的业务逻辑不同。

```python
from typing import TypedDict
from langgraph.graph import StateGraph, START, END


# 1. 定义共享状态 Schema
class GreetingState(TypedDict):
    name: str
    normalized_name: str
    message: str


# 2. 定义节点函数：读取 state，仅返回需要更新的字段
def normalize_node(state: GreetingState) -> dict:
    clean_name = state["name"].strip().title()
    return {"normalized_name": clean_name}


def greet_node(state: GreetingState) -> dict:
    msg = f"你好，{state['normalized_name']}！欢迎进入 LangGraph 世界。"
    return {"message": msg}


# 3. 构图并编译
builder = StateGraph(GreetingState)
builder.add_node("normalize", normalize_node)
builder.add_node("greet", greet_node)

builder.add_edge(START, "normalize")
builder.add_edge("normalize", "greet")
builder.add_edge("greet", END)

app = builder.compile()

# 4. 执行并观察结果
if __name__ == "__main__":
    result = app.invoke({"name": "  alice  "})
    print("最终状态:", result)

    print("\n--- 按节点流式观察 ---")
    for chunk in app.stream({"name": "  bob  "}, stream_mode="updates"):
        print(chunk)
```

### 4. `stream_mode` 的常见模式

- `stream_mode="updates"`（默认）：每次产出 `{node_name: partial_update_dict}`，最适合定位“是哪个节点改了哪个字段”。
- `stream_mode="values"`：每次产出更新后的**完整 State 快照**，最适合观察全局状态演变。
- 图结构可视化：执行 `print(app.get_graph().draw_mermaid())` 可直接输出 Mermaid 流程图源码，粘贴到 Markdown 即可渲染。

---

## 动手练习说明

打开并完成 [exercise.py](exercise.py)，实现一个**两节点的研究主题预处理工作流**（为后续 Research Agent 做热身）：

1. **定义 `TopicWorkflowState(TypedDict)`**，包含以下字段：
   - `raw_query: str`（用户原始输入，可能带多余空格、换行或中英文混排）
   - `cleaned_query: str`（清洗后的主题）
   - `keywords: list[str]`（提取出的核心关键词列表）
   - `brief_prompt: str`（整理后的标准研究提示词）
   - `step_count: int`（记录已执行的节点数量，默认从 0 递增）
2. **实现节点 1：`preprocess_node(state)`**：
   - 去除 `raw_query` 首尾空白并将连续空白折叠为单个空格；
   - 如果清洗后为空字符串，则设为 `"未指定研究主题"`；
   - 按空格/标点简单拆分提取去重后的关键词（过滤长度 `< 2` 的噪声词，最多保留 5 个）；
   - 返回 `cleaned_query`、`keywords` 以及 `step_count = state.get("step_count", 0) + 1`。
3. **实现节点 2：`build_prompt_node(state)`**：
   - 基于 `cleaned_query` 和 `keywords` 拼接结构化的 `brief_prompt`（例如包含研究主题、关键词清单、输出要求）；
   - 将 `step_count` 再 `+ 1` 并返回局部更新字典。
4. **实现 `build_two_node_graph()`**：
   - 创建 `StateGraph(TopicWorkflowState)`，注册上述两个节点，串联 `START -> preprocess -> build_prompt -> END`，返回编译后的图。
5. **在 `main` 中运行验证**：
   - 分别用 `invoke()` 和 `stream(..., stream_mode="updates")` 测试正常输入与边界输入（全空格输入、重复词输入）；
   - 打印 `graph.get_graph().draw_mermaid()` 的输出并检查图结构是否正确。

---

## 常见坑与排错指南

1. **节点直接修改 `state["x"] = ...` 却忘记 `return`（或返回 `None`）**
   - **现象**：下游节点读不到更新，或者 LangGraph 抛出 `InvalidUpdateError`。
   - **排错**：LangGraph 要求节点**返回字典**来表示状态更新，不要依赖原地修改 `state`；保持节点函数纯函数风格，只返回本次变更的键。

2. **返回的键名拼写与 `State` 定义不一致**
   - **现象**：某个字段在最终结果里消失，没有报错但下游 `KeyError`。
   - **排错**：`StateGraph` 会忽略未在 `TypedDict` 中声明的键！检查节点返回 dict 的 key 是否与 `TopicWorkflowState` 完全一致。

3. **忘记连接 `START` 或 `END`**
   - **现象**：调用 `builder.compile()` 时报错 `ValueError: Graph must have an entrypoint`。
   - **排错**：现代 LangGraph 推荐显式使用 `builder.add_edge(START, "first_node")` 和 `builder.add_edge("last_node", END)`（替代旧版 `set_entry_point` / `set_finish_point`）。

4. **误把整个 `state` 原样返回**
   - **现象**：单节点没事，但一旦引入并发分支或 Reducer 字段（明天会学），把旧字段原样返回会导致数据重复累加或并发写冲突。
   - **排错**：养成习惯——每个节点**只返回自己负责更新的字段**。

---

## 自测问答（不看资料能讲出来才算过）

1. LangGraph 的 `State`、`Node`、`Edge` 分别承担什么职责？节点之间是直接传参调用，还是通过什么机制传递数据？
2. 节点函数返回 `{"step_count": 1}` 时，为什么 `State` 里的其他字段不会丢失？
3. `graph.invoke()`、`graph.stream(mode="updates")` 和 `graph.stream(mode="values")` 三者在返回值和使用场景上有什么区别？
4. 为什么说“不要在节点中原地修改 `state` 后返回整个 `state`”是良好工程习惯？

---

## 延伸阅读

- [LangGraph Overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph Graph API Concepts](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [Python `typing.TypedDict` 官方文档](https://docs.python.org/3/library/typing.html#typing.TypedDict)

---

## 模块 2：Day 58｜1 月 19 日：条件边与状态管理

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
