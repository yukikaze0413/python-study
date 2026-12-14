# Day 27｜12 月 31 日：流式输出（SSE）、超时重试与错误处理

> **阶段**：第三阶段 — LLM 应用开发（第 6 周 Day 5）  
> **日期**：2027 年 1 月 1 日  
> **当天应掌握**：
> - 能实现基于生成器与 SSE 协议的流式 LLM 输出
> - 能正确分类并处理超时、限流（429）与常见 API 错误，实现带退避的重试机制

---

## 一、今日时间安排

| 时间段 | 学习/任务内容 |
|---|---|
| 09:00–10:00 | Streaming 原理、TTFT 指标、SSE（Server-Sent Events）协议格式 |
| 10:15–12:15 | 超时控制（连接/读取超时）、指数退避重试、Rate Limit（429）、API 错误分级处理 |
| 14:00–14:45 | 实现流式 LLM 接口与健壮重试封装（完成 `exercise.py`） |
| 14:45–15:15 | 测试超时、模拟 429 限流、5xx 重试与 401 不可重试异常场景 |

---

## 二、核心知识精讲

### 1. 为什么必须掌握 Streaming（流式输出）？

LLM 生成一段 500 字的论文摘要往往需要 5~15 秒。如果不使用流式输出，用户只能对着转圈圈的白屏苦等 15 秒；而开启流式输出后，模型每生成一个 Token 就立刻推给前端：
- **TTFT（Time To First Token，首字延迟）** 通常只有 0.3~1.5 秒，极大改善交互体验。
- **避免网关超时**：很多反向代理（Nginx / 云负载均衡）默认 30s 无响应就断连，流式持续发送数据块能保持连接活跃。
- **提前中止**：用户发现方向不对时可以立刻取消请求，节省后续生成 Token 成本。

### 2. SSE（Server-Sent Events）基本概念

LLM 文本流式接口几乎统一采用 **SSE（Server-Sent Events）** 协议（而非笨重的 WebSocket），因为 LLM 对话是典型的“客户端发一次 POST，服务端单向持续推送文本流”场景：

- 响应头：`Content-Type: text/event-stream; charset=utf-8`，通常附带 `Cache-Control: no-cache`。
- 协议帧格式：每个事件由 `data: <负载>\n\n`（**双换行 `\n\n` 结束一帧**）组成，例如 OpenAI 的流式数据帧：

```text
data: {"id":"chatcmpl-1","choices":[{"delta":{"content":"大"}}]}

data: {"id":"chatcmpl-1","choices":[{"delta":{"content":"模型"}}]}

data: [DONE]
```

在 Python SDK 中，只需传入 `stream=True`，SDK 会返回一个可迭代的 `Stream[ChatCompletionChunk]`：

```python
# 概念演示：消费 OpenAI 流式分块（注意 delta.content 可能为 None）
stream = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": "用三句话介绍 SSE 协议。"}],
    stream=True,
)
for chunk in stream:
    if not chunk.choices:
        continue
    delta_text = chunk.choices[0].delta.content
    if delta_text:
        print(delta_text, end="", flush=True)
print()
```

### 3. API 错误分类：哪些该重试？哪些绝不该重试？

这是后端与 AI 工程面试中的**必考题**。盲目对所有异常 `except Exception: retry` 既浪费配额又掩盖 Bug！

| 异常类型（`openai` SDK） | HTTP 状态码 | 是否应该重试？ | 正确处理策略 |
|---|---|---|---|
| `APITimeoutError` | 超时（无状态码） | **是** | 指数退避重试；必要时合理调大 `timeout` |
| `APIConnectionError` | 网络抖动/DNS/断连 | **是** | 指数退避重试 |
| `RateLimitError` | `429` | **是** | 优先尊重响应头 `Retry-After`，否则指数退避 + 随机抖动 |
| `InternalServerError` | `500 / 502 / 503 / 504` | **是** | 服务端临时故障，指数退避重试 |
| `AuthenticationError` | `401` | **否** | API Key 无效/过期，立刻失败并告警 |
| `PermissionDeniedError` | `403` | **否** | 账户无权限或地区受限，立刻失败 |
| `BadRequestError` | `400` | **否** | 参数错误/上下文超限/模型名写错，重试 100 次也会失败 |
| `NotFoundError` | `404` | **否** | `base_url` 或模型不存在，立刻失败 |

### 4. 指数退避（Exponential Backoff）+ 随机抖动（Jitter）

如果并发的 50 个请求同时遭遇 429 限流，又都在精确的 1 秒后一起重试，会形成**惊群效应（Thundering Herd）**，再次瞬间把接口打挂。

标准退避等待公式：

$$\text{delay} = \min(\text{base\_delay} \times 2^{\text{attempt}}, \text{max\_delay}) + \text{random.uniform}(0, \text{jitter})$$

同时，OpenAI Python SDK 默认开启了内置重试（`max_retries=2`）。当你自己编写可控的重试策略或做超时/重试测试时，可以显式传入 `OpenAI(..., max_retries=0)` 关闭 SDK 隐藏重试，由你自己的重试器统一记录日志和指标，避免“外层重试 3 次 × 内层重试 2 次 = 实际打了 9 次请求”的重试放大问题！

### 5. 超时精细控制

推荐使用 `httpx.Timeout` 区分不同阶段超时，而不是一个笼统数字：
- `connect=5.0`：建立 TCP/TLS 连接超过 5 秒立刻失败。
- `read=30.0`：等待服务端返回首个字节（或流式两个 chunk 之间）超过 30 秒判定超时。
- `write=10.0`：发送请求体超时。

---

## 三、动手练习说明

今日练习文件：[`exercise.py`](./exercise.py)

### 核心需求

1. **自定义领域异常与错误分类函数**：
   - 定义 `LLMServiceError`（基类）、`LLMRetryableError`（可重试异常）、`LLMNonRetryableError`（不可重试异常）。
   - 实现 `is_retryable_exception(exc: Exception) -> bool`：准确区分超时/连接错误/429/5xx（返回 `True`）与 400/401/403/404/ValueError（返回 `False`）。
2. **实现带指数退避与随机抖动的通用重试执行器 `execute_with_retry(...)`**：
   - 参数：`func: Callable[[], T]`、`max_retries: int = 3`、`base_delay: float = 0.5`、`max_delay: float = 8.0`、`sleep_fn: Callable[[float], None] = time.sleep`（注入 `sleep_fn` 便于单测加速与验证退避时长！）。
   - 若执行成功直接返回结果；
   - 若抛出不可重试异常，**立即原样向上抛出（0 次重试）**；
   - 若抛出可重试异常且未耗尽重试次数，计算退避时间并记录日志后休眠再重试；
   - 若耗尽重试次数仍失败，抛出带重试次数说明的 `LLMRetryableError`。
3. **实现流式调用与 SSE 帧生成器**：
   - `stream_chat(...) -> Iterator[str]`：调用 `stream=True`，逐块 `yield` 非空文本增量（同时注意记录首字延迟 TTFT 与总耗时）。
   - `format_sse_event(data: str | dict[str, Any], event: str | None = None) -> str`：按标准 SSE 规范格式化单条事件帧（若 `data` 为字典则转为 JSON 字符串，每帧以 `\n\n` 结尾）。
   - `stream_as_sse(chunks: Iterator[str]) -> Iterator[str]`：将文本块流包装为标准 SSE 事件流，并在结束时输出 `data: [DONE]\n\n`；若流式中途发生异常，输出一条 `event: error\ndata: {...}\n\n` 帧而不是让前端永远挂起。
4. **实现离线故障演练测试 `run_fault_injection_tests()`**：
   - 测试 1：模拟前 2 次触发临时限流（`429` / `LLMRetryableError`）、第 3 次成功 → 断言最终成功且记录了 2 次递增退避等待。
   - 测试 2：模拟认证失败（`LLMNonRetryableError` / `401`）→ 断言**立刻失败，不进行任何重试**（调用次数 == 1）。
   - 测试 3：模拟持续超时（`TimeoutError`）耗尽全部重试 → 断言抛出 `LLMRetryableError` 且总调用次数 == `1 + max_retries`。
   - 测试 4：模拟 SSE 流中途抛出异常 → 断言能收到前置正常 `data:` 帧以及最后的 `event: error` 帧。

---

## 四、常见坑与排错指南

1. **忘记处理 `chunk.choices` 为空或 `delta.content is None`**
   - **症状**：流式遍历到最后一个 chunk（通常带 `usage` 统计或 `finish_reason="stop"`）时触发 `IndexError` 或 `TypeError: can only concatenate str (not "NoneType") to str`。
   - **解决**：每次迭代都先判断 `if not chunk.choices: continue`，再取出 `delta = chunk.choices[0].delta.content`，仅在 `delta` 非空时 `yield`。
2. **重试放大（Retry Amplification）**
   - **症状**：自己写了 `max_retries=3`，但日志里发现一次故障实际等待了很久、发了 9 次请求。
   - **解决**：`openai` SDK 默认自带 `max_retries=2`！如果在外层自己实现重试机制，务必在初始化客户端时设置 `OpenAI(..., max_retries=0)`。
3. **在流式已经开始输出一半之后强行重试**
   - **症状**：用户屏幕上已经吐出“深度学习是……”，网络断开后代码自动重试，结果屏幕变成“深度学习是……深度学习是指……”，内容拼接错乱。
   - **解决**：自动重试只适用于**尚未向客户端发出任何字节之前**（建连/首包阶段）；一旦流式传输中途断开，应发送清晰的 `error` 事件通知前端，由前端提示用户重发或续写。
4. **SSE 事件帧少写了一个换行符**
   - **症状**：浏览器或前端 `EventSource` 收不到数据，直到整个流关闭才一次性全部吐出。
   - **解决**：SSE 规范严格要求每个事件以**两个换行符 `\n\n`** 分隔，并且服务端响应不能被缓冲（在 FastAPI / Nginx 场景要注意 `X-Accel-Buffering: no`）。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 什么是 TTFT（Time To First Token）？流式输出为什么能显著降低用户感知延迟？
2. SSE 协议的数据帧格式是什么？它和 WebSocket 在 LLM 聊天场景中各有什么优缺点？
3. HTTP 状态码 `400`、`401`、`429`、`503` 分别代表什么含义？其中哪些应该自动重试，哪些绝不应该重试？
4. 为什么指数退避（Exponential Backoff）通常还要叠加随机抖动（Jitter）？
5. 如果流式输出进行到第 50 个 Token 时突然断网，你认为后端应该直接静默重试还是发送错误事件？为什么？

---

## 六、延伸阅读

- [OpenAI Streaming Responses 文档](https://platform.openai.com/docs/guides/streaming-responses)
- [OpenAI API 错误码与限流处理指南](https://platform.openai.com/docs/guides/error-codes)
- [MDN: Using Server-Sent Events (SSE)](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events/Using_server-sent_events)
- [HTTPX Timeouts 官方文档](https://www.python-httpx.org/advanced/timeouts/)
