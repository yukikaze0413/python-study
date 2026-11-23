"""Day 59 动手练习：基于 LangGraph 构建 ReAct Agent（接入搜索与计算工具）。

运行方式：
    # 1. 若已在 .env 配置 OPENAI_API_KEY，则使用真实 LLM：
    python react_agent.py
    # 2. 若暂未配置 API Key，将自动回退到 ScriptedMockLLM，方便先验证 ReAct 图结构与循环逻辑！

目标拓扑：
    START -> agent --(has tool_calls?)--> tools -> agent
               \\--(no tool_calls / max steps)--> END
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
    参数:
        query: 简明扼要的检索关键词（中英文皆可）。
    """
    # TODO: 实现基于关键词匹配的检索逻辑（也可接入你之前写的搜索引擎 API）
    # 提示：
    #   1. 将 query 按空白拆分为小写关键词，匹配 LOCAL_SEARCH_CORPUS 中 title/content
    #   2. 若命中，按 "[WEB-01] 标题: 内容" 格式拼接返回
    #   3. 若未命中，返回明确的 "未检索到相关资料" 提示
    raise NotImplementedError("请完成 search_knowledge 工具的实现")


@tool
def calculator(expression: str) -> str:
    """精确计算数学四则运算表达式（支持 + - * / 和括号）。

    当问题涉及任何数值计算时，必须调用此工具，不要心算。
    参数:
        expression: 纯数学表达式，例如 '(128 + 256) * 3' 或 '18 * 4'。
    """
    # TODO: 使用 ast 安全解析并计算 expression，捕获除零与语法错误并返回可读错误信息
    # 提示：可复用 Day 58 的 safe_eval_arithmetic 思路，注意不要裸用 eval()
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
    """推理节点：调用绑定了工具的 LLM 生成下一步行动或最终答案。"""
    # TODO:
    #   1. 构造发给 LLM 的消息列表（在最前面加上 SystemMessage(content=SYSTEM_PROMPT)）
    #   2. 调用 LLM_WITH_TOOLS.invoke(...) 得到 AIMessage
    #   3. 返回 {"messages": [response], "step_count": state.get("step_count", 0) + 1}
    raise NotImplementedError("请完成 agent_node 的实现")


def tools_node(state: ReActState) -> dict[str, Any]:
    """行动节点：执行最后一条 AIMessage 中的全部 tool_calls 并返回 ToolMessage 列表。"""
    # TODO:
    #   1. 取出 state["messages"][-1] 中的 tool_calls
    #   2. 遍历每个 tool_call：
    #      - 查找 TOOLS_BY_NAME.get(tc["name"])
    #      - 若工具不存在，构造错误提示文本；若存在，用 try/except 调用 tool.invoke(tc["args"])
    #      - 构造 ToolMessage(content=str(output), tool_call_id=tc["id"], name=tc["name"])
    #   3. 返回 {"messages": tool_messages}
    raise NotImplementedError("请完成 tools_node 的实现")


def should_continue(state: ReActState) -> Literal["tools", "__end__"]:
    """条件路由：判断是否继续执行工具或结束循环。"""
    # TODO:
    #   1. 若 state.get("step_count", 0) >= MAX_STEPS，返回 END ("__end__") 防止死循环
    #   2. 检查最后一条消息是否有非空 tool_calls；有则返回 "tools"，否则返回 END ("__end__")
    raise NotImplementedError("请完成 should_continue 的实现")


def build_react_graph():
    """构建并编译 ReAct StateGraph。"""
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
