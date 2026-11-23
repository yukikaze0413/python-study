"""Day 44 练习：工具注册系统（ToolRegistry）与 Pydantic 参数验证。

任务清单：
1. 实现 ToolSpec.to_openai_schema()，使用 Pydantic model_json_schema() 自动导出工具 Schema。
2. 实现 ToolRegistry 的 register / get / list_names / get_openai_tools / dispatch 方法。
3. 定义 3 个工具的参数模型与处理函数，并注册到 ToolRegistry：
   - convert_temperature（温度单位换算）
   - get_current_time（获取指定时区当前时间）
   - text_stats（统计文本字数、词数、行数）
4. 验证正常调用、参数缺失、类型错误、非法 JSON、未知工具等边界情况，并可选对接真实 LLM 测试多工具选择。

运行方式：
    python tool_registry.py
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, ValidationError


# ============================================================
# 第一部分：统一数据结构（ToolResult & ToolSpec）
# ============================================================


@dataclass
class ToolResult:
    """统一的工具执行返回结构。"""

    ok: bool
    tool_name: str
    data: Any = None
    error: str | None = None

    def to_json(self) -> str:
        """序列化为 JSON 字符串，供回填至 LLM 的 tool 消息。"""
        return json.dumps(asdict(self), ensure_ascii=False)


@dataclass
class ToolSpec:
    """单个工具的元信息与执行函数绑定。"""

    name: str
    description: str
    args_model: type[BaseModel]
    handler: Callable[[Any], Any]

    def to_openai_schema(self) -> dict[str, Any]:
        """自动将 Pydantic 参数模型转换为 OpenAI Function Calling Tool Schema。"""
        # TODO: 实现 Schema 自动生成
        # 提示：
        # 1. 调用 self.args_model.model_json_schema() 获取原始 JSON Schema
        # 2. 移除顶层多余的 "title" 字段（使用 pop("title", None)）
        # 3. 返回 {"type": "function", "function": {"name": ..., "description": ..., "parameters": ...}}
        raise NotImplementedError("请完成 ToolSpec.to_openai_schema()")


# ============================================================
# 第二部分：ToolRegistry 工具注册中心
# ============================================================


class ToolRegistry:
    """集中管理所有工具的注册、Schema 导出、参数解析与安全分发。"""

    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(
        self,
        name: str,
        description: str,
        args_model: type[BaseModel],
        handler: Callable[[Any], Any],
    ) -> None:
        """注册一个新工具；若名称已存在则抛出 ValueError。"""
        # TODO: 实现工具注册逻辑
        # 提示：
        # 1. 校验 name 非空且不在 self._tools 中，重复注册时抛出 ValueError
        # 2. 构造 ToolSpec 并存入 self._tools[name]
        raise NotImplementedError("请完成 ToolRegistry.register()")

    def get(self, name: str) -> ToolSpec | None:
        """根据工具名获取 ToolSpec，不存在则返回 None。"""
        return self._tools.get(name)

    def list_names(self) -> list[str]:
        """返回所有已注册工具的名称列表。"""
        return list(self._tools.keys())

    def get_openai_tools(self) -> list[dict[str, Any]]:
        """导出全部已注册工具的 OpenAI Schema 列表。"""
        # TODO: 遍历 self._tools.values() 调用 spec.to_openai_schema()
        raise NotImplementedError("请完成 ToolRegistry.get_openai_tools()")

    @staticmethod
    def _format_validation_error(exc: ValidationError) -> str:
        """将 Pydantic ValidationError 压缩为简洁易读的错误摘要。"""
        # TODO: 遍历 exc.errors()，提取 loc 和 msg 拼接为一行或分号分隔的字符串
        # 示例输出: "参数校验失败: value -> Input should be a valid number; from_unit -> Field required"
        raise NotImplementedError("请完成 ToolRegistry._format_validation_error()")

    def dispatch(self, name: str, raw_arguments: str | dict[str, Any]) -> ToolResult:
        """解析参数、执行 Pydantic 校验并调用对应工具函数。

        注意：此方法不应向调用方抛出业务/校验异常，而应统一包装为 ToolResult(ok=False, ...)。
        """
        # TODO: 实现完整的分发流水线
        # 提示：
        # 1. 查找 spec = self.get(name)，不存在则返回 ToolResult(ok=False, tool_name=name, error=...)
        # 2. 如果 raw_arguments 是 str，用 json.loads 解析，捕获 json.JSONDecodeError
        # 3. 确认解析后的对象是 dict，否则返回错误 ToolResult
        # 4. 使用 spec.args_model.model_validate(parsed_args) 校验参数，捕获 ValidationError 并调用 _format_validation_error
        # 5. 调用 spec.handler(validated_args)，捕获一般 Exception 返回错误 ToolResult
        # 6. 成功时返回 ToolResult(ok=True, tool_name=name, data=output)
        raise NotImplementedError("请完成 ToolRegistry.dispatch()")


# ============================================================
# 第三部分：定义并注册 3 个实用工具
# ============================================================


class ConvertTemperatureArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    value: float = Field(..., description="待换算的温度数值")
    from_unit: Literal["C", "F", "K"] = Field(..., description="原始单位：C(摄氏)/F(华氏)/K(开尔文)")
    to_unit: Literal["C", "F", "K"] = Field(..., description="目标单位：C(摄氏)/F(华氏)/K(开尔文)")


def handle_convert_temperature(args: ConvertTemperatureArgs) -> dict[str, Any]:
    """温度换算工具处理函数。"""
    # TODO: 实现 C / F / K 任意两两互转（提示：先统一转为摄氏度 C，再转目标单位）
    # 边界提示：绝对零度校验（例如 K < 0 或 C < -273.15 时抛出 ValueError）
    raise NotImplementedError("请完成 handle_convert_temperature()")


class GetCurrentTimeArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tz_name: str = Field(
        default="Asia/Shanghai",
        description="IANA 时区名称，例如 'Asia/Shanghai'、'UTC'、'America/New_York'",
    )


def handle_get_current_time(args: GetCurrentTimeArgs) -> dict[str, Any]:
    """获取指定时区的当前时间。"""
    # TODO: 使用 ZoneInfo(args.tz_name) 或 timezone.utc 获取当前 ISO 格式时间并返回字典
    # 提示：Windows 环境下若未安装 tzdata 包可能导致 ZoneInfo 报 ZoneInfoNotFoundError，
    #       可提示安装 `pip install tzdata` 或对常见时区做兜底说明。
    _ = (datetime, timezone, ZoneInfo)
    raise NotImplementedError("请完成 handle_get_current_time()")


class TextStatsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, description="需要统计分析的文本内容")


def handle_text_stats(args: TextStatsArgs) -> dict[str, Any]:
    """统计文本字符数、非空白字符数、词数和行数。"""
    # TODO: 返回包含 char_count / non_space_char_count / word_count / line_count 的字典
    raise NotImplementedError("请完成 handle_text_stats()")


def create_default_registry() -> ToolRegistry:
    """创建并注册本周 Day 44 的 3 个示例工具。"""
    registry = ToolRegistry()
    # TODO: 使用 registry.register(...) 注册上述 3 个工具，写出清晰的 description
    return registry


def demo_llm_tool_selection(registry: ToolRegistry, queries: list[str]) -> None:
    """可选：使用真实 LLM API 测试模型对多个工具的自动选择效果。"""
    if not os.getenv("OPENAI_API_KEY"):
        print("[跳过] 未检测到 OPENAI_API_KEY，跳过真实模型选择测试。")
        return

    from openai import OpenAI

    client = OpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_BASE_URL") or None,
    )
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    tools = registry.get_openai_tools()

    for query in queries:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "你是一个工具助手，根据用户需求选择合适的工具。"},
                {"role": "user", "content": query},
            ],
            tools=tools,
            tool_choice="auto",
        )
        msg = resp.choices[0].message
        print(f"\n用户问题: {query}")
        if msg.tool_calls:
            for tc in msg.tool_calls:
                res = registry.dispatch(tc.function.name, tc.function.arguments)
                print(f"  -> 模型选择工具: {tc.function.name}({tc.function.arguments})")
                print(f"  -> 本地执行结果: {res.to_json()}")
        else:
            print(f"  -> 模型直接回复: {msg.content}")


if __name__ == "__main__":
    print("=== Day 44 ToolRegistry 与参数验证自测 ===")
    # 完成 TODO 后取消下面注释进行验证：
    # registry = create_default_registry()
    # print("已注册工具:", registry.list_names())
    # print("导出的 OpenAI Tools Schema:\n", json.dumps(registry.get_openai_tools(), ensure_ascii=False, indent=2))
    #
    # # 1. 正常调用测试
    # print("温度换算:", registry.dispatch("convert_temperature", '{"value": 100, "from_unit": "C", "to_unit": "F"}'))
    # print("文本统计:", registry.dispatch("text_stats", {"text": "Hello Agent\nHello Tool"}))
    # print("当前时间:", registry.dispatch("get_current_time", '{"tz_name": "UTC"}'))
    #
    # # 2. 异常与参数校验测试
    # print("未知工具:", registry.dispatch("delete_database", "{}"))
    # print("非法 JSON:", registry.dispatch("text_stats", "{bad json"))
    # print("缺少必填项:", registry.dispatch("convert_temperature", '{"value": 36.5}'))
    # print("非法枚举值:", registry.dispatch("convert_temperature", '{"value": 36.5, "from_unit": "X", "to_unit": "C"}'))
    # print("多余字段拦截:", registry.dispatch("text_stats", '{"text": "hi", "hack": 123}'))
    #
    # # 3. 可选真实 LLM 测试
    # demo_llm_tool_selection(
    #     registry,
    #     [
    #         "请把 98.6 华氏度转换成摄氏度",
    #         "统计一下这句话有多少字：AI Agent 正在改变软件开发方式。",
    #         "现在 UTC 时间是几点？",
    #     ],
    # )
    print("请先完成 tool_registry.py 中的 TODO，再取消 __main__ 中的测试注释运行验证。")
