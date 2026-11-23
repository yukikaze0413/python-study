# Day 43｜1 月 4 日：Function Calling 原理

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
