# Day 57｜1 月 18 日：LangGraph 基础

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
