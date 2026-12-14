# Day 26｜12 月 30 日：结构化输出（JSON Schema + Pydantic 校验修复）

> **阶段**：第三阶段 — LLM 应用开发（第 6 周 Day 4）  
> **日期**：2026 年 12 月 31 日  
> **当天应掌握**：
> - 能让 LLM 稳定输出符合 Schema 约束的结构化 JSON 数据
> - 能用 Pydantic 校验模型返回结果，并处理非法 JSON 与缺失字段

---

## 一、今日时间安排

| 时间段 | 学习/任务内容 |
|---|---|
| 09:00–10:00 | JSON Output（JSON Mode）、Structured Output（JSON Schema 约束解码）、Schema 概念 |
| 10:15–12:15 | Pydantic v2 与 LLM 输出结合、JSON 解析清洗、输出验证与自动修复（Retry-with-Error） |
| 14:00–14:45 | 实现论文信息抽取程序（完成 `exercise.py`） |
| 14:45–15:15 | 测试无效 JSON、Markdown 代码块包裹和缺失字段的校验与修复逻辑 |

---

## 二、核心知识精讲

### 1. 为什么自由文本不够？——从“给人看”到“给程序用”

Day 38 的 Markdown 论文摘要很适合人眼阅读，但如果要把提取出的论文信息写入 PostgreSQL 数据库、返回给前端渲染表格、或作为下一步 Agent 工具的参数，就必须把 LLM 输出变成**强类型、可机读的结构化数据（JSON）**。

### 2. JSON Mode vs. Structured Outputs 的区别（高频考点）

在 OpenAI 兼容生态中，约束 JSON 输出主要有三个层级：

| 层级 | 实现方式 | 保证程度 | 兼容性 |
|---|---|---|---|
| **L1：纯 Prompt 约束** | 在 System Prompt 中贴上 JSON Schema 并要求“只输出合法 JSON” | 弱：模型可能包裹 ```` ```json ````、多说寒暄语或拼错字段名 | 所有模型通用 |
| **L2：JSON Mode** | 传参 `response_format={"type": "json_object"}`（同时 Prompt 中须出现 `JSON` 字样） | 中：保证语法一定是合法 JSON，但**不保证字段名和数据类型完全符合你的 Schema** | 主流兼容服务商普遍支持（OpenAI / DeepSeek / Qwen 等） |
| **L3：Structured Outputs** | 传参 `response_format={"type": "json_schema", ...}` 或使用 SDK 的 `client.beta.chat.completions.parse(..., response_format=MyModel)` | 强：服务端在解码阶段做受限采样（Constrained Decoding），严格保证符合 JSON Schema | OpenAI 新模型及部分支持 `json_schema` 的兼容厂商 |

**工程实战策略**：为了同时兼容所有 OpenAI 兼容模型（包括不支持 L3 的模型），生产代码最稳健的做法是**“四层防御流水线”**：

```text
1. Prompt 注入 Pydantic 导出的 JSON Schema (+ response_format={"type": "json_object"})
      │
      ▼
2. 响应清洗（剥离 ```json ... ``` 围栏、定位最外层 { ... }）
      │
      ▼
3. Pydantic 严格校验（Model.model_validate_json / model_validate）
      │
      ├── 校验通过 ──► 返回强类型 Pydantic 对象
      └── 校验失败（JSONDecodeError / ValidationError）
             │
             ▼
4. 自动修复（将“原始错误输出 + 具体报错信息”反馈给 LLM 重新生成，最多重试 N 次）
```

### 3. Pydantic v2 与 LLM Schema 导出

Pydantic v2 不仅可以做后端校验，它的 `model_json_schema()` 方法还能直接把 Python 类转成标准 JSON Schema 放进 Prompt，形成**单一事实来源（Single Source of Truth）**——改了 Python 模型定义，Prompt 中的字段说明自动同步，不会漂移！

```python
# 概念演示：Pydantic v2 定义 Schema 并导出 JSON Schema
import json
from pydantic import BaseModel, Field

class CitationItem(BaseModel):
    claim: str = Field(..., description="论文中的核心结论")
    metric_value: str | None = Field(default=None, description="原文给出的数值指标，没有则为 null")
    confidence: float = Field(..., ge=0.0, le=1.0, description="抽取置信度 0~1")

schema_str = json.dumps(CitationItem.model_json_schema(), ensure_ascii=False, indent=2)
print(schema_str)
```

### 4. 输出清洗与“带错误反馈的自动修复（Repair Loop）”

即使开了 JSON Mode，实战中依然会遇到两类经典异常：
1. **格式噪音**：模型输出 `"好的，以下是结果：\n```json\n{...}\n```"`，直接 `json.loads()` 会抛出 `JSONDecodeError`。
2. **Schema 不匹配**：模型漏掉了必填字段、把 `list[str]` 写成了单个 `str`、或把 `year` 写成了 `"2024年"` 而不是整数 `2024`，触发 `pydantic.ValidationError`。

**修复技巧**：把 `ValidationError` 的简洁错误摘要（`err.errors()`）和模型上一轮的错误输出一起放回下一轮 `messages`：
> “你上次输出的 JSON 未通过 Schema 校验，错误如下：`[...]`。请仅输出修正后的合法 JSON 对象，不要附加任何解释。”

一般 1~2 次修复即可将结构化抽取成功率从 ~85% 拉高到 >99%。

---

## 三、动手练习说明

今日练习文件：[`exercise.py`](./exercise.py)

### 核心需求

实现一个完整的**论文信息结构化抽取与容错修复程序**：

1. **定义 Pydantic Schema（`PaperInfo`）**：
   - `title: str`（论文标题，非空）
   - `authors: list[str]`（作者列表，原文未提及则为空列表 `[]`）
   - `publication_year: int | None`（发表年份，可选，若存在需在 `1950 <= year <= 2030` 之间）
   - `research_problem: str`（研究问题，1–2 句中文概括）
   - `methodology: str`（核心方法，中文概括）
   - `datasets: list[str]`（使用的数据集或基准名称列表，没有则 `[]`）
   - `key_metrics: list[str]`（原文明确提到的关键实验指标，如 `"BLEU-1: 42.8%"`）
   - `limitations: list[str]`（论文提及的局限性，原文未提及则 `[]`）
   - `keywords: list[str]`（3–5 个关键技术标签，至少 1 个）
   - 至少编写 1 个 `@field_validator`（例如去除字符串首尾空白，或将不小心返回为逗号分隔字符串的 `keywords` 规范化/拦截）。
2. **实现 JSON 清洗函数 `extract_json_text(raw_text: str) -> str`**：
   - 支持处理纯 JSON 字符串；
   - 支持剥离 ```` ```json ... ``` ```` 或 ```` ``` ... ``` ```` 代码块；
   - 支持处理 JSON 前后带有中文解释废话的情况（提取最外层 `{ ... }`）；
   - 如果完全找不到 JSON 对象边界，抛出 `ValueError`。
3. **实现校验解析函数 `parse_and_validate_paper(raw_text: str) -> PaperInfo`**：
   - 调用 `extract_json_text` → `json.loads` → `PaperInfo.model_validate(...)`。
4. **实现带修复循环的抽取函数 `extract_paper_info(paper_text: str, ..., max_repair_attempts: int = 2) -> PaperInfo`**：
   - 构造携带 `PaperInfo.model_json_schema()` 的 System Prompt，调用 LLM（支持开启 JSON Mode）。
   - 若解析或校验失败，记录错误详情，构造修复消息再次请求 LLM，最多重试 `max_repair_attempts` 次；全部失败后抛出带完整上下文的 `ValueError`。
5. **实现离线防御测试 `run_invalid_json_tests()`**：
   - 不依赖在线 API，对 4 种坏样本逐一验证你的解析与校验逻辑：
     1. 被 Markdown 代码块 + 前后废话包裹的合法 JSON（应成功解析）
     2. 截断/缺少右括号的非法 JSON（应抛出 `json.JSONDecodeError` 或 `ValueError`）
     3. 缺失必填字段（如缺少 `research_problem`）的 JSON（应抛出 `ValidationError`）
     4. 字段类型或范围错误（如 `publication_year: 1800` 或 `datasets: "ZuCo"` 非列表）（应抛出 `ValidationError`）

---

## 四、常见坑与排错指南

1. **开启 `response_format={"type": "json_object"}` 却报 `400 Bad Request`**
   - **症状**：OpenAI 返回 `'messages' must contain the word 'json' in some form, to use 'response_format' of type 'json_object'`。
   - **解决**：使用 JSON Mode 时，必须在 System 或 User Prompt 中明确出现 `JSON` 字样（否则模型可能无限生成空白字符直到打满 `max_tokens`）。
2. **`max_tokens` 设得太小导致 JSON 被截断**
   - **症状**：模型输出到一半突然停止，报 `json.JSONDecodeError: Unterminated string`。
   - **解决**：结构化输出务必给足 `max_tokens`（如 `1024~2048`），并且在拿到响应后首先检查 `finish_reason == "length"`，若是截断直接按异常/扩容处理。
3. **用正则贪婪匹配 `{.*}` 导致多段文本误匹配**
   - **症状**：原文里或解释文字里也有 `{...}` 时，清洗提取出错误片段。
   - **解决**：优先提取 ```` ```json ... ``` ```` 代码块；若无代码块，再定位第一个 `{` 和最后一个 `}`，并用 `json.loads()` 实测验证。
4. **把 `Optional` 字段和“允许省略默认值”混为一谈**
   - **症状**：写了 `publication_year: int | None` 却没写 `= None`，结果模型没传这个 key 时报 `Field required`。
   - **解决**：在 Pydantic v2 中，`int | None` 表示“值可以是 None，但键必须存在”；若希望缺省时自动填充 `None`，必须显式写 `publication_year: int | None = None`。

---

## 五、自测问答（不看资料能讲出来才算过）

1. `JSON Mode` 和 `Structured Outputs (json_schema)` 有什么本质区别？如果你的项目需要兼容多家大模型 API，该如何设计结构化输出层？
2. 为什么推荐用 `PydanticModel.model_json_schema()` 动态生成 Prompt 中的 Schema，而不是手写一份 JSON 示例？
3. 当 LLM 返回的 JSON 校验失败触发自动修复循环（Repair Loop）时，应该把哪些信息反馈给模型？为什么要限制最大修复次数？
4. 在 Pydantic v2 中，`model_validate`、`model_validate_json` 和 `model_dump_json` 各自的作用是什么？

---

## 六、延伸阅读

- [OpenAI Structured Outputs 官方指南](https://platform.openai.com/docs/guides/structured-outputs)
- [Pydantic v2 Validators（字段与模型校验器）](https://docs.pydantic.dev/latest/concepts/validators/)
- [Pydantic v2 JSON Schema 导出文档](https://docs.pydantic.dev/latest/concepts/json_schema/)
