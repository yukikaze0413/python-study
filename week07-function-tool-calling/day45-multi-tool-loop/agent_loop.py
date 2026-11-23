"""Day 45 练习：多工具调用循环（Multi-Tool Calling Loop）。

任务清单：
1. 理解并复用简化版工具表（已提供 3 个电商/计算演示工具，让你把精力聚焦在循环控制上）。
2. 实现 AgentLoop.run() 的完整多轮循环逻辑：
   - 支持单轮多个并行 tool_calls
   - 支持跨轮串联调用（例如：查价格 + 查折扣 -> 计算折后总价）
   - 支持 max_steps 终止保护
   - 记录每步工具调用耗时与执行 trace
3. 使用内置 MultiStepMockLLM 跑通 3 个场景（串联调用、并行调用、max_steps 截断），
   并在配置 OPENAI_API_KEY 后使用 OpenAIChatAdapter 测试真实模型。

运行方式：
    python agent_loop.py
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol


# ============================================================
# 第一部分：极简内置工具集合（聚焦于练习多轮循环本身）
# ============================================================

PRODUCT_CATALOG: dict[str, float] = {
    "laptop": 6999.0,
    "keyboard": 499.0,
    "monitor": 1899.0,
    "mouse": 199.0,
}

MEMBER_DISCOUNTS: dict[str, float] = {
    "regular": 1.0,
    "silver": 0.95,
    "gold": 0.85,
}


def get_product_price(product_name: str) -> dict[str, Any]:
    key = product_name.strip().lower()
    if key not in PRODUCT_CATALOG:
        return {"ok": False, "error": f"未找到商品 '{product_name}'，可选商品: {list(PRODUCT_CATALOG.keys())}"}
    return {"ok": True, "product": key, "price_cny": PRODUCT_CATALOG[key]}


def get_discount_rate(member_level: str) -> dict[str, Any]:
    key = member_level.strip().lower()
    if key not in MEMBER_DISCOUNTS:
        return {"ok": False, "error": f"未知会员等级 '{member_level}'，可选: {list(MEMBER_DISCOUNTS.keys())}"}
    return {"ok": True, "member_level": key, "discount_rate": MEMBER_DISCOUNTS[key]}


def calculate_expression(operation: str, a: float, b: float) -> dict[str, Any]:
    ops: dict[str, Callable[[float, float], float]] = {
        "add": lambda x, y: x + y,
        "subtract": lambda x, y: x - y,
        "multiply": lambda x, y: x * y,
        "divide": lambda x, y: x / y,
    }
    if operation not in ops:
        return {"ok": False, "error": f"不支持的运算: {operation}"}
    if operation == "divide" and b == 0:
        return {"ok": False, "error": "除数不能为 0"}
    return {"ok": True, "result": round(ops[operation](float(a), float(b)), 4)}


DEMO_TOOL_HANDLERS: dict[str, Callable[..., dict[str, Any]]] = {
    "get_product_price": get_product_price,
    "get_discount_rate": get_discount_rate,
    "calculate_expression": calculate_expression,
}

DEMO_TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_product_price",
            "description": "查询商品的单价（人民币）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "product_name": {"type": "string", "description": "商品英文名，如 laptop, keyboard, monitor, mouse"}
                },
                "required": ["product_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_discount_rate",
            "description": "查询不同会员等级对应的折扣系数（例如 0.85 表示 85 折）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "member_level": {
                        "type": "string",
                        "enum": ["regular", "silver", "gold"],
                        "description": "会员等级",
                    }
                },
                "required": ["member_level"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate_expression",
            "description": "执行精确的加减乘除计算。",
            "parameters": {
                "type": "object",
                "properties": {
                    "operation": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]},
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                },
                "required": ["operation", "a", "b"],
            },
        },
    },
]


def execute_demo_tool(name: str, arguments_json: str) -> dict[str, Any]:
    """执行演示工具并返回字典结果。"""
    handler = DEMO_TOOL_HANDLERS.get(name)
    if handler is None:
        return {"ok": False, "error": f"未知工具: {name}"}
    try:
        args = json.loads(arguments_json)
        if not isinstance(args, dict):
            return {"ok": False, "error": "工具参数必须是 JSON 对象"}
        return handler(**args)
    except (json.JSONDecodeError, TypeError, ValueError) as exc:
        return {"ok": False, "error": f"参数解析或调用失败: {exc}"}


# ============================================================
# 第二部分：LLM 协议接口与适配器（Mock + Real OpenAI）
# ============================================================


class ChatLLMProtocol(Protocol):
    """统一的模型调用协议，返回标准化的 assistant 消息字典。"""

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]: ...


class MultiStepMockLLM:
    """支持多步串联和并行工具调用的离线 Mock 模型，用于确定性测试 AgentLoop。"""

    def __init__(self, scripted_responses: list[dict[str, Any]]) -> None:
        self._responses = list(scripted_responses)
        self._call_index = 0

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        if self._call_index >= len(self._responses):
            return {"role": "assistant", "content": "（Mock 剧本已结束）"}
        resp = self._responses[self._call_index]
        self._call_index += 1
        return resp


class OpenAIChatAdapter:
    """将 OpenAI SDK 响应标准化为纯 dict 的适配器。"""

    def __init__(self, model: str | None = None) -> None:
        from openai import OpenAI

        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL") or None,
        )
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,  # type: ignore[arg-type]
            tools=tools,  # type: ignore[arg-type]
            tool_choice="auto",
        )
        msg = response.choices[0].message
        result: dict[str, Any] = {
            "role": "assistant",
            "content": msg.content,
        }
        if msg.tool_calls:
            result["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ]
        return result


# ============================================================
# 第三部分：AgentLoop 核心执行循环（请补全 TODO）
# ============================================================


@dataclass
class ToolCallTrace:
    """记录单次工具调用的可观测数据。"""

    step: int
    tool_call_id: str
    tool_name: str
    arguments_json: str
    output: dict[str, Any]
    duration_ms: float


@dataclass
class AgentRunResult:
    """AgentLoop 完整运行结果。"""

    final_answer: str
    steps_used: int
    finish_reason: str  # "completed" | "max_steps_reached"
    traces: list[ToolCallTrace] = field(default_factory=list)
    messages: list[dict[str, Any]] = field(default_factory=list)


class AgentLoop:
    """多轮工具调用循环控制器。"""

    def __init__(
        self,
        llm: ChatLLMProtocol,
        tool_schemas: list[dict[str, Any]],
        tool_executor: Callable[[str, str], dict[str, Any]],
        system_prompt: str = "你是一个严谨的购物与计算助手，必须通过工具查询数据并进行精确计算。",
        max_steps: int = 5,
    ) -> None:
        if max_steps < 1:
            raise ValueError("max_steps 必须 >= 1")
        self.llm = llm
        self.tool_schemas = tool_schemas
        self.tool_executor = tool_executor
        self.system_prompt = system_prompt
        self.max_steps = max_steps

    def run(self, user_query: str) -> AgentRunResult:
        """执行多轮工具调用循环，直到模型输出最终文本或达到 max_steps。"""
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_query},
        ]
        traces: list[ToolCallTrace] = []

        # TODO: 实现多轮循环逻辑
        # 提示：
        # for step in range(1, self.max_steps + 1):
        #   1. 调用 self.llm.chat(messages, self.tool_schemas) 获取 assistant_msg
        #   2. 将 assistant_msg 追加到 messages
        #   3. 读取 tool_calls = assistant_msg.get("tool_calls") or []
        #   4. 如果没有 tool_calls：
        #        返回 AgentRunResult(
        #            final_answer=assistant_msg.get("content") or "",
        #            steps_used=step,
        #            finish_reason="completed",
        #            traces=traces,
        #            messages=messages,
        #        )
        #   5. 如果有 tool_calls，遍历每一个 tc：
        #        - 取出 tc_id = tc["id"]，name = tc["function"]["name"]，args_json = tc["function"]["arguments"]
        #        - 使用 time.perf_counter() 测量执行 self.tool_executor(name, args_json) 的耗时（毫秒）
        #        - 构造 ToolCallTrace 并追加到 traces
        #        - 构造 {"role": "tool", "tool_call_id": tc_id, "content": json.dumps(output, ensure_ascii=False)}
        #          并追加到 messages
        # 循环结束后若仍未返回：
        #   返回 AgentRunResult(
        #       final_answer="已达到最大工具调用步数上限，任务已中止。",
        #       steps_used=self.max_steps,
        #       finish_reason="max_steps_reached",
        #       traces=traces,
        #       messages=messages,
        #   )
        _ = (time, traces)
        raise NotImplementedError("请完成 AgentLoop.run() 的多轮循环实现")


def build_parallel_then_calc_mock() -> MultiStepMockLLM:
    """构造一个 3 步剧本：第 1 步并行查商品价格和会员折扣 -> 第 2 步计算折后价 -> 第 3 步总结回复。"""
    return MultiStepMockLLM(
        [
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_1",
                        "type": "function",
                        "function": {
                            "name": "get_product_price",
                            "arguments": json.dumps({"product_name": "laptop"}),
                        },
                    },
                    {
                        "id": "call_2",
                        "type": "function",
                        "function": {
                            "name": "get_discount_rate",
                            "arguments": json.dumps({"member_level": "gold"}),
                        },
                    },
                ],
            },
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_3",
                        "type": "function",
                        "function": {
                            "name": "calculate_expression",
                            "arguments": json.dumps({"operation": "multiply", "a": 6999.0, "b": 0.85}),
                        },
                    }
                ],
            },
            {
                "role": "assistant",
                "content": "laptop 原价 6999 元，gold 会员享受 85 折，折后价为 5949.15 元。",
            },
        ]
    )


if __name__ == "__main__":
    print("=== Day 45 多工具调用循环自测 ===")
    # 完成 AgentLoop.run() 后取消下面注释进行验证：
    #
    # # 场景 1：多步 + 并行工具调用
    # mock_agent = AgentLoop(
    #     llm=build_parallel_then_calc_mock(),
    #     tool_schemas=DEMO_TOOL_SCHEMAS,
    #     tool_executor=execute_demo_tool,
    #     max_steps=5,
    # )
    # res = mock_agent.run("我是 gold 会员，买一台 laptop 折后多少钱？")
    # print("状态:", res.finish_reason, "使用步数:", res.steps_used)
    # print("最终回复:", res.final_answer)
    # for t in res.traces:
    #     print(f"  [Step {t.step}] {t.tool_name}({t.arguments_json}) -> {t.output} ({t.duration_ms:.2f}ms)")
    #
    # # 场景 2：max_steps 截断保护
    # limited_agent = AgentLoop(
    #     llm=build_parallel_then_calc_mock(),
    #     tool_schemas=DEMO_TOOL_SCHEMAS,
    #     tool_executor=execute_demo_tool,
    #     max_steps=1,
    # )
    # limited_res = limited_agent.run("我是 gold 会员，买一台 laptop 折后多少钱？")
    # assert limited_res.finish_reason == "max_steps_reached"
    # print("max_steps 截断测试通过:", limited_res.final_answer)
    #
    # # 场景 3：真实 API 连续多工具调用测试
    # if os.getenv("OPENAI_API_KEY"):
    #     real_agent = AgentLoop(
    #         llm=OpenAIChatAdapter(),
    #         tool_schemas=DEMO_TOOL_SCHEMAS,
    #         tool_executor=execute_demo_tool,
    #         max_steps=6,
    #     )
    #     real_res = real_agent.run("如果我是 silver 会员，买一个 monitor 和一个 keyboard 一共需要付多少钱？")
    #     print("\n[真实 API] 最终回复:", real_res.final_answer)
    #     print("[真实 API] 工具调用轨迹条数:", len(real_res.traces))
    print("请先完成 agent_loop.py 中的 TODO，再取消 __main__ 中的测试注释运行验证。")
