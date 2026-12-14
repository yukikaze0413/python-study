# Day 40｜1 月 19 日：基于 LangGraph 的 ReAct 工具调用 Agent

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 理解 **ReAct（Reasoning + Acting）** 核心范式与工具调用循环（Think → Call Tool → Observe → Think → Final Answer）。
> - 掌握在 LangGraph 中使用 `add_messages`（或 `MessagesState`）、`llm.bind_tools(...)` 和工具执行节点构建 ReAct Agent。
> - 能将搜索工具与计算工具接入 LangGraph ReAct 循环，并清晰观察每一步的消息流转。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 理解 ReAct 论文思想、Reasoning 与 Acting 交替循环及 Function Calling 协议 | 画出 `agent <-> tools` 循环状态机图 |
| **10:15–12:15** | 学习 `add_messages` Reducer、`@tool`、`bind_tools` 与 `ToolNode` / 手写工具节点 | 观察 `AIMessage.tool_calls` 与 `ToolMessage` 的对应关系 |
| **14:00–14:45** | 完成 [react_agent.py](react_agent.py)，接入搜索与计算工具 | 支持单工具、多步骤串联工具调用与步数上限保护 |
| **14:45–15:15** | 测试多组需要搜索/计算的复合问题，观察执行轨迹并记录 [notes.md](notes.md) | 验证工具调用正确率与循环终止条件 |

---

## 核心知识精讲

### 1. 什么是 ReAct 范式？

**ReAct**（Reason + Act，Yao et al., 2022）让模型不再一口气凭记忆编答案，而是在一个闭环中交替执行：
1. **Reasoning（推理）**：根据用户问题与已有观察结果，决定“信息够不够？还缺什么？需要调用哪个工具、传什么参数？”
2. **Acting（行动）**：输出结构化的工具调用请求（现代 LLM 通过原生 Tool Calling 返回 `AIMessage(tool_calls=[...])`）。
3. **Observation（观察）**：外部程序执行工具，把结果包装成 `ToolMessage(content=..., tool_call_id=...)` 写回对话状态。
4. **循环往复**：再次把完整消息历史发给模型，直到模型认为信息充分，不再发起 `tool_calls`，直接输出最终答案。

### 2. 用 LangGraph 表达 ReAct 循环

ReAct 在 LangGraph 中本质上只有**两个核心节点 + 一条条件边 + 一条回边**：

```
START ──▶ agent_node ──(有 tool_calls?)──▶ tools_node
              ▲                                │
              └──────────── 回边 ──────────────┘
              │
         (无 tool_calls)
              ▼
             END
```

核心组件拆解：
- **State**：使用 `Annotated[list[AnyMessage], add_messages]`（LangGraph 也内置了等价的 `MessagesState`）。`add_messages` 是专为聊天消息设计的 Reducer：既支持追加新消息，也支持按消息 `id` 更新旧消息。
- **Tool 定义**：使用 `@tool` 装饰器，**函数的 docstring 和参数类型标注极其重要**——它们会被转换成 JSON Schema 发给 LLM，直接决定模型能不能正确选工具、传参数！
- **绑定工具**：`llm_with_tools = llm.bind_tools(tools)`。
- **工具节点**：可以直接用 `langgraph.prebuilt.ToolNode(tools)`，也可以自己手写一个 15 行的 `tool_executor_node`（**强烈建议先手写一遍**，彻底看清 `tool_call["id"]`、`tool_call["name"]`、`tool_call["args"]` 与 `ToolMessage` 的映射关系！）。
- **循环护栏**：防止模型反复调用失败工具导致死循环，可以同时采取：
  1. 在 `State` 中维护 `iterations: int`，超过 `max_iterations` 时强制终止；
  2. `graph.invoke(..., config={"recursion_limit": 15})`。

### 3. 概念演示代码（最小工具调用骨架）

> 注意：下面是概念演示，展示 `add_messages`、`@tool` 和 `AIMessage` / `ToolMessage` 的协议结构。

```python
from typing import Annotated, Literal, TypedDict
from langchain_core.messages import AnyMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


@tool
def get_weather(city: str) -> str:
    """查询指定城市的实时天气。参数 city 为城市中文名。"""
    return f"{city}：晴，22°C，微风。"


class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def should_continue(state: AgentState) -> Literal["tools", "__end__"]:
    last_message = state["messages"][-1]
    # 当最新一条 AIMessage 包含 tool_calls 时，进入工具执行节点
    if getattr(last_message, "tool_calls", None):
        return "tools"
    return "__end__"
```

### 4. 如何观察与调试 ReAct 轨迹？

在调试 Agent 时，**千万不要只看最终回答**，一定要把中间每一步打印出来：
- 模型决定调用哪个工具、传了什么参数？
- 工具实际返回了什么内容（是否报错、是否为空）？
- 总共走了几轮循环？

使用 `app.stream(inputs, stream_mode="updates")` 逐节点打印 `AIMessage.tool_calls` 和 `ToolMessage.content`，一眼就能看出是“工具描述写得不清”还是“模型推理跑偏”。

---

## 动手练习说明

打开并完成 [react_agent.py](react_agent.py)，用 LangGraph 从零搭建一个**支持搜索与计算工具的 ReAct Agent**：

1. **工具定义（已给出签名与模拟知识库，你可接入前面周次写好的真实搜索/计算逻辑）**：
   - `search_knowledge(query: str) -> str`：根据关键词检索内置知识库（或你接入的 Tavily/DuckDuckGo 搜索），返回带来源编号的摘要。
   - `calculator(expression: str) -> str`：安全计算四则运算表达式并返回结果字符串（捕获除零与非法表达式，返回明确错误提示而不是让整个图崩溃）。
2. **定义 `ReActState`**：
   - `messages: Annotated[list[AnyMessage], add_messages]`
   - `step_count: int`（记录模型思考轮次，用于防死循环保护）
3. **实现核心节点与路由**：
   - `agent_node(state)`：
     - 注入 `SystemMessage`（明确告诉模型何时使用 `search_knowledge`、何时使用 `calculator`，以及回答时需引用检索来源）；
     - 调用绑定了工具的 LLM（脚手架已提供 `build_llm()`，检测到 `OPENAI_API_KEY` 时使用真实 `ChatOpenAI`，否则可切换演示用 Mock LLM 方便先验通图逻辑）；
     - 返回 `{"messages": [response], "step_count": state.get("step_count", 0) + 1}`。
   - `tools_node(state)`（手写工具执行节点，或对比 `ToolNode`）：
     - 遍历最后一条 `AIMessage.tool_calls`；
     - 按 `name` 找到对应工具并用 `tool.invoke(args)` 执行；
     - 用 `try/except` 兜底工具异常，将结果封装为 `ToolMessage(content=str(result), tool_call_id=tc["id"], name=tc["name"])` 返回。
   - `should_continue(state)`：
     - 若 `step_count >= MAX_STEPS`，直接返回 `END` 防止死循环；
     - 若最后一条消息包含非空 `tool_calls`，返回 `"tools"`；
     - 否则返回 `END`。
4. **编排并测试 3 类问题**：
   - 纯计算题：`"帮我算一下 (128 + 256) * 3 等于多少？"`
   - 纯检索题：`"查一下 EEG Semantic Decoding 常用的数据集有哪些？"`
   - 复合题（先搜索再计算）：`"查一下 ZuCo 数据集的受试者人数，如果每人平均采集 4 小时数据，总共大约是多少小时？"`

---

## 常见坑与排错指南

1. **`ToolMessage` 缺少 `tool_call_id` 或 ID 不匹配**
   - **现象**：OpenAI / 兼容 API 报 `400 Bad Request: An assistant message with 'tool_calls' must be followed by tool messages responding to each 'tool_call_id'`。
   - **排错**：模型一次可能并行发出多个 `tool_calls`，必须为**每一个** `tc` 返回一条 `ToolMessage`，且 `tool_call_id=tc["id"]` 严格对应。

2. **工具 docstring 写得过于敷衍，导致模型不调工具或传错参数**
   - **现象**：模型直接口算出错（如大数乘法），就是不调用 `calculator`。
   - **排错**：写清 `@tool` 的 docstring（说明适用场景、参数格式示例）并在 `SystemMessage` 中强调“涉及数学计算必须调用 `calculator`，不要心算”。

3. **工具内部抛出未捕获异常导致整个工作流崩溃**
   - **现象**：模型传了 `"1 / 0"` 或非法字符，Python 直接抛出 `ZeroDivisionError` 中断图执行。
   - **排错**：在工具函数或 `tools_node` 内捕获异常，返回可读错误文本（如 `"计算失败：除数不能为 0，请修正表达式"`），让模型有机会自我纠错！

4. **死循环（`GraphRecursionError`）**
   - **现象**：工具一直返回“未找到结果”，模型不死心反复换参数调用，最终触发 LangGraph 默认 25 步上限报错。
   - **排错**：在 `should_continue` 中加 `step_count >= MAX_STEPS` 提前退出，或在提示词中约束“若连续 2 次检索无果，请基于已有信息如实回答”。

---

## 自测问答（不看资料能讲出来才算过）

1. ReAct 循环中，`AIMessage`（带 `tool_calls`）和 `ToolMessage` 在对话历史中是如何配对出现的？
2. `add_messages` 和普通的 `operator.add` 相比有什么额外能力？
3. 如果某次工具调用抛出异常，直接崩溃和把错误信息包装成 `ToolMessage` 返回给 LLM，这两种做法对 Agent 鲁棒性有什么区别？
4. 当模型连续多轮调用工具仍得不到答案时，工程上应该如何防止无限循环与 Token 爆炸？

---

## 延伸阅读

- [LangGraph Workflows & Agents：Agent（ReAct）模式](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangChain Tools 官方文档](https://docs.langchain.com/oss/python/langchain/tools)
- [ReAct 原始论文：Synergizing Reasoning and Acting in Language Models (ICLR 2023)](https://arxiv.org/abs/2210.03629)
