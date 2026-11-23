"""Day 43 练习：Function Calling 原理与计算器工具调用。

任务清单：
1. 实现 calculate() 工具函数，支持 add / subtract / multiply / divide，并处理除零和非法运算符。
2. 补全 CALCULATOR_TOOL_SCHEMA，使其符合 OpenAI Function Calling 协议。
3. 实现 execute_tool_call()，安全解析 JSON 参数并执行对应工具。
4. 实现 run_single_turn()，跑通“用户提问 -> 模型决策 -> 本地执行 -> 回传 tool 消息 -> 最终回复”流程。

运行方式：
    python exercise.py
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any


# ============================================================
# 第一部分：工具函数与 Tool Schema 定义
# ============================================================


def calculate(operation: str, a: float, b: float) -> dict[str, Any]:
    """执行基础四则运算，并返回结构化结果字典。

    Args:
        operation: 运算类型，可选值为 "add", "subtract", "multiply", "divide"。
        a: 第一个操作数。
        b: 第二个操作数。

    Returns:
        成功示例: {"ok": True, "operation": "multiply", "a": 12, "b": 3, "result": 36.0}
        失败示例: {"ok": False, "error": "除数不能为 0"}
    """
    # TODO: 实现加减乘除逻辑
    # 提示：
    # 1. 检查 operation 是否属于 {"add", "subtract", "multiply", "divide"}
    # 2. 当 operation == "divide" 且 b == 0 时，返回 {"ok": False, "error": "..."}
    # 3. 建议把 a 和 b 转为 float 计算，避免类型问题
    raise NotImplementedError("请完成 calculate() 函数的实现")


# TODO: 补全符合 OpenAI Function Calling 规范的计算器 Tool Schema
# 提示：
# - 顶层结构: {"type": "function", "function": {"name": ..., "description": ..., "parameters": ...}}
# - name 必须为 "calculate"
# - parameters 中使用 enum 约束 operation，使用 number 定义 a 和 b，并声明 required
CALCULATOR_TOOL_SCHEMA: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "calculate",
        "description": "",  # TODO: 填写清晰的工具描述，告诉模型何时应该调用计算器
        "parameters": {
            "type": "object",
            "properties": {
                # TODO: 定义 operation, a, b 三个参数
            },
            "required": [],  # TODO: 填写必填参数列表
            "additionalProperties": False,
        },
    },
}


# ============================================================
# 第二部分：工具参数解析与本地执行
# ============================================================


def execute_tool_call(tool_name: str, arguments_json: str) -> str:
    """解析模型传入的 JSON 参数字符串并执行对应本地工具。

    Args:
        tool_name: 模型请求调用的工具名。
        arguments_json: 模型生成的 JSON 参数字符串。

    Returns:
        序列化后的 JSON 字符串，供回填到 role="tool" 消息的 content 字段。
    """
    # TODO: 实现工具分发与参数解析
    # 提示：
    # 1. 如果 tool_name != "calculate"，返回 {"ok": False, "error": f"未知工具: {tool_name}"} 的 JSON 字符串
    # 2. 使用 json.loads(arguments_json) 解析参数，捕获 json.JSONDecodeError
    # 3. 校验解析结果是否为 dict，以及必填键 operation/a/b 是否齐全
    # 4. 调用 calculate(...)，使用 json.dumps(result, ensure_ascii=False) 返回结果
    raise NotImplementedError("请完成 execute_tool_call() 函数的实现")


# ============================================================
# 第三部分：离线 Mock 辅助类（用于无 API Key 时测试消息流转）
# ============================================================


@dataclass
class MockFunctionCall:
    name: str
    arguments: str


@dataclass
class MockToolCall:
    id: str
    function: MockFunctionCall
    type: str = "function"


def mock_llm_chat(messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
    """极简本地模拟模型，用于离线验证单轮 Function Calling 协议流转。"""
    last_msg = messages[-1]
    if last_msg["role"] == "user":
        content = str(last_msg.get("content", ""))
        if "乘" in content or "*" in content:
            return {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_mock_001",
                        "type": "function",
                        "function": {
                            "name": "calculate",
                            "arguments": json.dumps(
                                {"operation": "multiply", "a": 12345.6, "b": 78.9}
                            ),
                        },
                    }
                ],
            }
        return {
            "role": "assistant",
            "content": "这是一个普通对话回复，无需调用任何外部工具。",
        }

    if last_msg["role"] == "tool":
        tool_result = json.loads(last_msg["content"])
        if tool_result.get("ok"):
            return {
                "role": "assistant",
                "content": f"根据计算器工具的精确结果，答案是 {tool_result['result']}。",
            }
        return {
            "role": "assistant",
            "content": f"计算失败，工具返回错误：{tool_result.get('error')}",
        }

    return {"role": "assistant", "content": "无法处理当前消息状态。"}


# ============================================================
# 第四部分：单轮 Function Calling 闭环
# ============================================================


def run_single_turn(user_query: str, use_mock: bool = True) -> str:
    """运行一次完整的单轮 Function Calling 流程。

    Args:
        user_query: 用户自然语言输入。
        use_mock: True 时使用本地 mock_llm_chat；False 时调用真实 OpenAI 兼容 API。

    Returns:
        模型生成的最终自然语言回复。
    """
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": "你是一个严谨的助手。当涉及精确数值计算时，请调用 calculate 工具，不要心算。",
        },
        {"role": "user", "content": user_query},
    ]
    tools = [CALCULATOR_TOOL_SCHEMA]

    if use_mock:
        # TODO: 完成 Mock 模式下的完整闭环
        # 提示：
        # 1. 调用 mock_llm_chat(messages, tools) 获取第一轮响应 assistant_msg
        # 2. 判断 assistant_msg.get("tool_calls") 是否非空
        # 3. 若为空，直接返回 assistant_msg.get("content", "")
        # 4. 若非空：
        #    a) 将 assistant_msg 追加进 messages
        #    b) 遍历每个 tool_call，取出 tool_call["id"]、name、arguments
        #    c) 调用 execute_tool_call(name, arguments) 获得 tool_output
        #    d) 将 {"role": "tool", "tool_call_id": ..., "content": tool_output} 追加进 messages
        #    e) 再次调用 mock_llm_chat(messages, tools) 获取最终回答并返回 content
        raise NotImplementedError("请完成 Mock 模式下的单轮工具调用闭环")

    # 真实 API 模式（需要配置环境变量 OPENAI_API_KEY，可选 OPENAI_BASE_URL / OPENAI_MODEL）
    from openai import OpenAI

    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL") or None,
    )
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # TODO: 完成真实 OpenAI API 模式下的单轮工具调用闭环
    # 提示：
    # 1. 调用 client.chat.completions.create(model=model, messages=messages, tools=tools, tool_choice="auto")
    # 2. 检查 response.choices[0].message.tool_calls
    # 3. 若有 tool_calls，先把 message.model_dump(exclude_none=True) 追加到 messages
    # 4. 逐个执行 execute_tool_call() 并追加 role="tool" 消息
    # 5. 发起第二次 chat.completions.create(...) 并返回最终文本 content
    _ = (client, model)
    raise NotImplementedError("请完成真实 API 模式下的单轮工具调用闭环")


if __name__ == "__main__":
    print("=== Day 43 Function Calling 基础测试 ===")

    # 1. 测试 Schema 基本结构
    assert CALCULATOR_TOOL_SCHEMA["function"]["name"] == "calculate"
    print("[检查] Schema 名称正确")

    # 2. 测试本地 calculate 与 execute_tool_call（完成 TODO 后取消下面注释验证）
    # print("加法:", calculate("add", 10, 25))
    # print("除零:", calculate("divide", 10, 0))
    # print("执行工具:", execute_tool_call("calculate", '{"operation": "multiply", "a": 6, "b": 7}'))

    # 3. 测试 Mock 模式完整闭环
    # print("Mock 计算问答:", run_single_turn("请帮我计算 12345.6 乘以 78.9", use_mock=True))
    # print("Mock 普通问答:", run_single_turn("什么是 Function Calling？", use_mock=True))

    # 4. 配置好 OPENAI_API_KEY 后，测试真实模型
    # if os.getenv("OPENAI_API_KEY"):
    #     print("真实 API 计算问答:", run_single_turn("请帮我计算 12345.6 乘以 78.9", use_mock=False))
    #     print("真实 API 普通问答:", run_single_turn("用一句话解释 Python 的 list 和 tuple 区别", use_mock=False))
    print("请先完成 exercise.py 中的 TODO，然后取消 __main__ 中的测试注释运行验证。")
