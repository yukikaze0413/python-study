# Day 29｜1 月 4 日：Function Calling 原理与工具注册参数解析

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 43｜1 月 4 日：Function Calling 原理

- **日期**：2027-01-04（周一）
- **所属阶段**：第 7 周 · Function Calling 与 Tool Calling
- **当天应掌握**：
  1. 能清楚解释模型为什么需要调用工具（普通对话与工具调用的本质区别）。
  2. 能按照 OpenAI-compatible 协议定义基本工具的 JSON Schema（工具名、描述、参数结构、必填项）。
  3. 能实现一个计算器工具，并跑通“用户提问 → 模型返回 `tool_calls` → 本地执行工具 → 回传结果 → 模型生成最终回答”的单次完整链路。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习普通对话与工具调用的区别、Tool Schema 结构、Function Calling 协议流转 |
| 10:15–12:15 | 2 小时 | 练习定义工具名称、描述和参数；理解模型如何依据 Schema 选择工具 |
| 14:00–14:45 | 45 分钟 | 在 `exercise.py` 中实现计算器工具及其 Schema，并完成工具调用测试 |
| 14:45–15:15 | 30 分钟 | 画图总结 Function Calling 完整调用流程，填写 `notes.md` 并完成 Git Commit |

---

## 核心知识精讲

### 1. 普通 LLM 对话 vs. 工具调用（Tool Calling）

普通 LLM 本质上是一个**基于训练数据的概率文本生成器**，存在三个天然短板：
1. **知识截止**：不知道实时天气、最新论文、公司内部文档或数据库里的最新数据。
2. **精确计算与逻辑执行不稳定**：复杂浮点运算、大数乘除、日期推算容易产生“算术幻觉”。
3. **没有外部行动能力**：不能读本地文件、查数据库、发 HTTP 请求或操作业务系统。

**Function Calling（现代 API 中常称为 Tool Calling）** 解决的正是这个问题。但初学者最容易误解的一点是：

> **核心认知：大模型从来不会亲自运行你的 Python 函数！**  
> 模型做的唯一事情是：阅读你提供的工具说明书（Tool Schema），决定“现在要不要调用某个工具”，并输出一段**结构化的调用请求**（包含函数名和 JSON 格式参数）。真正执行代码的是**你的 Python 应用程序**，执行完后再把结果塞回消息历史，让模型组织自然语言回复。

### 2. Tool Schema 的标准结构

在 OpenAI 兼容的 Chat Completions API 中，每个工具通过一个字典描述，并通过请求参数 `tools=[...]` 传给模型。下面是一个**天气查询工具**的 Schema 示例（概念演示）：

```python
weather_tool_schema = {
    "type": "function",
    "function": {
        "name": "get_current_weather",
        "description": "获取指定城市的当前天气信息。当用户询问某地天气、温度或是否下雨时调用。",
        "parameters": {
            "type": "object",
            "properties": {
                "city": {
                    "type": "string",
                    "description": "城市名称，例如 'Beijing' 或 '上海'",
                },
                "unit": {
                    "type": "string",
                    "enum": ["celsius", "fahrenheit"],
                    "description": "温度单位，默认为摄氏度 celsius",
                },
            },
            "required": ["city"],
            "additionalProperties": False,
        },
    },
}
```

拆解四个关键字段：
- `name`：工具唯一标识，通常用小写蛇形命名（`snake_case`），只含字母、数字、下划线或短横线。
- `description`：**极其重要！** 它本质上是写给 LLM 看的 Prompt。描述越清晰（说明“做什么”和“什么时候该用/不该用”），模型选错工具的概率越低。
- `parameters`：标准的 JSON Schema 对象（顶层必须是 `"type": "object"`）。
  - `properties`：每个参数的名称、类型（`string` / `number` / `integer` / `boolean` / `array` / `object`）、可选枚举 `enum` 和语义描述 `description`。
  - `required`：必填参数名列表。
  - `additionalProperties: False`：禁止模型随意编造未声明的多余参数。

### 3. 模型如何选择工具与 `tool_choice`

发送请求时，除了 `tools`，还可以控制 `tool_choice` 参数：
- `"auto"`（默认）：模型自行决定是直接回复文本，还是调用 1 个或多个工具。
- `"none"`：禁止模型调用任何工具，强制直接回复。
- `"required"`：强制模型至少调用一个工具。
- `{"type": "function", "function": {"name": "xxx"}}`：强制调用指定工具。

### 4. 单轮 Function Calling 的完整消息流转

下面用“查天气”演示一次完整的两步 API 交互（注意观察 `messages` 列表的变化）：

```python
import json
from openai import OpenAI

client = OpenAI()

# 第 1 步：带着 tools 发送用户问题
messages = [
    {"role": "system", "content": "你是一个乐于助人的助手，必要时调用工具获取准确信息。"},
    {"role": "user", "content": "上海今天多少度？"},
]

response = client.chat.completions.create(
    model="gpt-4o-mini",  # 或其他兼容 OpenAI 协议的模型名
    messages=messages,
    tools=[weather_tool_schema],
    tool_choice="auto",
)

assistant_msg = response.choices[0].message

# 第 2 步：检查模型是否发起了 tool_calls
if assistant_msg.tool_calls:
    # 必须先把包含 tool_calls 的 assistant 消息追加进对话历史！
    messages.append(assistant_msg.model_dump(exclude_none=True))

    for tool_call in assistant_msg.tool_calls:
        func_name = tool_call.function.name
        # 注意：arguments 是 JSON 字符串，必须 json.loads 解析！
        func_args = json.loads(tool_call.function.arguments)

        # 第 3 步：在本地执行对应函数（此处为示意）
        result_data = {"city": func_args["city"], "temp": 18, "condition": "晴"}

        # 第 4 步：把执行结果作为 role="tool" 追加，并严格对应 tool_call_id
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result_data, ensure_ascii=False),
            }
        )

    # 第 5 步：再次请求 LLM，让它结合工具结果生成自然语言回答
    final_response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=[weather_tool_schema],
    )
    print(final_response.choices[0].message.content)
else:
    print(assistant_msg.content)
```

把上面的流程浓缩成一条主线：
`user` → `assistant(tool_calls)` → **本地执行** → `tool(tool_call_id + content)` → `assistant(最终文本)`。

---

## 动手练习说明

请打开同目录下的脚手架文件 [`exercise.py`](./exercise.py)，独立补全所有 `# TODO` 区域：

### 任务目标
实现一个**计算器工具（`calculate`）**的完整 Function Calling 流程。

### 具体要求
1. **工具函数 `calculate(operation: str, a: float, b: float) -> dict[str, Any]`**：
   - 支持 4 种基础运算：`add`（加）、`subtract`（减）、`multiply`（乘）、`divide`（除）。
   - 处理边界情况：
     - 除数 `b == 0` 时，不能直接让 `ZeroDivisionError` 崩掉程序，应返回带错误说明的结构化字典（或抛清晰异常由上层捕获）。
     - `operation` 不在允许范围内时，返回清晰的错误信息。
2. **定义 `CALCULATOR_TOOL_SCHEMA`**：
   - 严格遵循 OpenAI Function Calling JSON Schema 规范。
   - 使用 `enum` 限定 `operation` 的合法值，给 `a` 和 `b` 写明类型（`number`）和清晰描述。
3. **实现参数解析与本地分发 `execute_tool_call(tool_name: str, arguments_json: str) -> str`**：
   - 安全解析 `arguments_json`（处理非法 JSON）。
   - 校验未知工具名，调用 `calculate`，将返回结果序列化为 JSON 字符串（`ensure_ascii=False`）。
4. **实现单次工具调用闭环 `run_single_turn(user_query: str, use_mock: bool = False) -> str`**：
   - 支持两种运行模式：
     - `use_mock=True`：用内置的模拟模型响应跑通整个消息流转，便于无 API Key 时验证逻辑。
     - `use_mock=False`：调用真实 OpenAI 兼容 API 完成计算问答（至少测试两类问题：需要计算的，如 `"帮我算一下 12345.6 乘以 78.9 等于多少"`；不需要计算的，如 `"用一句话解释什么是 Python 装饰器"`）。

### 运行验证
```bash
python exercise.py
```

---

## 常见坑与排错指南

1. **忘记把 `assistant` 的 `tool_calls` 消息放进 `messages`**
   - **现象**：第二次调用 API 报错 `400 Bad Request: messages with role 'tool' must be a response to a preceeding message with 'tool_calls'`。
   - **修复**：在追加 `role="tool"` 消息之前，必须先把第一轮模型返回的 `assistant` 消息（带 `tool_calls` 字段）追加到 `messages`。
2. **把 `tool_call.function.arguments` 当作字典直接下标取值**
   - **现象**：报错 `TypeError: string indices must be integers`。
   - **原因**：API 返回的 `arguments` 是 **JSON 字符串**（如 `'{"a": 3, "b": 5}'`），不是 Python `dict`。
   - **修复**：先用 `json.loads(...)` 解析，并做好 `json.JSONDecodeError` 异常保护。
3. **`tool_call_id` 不匹配或遗漏多个并行调用**
   - **现象**：API 报错 `An assistant message with 'tool_calls' must be followed by tool messages responding to each 'tool_call_id'`。
   - **原因**：模型有时会在一轮里返回 2 个 `tool_calls`，你只处理了 `tool_calls[0]`，漏掉了第二个。
   - **修复**：始终使用 `for tc in assistant_msg.tool_calls:` 遍历全部调用，并为每一个追加对应的 `role="tool"` 消息。
4. **Schema 的 `description` 写得过于含糊导致模型不调用工具**
   - **现象**：明明问了复杂乘法，模型却自己心算并算错了。
   - **修复**：优化工具 `description`（明确指出“所有精确数学计算都应使用此工具，避免心算误差”）并在 System Prompt 中引导模型优先使用工具。

---

## 自测问答（不看资料能讲出来才算过）

1. Function Calling 过程中，Python 函数是在大模型服务器执行的，还是在我们的应用代码里执行的？
2. 一次完整的单步工具调用，至少需要调用几次 LLM API？每一步的 `messages` 中分别有哪些 `role`？
3. Tool Schema 中的 `description`、`enum` 和 `required` 各自如何影响模型的工具调用准确率？
4. 为什么回传工具结果时必须附带 `tool_call_id`，而不能只传一个字符串内容？

---

## 延伸阅读

- [OpenAI Function Calling 官方指南](https://platform.openai.com/docs/guides/function-calling)
- [JSON Schema 入门：Understanding JSON Schema](https://json-schema.org/understanding-json-schema/reference/object)
- [OpenAI Python SDK GitHub](https://github.com/openai/openai-python)

---

## 模块 2：Day 44｜1 月 5 日：工具注册与参数解析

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
