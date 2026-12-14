"""Day 29（第 6 周）动手练习：工具注册系统（ToolRegistry）与 Pydantic 参数验证。

================================================================================
一、学习目标与业务背景
================================================================================
手写 JSON Schema 既繁琐又容易与 Python 函数签名脱节，且模型传回的参数往往存在
缺失字段、类型错乱、枚举越界或臆造多余字段等问题。本练习构建一个生产风格的
`ToolRegistry` 工具注册中心：以 Pydantic `BaseModel` 作为单一事实来源（Single
Source of Truth），自动导出 OpenAI Function Calling Schema，并在执行前完成
JSON 解析、强类型校验、友好错误格式化与异常隔离。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖安装：
       pip install pydantic tzdata
       pip install openai          # 可选，仅在运行 demo_llm_tool_selection() 时需要
   注：Windows 环境下 Python 标准库 `zoneinfo` 不自带系统时区数据库，必须安装
   `tzdata` 包，否则 `ZoneInfo("Asia/Shanghai")` 会抛出 `ZoneInfoNotFoundError`。
2. 环境变量（可选，用于真实 LLM 多工具选择演示，Windows PowerShell）：
       $env:OPENAI_API_KEY = "sk-..."
       $env:OPENAI_BASE_URL = "https://api.openai.com/v1"
       $env:OPENAI_MODEL = "gpt-4o-mini"
3. 运行命令（在当前目录执行）：
       python tool_registry.py

================================================================================
三、任务清单
================================================================================
1. 实现 `ToolSpec.to_openai_schema()`：利用 Pydantic `model_json_schema()` 自动导出 OpenAI Schema。
2. 实现 `ToolRegistry` 核心方法：`register()`、`get_openai_tools()`、`_format_validation_error()`、`dispatch()`。
3. 实现 3 个实用工具处理函数：`handle_convert_temperature()`、`handle_get_current_time()`、`handle_text_stats()`。
4. 在 `create_default_registry()` 中注册上述 3 个工具，并在 `__main__` 中验证全部正常与异常边界场景。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `pydantic.BaseModel.model_json_schema(by_alias: bool = True, ref_template: str = '#/$defs/{model}') -> dict[str, Any]`
   - 参数说明：类方法（直接在模型类 `self.args_model` 上调用），`by_alias` 控制字段名是否使用别名。
   - 返回值：标准 JSON Schema 字典，通常包含 `type`、`properties`、`required`、`additionalProperties` 以及顶层 `title`。
   - 注意事项：导出给 OpenAI `function.parameters` 时，建议 `schema.pop("title", None)` 清理多余的顶层 `title`。

2. `pydantic.BaseModel.model_validate(obj: Any, *, strict: bool | None = None, from_attributes: bool | None = None) -> Self`
   - 参数说明：
     * `obj` (`dict[str, Any]`): 解析后的参数字典。
     * `strict` (`bool | None`): 为 `True` 时禁止隐式类型转换（如 `"100"` -> `100.0`）；默认 `None` 允许合理转换。
   - 返回值：校验通过的 `BaseModel` 实例，可直接通过属性访问字段（如 `args.value`）。
   - 常见异常：校验失败抛出 `pydantic.ValidationError`。

3. `pydantic.ConfigDict(*, extra: Literal["allow", "ignore", "forbid"] | None = None, ...)`
   - 参数说明：`extra="forbid"` 表示拒绝模型臆造的任何未声明字段（强烈推荐用于 Agent 工具入参防呆）。
   - 注意事项：配合 `model_config = ConfigDict(extra="forbid")` 会同时在 JSON Schema 中自动生成 `"additionalProperties": false`。

4. `pydantic.Field(default: Any = PydanticUndefined, *, description: str | None = None, min_length: int | None = None, ge: float | None = None, le: float | None = None)`
   - 参数说明：
     * 首个位置参数传 `...`（`Ellipsis`）表示必填字段；传具体值表示默认值。
     * `description` (`str`): 会直接写入 JSON Schema，作为给 LLM 的参数提示词！
     * `min_length` / `ge` / `le`: 字符串最小长度 / 数值下界 / 数值上界约束。

5. `pydantic.ValidationError.errors(*, include_url: bool = True, include_context: bool = True) -> list[ErrorDetails]`
   - 返回值：错误明细字典列表，每条记录常用键：
     * `err["loc"]` (`tuple[str | int, ...]`): 出错字段路径，例如 `("value",)`，可用 `".".join(map(str, err["loc"]))` 拼接。
     * `err["msg"]` (`str`): 人类可读的错误原因，如 `"Field required"`。
     * `err["type"]` (`str`): 错误类型编码，如 `"extra_forbidden"`、`"literal_error"`。

6. `typing.Literal[v1, v2, ...]`
   - 作用：限定字段只能取列举的字面量之一（如 `Literal["C", "F", "K"]`），Pydantic 会自动将其映射为 JSON Schema 的 `enum`。

7. `dataclasses.asdict(obj: Any) -> dict[str, Any]`
   - 参数说明：`obj` 为 dataclass 实例（如 `ToolResult`）。
   - 返回值：递归转换后的普通 `dict`，配合 `json.dumps(..., ensure_ascii=False)` 序列化。

8. `zoneinfo.ZoneInfo(key: str)`、`datetime.datetime.now(tz: tzinfo | None = None)` 与 `datetime.timezone.utc`
   - 参数说明：
     * `key` (`str`): IANA 时区名称，如 `"Asia/Shanghai"`、`"UTC"`、`"America/New_York"`。
     * `datetime.now(tz)`: 返回带时区信息（timezone-aware）的当前时间对象。
     * `dt.isoformat(timespec: str = "auto") -> str`: 输出 ISO-8601 字符串，如 `"2027-01-01T12:00:00+08:00"`。
   - 常见异常 / 注意事项：
     * 非法时区名或 Windows 缺少 `tzdata` 包会抛出 `zoneinfo.ZoneInfoNotFoundError`（`KeyError` 子类）。
     * 对 `"UTC"` / `"utc"` 可直接兼容 `timezone.utc`，提升鲁棒性。

9. `json.loads(s: str) -> Any` & `json.dumps(obj: Any, *, ensure_ascii: bool = True, indent: int | None = None) -> str`
   - 注意事项：`dispatch()` 同时接受 `raw_arguments: str | dict[str, Any]`，需先判断 `isinstance(raw_arguments, str)` 再决定是否调用 `json.loads()`。

10. `str.split(sep=None)` / `str.splitlines()` / `str.isspace()`
    - `text.split()`（不传参数）按任意连续空白符分词并自动忽略首尾空白；
    - `text.splitlines()` 按换行符拆行（兼容 `\\n` / `\\r\\n`），空文本返回 `[]`；
    - `sum(1 for ch in text if not ch.isspace())` 统计非空白字符数。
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
        """自动将 Pydantic 参数模型转换为 OpenAI Function Calling Tool Schema。

        Returns:
            dict[str, Any]: 标准 OpenAI Function Calling 工具定义字典，格式为：
                ```python
                {
                    "type": "function",
                    "function": {
                        "name": self.name,
                        "description": self.description,
                        "parameters": { ... },  # 不含顶层 "title"
                    },
                }
                ```

        Raises:
            无预期异常（假设 `self.args_model` 是合法的 `pydantic.BaseModel` 子类）。

        实现步骤与边界条件：
            1. 调用 `parameters = self.args_model.model_json_schema()` 获取原始 JSON Schema 字典。
            2. 使用 `parameters.pop("title", None)` 移除顶层多余的 `"title"` 字段（避免污染模型提示词）。
            3. 按 OpenAI 协议组装并返回 `{"type": "function", "function": {...}}`。
        """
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
        """注册一个新工具到注册中心；若名称为空或已存在则抛出 ValueError。

        Args:
            name (str): 工具唯一标识符（如 `"convert_temperature"`），去除首尾空白后不能为空。
            description (str): 工具用途说明，直接提供给 LLM 决策使用，建议明确输入输出场景。
            args_model (type[BaseModel]): 继承自 `pydantic.BaseModel` 的参数校验模型类。
            handler (Callable[[Any], Any]): 接收校验后的 `args_model` 实例并返回结果的执行函数。

        Returns:
            None

        Raises:
            ValueError: 当 `name` 为空/纯空白，或 `name` 已存在于 `self._tools` 中时抛出。

        实现步骤与边界条件：
            1. 校验 `name` 是否非空（如 `not name or not name.strip()`），非法时 `raise ValueError(...)`。
            2. 检查 `name in self._tools`，若重复注册则 `raise ValueError(f"工具 '{name}' 已存在")`。
            3. 构造 `ToolSpec(name=name, description=description, args_model=args_model, handler=handler)`
               并写入 `self._tools[name]`。
        """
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
        """导出全部已注册工具的 OpenAI Function Calling Schema 列表。

        Returns:
            list[dict[str, Any]]: 与注册顺序一致的 OpenAI Tool Schema 列表；无工具时返回 `[]`。

        实现步骤与边界条件：
            1. 遍历 `self._tools.values()`，对每个 `spec` 调用 `spec.to_openai_schema()`。
            2. 返回生成的列表（可直接传给 OpenAI API 的 `tools=` 参数）。
        """
        # TODO: 遍历 self._tools.values() 调用 spec.to_openai_schema()
        raise NotImplementedError("请完成 ToolRegistry.get_openai_tools()")

    @staticmethod
    def _format_validation_error(exc: ValidationError) -> str:
        """将 Pydantic ValidationError 压缩为简洁易读的单行错误摘要，供回传给 LLM 自我纠错。

        Args:
            exc (ValidationError): Pydantic `model_validate()` 抛出的校验异常对象。

        Returns:
            str: 简洁可读的错误摘要字符串。
                示例: `"参数校验失败: value -> Input should be a valid number; from_unit -> Field required"`

        实现步骤与边界条件：
            1. 调用 `exc.errors()` 获取错误列表；每条 `err` 包含 `err["loc"]`（元组）与 `err["msg"]`（字符串）。
            2. 用 `".".join(str(part) for part in err.get("loc", ()))` 格式化字段路径（若 `loc` 为空可用 `"<root>"`）。
            3. 用 `"; "` 拼接各条错误并加上 `"参数校验失败: "` 前缀返回。
        """
        # TODO: 遍历 exc.errors()，提取 loc 和 msg 拼接为一行或分号分隔的字符串
        # 示例输出: "参数校验失败: value -> Input should be a valid number; from_unit -> Field required"
        raise NotImplementedError("请完成 ToolRegistry._format_validation_error()")

    def dispatch(self, name: str, raw_arguments: str | dict[str, Any]) -> ToolResult:
        """解析参数、执行 Pydantic 校验并调用对应工具函数，统一返回 ToolResult。

        Args:
            name (str): 请求调用的工具名称（如 `"convert_temperature"`）。
            raw_arguments (str | dict[str, Any]): 模型返回的 JSON 参数字符串（如 `'{"text": "hi"}'`）
                或已解析的参数字典（如 `{"text": "hi"}`）。

        Returns:
            ToolResult: 统一执行结果对象：
                - 成功: `ToolResult(ok=True, tool_name=name, data=<handler返回值>, error=None)`
                - 失败: `ToolResult(ok=False, tool_name=name, data=None, error="<明确错误原因>")`

        Raises:
            不向调用方抛出业务/解析/校验异常！所有异常均应在内部捕获并包装为 `ToolResult(ok=False, ...)`，
            确保 Agent 循环不会因单次工具错误崩溃。

        实现步骤与边界条件：
            1. 查找 `spec = self.get(name)`；若为 `None`，返回 `ToolResult(ok=False, tool_name=name, error=f"未知工具: {name}")`。
            2. 若 `isinstance(raw_arguments, str)`：调用 `json.loads(raw_arguments)`，捕获 `json.JSONDecodeError` 返回错误结果。
               （边界：若传入空字符串 `""` 或非法 JSON `"{bad"` 均会被拦截）。
            3. 校验解析后的 `parsed_args` 必须是 `dict`（`isinstance(parsed_args, dict)`），否则返回错误结果。
            4. 调用 `validated_args = spec.args_model.model_validate(parsed_args)`；
               捕获 `ValidationError` 并通过 `self._format_validation_error(exc)` 生成错误信息返回。
            5. 调用 `output = spec.handler(validated_args)`；捕获 `Exception as exc` 返回 `ToolResult(ok=False, ...)`。
            6. 成功时返回 `ToolResult(ok=True, tool_name=name, data=output)`。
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
    """温度换算工具处理函数，支持摄氏度（C）、华氏度（F）、开尔文（K）任意两两互转。

    Args:
        args (ConvertTemperatureArgs): 已通过 Pydantic 校验的温度参数对象，包含：
            - `value` (`float`): 原始温度值。
            - `from_unit` (`Literal["C", "F", "K"]`): 原始单位。
            - `to_unit` (`Literal["C", "F", "K"]`): 目标单位。

    Returns:
        dict[str, Any]: 换算结果字典，例如：
            `{"input_value": 100.0, "from_unit": "C", "to_unit": "F", "result": 212.0}`

    Raises:
        ValueError: 当换算后的摄氏温度低于绝对零度（`-273.15°C`，即开尔文 `< 0K`）时抛出，
            由 `ToolRegistry.dispatch()` 捕获并包装为 `ToolResult(ok=False, ...)`。

    实现步骤与边界条件：
        1. 先把 `args.value` 统一换算为摄氏度 `celsius`：
           - `C`: `celsius = args.value`
           - `F`: `celsius = (args.value - 32.0) * 5.0 / 9.0`
           - `K`: `celsius = args.value - 273.15`
        2. 校验物理下界：若 `celsius < -273.15 - 1e-9`，`raise ValueError("温度低于绝对零度（-273.15°C / 0K）")`。
        3. 再由 `celsius` 转为目标单位 `args.to_unit`（`F = C * 9/5 + 32`，`K = C + 273.15`），
           可用 `round(result, 4)` 避免浮点尾差，返回结构化字典。
    """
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
    """获取指定 IANA 时区的当前时间。

    Args:
        args (GetCurrentTimeArgs): 已校验的参数对象，包含 `tz_name`（默认 `"Asia/Shanghai"`）。

    Returns:
        dict[str, Any]: 包含时区与 ISO-8601 时间戳的字典，例如：
            `{"timezone": "UTC", "iso_time": "2027-01-01T08:00:00+00:00", "unix_timestamp": 1798790400}`

    Raises:
        ValueError / ZoneInfoNotFoundError: 当 `args.tz_name` 不是合法 IANA 时区或 Windows 缺少 `tzdata` 包时抛出。

    实现步骤与边界条件：
        1. 若 `args.tz_name.upper() == "UTC"`，可直接使用 `tz = timezone.utc`（零外部依赖）。
        2. 否则调用 `tz = ZoneInfo(args.tz_name)`（需导入 `ZoneInfoNotFoundError` 捕获并给出友好提示，
           提醒检查时区名或安装 `pip install tzdata`）。
        3. 调用 `now = datetime.now(tz)`，返回包含 `timezone`、`iso_time`（`now.isoformat()`）等字段的字典。
    """
    # TODO: 使用 ZoneInfo(args.tz_name) 或 timezone.utc 获取当前 ISO 格式时间并返回字典
    # 提示：Windows 环境下若未安装 tzdata 包可能导致 ZoneInfo 报 ZoneInfoNotFoundError，
    #       可提示安装 `pip install tzdata` 或对常见时区做兜底说明。
    _ = (datetime, timezone, ZoneInfo)
    raise NotImplementedError("请完成 handle_get_current_time()")


class TextStatsArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=1, description="需要统计分析的文本内容")


def handle_text_stats(args: TextStatsArgs) -> dict[str, Any]:
    """统计文本总字符数、非空白字符数、按空白划分的词数与行数。

    Args:
        args (TextStatsArgs): 已校验的参数对象，包含非空字符串 `text`（`min_length=1`）。

    Returns:
        dict[str, Any]: 统计结果字典，包含以下 4 个整数键：
            - `"char_count"` (`int`): 文本总字符数 `len(args.text)`。
            - `"non_space_char_count"` (`int`): 去除所有空白符后的字符数。
            - `"word_count"` (`int`): 按空白分隔的词数 `len(args.text.split())`。
            - `"line_count"` (`int`): 文本行数 `len(args.text.splitlines())`（注意纯换行或单行边界）。

    实现步骤与边界条件：
        1. `char_count = len(args.text)`。
        2. `non_space_char_count = sum(1 for ch in args.text if not ch.isspace())`。
        3. `word_count = len(args.text.split())`（注意纯空格文本词数为 0）。
        4. `line_count = len(args.text.splitlines())`（若 `args.text` 非空但 `splitlines()` 为空不会发生，
           单行 `"hello"` 返回 `1`，`"a\nb"` 返回 `2`）。
    """
    # TODO: 返回包含 char_count / non_space_char_count / word_count / line_count 的字典
    raise NotImplementedError("请完成 handle_text_stats()")


def create_default_registry() -> ToolRegistry:
    """创建并注册 Day 29 的 3 个示例工具（convert_temperature / get_current_time / text_stats）。

    Returns:
        ToolRegistry: 已完成 3 个工具注册的 `ToolRegistry` 实例。

    实现步骤与边界条件：
        1. 依次调用 `registry.register(name=..., description=..., args_model=..., handler=...)`
           注册 `"convert_temperature"`、`"get_current_time"`、`"text_stats"`。
        2. 为每个工具编写清晰、无歧义的 `description`，说明适用场景与返回内容，便于真实 LLM 准确选型。
    """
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
    print("=== Day 29 ToolRegistry 与参数验证自测 ===")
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
