"""Day 30（第 6 周）动手练习：多工具调用循环（Multi-Tool Calling Loop）。

================================================================================
一、学习目标与业务背景
================================================================================
真实业务问题往往无法靠单次工具调用解决。例如“我是 gold 会员，买一台 laptop 折后
多少钱？”需要模型先并行查询商品单价与会员折扣，再把两项结果输入计算器算出折后价，
最后汇总回复。这就是 Agent 的核心执行引擎——多轮工具调用循环（ReAct / Tool Loop）。
本练习聚焦循环控制本身：并行 tool_calls 处理、跨轮串联执行、单步耗时追踪与
`max_steps` 防死循环熔断。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖安装：
   - 离线 Mock 剧本模式：仅需 Python 3.10+ 标准库，无需 API Key。
   - 真实 API 模式（可选）：
       pip install openai
2. 环境变量（仅测试场景 3 真实模型时需要，Windows PowerShell）：
       $env:OPENAI_API_KEY = "sk-..."
       $env:OPENAI_BASE_URL = "https://api.openai.com/v1"
       $env:OPENAI_MODEL = "gpt-4o-mini"
3. 运行命令（在当前目录执行）：
       python agent_loop.py

================================================================================
三、任务清单
================================================================================
1. 阅读并理解已提供的演示工具集（`get_product_price`、`get_discount_rate`、`calculate_expression`）
   及 `ChatLLMProtocol` / `MultiStepMockLLM` / `OpenAIChatAdapter` 适配器设计。
2. 实现 `AgentLoop.run()` 的完整多轮工具调用循环：
   - 支持单轮多个并行 `tool_calls` 逐一执行并回填对应 `tool_call_id`
   - 支持跨轮串联调用，直至模型不再请求工具并输出最终文本
   - 使用 `time.perf_counter()` 记录每步工具耗时与 `ToolCallTrace`
   - 达到 `max_steps` 时安全终止并返回 `finish_reason="max_steps_reached"`
3. 取消 `__main__` 中的测试注释，跑通并行+串联、max_steps 截断、真实 API 三个场景。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `typing.Protocol`
   - 作用：定义结构化子类型接口（如 `ChatLLMProtocol`）。任何实现了相同签名
     `chat(self, messages, tools) -> dict[str, Any]` 的类（如 `MultiStepMockLLM` 和
     `OpenAIChatAdapter`）无需显式继承即可通过类型检查并替换注入，便于解耦测试。

2. `dataclasses.dataclass` 与 `dataclasses.field(*, default=..., default_factory: Callable[[], T] = ...)`
   - 参数说明：
     * `default_factory` (`Callable[[], T]`): 为 `list`/`dict`/`set` 等可变类型提供惰性工厂
       （如 `field(default_factory=list)`），防止所有实例共享同一个列表对象！
   - 注意事项：在 dataclass 中直接写 `traces: list = []` 会抛出 `ValueError`。

3. `time.perf_counter() -> float`
   - 参数说明：无参数。
   - 返回值：高分辨率单调递增时钟读数（单位：秒，`float`），不受系统时间回调影响。
   - 典型用法：
       `t0 = time.perf_counter()`
       `output = self.tool_executor(name, args_json)`
       `duration_ms = round((time.perf_counter() - t0) * 1000, 2)`

4. `json.dumps(obj: Any, *, ensure_ascii: bool = True) -> str` 与 `json.loads(s: str) -> Any`
   - 参数说明：`ensure_ascii=False` 保留中文商品/错误信息原文。
   - 返回值：供填充 `{"role": "tool", "tool_call_id": tc_id, "content": ...}` 的 JSON 字符串。
   - 注意事项：`role="tool"` 的 `content` 字段必须是 `str`，不能直接放 Python `dict`！

5. `collections.abc.Callable[[ArgType1, ArgType2], ReturnType]`
   - 作用：标注函数/可调用对象类型。例如 `tool_executor: Callable[[str, str], dict[str, Any]]`
     表示接收 `(tool_name, arguments_json)` 并返回结果字典的执行函数。

6. `range(start: int, stop: int, step: int = 1)`
   - 典型用法：`for step in range(1, self.max_steps + 1):` 使 `step` 为直观的 1-based 步数
     （第 1 步、第 2 步……第 `max_steps` 步），方便记录 `ToolCallTrace.step` 和 `steps_used`。

7. `openai.OpenAI` 与 `client.chat.completions.create(model=..., messages=..., tools=..., tool_choice="auto")`
   - 返回值：`response.choices[0].message`（已由 `OpenAIChatAdapter.chat()` 标准化为纯字典
     `{"role": "assistant", "content": ..., "tool_calls": [...]}`）。
   - 注意事项：当某轮产生多个并行 `tool_calls` 时，必须先追加一条 `assistant` 消息，
     再按顺序为**每一个** `tc["id"]` 追加对应的 `role="tool"` 消息，缺一不可。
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
        """执行多轮工具调用循环，直到模型输出最终文本或达到 max_steps 上限。

        Args:
            user_query (str): 用户自然语言提问，例如 `"我是 gold 会员，买一台 laptop 折后多少钱？"`。

        Returns:
            AgentRunResult: 包含完整执行结果的 dataclass：
                - `final_answer` (`str`): 最终自然语言回答（或达到上限时的兜底提示语）。
                - `steps_used` (`int`): 实际调用 LLM 的轮数（`1 <= steps_used <= self.max_steps`）。
                - `finish_reason` (`str`): `"completed"`（正常完成）或 `"max_steps_reached"`（步数熔断）。
                - `traces` (`list[ToolCallTrace]`): 按执行顺序记录的每次工具调用轨迹与毫秒耗时。
                - `messages` (`list[dict[str, Any]]`): 完整对话消息历史（含 system / user / assistant / tool）。

        Raises:
            Exception: 若底层 `self.llm.chat()` 抛出网络或鉴权异常将向上传播（本练习聚焦循环控制，
                异常隔离与事务回滚将在 Day 33 完整助手中实现）。

        实现步骤与边界条件：
            1. 循环 `for step in range(1, self.max_steps + 1):`：
               a) 调用 `assistant_msg = self.llm.chat(messages, self.tool_schemas)`；
               b) 将 `assistant_msg` 追加到 `messages`；
               c) 读取 `tool_calls = assistant_msg.get("tool_calls") or []`；
               d) **终止分支**：若 `not tool_calls`，直接返回 `AgentRunResult`
                  （`final_answer=assistant_msg.get("content") or ""`, `steps_used=step`,
                  `finish_reason="completed"`, `traces=traces`, `messages=messages`）；
               e) **工具分支**：遍历 `tool_calls` 中每条 `tc`（支持同一轮并行多个调用）：
                  - 提取 `tc_id = tc["id"]`、`name = tc["function"]["name"]`、`args_json = tc["function"]["arguments"]`；
                  - 用 `time.perf_counter()` 测量 `output = self.tool_executor(name, args_json)` 的耗时（毫秒）；
                  - 构造 `ToolCallTrace(...)` 追加到 `traces`；
                  - 追加 `{"role": "tool", "tool_call_id": tc_id, "content": json.dumps(output, ensure_ascii=False)}`
                    到 `messages`。
            2. **步数熔断分支**：若 `for` 循环自然结束仍未返回，说明在第 `max_steps` 步模型仍在请求工具，
               返回 `finish_reason="max_steps_reached"`、`steps_used=self.max_steps` 的 `AgentRunResult`。
            3. **边界注意**：`assistant_msg.get("content")` 在触发工具调用时为 `None`，直接回答时也可能为 `None`，
               因此建议用 `assistant_msg.get("content") or ""` 兜底为空字符串。
        """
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
    print("=== Day 30 多工具调用循环自测 ===")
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
