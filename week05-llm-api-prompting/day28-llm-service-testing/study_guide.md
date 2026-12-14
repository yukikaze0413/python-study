# Day 28｜2027 年 1 月 1 日：FastAPI 论文摘要服务集成与验收测试

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 41｜1 月 2 日：LLM 应用综合练习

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
uvicorn app:app --reload --port 8000 --app-dir week05-llm-api-prompting/day28-llm-service-testing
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

---

## 模块 2：Day 42｜1 月 3 日：第六周验收

> **阶段**：第三阶段 — LLM 应用开发（第 6 周 Day 7 — 周验收日）  
> **日期**：2027 年 1 月 3 日  
> **本周验收目标**：逐项检验并补齐第 6 周所有工程能力，确保产出一套**结构清晰、有日志、有错误处理、有自动化测试**的可运行 LLM 后端服务。

---

## 一、今日时间安排

| 时间段 | 学习/任务内容 |
|---|---|
| 09:00–10:00 | 全面检查 `LLMClient`（配置管理、连接复用、无状态设计、脱敏日志、参数透传） |
| 10:15–12:15 | 测试 FastAPI 论文摘要 API、结构化输出修复循环与 SSE 流式接口（完成并运行 `test_llm_service.py`） |
| 14:00–14:45 | 补齐错误处理、结构化日志与边界情况校验（对照 `acceptance_checklist.md` 逐项打勾） |
| 14:45–15:15 | 整理本周代码、确认无密钥泄露、提交 GitHub，并填写 [`week_review.md`](../week_review.md) |

---

## 二、核心知识精讲：如何测试依赖外部 LLM 的后端服务？

很多初学者写完 LLM 服务后只靠手动点一次 Swagger，不敢写自动化测试，原因是“真实调用 API 又慢、又花钱、输出还不确定”。在工程实践中，LLM 服务测试应该采用**双层测试策略**：

### 1. 第一层：离线确定性测试（Mock / Fake Gateway，每次提交必跑）

通过我们在 Day 41 引入的 `LLMGatewayProtocol` 接口抽象与 FastAPI 的 `app.dependency_overrides`，我们可以在单元测试中注入一个 `FakeLLMGateway`：
- **零费用、毫秒级执行**，完全不依赖外网和 API Key。
- **100% 确定性覆盖危险分支**：
  - 模拟模型第一轮输出非法 JSON、第二轮修复成功 → 验证 Repair Loop 真正生效！
  - 模拟模型连续输出垃圾文本耗尽修复次数 → 验证接口准确返回 `502 Bad Gateway`！
  - 模拟上游限流（`UpstreamRateLimitError`）和超时（`UpstreamTimeoutError`）→ 验证接口返回 `429` 和 `504`！
  - 模拟流式输出正常推流与中途断流 → 验证 SSE 帧格式、`[DONE]` 结束符与 `event: error`！

```python
# 概念演示：FastAPI dependency_overrides 替换外部 LLM 依赖
from fastapi.testclient import TestClient

# app.dependency_overrides[get_paper_summary_service] = lambda: fake_service
# try:
#     client = TestClient(app)
#     resp = client.post("/api/v1/summarize", json={...})
#     assert resp.status_code == 200
# finally:
#     app.dependency_overrides.clear()
```

### 2. 第二层：在线冒烟测试（Live Smoke Test，发版前/手动触发）

用 `@pytest.mark.skipif(not os.getenv("RUN_LIVE_LLM_TESTS"), reason="...")` 隔离少量真实 API 集成测试。平时 `pytest` 秒过；验收或切换新模型时运行：

```bash
# PowerShell 中开启在线测试
$env:RUN_LIVE_LLM_TESTS="1"; pytest week05-llm-api-prompting/day28-llm-service-testing/test_llm_service.py -v
```

### 3. 代码收尾与开源仓库卫生检查

在把本周代码 push 到 GitHub 之前，养成专业后端工程师的发版前习惯：
1. **密钥安全检查**：运行 `git status` 和 `git diff`，确认 `.env` 绝对不在暂存区，代码中无任何 `sk-` 开头的明文密钥。
2. **日志检查**：确认正常请求打印 `INFO`（含 `request_id`、`latency_ms`、`total_tokens`），可重试故障打印 `WARNING`，最终失败打印 `ERROR`，且不打印完整 API Key。
3. **代码整洁**：删除调试用的 `print("111")`，保持所有 `.py` 文件通过语法检查与 `pytest`。

---

## 三、动手练习说明

今日包含两个核心验收文件：
1. [`acceptance_checklist.md`](./acceptance_checklist.md) — 覆盖全部 6 条本周验收标准的逐项核查表
2. [`test_llm_service.py`](./test_llm_service.py) — 基于 `pytest` + `FastAPI TestClient` 的离线自动化测试与可选在线冒烟测试脚手架

### 执行步骤

1. 打开 [`test_llm_service.py`](./test_llm_service.py)，补全 `FakeLLMGateway` 与 7 个核心测试用例：
   - `test_health_endpoint`：验证 `/health` 返回 `200` 及 `status == "ok"`。
   - `test_summarize_success`：验证正常结构化摘要返回 `200`、包含 `X-Request-ID` 响应头以及完整的 `summary` 字段。
   - `test_summarize_repair_after_invalid_json`：模拟模型第 1 次返回残缺 JSON、第 2 次返回合法 JSON，验证服务自动修复成功且累计了 2 次 Token 消耗。
   - `test_summarize_invalid_output_returns_502`：模拟模型始终返回非法文本，验证接口返回 `502`。
   - `test_summarize_rate_limit_and_timeout_mapping`：验证上游限流映射为 `429`、超时映射为 `504`。
   - `test_summarize_validation_error_short_text`：验证输入少于 30 字符时自动返回 `422`。
   - `test_summarize_stream_sse_and_midstream_error`：验证 SSE 正常流包含 `data:` 帧和 `[DONE]`，以及流中途抛错时包含 `event: error`。
2. 运行离线测试，直到全部 `PASSED`：

```bash
pytest week05-llm-api-prompting/day28-llm-service-testing/test_llm_service.py -v
```

3. 启动 `day41` 的 FastAPI 服务，或开启 `RUN_LIVE_LLM_TESTS=1` 跑通至少一次真实 API 在线冒烟测试。
4. 逐项完成 [`acceptance_checklist.md`](./acceptance_checklist.md) 和根目录的 [`week_review.md`](../week_review.md)。

---

## 四、常见坑与排错指南

1. **测试里修改了 `app.dependency_overrides` 却忘记清理**
   - **症状**：前一个测试注入了报错 Mock，导致后面的正常测试莫名其妙也报错。
   - **解决**：使用 `pytest.fixture` + `yield` + `finally: app.dependency_overrides.clear()`，保证每个测试用例环境完全隔离。
2. **跨目录导入 `day28-llm-service-testing/app.py` 报错 `ModuleNotFoundError`**
   - **原因**：目录名带有短横线 `-`，不能直接 `from day28-llm-service-testing import app`。
   - **解决**：脚手架中已示范通过 `sys.path.insert(0, str(DAY41_DIR))` 安全导入 `app` 模块（未来在做最终大项目时，统一用合法的 Python 包名如 `src/llm/`）。
3. **测试通过但真实请求依然失败**
   - **原因**：Fake Gateway 假设的返回格式与真实服务商存在细微差别（比如真实服务商不支持 `response_format` 或 `usage` 为 `None`）。
   - **解决**：离线单测负责测逻辑与边界，上线/验收前必须跑一次真实的 Live Smoke Test 双重验证。

---

## 五、自测问答（本周总检，不看资料能讲出来才算过）

1. 如果面试官让你用 3 分钟介绍你本周开发的“FastAPI 论文摘要服务”，你会如何从架构分层、Prompt 管理、结构化输出保证、流式体验和容错设计五个方面来阐述？
2. 你是如何对依赖外部付费 LLM API 的接口编写自动化测试的？离线测试和在线测试各自测什么？
3. 本周你踩过最印象深刻的一个 LLM API 或 Prompt 坑是什么？你是如何定位并彻底解决的？

---

## 六、延伸阅读

- [FastAPI Testing 官方指南](https://fastapi.tiangolo.com/tutorial/testing/)
- [pytest Fixtures 官方文档](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [OpenAI Production Best Practices](https://platform.openai.com/docs/guides/production-best-practices)
