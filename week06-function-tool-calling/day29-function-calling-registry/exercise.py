"""Day 29（第 6 周）动手练习：Function Calling 原理与计算器工具调用。

================================================================================
一、学习目标与业务背景
================================================================================
大语言模型（LLM）擅长自然语言理解与推理，但不擅长精确的多位数算术运算。
OpenAI Function Calling（Tool Calling）协议允许开发者把本地 Python 函数通过
JSON Schema 暴露给模型：模型根据用户意图决定是否调用工具、生成结构化参数，
由本地程序执行后再把结果以 `role="tool"` 消息回传给模型，最终由模型整合输出
自然语言答复。本练习带你亲手跑通完整的单轮 Function Calling 协议闭环。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖安装：
   - 离线 Mock 模式：仅需 Python 3.10+ 标准库，无需安装第三方包或 API Key。
   - 真实 API 模式：需安装 OpenAI SDK 并配置环境变量：
       pip install openai
2. 环境变量（仅 `use_mock=False` 真实调用时需要，Windows PowerShell）：
       $env:OPENAI_API_KEY = "sk-..."
       $env:OPENAI_BASE_URL = "https://api.openai.com/v1"   # 可选，支持兼容厂商
       $env:OPENAI_MODEL = "gpt-4o-mini"                    # 可选，默认 gpt-4o-mini
3. 运行命令（在当前目录执行）：
       python exercise.py

================================================================================
三、任务清单
================================================================================
1. 实现 `calculate()` 工具函数：支持 add / subtract / multiply / divide，处理除零与非法运算符。
2. 补全 `CALCULATOR_TOOL_SCHEMA`：按 OpenAI Function Calling JSON Schema 规范声明参数。
3. 实现 `execute_tool_call()`：安全解析模型返回的 JSON 参数字符串、校验字段并执行工具。
4. 实现 `run_single_turn()`：分别补全离线 Mock 模式与真实 OpenAI API 模式的单轮调用闭环。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `json.loads(s: str | bytes | bytearray, *, parse_float=None, ...) -> Any`
   - 参数说明：
     * `s` (`str | bytes | bytearray`): 待反序列化的 JSON 格式字符串（如模型生成的 `arguments`）。
   - 返回值：对应的 Python 对象（JSON 对象 -> `dict`，数组 -> `list`，数字 -> `int/float`）。
   - 常见异常 / 注意事项：
     * 语法非法（如截断 JSON、单引号）抛出 `json.JSONDecodeError`（`ValueError` 子类）。
     * 合法 JSON 可能是 `"hello"`、`123` 或 `[1, 2]`，解析后必须用 `isinstance(data, dict)` 校验！

2. `json.dumps(obj: Any, *, ensure_ascii: bool = True, indent: int | str | None = None, default=None) -> str`
   - 参数说明：
     * `obj` (`Any`): 待序列化的 Python 对象（如 `dict`）。
     * `ensure_ascii` (`bool`, 默认 `True`): 设为 `False` 以直接输出中文字符而非 `\\uXXXX` 转义。
     * `indent` (`int | str | None`, 默认 `None`): 美化缩进空格数，日志/调试打印可用 `indent=2`。
   - 返回值：JSON 字符串（`str`），用于填充 `role="tool"` 消息的 `content` 字段。
   - 常见异常 / 注意事项：遇到不可序列化对象（如 `set`/`datetime`）抛出 `TypeError`。

3. `float(x: int | float | str = 0.0) -> float` 与 `isinstance(obj, classinfo) -> bool`
   - 参数说明：`x` 为可转浮点数的数值或数字字符串。
   - 返回值：转换后的 `float`。
   - 常见异常 / 注意事项：
     * 传入非数字字符串抛出 `ValueError`，传入 `None`/`dict` 抛出 `TypeError`。
     * 陷阱：在 Python 中 `bool` 是 `int` 的子类，`isinstance(True, (int, float))` 为 `True` 且 `float(True) == 1.0`；
       若需严格拒绝布尔值，应额外判断 `not isinstance(x, bool)`。

4. `os.getenv(key: str, default: str | None = None) -> str | None`
   - 参数说明：`key` 为环境变量名；`default` 为未设置时的兜底返回值（默认 `None`）。
   - 返回值：环境变量字符串值或 `default`（注意若环境变量设为空字符串 `""`，返回 `""` 而非 `default`，
     因此常见写法 `os.getenv("OPENAI_BASE_URL") or None`）。

5. `dataclasses.dataclass(*, init: bool = True, repr: bool = True, eq: bool = True, frozen: bool = False)`
   - 参数说明：装饰器，自动为类生成 `__init__`、`__repr__`、`__eq__` 等样板方法。
   - 注意事项：用于本文件 `MockFunctionCall` / `MockToolCall` 等轻量数据结构定义。

6. `openai.OpenAI(*, api_key: str | None = None, base_url: str | None = None, timeout: float | None = None, max_retries: int = 2)`
   - 参数说明：
     * `api_key` (`str | None`): API 密钥，为 `None` 时自动读取 `OPENAI_API_KEY`。
     * `base_url` (`str | None`): 自定义 OpenAI 兼容服务端点 URL，为 `None` 时使用官方默认地址。
   - 返回值：`OpenAI` 客户端实例。
   - 常见异常：`api_key` 缺失时抛出 `openai.OpenAIError`。

7. `client.chat.completions.create(*, model: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None, tool_choice: str | dict[str, Any] = "auto", temperature: float | None = None) -> ChatCompletion`
   - 参数说明：
     * `model` (`str`): 模型名称，如 `"gpt-4o-mini"`。
     * `messages` (`list[dict]`): 对话消息历史列表，按顺序包含 `system` / `user` / `assistant` / `tool` 消息。
     * `tools` (`list[dict] | None`): OpenAI Function Calling Tool Schema 列表。
     * `tool_choice` (`"auto" | "none" | "required" | dict`): `"auto"` 表示由模型自行决定是否调用工具。
   - 返回值：`ChatCompletion` 对象，核心路径：
     * `msg = response.choices[0].message`（类型为 `ChatCompletionMessage`）
     * `msg.content` (`str | None`): 文本回复内容；触发工具调用时常为 `None`。
     * `msg.tool_calls` (`list[ChatCompletionMessageToolCall] | None`): 每项包含 `tc.id`、`tc.function.name`、`tc.function.arguments`（JSON 字符串）。
     * `msg.model_dump(exclude_none=True)` -> `dict[str, Any]`：转为纯字典以追加回 `messages`。
   - 常见异常 / 注意事项：
     * 每次 `assistant` 消息中若包含 `tool_calls`，紧随其后必须为每一个 `tc.id` 追加一条
       `{"role": "tool", "tool_call_id": tc.id, "content": "<JSON字符串>"}`，否则 API 会报 `400 BadRequestError`！
     * 网络/鉴权/限流错误分别对应 `APIConnectionError` / `AuthenticationError` / `RateLimitError`。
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
    """执行基础四则运算，并返回结构化结果字典（不向外抛出运算异常，统一用 ok 字段标识状态）。

    Args:
        operation (str): 运算类型，仅允许以下 4 个值之一：
            `"add"`（加法）、`"subtract"`（减法）、`"multiply"`（乘法）、`"divide"`（除法）。
        a (float): 第一个操作数（支持整数、浮点数或可转浮点数的数值，建议内部转为 `float`）。
        b (float): 第二个操作数（当 `operation == "divide"` 时不允许为 `0`）。

    Returns:
        dict[str, Any]: 结构化执行结果：
            - 成功示例: `{"ok": True, "operation": "multiply", "a": 12.0, "b": 3.0, "result": 36.0}`
            - 失败示例: `{"ok": False, "error": "除数不能为 0"}` 或 `{"ok": False, "error": "不支持的运算: power"}`

    Raises:
        本函数设计为工具处理器，预期捕获/拦截常见输入错误并返回 `{"ok": False, "error": ...}`，
        不直接抛出 `ZeroDivisionError` 或 `ValueError`。

    实现步骤与边界条件：
        1. 校验 `operation` 是否属于 `{"add", "subtract", "multiply", "divide"}`，不合法则返回 `ok=False`。
        2. 校验 `a`、`b` 非布尔值且可转为 `float`（捕获 `(TypeError, ValueError)` 返回 `ok=False`）。
        3. 当 `operation == "divide"` 且 `float(b) == 0.0` 时，返回 `{"ok": False, "error": "除数不能为 0"}`。
        4. 执行对应四则运算并返回包含 `ok`、`operation`、`a`、`b`、`result` 的字典。
    """
    # TODO: 实现加减乘除逻辑
    # 提示：
    # 1. 检查 operation 是否属于 {"add", "subtract", "multiply", "divide"}
    # 2. 当 operation == "divide" 且 b == 0 时，返回 {"ok": False, "error": "..."}
    # 3. 建议把 a 和 b 转为 float 计算，避免类型问题（注意排除 bool 类型）
    raise NotImplementedError("请完成 calculate() 函数的实现")


# TODO: 补全符合 OpenAI Function Calling 规范的计算器 Tool Schema
# Schema 编写规范与校验要点：
# - 顶层结构必须为: {"type": "function", "function": {"name": ..., "description": ..., "parameters": ...}}
# - function.name 必须与本地工具名完全一致："calculate"
# - function.description 需用清晰语义告诉模型何时调用（例如“执行精确的四则数学运算...”），不可留空
# - parameters.properties 需声明 3 个字段：
#     * "operation": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"], "description": "..."}
#     * "a": {"type": "number", "description": "..."}
#     * "b": {"type": "number", "description": "..."}
# - parameters.required 必须列出全部 3 个必填参数：["operation", "a", "b"]
# - additionalProperties: False 可提示模型不要臆造未定义字段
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
    """解析模型传入的 JSON 参数字符串并执行对应本地工具，返回 JSON 字符串结果。

    Args:
        tool_name (str): 模型请求调用的工具名称（本练习仅支持 `"calculate"`）。
        arguments_json (str): 模型生成的 JSON 参数字符串，
            例如 `'{"operation": "multiply", "a": 6, "b": 7}'`。

    Returns:
        str: 使用 `json.dumps(..., ensure_ascii=False)` 序列化后的 JSON 字符串，
            直接用于回填 `{"role": "tool", "tool_call_id": ..., "content": <此处返回值>}`。
            - 成功示例: `'{"ok": true, "operation": "multiply", "a": 6.0, "b": 7.0, "result": 42.0}'`
            - 失败示例: `'{"ok": false, "error": "未知工具: foo"}'`

    Raises:
        不向外抛出解析或执行异常；所有非法工具名、非法 JSON、参数缺失与类型错误均应转换为
        `{"ok": False, "error": "..."}` 的 JSON 字符串返回给模型，方便模型自我纠正。

    实现步骤与边界条件：
        1. 若 `tool_name != "calculate"`，直接返回 `{"ok": False, "error": f"未知工具: {tool_name}"}` 的 JSON。
        2. 使用 `json.loads(arguments_json)` 解析参数；捕获 `json.JSONDecodeError`（以及 `TypeError`）返回错误 JSON。
        3. 检查 `isinstance(parsed, dict)`；若模型返回了数组或标量（如 `"[1, 2]"`），返回错误 JSON。
        4. 检查 `"operation"`、`"a"`、`"b"` 三个必填键是否均存在于 `parsed` 中，缺失则返回明确报错。
        5. 调用 `calculate(parsed["operation"], parsed["a"], parsed["b"])`，用
           `json.dumps(result, ensure_ascii=False)` 返回最终字符串。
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
    """运行一次完整的单轮 Function Calling 流程（用户提问 -> 模型决策 -> 工具执行 -> 最终回复）。

    Args:
        user_query (str): 用户自然语言提问，例如 `"请帮我计算 12345.6 乘以 78.9"`。
        use_mock (bool, optional): 是否使用本地 `mock_llm_chat` 离线模拟模型。默认为 `True`；
            设为 `False` 时调用真实 OpenAI 兼容 API（需配置 `OPENAI_API_KEY`）。

    Returns:
        str: 模型生成的最终自然语言回复文本（若 `content` 为 `None` 则返回 `""`）。

    Raises:
        openai.OpenAIError: 仅在 `use_mock=False` 且 API Key 缺失、网络异常或请求格式不合法时可能抛出。

    实现步骤与边界条件：
        - **Mock 模式 (`use_mock=True`)**：
          1. 调用 `mock_llm_chat(messages, tools)` 得到首轮 `assistant_msg`（`dict`）。
          2. 若 `assistant_msg.get("tool_calls")` 为空或不存在，直接返回 `assistant_msg.get("content") or ""`。
          3. 若存在 `tool_calls`：
             a) 先把 `assistant_msg` 原样 `append` 到 `messages`；
             b) 遍历每条 `tc`，取出 `tc["id"]`、`tc["function"]["name"]`、`tc["function"]["arguments"]`；
             c) 调用 `execute_tool_call(name, arguments)` 获取 JSON 字符串结果；
             d) 追加 `{"role": "tool", "tool_call_id": tc["id"], "content": tool_output}` 到 `messages`；
             e) 再次调用 `mock_llm_chat(messages, tools)` 并返回最终的 `content` 字符串。
        - **真实 API 模式 (`use_mock=False`)**：
          1. 调用 `client.chat.completions.create(model=model, messages=messages, tools=tools, tool_choice="auto")`。
          2. 读取 `first_msg = response.choices[0].message`。
          3. 若 `not first_msg.tool_calls`，直接返回 `first_msg.content or ""`。
          4. 若有 `tool_calls`，先把 `first_msg.model_dump(exclude_none=True)` 追加到 `messages`，
             遍历每个 `tc`（访问 `tc.id`、`tc.function.name`、`tc.function.arguments`）执行并追加 `role="tool"` 消息。
          5. 发起第二次 `client.chat.completions.create(model=model, messages=messages, tools=tools)` 并返回最终 `content or ""`。
        - **关键协议坑点**：不要漏掉追加首轮 `assistant` 消息，也不要填错 `tool_call_id`，否则真实 API 会报错。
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
    print("=== Day 29 Function Calling 基础测试 ===")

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
