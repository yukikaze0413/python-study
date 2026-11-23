# Day 44｜1 月 5 日：工具注册与参数解析

- **日期**：2027-01-05（周二）
- **所属阶段**：第 7 周 · Function Calling 与 Tool Calling
- **当天应掌握**：
  1. 能设计并实现可扩展的 `ToolRegistry` 工具注册系统，告别手写 `if/elif` 分发和手写 JSON Schema。
  2. 能结合 Pydantic v2 自动生成工具 Schema，并在执行工具前完成严格的参数解析与类型验证。
  3. 能统一封装工具执行结果（`ToolResult`），测试模型在多个工具中自动选择并正确传参。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习 Tool Registry 设计模式、工具元数据抽象（ToolSpec）与函数绑定 |
| 10:15–12:15 | 2 小时 | 深入掌握 Pydantic v2 参数解析、参数验证、`model_json_schema()` 与统一执行结果设计 |
| 14:00–14:45 | 45 分钟 | 在 `tool_registry.py` 中实现 `ToolRegistry` 并注册至少 3 个工具 |
| 14:45–15:15 | 30 分钟 | 编写测试用例，测试模型/分发器在不同意图下选择不同工具与错误参数拦截，提交 Git |

---

## 核心知识精讲

### 1. 为什么需要 Tool Registry？

在 Day 43 中，我们只有一个计算器工具，手写一份 `CALCULATOR_TOOL_SCHEMA` 和一个 `if tool_name == "calculate":` 还能应付。但真实 Agent 项目中往往有 5 个、10 个甚至几十个工具，如果继续手写就会遇到三大工程痛点：
1. **Schema 与代码容易不同步**：函数加了一个参数，忘了改 JSON Schema，导致模型永远不传新参数。
2. **大量重复的 `if/elif` 分发逻辑**：每加一个工具都要改调度函数，违反开闭原则。
3. **参数校验碎片化**：模型虽然大多遵守 Schema，但偶尔仍会传错类型（如把数字传成 `"abc"`）、漏掉必填字段、或者编造不存在的参数。如果直接 `func(**args)`，程序很容易抛 `TypeError` 崩溃。

**Tool Registry（工具注册表）** 的核心思想是 **Single Source of Truth（单一事实来源）**：
- 每个工具绑定 4 个要素：`name`、`description`、`args_model`（Pydantic `BaseModel` 子类）、`handler`（实际可调用 Python 函数）。
- Schema 直接由 `args_model.model_json_schema()` 自动导出。
- 调用前先由 `args_model.model_validate(...)` 做强校验，再传给 `handler`。

### 2. 用 Pydantic v2 自动生成 OpenAI Tool Schema

下面以一个“查询快递物流”工具为例，展示 Pydantic v2 如何同时承担**Schema 生成**和**运行时校验**两项职责（概念演示）：

```python
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class TrackPackageArgs(BaseModel):
    """查询快递状态的参数模型。"""

    # extra="forbid" 会在 Schema 中生成 additionalProperties: false，
    # 并且在 model_validate 时拒绝模型编造的多余字段！
    model_config = ConfigDict(extra="forbid")

    tracking_no: str = Field(..., min_length=6, description="快递单号，至少 6 位字符")
    carrier: Literal["sf", "jd", "ems", "auto"] = Field(
        default="auto",
        description="快递公司代码，不确定时填 auto",
    )


def build_openai_schema(name: str, description: str, args_model: type[BaseModel]) -> dict:
    raw_schema = args_model.model_json_schema()
    # 移除 Pydantic 自动附带的顶层 title 字段，保持 Schema 干净精简
    raw_schema.pop("title", None)
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": raw_schema,
        },
    }


print(build_openai_schema("track_package", "根据单号查询快递物流进度", TrackPackageArgs))
```

这样做的好处非常明显：
- 修改 `TrackPackageArgs` 的字段类型、默认值、`Field(description=...)` 或校验约束（`ge` / `le` / `min_length`），Schema 和运行时校验**自动同步更新**。
- `ConfigDict(extra="forbid")` 让非法额外参数在进入函数前就被拦住。

### 3. 参数解析与验证的完整流水线

从模型吐出 `arguments` 字符串到真正调用函数，标准的 4 步流水线如下：

```text
arguments (JSON str)
   │
   ├─► Step 1: json.loads() ──► 失败? 返回结构化错误 (JSON 格式非法)
   │
   ├─► Step 2: 检查是否为 dict ──► 不是 dict? 返回结构化错误
   │
   ├─► Step 3: args_model.model_validate(data) ──► ValidationError? 提取易读错误字段返回给模型
   │
   └─► Step 4: handler(validated_args) ──► 执行业务逻辑，包装为 ToolResult
```

> **重要工程经验**：当 `ValidationError` 发生时，**不要把整页 traceback 抛出去导致服务崩溃**，而是把“哪个字段错、为什么错”整理成简短清晰的错误信息返回给模型。优秀的模型看到报错后（例如 `"Field 'unit' must be one of ['celsius', 'fahrenheit']"`），会在下一轮自动修正参数重试！

### 4. 统一工具执行结果 `ToolResult`

为了方便后续记录日志、判断成功与否以及序列化回传给 LLM，建议用 `dataclass` 或 Pydantic 定义统一的 `ToolResult`：

```python
from dataclasses import dataclass, asdict
import json
from typing import Any


@dataclass
class ToolResult:
    ok: bool
    tool_name: str
    data: Any = None
    error: str | None = None

    def to_message_content(self) -> str:
        """序列化为可放入 role='tool' 消息 content 字段的 JSON 字符串。"""
        return json.dumps(asdict(self), ensure_ascii=False)
```

---

## 动手练习说明

请打开同目录下的 [`tool_registry.py`](./tool_registry.py)，独立补全所有 `# TODO` 区域：

### 任务目标
构建一个可复用的 `ToolRegistry` 工具注册与调度系统，并注册至少 **3 个不同用途的工具**。

### 具体要求
1. **完善 `ToolSpec` 与 `ToolResult`**：
   - `ToolSpec.to_openai_schema()`：利用 `self.args_model.model_json_schema()` 生成符合 OpenAI 标准的工具定义字典。
   - `ToolResult.to_json()`：输出整洁的 JSON 字符串。
2. **实现 `ToolRegistry` 核心方法**：
   - `register(name, description, args_model, handler)`：注册工具；如果重复注册同名工具，抛出 `ValueError` 防止静默覆盖。
   - `get(name)` / `list_names()` / `get_openai_tools()`：查询工具与批量导出所有工具的 Schema 列表。
   - `dispatch(name: str, raw_arguments: str | dict[str, Any]) -> ToolResult`：
     - 工具不存在 → 返回 `ToolResult(ok=False, ...)`。
     - `raw_arguments` 是 `str` 时用 `json.loads` 解析，解析失败或不是 `dict` → 返回 `ToolResult(ok=False, ...)`。
     - 使用 `spec.args_model.model_validate(parsed_args)` 验证参数，捕获 `ValidationError` 并格式化报错信息。
     - 执行 `spec.handler(validated_args)`，捕获运行时异常并返回结构化错误，确保 `dispatch` 永不因单次工具错误崩溃。
3. **注册 3 个示例工具**：
   - `convert_temperature`：温度换算（摄氏度/华氏度/开尔文）。
   - `get_current_time`：获取指定时区（如 `Asia/Shanghai`、`UTC`、`America/New_York`）的当前时间。
   - `text_stats`：统计一段文本的字符数、词数、行数及高频词（Top N）。
4. **测试多工具自动选择**：
   - 完成注册后，先运行离线单元测试（正常调用、缺失参数、类型错误、非法 JSON、未知工具）。
   - 若配置了 `OPENAI_API_KEY`，用 3 个不同意图的问题测试真实模型能否准确选出对应工具。

### 运行验证
```bash
python tool_registry.py
```

---

## 常见坑与排错指南

1. **忘记处理嵌套模型生成的 `$defs` 引用**
   - **现象**：某些兼容 OpenAI 的第三方模型在遇到包含 `$defs` / `$ref` 的复杂嵌套 Pydantic Schema 时解析报错。
   - **修复**：工具参数尽量设计得扁平直观（基础类型 + 简单列表/枚举），这是 Anthropic 和 OpenAI 官方都推荐的 Tool 设计最佳实践。
2. **`Pydantic` 宽松类型转换（Type Coercion）导致的意外**
   - **现象**：模型传了 `"123"`（字符串），Pydantic 默认自动转成了 `123`（int）。多数时候这很友好，但如果你把 `int` 传给 `str` 或传了布尔值给数字，可能产生隐蔽 Bug。
   - **修复**：理解 Pydantic 的默认转换行为；若某字段必须严格类型，可用 `StrictInt` / `StrictStr` 或在 `Field` 中加约束（如 `ge=0`）。
3. **向模型返回了过长的异常堆栈**
   - **现象**：`ValidationError` 直接 `str(e)` 会带上一堆 Pydantic 文档链接（`For further information visit https://errors.pydantic.dev/...`），白白浪费 Token。
   - **修复**：遍历 `e.errors()`，提取每个错误的 `loc`（字段路径）和 `msg`（错误原因），拼成紧凑清晰的提示字符串。
4. **工具函数签名与 `dispatch` 传参方式不匹配**
   - **现象**：有的工具写成了 `def fn(args: MyArgs)`，有的写成了 `def fn(a: int, b: str)`，调用时报错。
   - **修复**：在 `ToolRegistry` 里约定统一契约！例如所有 `handler` 统一接收一个已校验的 `BaseModel` 实例（`handler(validated_args)`），或者统一用 `handler(**validated_args.model_dump())`，不要混用。

---

## 自测问答（不看资料能讲出来才算过）

1. 相比手写 JSON Schema 和 `if/elif`，使用 `ToolRegistry + Pydantic` 有哪三个核心工程优势？
2. 为什么要在 Pydantic 参数模型中设置 `ConfigDict(extra="forbid")`？
3. 当模型传入了不合法的参数时，应该直接抛出异常终止程序，还是返回结构化错误给模型？为什么？
4. 如果两个工具的功能边界有重叠（比如 `search_files` 和 `read_file`），你如何通过命名和 `description` 减少模型选错工具的概率？

---

## 延伸阅读

- [Pydantic v2 JSON Schema 官方文档](https://docs.pydantic.dev/latest/concepts/json_schema/)
- [Pydantic v2 ValidationError 错误处理](https://docs.pydantic.dev/latest/errors/errors/)
- [Python 标准库 `zoneinfo` 时区文档](https://docs.python.org/3/library/zoneinfo.html)
