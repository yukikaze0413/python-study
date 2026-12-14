r"""Day 40（第 8 周）动手练习：基于 LangGraph 构建 ReAct Agent（接入搜索与计算工具）。

================================================================================
一、学习目标与业务背景
================================================================================
ReAct（Reasoning + Acting）是最经典的自主工具调用 Agent 范式：LLM 在每轮推理中自主决定
“直接回答”还是“发起一个或多个工具调用（`tool_calls`）”；执行完工具后将 `ToolMessage`
回填到对话历史，再循环回到推理节点，直到获得足够事实信息或触达安全步数上限。

本练习基于 LangGraph 手写完整的 ReAct 状态循环图，重点掌握：
  1. 用 `@tool` 定义标准工具，并通过 `llm.bind_tools(TOOLS)` 暴露 Schema 给模型；
  2. 使用 `add_messages` Reducer 管理包含 `HumanMessage` / `AIMessage` / `ToolMessage` 的完整消息轨迹；
  3. 正确配对 `tool_call_id` 构造 `ToolMessage`，避免 OpenAI 协议报 400 错误；
  4. 通过 `MAX_STEPS` 与 `recursion_limit` 实现双重防死循环保护。

目标拓扑：
    START -> agent --(has tool_calls & step_count < MAX_STEPS)--> tools -> agent
               \--(no tool_calls / max steps)------------------> END

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph langchain-core python-dotenv
   # 可选：若需调用真实 OpenAI / 兼容 API
   pip install langchain-openai

2. 环境变量（可选，在 `.env` 或终端配置）：
   - `OPENAI_API_KEY`：配置后使用真实 `ChatOpenAI`；未配置时自动回退到内置 `ScriptedMockLLM`，离线也能验证多步循环！
   - `LLM_MODEL`：默认 `"gpt-4o-mini"`
   - `OPENAI_BASE_URL`：可选，用于国内中转或兼容接口

3. 终端运行（Windows PowerShell）：
   cd "d:\python study\week08-langgraph-workflows\day40-react-agent"
   python react_agent.py

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `@tool` 函数 `search_knowledge(query)` —— 对 `LOCAL_SEARCH_CORPUS` 做关键词检索。
- [ ] 任务 2：实现 `@tool` 函数 `calculator(expression)` —— 基于 `ast.parse` 安全解析并计算四则运算。
- [ ] 任务 3：实现 `agent_node(state)` —— 拼接 `SystemMessage` + 历史消息，调用 `LLM_WITH_TOOLS.invoke()` 并递增 `step_count`。
- [ ] 任务 4：实现 `tools_node(state)` —— 遍历最后一条 `AIMessage.tool_calls`，异常安全地执行工具并封装 `ToolMessage`。
- [ ] 任务 5：实现 `should_continue(state)` —— 检查 `MAX_STEPS` 与 `tool_calls` 决定走 `"tools"` 还是 `END`。
- [ ] 任务 6：实现 `build_react_graph()` —— 注册节点、条件边与回边 `tools -> agent` 并编译。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. langchain_core.tools.tool（装饰器）与 BaseTool
   - 签名：`@tool` 或 `@tool(name_or_callable=None, *, return_direct: bool = False, args_schema=None)`
   - 参数说明：
     * 被装饰函数的**函数名**成为 `tool.name`；
     * **函数 docstring** 直接作为 LLM 可见的工具说明（决定模型何时调用它，必须清晰！）；
     * **类型注解**自动转换为 JSON Schema `args_schema`。
   - 调用方法：`tool_obj.invoke(input: dict[str, Any] | str, config: dict | None = None) -> Any`
     * `input`：当参数为字典（如 `tc["args"]`）时按参数名自动解包传入原函数。
   - 常用属性：`tool_obj.name: str`、`tool_obj.description: str`。
   - 常见异常：参数不符合 Schema 时抛出 `pydantic.ValidationError`；工具函数内部错误会原样抛出，因此在 `tools_node` 中必须 `try/except`。

2. langchain_core.messages（核心消息协议类）
   - `SystemMessage(content: str)`：系统角色指令；建议在调用 LLM 时临时拼在消息列表头部，避免重复写入 State。
   - `HumanMessage(content: str)`：用户输入消息。
   - `AIMessage(content: str, tool_calls: list[dict[str, Any]] = ...)`：
     * `msg.tool_calls`：工具调用请求列表，每项为 `{"id": str, "name": str, "args": dict[str, Any]}`；无调用时为 `[]`。
   - `ToolMessage(content: str, tool_call_id: str, name: str | None = None)`：
     * `content`：工具执行结果字符串（必须是 `str`）；
     * `tool_call_id`：**必须严格等于**对应 `AIMessage.tool_calls` 中某项的 `"id"`，否则真实 LLM API 会报 400 Bad Request；
     * `name`：被调用的工具名称。

3. langgraph.graph.message.add_messages
   - 签名：`messages: Annotated[list[AnyMessage], add_messages]`
   - 作用：LangGraph 内置消息专用 Reducer；既支持将新消息列表追加到历史末尾，也支持按消息 `id` 覆盖更新，并自动把 dict/tuple 格式归一化为 `BaseMessage`。
   - 注意事项：与 `operator.add` 一样，节点只需返回本步**新增的消息列表**（如 `{"messages": [response]}`）。

4. langchain_openai.ChatOpenAI & bind_tools
   - 构造签名：`ChatOpenAI(model: str, api_key: str | None = None, base_url: str | None = None, temperature: float = 0.7)`
   - `llm.bind_tools(tools: Sequence[BaseTool | Callable]) -> Runnable`：
     * 将工具定义绑定到模型调用参数，返回一个支持 `.invoke(messages) -> AIMessage` 的新 Runnable（不原地修改原 `llm`）。

5. ast.parse & operator（安全算术求值）
   - `ast.parse(source: str, mode: str = "eval") -> ast.Expression`：
     * 将算术表达式解析为 AST，仅白名单允许 `ast.Constant`（`int`/`float`）、`ast.BinOp`（`Add`/`Sub`/`Mult`/`Div`）
       与 `ast.UnaryOp`（`UAdd`/`USub`），彻底杜绝裸用 `eval()` 带来的任意代码执行风险。
   - 常见异常：`SyntaxError`、`ValueError`、`ZeroDivisionError`。

6. dotenv.load_dotenv & os.getenv
   - `load_dotenv(dotenv_path=None, override=False) -> bool`：从 `.env` 加载环境变量到 `os.environ`。
   - `os.getenv(key: str, default: str | None = None) -> str | None`：读取环境变量。

7. CompiledStateGraph.stream & recursion_limit
   - `app.stream(input, config={"recursion_limit": 15}, stream_mode="updates") -> Iterator[dict]`：
     * `recursion_limit`（默认 25）：LangGraph 引擎级最大超步（super-step）保护，超限时抛出
       `langgraph.errors.GraphRecursionError`；业务层仍应同时检查 `MAX_STEPS` 优雅收敛。
"""

from __future__ import annotations

import ast
import operator
import os
from typing import Annotated, Any, Literal, TypedDict

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool, tool
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

load_dotenv()

MAX_STEPS = 6

# 内置小型本地搜索语料（你也可以替换成前面周次实现的真实 Web Search 工具）
LOCAL_SEARCH_CORPUS: list[dict[str, str]] = [
    {
        "id": "WEB-01",
        "title": "ZuCo 1.0 & 2.0 EEG-to-Text 数据集概览",
        "content": (
            "ZuCo 1.0 包含 12 名母语为英语的受试者在自然阅读任务中的同步 EEG 与眼动数据；"
            "ZuCo 2.0 进一步扩展了 18 名受试者的数据。常用于 EEG Semantic Decoding 评测。"
        ),
    },
    {
        "id": "WEB-02",
        "title": "EEG-To-Text 与预训练语言模型（BART / DeWave）",
        "content": (
            "早期代表工作 EEG-To-Text (AAAI 2022) 将词级 EEG 特征映射到预训练 BART 模型进行开放词汇解码；"
            "DeWave (NeurIPS 2023) 提出离散编码本，无需眼动标记即可实现原始 EEG 片段到文本的解码。"
        ),
    },
    {
        "id": "WEB-03",
        "title": "LangGraph Agent 工作流简介",
        "content": (
            "LangGraph 将 Agent 建模为有状态图，支持循环、条件路由、持久化检查点与人工审核中断。"
        ),
    },
]


@tool
def search_knowledge(query: str) -> str:
    """检索知识库中的技术资料与研究事实。

    当需要查询论文、数据集、技术概念或外部事实时调用此工具。

    Args:
        query (str): 简明扼要的检索关键词（中英文皆可），例如 ``"ZuCo 受试者"`` 或 ``"DeWave"``。

    Returns:
        str: 命中时按 ``"[WEB-01] 标题: 内容"`` 格式用换行拼接全部匹配条目；
        未命中或 ``query`` 为空时返回明确的 ``"未检索到相关资料"`` 提示字符串。

    Raises:
        无主动抛出的业务异常（工具应尽量返回可读文本而非崩溃）。

    实现步骤与边界条件:
        1. 对 ``query.strip()`` 做空串保护；按空白拆分并转为小写关键词列表（``terms = query.lower().split()``）。
        2. 遍历 ``LOCAL_SEARCH_CORPUS``，将每条记录的 ``title`` 与 ``content`` 拼为小写检索文本，
           判断是否有任意关键词（或按命中词数排序）命中。
        3. 若有命中，格式化为 ``f"[{doc['id']}] {doc['title']}: {doc['content']}"`` 并用 ``"\\n"`` 连接；
           若无命中，返回 ``f"未检索到与 '{query}' 相关的资料。"``。
    """
    # TODO: 实现基于关键词匹配的检索逻辑（也可接入你之前写的搜索引擎 API）
    # 提示：
    #   1. 将 query 按空白拆分为小写关键词，匹配 LOCAL_SEARCH_CORPUS 中 title/content
    #   2. 若命中，按 "[WEB-01] 标题: 内容" 格式拼接返回
    #   3. 若未命中，返回明确的 "未检索到相关资料" 提示
    raise NotImplementedError("请完成 search_knowledge 工具的实现")


@tool
def calculator(expression: str) -> str:
    """精确计算数学四则运算表达式（支持 ``+`` ``-`` ``*`` ``/`` 和括号）。

    当问题涉及任何数值计算时，必须调用此工具，不要心算。

    Args:
        expression (str): 纯数学表达式字符串，例如 ``"(128 + 256) * 3"`` 或 ``"(12 + 18) * 4"``。

    Returns:
        str: 计算结果的字符串形式（如 ``"1152"`` 或 ``"120.0"``）；
        当表达式非法、为空或发生除零时，返回可读的错误提示字符串（而非抛出未捕获异常）。

    Raises:
        无对外抛出的未捕获异常；内部需捕获 ``SyntaxError``、``ValueError``、``ZeroDivisionError``。

    实现步骤与边界条件:
        1. 使用 ``ast.parse(expression.strip(), mode="eval")`` 解析表达式树（**严禁裸用** ``eval()``）。
        2. 递归遍历 AST 节点，仅允许 ``ast.Constant``（且值为 ``int``/``float``，注意排除 ``bool``）、
           ``ast.BinOp``（``+ - * /``）与 ``ast.UnaryOp``（正负号）；遇到其他节点抛出 ``ValueError``。
        3. 可参考 Day 39（``conditional_graph.py``）的 ``safe_eval_arithmetic`` 思路。
        4. 在 ``try...except`` 中返回格式化数值字符串（若结果是整数值如 ``120.0`` 可转为 ``"120"`` 或保留两位小数）
           或可读错误说明（如 ``"计算失败：除数不能为零"``）。
    """
    # TODO: 使用 ast 安全解析并计算 expression，捕获除零与语法错误并返回可读错误信息
    # 提示：可复用 Day 39（conditional_graph.py）的 safe_eval_arithmetic 思路，注意不要裸用 eval()
    raise NotImplementedError("请完成 calculator 工具的实现")


TOOLS: list[BaseTool] = [search_knowledge, calculator]
TOOLS_BY_NAME: dict[str, BaseTool] = {t.name: t for t in TOOLS}


class ReActState(TypedDict, total=False):
    """ReAct Agent 共享状态。"""

    messages: Annotated[list[AnyMessage], add_messages]
    step_count: int


class ScriptedMockLLM:
    """无 API Key 时的本地演示 Mock LLM，模拟原生 Tool Calling 协议。

    这样即使离线也能完整跑通 ReAct 的 agent -> tools -> agent -> END 循环。
    """

    def bind_tools(self, tools: list[BaseTool]) -> "ScriptedMockLLM":
        return self

    def invoke(self, messages: list[AnyMessage]) -> AIMessage:
        user_texts = [m.content for m in messages if isinstance(m, HumanMessage)]
        tool_msgs = [m for m in messages if isinstance(m, ToolMessage)]
        question = str(user_texts[-1]) if user_texts else ""

        if "ZuCo" in question and "小时" in question:
            if len(tool_msgs) == 0:
                return AIMessage(
                    content="我先查询 ZuCo 数据集的受试者人数。",
                    tool_calls=[
                        {"id": "call_mock_1", "name": "search_knowledge", "args": {"query": "ZuCo 受试者"}}
                    ],
                )
            if len(tool_msgs) == 1:
                return AIMessage(
                    content="查到 ZuCo 1.0 有 12 人、ZuCo 2.0 有 18 人，我来计算总人数乘以 4 小时。",
                    tool_calls=[
                        {"id": "call_mock_2", "name": "calculator", "args": {"expression": "(12 + 18) * 4"}}
                    ],
                )
            return AIMessage(
                content=(
                    f"根据检索结果 [WEB-01]，ZuCo 1.0 有 12 名受试者，ZuCo 2.0 有 18 名受试者（共 30 人）。"
                    f"按每人 4 小时计算，总计约 {tool_msgs[-1].content} 小时。"
                )
            )

        if any(op in question for op in ("+", "-", "*", "/")) and len(tool_msgs) == 0:
            return AIMessage(
                content="我来调用计算器工具进行精确计算。",
                tool_calls=[
                    {"id": "call_mock_calc", "name": "calculator", "args": {"expression": "(128 + 256) * 3"}}
                ],
            )
        if len(tool_msgs) > 0:
            return AIMessage(content=f"工具执行完成，最终结果为：{tool_msgs[-1].content}")

        return AIMessage(
            content="我先检索相关资料。",
            tool_calls=[
                {"id": "call_mock_search", "name": "search_knowledge", "args": {"query": question}}
            ],
        )


def build_llm():
    """构建绑定了工具的 LLM；未配置 OPENAI_API_KEY 时回退到 ScriptedMockLLM。"""
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
            api_key=api_key,
            base_url=os.getenv("OPENAI_BASE_URL") or None,
            temperature=0,
        )
        return llm.bind_tools(TOOLS)

    print("[提示] 未检测到 OPENAI_API_KEY，当前使用 ScriptedMockLLM 运行本地 ReAct 演示。")
    return ScriptedMockLLM().bind_tools(TOOLS)


LLM_WITH_TOOLS = build_llm()

SYSTEM_PROMPT = (
    "你是一个严谨的科研助手。回答问题前请合理使用提供的工具："
    "1) 涉及事实、论文或数据集时调用 search_knowledge；"
    "2) 涉及数学计算时必须调用 calculator，禁止心算；"
    "3) 最终回答请简明清晰，并注明资料来源编号（如 [WEB-01]）。"
)


def agent_node(state: ReActState) -> dict[str, Any]:
    """推理节点：调用绑定了工具的 LLM，生成下一步工具调用请求或最终回答。

    Args:
        state (ReActState): 当前 ReAct 共享状态。
            - ``state.get("messages", [])``: 历史消息列表（含 ``HumanMessage`` / ``AIMessage`` / ``ToolMessage``）。
            - ``state.get("step_count", 0)``: 当前已执行的推理步数。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "messages": [AIMessage(content=..., tool_calls=[...])],
                "step_count": 1,
            }

    Raises:
        真实 LLM 调用时可能抛出网络或鉴权异常；使用本地 ``ScriptedMockLLM`` 时不会抛异常。

    实现步骤与边界条件:
        1. 构造本次请求的消息列表：``prompt_messages = [SystemMessage(content=SYSTEM_PROMPT), *state.get("messages", [])]``
           （不要把 ``SystemMessage`` 写回 ``state["messages"]``，否则每轮循环都会重复累加系统提示词）。
        2. 调用 ``response = LLM_WITH_TOOLS.invoke(prompt_messages)`` 得到 ``AIMessage``。
        3. 返回 ``{"messages": [response], "step_count": state.get("step_count", 0) + 1}``。
           注意 ``messages`` 字段配置了 ``add_messages`` Reducer，仅返回包含单条新消息的列表即可。
    """
    # TODO:
    #   1. 构造发给 LLM 的消息列表（在最前面加上 SystemMessage(content=SYSTEM_PROMPT)）
    #   2. 调用 LLM_WITH_TOOLS.invoke(...) 得到 AIMessage
    #   3. 返回 {"messages": [response], "step_count": state.get("step_count", 0) + 1}
    raise NotImplementedError("请完成 agent_node 的实现")


def tools_node(state: ReActState) -> dict[str, Any]:
    """行动节点：执行最后一条 ``AIMessage`` 中的全部 ``tool_calls``，并封装为 ``ToolMessage`` 列表。

    Args:
        state (ReActState): 当前共享状态，要求最后一条消息为携带 ``tool_calls`` 的 ``AIMessage``。

    Returns:
        dict[str, Any]: 局部状态更新字典，包含所有工具执行结果消息::

            {
                "messages": [
                    ToolMessage(content="...", tool_call_id="call_mock_1", name="search_knowledge"),
                ]
            }

    Raises:
        本节点应捕获工具执行期间的所有业务/参数异常并写入 ``ToolMessage.content``，
        让 LLM 在下一轮推理中感知错误并自我修正，而不是直接让整个工作流崩溃。

    实现步骤与边界条件:
        1. 读取 ``last_msg = state["messages"][-1]``，安全取出 ``tool_calls = getattr(last_msg, "tool_calls", [])``。
        2. 依次遍历每个 ``tc``（字典含 ``"id"``、``"name"``、``"args"``）：
           - 通过 ``tool = TOOLS_BY_NAME.get(tc["name"])`` 查找对应 ``BaseTool``；
           - 若 ``tool is None``，设置错误文本 ``f"未知工具: {tc['name']}"``；
           - 否则在 ``try...except Exception as exc:`` 中调用 ``tool.invoke(tc["args"])``；
           - 用 ``ToolMessage(content=str(output), tool_call_id=tc["id"], name=tc["name"])`` 收集结果。
        3. 重要协议约束：每条 ``tool_call`` 必须有且仅有一条 ``tool_call_id`` 一一对应的 ``ToolMessage``。
        4. 返回 ``{"messages": tool_messages}``。
    """
    # TODO:
    #   1. 取出 state["messages"][-1] 中的 tool_calls
    #   2. 遍历每个 tool_call：
    #      - 查找 TOOLS_BY_NAME.get(tc["name"])
    #      - 若工具不存在，构造错误提示文本；若存在，用 try/except 调用 tool.invoke(tc["args"])
    #      - 构造 ToolMessage(content=str(output), tool_call_id=tc["id"], name=tc["name"])
    #   3. 返回 {"messages": tool_messages}
    raise NotImplementedError("请完成 tools_node 的实现")


def should_continue(state: ReActState) -> Literal["tools", "__end__"]:
    """条件路由函数：判断 ReAct 循环应继续调用工具还是结束输出。

    Args:
        state (ReActState): ``agent_node`` 执行完毕后的共享状态。

    Returns:
        Literal["tools", "__end__"]: 返回 ``"tools"`` 进入行动节点，或返回 ``END``（即 ``"__end__"``）结束循环。

    Raises:
        无。

    实现步骤与边界条件:
        1. 步数护栏：若 ``state.get("step_count", 0) >= MAX_STEPS``，立即返回 ``END`` 防止死循环。
        2. 边界保护：若 ``messages`` 为空，返回 ``END``。
        3. 检查 ``last_msg = state["messages"][-1]`` 是否为 ``AIMessage`` 且 ``bool(getattr(last_msg, "tool_calls", None))`` 为真：
           有工具调用返回 ``"tools"``，否则返回 ``END``。
    """
    # TODO:
    #   1. 若 state.get("step_count", 0) >= MAX_STEPS，返回 END ("__end__") 防止死循环
    #   2. 检查最后一条消息是否有非空 tool_calls；有则返回 "tools"，否则返回 END ("__end__")
    raise NotImplementedError("请完成 should_continue 的实现")


def build_react_graph():
    """构建并编译 ReAct ``StateGraph`` 循环工作流。

    目标拓扑::

        START -> agent --(should_continue)--> tools -> agent
                    \\-----------------------> END

    Args:
        无参数。

    Returns:
        CompiledStateGraph: 编译完成的 ReAct 工作流应用。

    Raises:
        ValueError: 若节点注册或边目标名称不一致，``compile()`` 会抛出校验错误。

    实现步骤与边界条件:
        1. 初始化 ``builder = StateGraph(ReActState)``。
        2. 注册节点 ``"agent"`` 与 ``"tools"``。
        3. 添加入口边 ``START -> "agent"``。
        4. 添加条件边：``builder.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})``。
        5. 添加回边：``builder.add_edge("tools", "agent")``，形成 Reason -> Act -> Observe 循环闭环。
        6. 返回 ``builder.compile()``。
    """
    # TODO:
    #   1. StateGraph(ReActState)
    #   2. add_node("agent", agent_node) 和 add_node("tools", tools_node)
    #   3. START -> "agent"
    #   4. add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    #   5. 回边："tools" -> "agent"
    #   6. 返回 builder.compile()
    raise NotImplementedError("请完成 build_react_graph 的实现")


def run_demo() -> None:
    """观察 ReAct Agent 处理计算、检索及多步复合问题的完整轨迹。"""
    app = build_react_graph()

    print("=== ReAct Mermaid 图 ===")
    print(app.get_graph().draw_mermaid())

    queries = [
        "帮我算一下 (128 + 256) * 3 等于多少？",
        "查一下 ZuCo 数据集的受试者人数，如果每人平均采集 4 小时数据，总共大约是多少小时？",
    ]

    for idx, q in enumerate(queries, start=1):
        print(f"\n================ 测试 {idx}: {q} ================")
        for event in app.stream(
            {"messages": [HumanMessage(content=q)], "step_count": 0},
            stream_mode="updates",
            config={"recursion_limit": 15},
        ):
            for node_name, update in event.items():
                print(f"[{node_name}]")
                for msg in update.get("messages", []):
                    if isinstance(msg, AIMessage) and msg.tool_calls:
                        print(f"  -> 请求工具调用: {msg.tool_calls}")
                    elif isinstance(msg, ToolMessage):
                        print(f"  -> 工具返回 ({msg.name}): {msg.content}")
                    else:
                        print(f"  -> 最终回答: {msg.content}")


if __name__ == "__main__":
    run_demo()
