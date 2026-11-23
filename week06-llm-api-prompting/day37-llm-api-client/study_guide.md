# Day 37｜12 月 29 日：LLM API 调用

> **阶段**：第三阶段 — LLM 应用开发（第 6 周 Day 2）  
> **日期**：2026 年 12 月 29 日  
> **当天应掌握**：
> - 能从 Python 规范地调用 LLM 模型
> - 能稳定解析模型响应与元数据，并封装独立的 `LLMClient`

---

## 一、今日时间安排

| 时间段 | 学习/任务内容 |
|---|---|
| 09:00–10:00 | API Key、Authentication（Bearer Token 鉴权）、Chat Completion 协议结构 |
| 10:15–12:15 | Python SDK（`openai` 同步/异步客户端）、常用请求参数、响应对象解析 |
| 14:00–14:45 | 编写独立可复用的 `LLMClient`（完成 `llm_client.py`） |
| 14:45–15:15 | 测试不同模型参数（`temperature`、`top_p`、`max_tokens`、`stop` 等），记录实验观察 |

---

## 二、核心知识精讲

### 1. API Key 与 Authentication（身份鉴权）

LLM 服务本质上是标准的 RESTful HTTPS API。客户端每次发起请求时，都在 HTTP 请求头中携带 **Bearer Token**：

```http
POST /v1/chat/completions HTTP/1.1
Host: api.openai.com
Authorization: Bearer sk-xxxxxxxxxxxx
Content-Type: application/json
```

工程安全规范：
- **配置与代码分离**：使用环境变量（`LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`）注入凭证，并通过专门的 `LLMConfig`（`dataclass` 或 Pydantic `BaseSettings`）加载与校验。
- **日志脱敏**：打印配置或调试日志时，**绝对不要打印完整的 API Key**（最多只保留前 4 位和后 4 位用于排查）。
- **连接复用**：不要每次调用都重新 `OpenAI(...)` 实例化——`OpenAI` 底层基于 `httpx.Client`，维护了 TCP 连接池；复用同一个客户端实例可以显著降低 TLS 握手开销。

### 2. Chat Completion 协议与核心请求参数

标准请求体（JSON Payload）的核心字段：

| 参数 | 类型 | 说明 | 常见取值 |
|---|---|---|---|
| `model` | `str` | 目标模型 ID | `gpt-4o-mini`、`deepseek-chat`、`qwen-plus` |
| `messages` | `list[dict]` | 按顺序排列的对话消息列表 | `[{"role": "system", ...}, {"role": "user", ...}]` |
| `temperature` | `float` | 控制输出随机性 | 任务型 `0.0~0.3`；创作型 `0.7~1.0` |
| `top_p` | `float` | 核采样概率阈值（建议与 `temperature` 二选一调节） | 默认 `1.0` |
| `max_tokens` | `int` | 最大输出 Token 数 | 依业务场景设置（如 `512`、`2048`） |
| `stop` | `str \| list[str]` | 停止序列，模型生成到该字符串立即终止 | 如 `["\n---"]` |
| `seed` | `int` | 随机种子（尽力提升可复现性，非 100% 保证） | 测试/评测时可固定为 `42` |
| `timeout` | `float` | 单次请求超时时间（秒） | 建议显式设置，如 `30.0` 或 `60.0` |

### 3. 响应对象解析（Response Parsing）

OpenAI Python SDK 返回的是强类型 Pydantic 对象（`ChatCompletion`），核心字段路径如下：

```python
# 概念演示：标准响应对象的关键信息提取
# raw_resp: openai.types.chat.ChatCompletion
choice = raw_resp.choices[0]
text = choice.message.content or ""          # 注意：工具调用或过滤时可能为 None
finish_reason = choice.finish_reason         # "stop" | "length" | "tool_calls" | "content_filter"
usage = raw_resp.usage                       # prompt_tokens / completion_tokens / total_tokens
request_id = getattr(raw_resp, "id", None)   # 便于线上排错追踪
```

### 4. 为什么要封装独立的 `LLMClient`？（面试高频设计题）

如果业务代码（比如 FastAPI 路由、论文摘要模块、Agent 规划器）到处直接写 `openai.OpenAI().chat.completions.create(...)`，很快就会陷入维护灾难：

1. **厂商解耦**：将来从 OpenAI 切换到 DeepSeek / Qwen，只需修改配置或 `LLMClient` 一处，业务层零改动。
2. **返回结构统一**：屏蔽 SDK 原始嵌套对象 `resp.choices[0].message.content`，对外返回项目自定义的 `LLMResponse` 数据类（自带耗时 `latency_ms`、Token 统计、模型名）。
3. **横切能力集中治理**：超时控制、自动重试（Day 40）、结构化日志、成本统计、Mock 单测（Day 42）全都可以收敛在 `LLMClient` 内部。
4. **演进友好**：本周用于文本对话和 JSON 抽取，第 7 周无缝扩展 `tools`（Function Calling），第 8 周接入 RAG，第 10 周直接注入 LangGraph 节点。

```python
# 概念演示：用 dataclass 定义清晰的内部响应契约
from dataclasses import dataclass

@dataclass(slots=True)
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
```

---

## 三、动手练习说明

今日练习文件：[`llm_client.py`](./llm_client.py)

### 核心需求

设计并实现一个生产风格、零业务耦合的 `LLMClient` 模块：

1. **配置类 `LLMConfig`（`@dataclass`）**：
   - 字段：`api_key: str`、`base_url: str`、`model: str`、`timeout: float = 30.0`、`default_temperature: float = 0.2`、`default_max_tokens: int = 1024`。
   - 提供类方法 `from_env()`：自动从环境变量加载配置，缺少 `LLM_API_KEY` 时抛出清晰的 `ValueError`。
   - 提供 `masked_api_key()` 方法用于安全打印（例如只保留前 4 位和后 4 位，中间用 `****` 遮蔽）。
2. **统一响应结构 `LLMResponse`（`@dataclass`）**：
   - 包含：`content: str`、`model: str`、`finish_reason: str | None`、`prompt_tokens: int`、`completion_tokens: int`、`total_tokens: int`、`latency_ms: float`、`response_id: str | None`。
3. **核心客户端类 `LLMClient`**：
   - `__init__(self, config: LLMConfig)`: 初始化并复用单个 `openai.OpenAI` 实例（传入 `api_key`、`base_url`、`timeout`）。
   - `chat(self, messages: list[dict[str, str]], *, model=None, temperature=None, max_tokens=None, top_p=None, stop=None, extra_params=None) -> LLMResponse`:
     - 验证 `messages` 非空且每条消息包含 `role` 和 `content`。
     - 使用 `time.perf_counter()` 精确计算单次调用耗时 `latency_ms`。
     - 仅把非 `None` 的可选参数传给 SDK，并把原始响应解析为 `LLMResponse`。
   - `ask(self, prompt: str, system_prompt: str | None = None, **kwargs) -> LLMResponse`:
     - 便捷单轮问答封装，内部构造 `messages` 后委托给 `self.chat(...)`。
4. **参数对比实验函数 `run_parameter_experiments(client: LLMClient)`**：
   - 使用固定提示词测试不同组合：`temperature`（`0.0` vs `0.9`）、`max_tokens`（`30` vs `200`）、`stop` 停止词（如遇到 `"3."` 停止），打印每组的输出片段、`finish_reason`、`total_tokens` 和 `latency_ms`。

### 边界情况检查

- `messages` 为空列表 `[]` → 应抛出 `ValueError`。
- `resp.choices` 为空或 `message.content` 为 `None` → 妥善处理，避免 `AttributeError` 或返回 `None`。
- `resp.usage` 在部分第三方兼容服务商下可能为空 → 默认回退为 `0`。

---

## 四、常见坑与排错指南

1. **在函数内部每次调用都新建 `OpenAI()` 客户端**
   - **后果**：无法复用底层 HTTP 连接池，高并发下容易出现连接数暴涨（`Too many open files`）或额外握手延迟。
   - **解决**：在 `LLMClient.__init__` 中初始化一次 `self._client = OpenAI(...)`，整个应用生命周期复用。
2. **把 `None` 值直接传给 SDK 可选参数**
   - **后果**：某些 OpenAI 兼容服务商（非官方实现）对 `"stop": null` 或 `"top_p": null` 校验不兼容，直接返回 `400 Bad Request`。
   - **解决**：构造请求参数字典 `payload`，只在参数不为 `None` 时才放入 `payload`，再使用 `**payload` 传参。
3. **误用 `time.time()` 测耗时**
   - **后果**：系统时间同步（NTP 跳变）会导致耗时出现负数或漂移。
   - **解决**：测量代码或 API 耗时始终使用单调时钟 `time.perf_counter()`。
4. **把多轮对话历史直接存成 `LLMClient` 的实例属性**
   - **后果**：当该 `LLMClient` 被 FastAPI 多个用户共享时，A 用户的对话历史会串到 B 用户那里（严重的并发串话 Bug！）。
   - **解决**：`LLMClient` 必须保持**无状态**，对话历史（Session Memory）应该由上层业务按 `session_id` 单独管理并作为参数传入 `messages`。

---

## 五、自测问答（不看资料能讲出来才算过）

1. HTTP 层面上，OpenAI 兼容 API 是通过什么方式完成身份认证的？如果收到 `401 Unauthorized` 通常有哪几种原因？
2. 为什么说封装独立 `LLMClient` 时，客户端本身不应该保存用户的对话历史（`self.history`）？
3. 在调用 Chat Completions 接口时，`messages` 数组中的 `system`、`user`、`assistant` 三种角色各自承担什么作用？
4. 为什么同时调整 `temperature` 和 `top_p` 通常是不推荐的做法？
5. 如何衡量和记录一次 LLM API 调用的端到端延迟与 Token 消耗？这些数据在生产系统中有什么用途？

---

## 六、延伸阅读

- [OpenAI Python SDK 官方仓库与用法示例](https://github.com/openai/openai-python)
- [OpenAI Chat Completions Create 参数完整文档](https://platform.openai.com/docs/api-reference/chat/create)
- [Python `dataclasses` 官方文档](https://docs.python.org/3/library/dataclasses.html)
