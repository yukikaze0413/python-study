# Day 41｜1 月 2 日：LLM 应用综合练习

> **阶段**：第三阶段 — LLM 应用开发（第 6 周 Day 6）  
> **日期**：2027 年 1 月 2 日  
> **当天应掌握**：
> - 能将 LLM Client、Prompt 模板、结构化输出、流式 SSE 与错误处理整合成一个可运行的 FastAPI 后端服务

---

## 一、今日时间安排

| 时间段 | 学习/任务内容 |
|---|---|
| 09:00–10:00 | 回顾本周四大核心模块：LLM Client（Day 37）、Prompt 模板（Day 38）、结构化 JSON 校验（Day 39）、Streaming & 错误处理（Day 40） |
| 10:15–12:15 | 开发**论文摘要服务**（支持文本输入、结构化 JSON 摘要与 SSE 流式摘要） |
| 14:00–14:45 | 接入 FastAPI（完成 `app.py`），通过 Swagger UI / `curl` 测试所有接口 |
| 14:45–15:15 | 更新本周/项目 README，补充接口文档、启动方式与调用示例 |

---

## 二、核心知识精讲

### 1. LLM 后端服务的分层架构（Clean Architecture 实战）

把 LLM 封装进 FastAPI 服务时，最忌讳把 `OpenAI(...)`、长段 Prompt、JSON 清洗、HTTP 状态码映射全部糊在一个路由函数里。推荐清晰划分为 **4 层**：

```text
HTTP 请求
   │
   ▼
[1. API 路由层 (FastAPI Router)]
   - 请求参数校验 (Pydantic Request Schema)
   - 依赖注入获取 Service 实例 (Depends)
   - 将领域异常映射为标准 HTTP 状态码 (422 / 429 / 502 / 504)
   │
   ▼
[2. 业务服务层 (PaperSummaryService)]
   - 调用 Prompt 模板拼装 messages
   - 编排结构化输出校验 & 修复循环
   - 编排流式 SSE 输出与日志记录
   │
   ▼
[3. 协议适配层 (LLMClient / Gateway)]
   - 统一封装 OpenAI 兼容 SDK 调用
   - 负责超时、指数退避重试、错误分类、Token/延迟统计
   │
   ▼
[4. 外部模型服务 (OpenAI / DeepSeek / Qwen ...)]
```

**分层带来的巨大收益（面试加分点）**：
- **可测试性**：通过 FastAPI 的 `Depends(get_summary_service)` + `app.dependency_overrides`，在 Day 42 编写自动化测试时无需消耗真实 API 额度就能 100% 覆盖接口路由、校验与异常分支。
- **职责单一**：修改 Prompt 只需动模板层，换模型只需改配置，换 Web 框架不影响业务逻辑。

### 2. FastAPI 中接入流式 SSE 接口的关键细节

在 FastAPI 中返回 SSE 流，需要使用 `fastapi.responses.StreamingResponse`：

```python
# 概念演示：FastAPI SSE 流式响应的标准写法
from collections.abc import Iterator
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

demo_app = FastAPI()

def event_stream() -> Iterator[str]:
    for token in ["Hello", ", ", "FastAPI", " SSE!"]:
        yield f'data: {{"delta": "{token}"}}\n\n'
    yield "data: [DONE]\n\n"

@demo_app.post("/demo/stream")
def demo_stream() -> StreamingResponse:
    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 防止 Nginx 等反向代理缓冲导致前端卡顿
        },
    )
```

> **同步 vs. 异步注意**：  
> 如果你的 `LLMClient` 使用的是同步 `openai.OpenAI` 客户端，那么 FastAPI 路由函数请使用普通 `def`（FastAPI 会自动将其放到线程池执行，**不会阻塞事件循环**）；如果使用 `openai.AsyncOpenAI`，路由函数则使用 `async def` + `AsyncIterator`。**千万不要在 `async def` 里直接调用同步阻塞的网络请求！**

### 3. 后端服务中的错误码映射规范

永远不要把 LLM SDK 原始报错堆栈（可能暴露内部 URL 或敏感上下文）直接甩给调用方，而应映射为清晰的 HTTP 状态码与统一错误体：

| 内部场景 / 异常 | 推荐 HTTP 状态码 | 说明 |
|---|---|---|
| 输入论文文本为空、过短或过长 | `422 Unprocessable Entity` | FastAPI + Pydantic 自动校验返回 |
| LLM 输出经多次修复仍无法满足 Schema | `502 Bad Gateway` | 上游模型返回非法数据 |
| 上游模型触发限流（429）且重试耗尽 | `429 Too Many Requests` | 告知调用方稍后重试 |
| 上游模型超时（Timeout） | `504 Gateway Timeout` | 上游响应超时 |
| 上游鉴权失败（401）或配置错误 | `500 Internal Server Error` | 服务端自身配置故障，日志告警，对外隐藏密钥细节 |

### 4. 结构化请求日志与追踪 ID（Request ID）

在生产 LLM 服务中，每条请求日志至少应该记录：
- `request_id`（UUID 短串，同时放进响应头 `X-Request-ID`，方便排查）
- `endpoint`（结构化接口还是流式接口）
- `input_chars`（输入文本长度）
- `model`、`total_tokens`、`latency_ms`
- `status`（`success` / `error` 及错误类型）

---

## 三、动手练习说明

今日练习文件：[`app.py`](./app.py)

### 核心接口契约

1. **`GET /health`**：
   - 返回服务运行状态、当前配置的模型名和时间戳，例如 `{"status": "ok", "model": "..."}`。
2. **`POST /api/v1/summarize`**（结构化论文摘要接口）：
   - **请求体（`PaperSummaryRequest`）**：
     - `text: str`（必填，最小长度 30 字符，最大长度 20,000 字符，去首尾空白）
     - `language: Literal["zh", "en"] = "zh"`（输出语言，默认中文）
     - `max_tokens: int = Field(default=1024, ge=128, le=4096)`
   - **响应体（`PaperSummaryResponse`）**：
     - `request_id: str`
     - `model: str`
     - `latency_ms: float`
     - `usage: UsageInfo`（`prompt_tokens` / `completion_tokens` / `total_tokens`）
     - `summary: PaperSummaryData`（包含 `title`、`research_problem`、`methodology`、`key_findings: list[str]`、`limitations: list[str]`、`keywords: list[str]`、`one_sentence_summary`）
3. **`POST /api/v1/summarize/stream`**（SSE 流式论文摘要接口）：
   - **请求体**：同 `PaperSummaryRequest`。
   - **响应**：`text/event-stream`，按 `data: {"delta": "..."}\n\n` 实时推送摘要内容，最后发送 `data: [DONE]\n\n`；中途异常发送 `event: error\ndata: {...}\n\n`。

### 实现步骤

1. 完成 `app.py` 中的 `OpenAILLMGateway`（封装 Day 37 & Day 40 的超时、重试与流式调用）。
2. 完成 `PaperSummaryService`（封装 Day 38 Prompt 模板与 Day 39 JSON 清洗 + Pydantic 校验 + 修复循环）。
3. 完成 FastAPI 路由、统一异常映射（`429` / `502` / `504` / `500`）与请求日志。
4. 启动本地服务并测试：

```bash
uvicorn app:app --reload --port 8000 --app-dir week06-llm-api-prompting/day41-llm-service-integration
```

5. 打开浏览器访问 `http://127.0.0.1:8000/docs` 测试 `/health` 和 `/api/v1/summarize`，并用 `curl -N` 测试 SSE 流式接口：

```bash
curl -N -X POST http://127.0.0.1:8000/api/v1/summarize/stream \
  -H "Content-Type: application/json" \
  -d '{"text": "Title: Demo Paper. Abstract: We propose a hybrid retrieval architecture combining BM25 and dense vectors for academic QA, improving recall by 12% on arXiv benchmarks.", "language": "zh"}'
```

---

## 四、常见坑与排错指南

1. **在 `async def` 路由中调用同步 `OpenAI` SDK 导致整个服务卡死**
   - **症状**：一个用户正在生成摘要（耗时 10 秒）时，其他用户连 `/health` 接口都卡住无响应。
   - **解决**：同步 SDK 必须配普通 `def` 路由函数（或者升级为 `AsyncOpenAI` 配 `async def`）。
2. **`curl` 测试 SSE 时看不到逐字输出，最后才一口气全部打印**
   - **原因**：`curl` 默认启用输出缓冲，或你的代码漏了 `\n\n`。
   - **解决**：测试时加上 `curl -N`（`--no-buffer`），并检查响应头是否为 `text/event-stream` 以及每帧末尾是否是双换行 `\n\n`。
3. **忘记限制用户输入的 `text` 最大长度**
   - **后果**：恶意或误操作粘贴 50 万字文本，直接打爆 Context Window 或产生高额账单。
   - **解决**：在 Pydantic `PaperSummaryRequest` 中严格声明 `min_length` 和 `max_length`（或在 Service 层增加 Token 预算检查）。
4. **每次 HTTP 请求都重新 `OpenAI(...)` 实例化导致性能下降**
   - **解决**：使用 `@lru_cache` 单例工厂函数提供 `PaperSummaryService`，并通过 FastAPI `Depends(...)` 注入到路由中——既复用连接池，又支持测试时 `dependency_overrides` 替换！

---

## 五、自测问答（不看资料能讲出来才算过）

1. 为什么在 FastAPI 中推荐通过 `Depends(get_summary_service)` 注入服务层，而不是在路由函数内部直接 `service = PaperSummaryService()`？
2. 当使用同步 `openai.OpenAI` SDK 时，FastAPI 的路由应该写成 `def` 还是 `async def`？背后的原理是什么？
3. 在流式接口（`StreamingResponse`）返回 `200 OK` 开始推流之后，如果中途 LLM 报错，FastAPI 的全局异常处理器还能把 HTTP 状态码改成 `502` 吗？应该怎么通知客户端？
4. 如果今天这个论文摘要服务要上线给 50 个同学同时用，你觉得还需要在哪几个地方加固（限流、超时、日志、费用监控）？

---

## 六、延伸阅读

- [FastAPI StreamingResponse 官方文档](https://fastapi.tiangolo.com/advanced/custom-response/#streamingresponse)
- [FastAPI Dependency Injection & Testing Overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/)
- [FastAPI Concurrency and `async / await` 原理说明](https://fastapi.tiangolo.com/async/)
