# Day 42｜1 月 3 日：第六周验收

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
$env:RUN_LIVE_LLM_TESTS="1"; pytest week06-llm-api-prompting/day42-week6-review/test_llm_service.py -v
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
pytest week06-llm-api-prompting/day42-week6-review/test_llm_service.py -v
```

3. 启动 `day41` 的 FastAPI 服务，或开启 `RUN_LIVE_LLM_TESTS=1` 跑通至少一次真实 API 在线冒烟测试。
4. 逐项完成 [`acceptance_checklist.md`](./acceptance_checklist.md) 和根目录的 [`week_review.md`](../week_review.md)。

---

## 四、常见坑与排错指南

1. **测试里修改了 `app.dependency_overrides` 却忘记清理**
   - **症状**：前一个测试注入了报错 Mock，导致后面的正常测试莫名其妙也报错。
   - **解决**：使用 `pytest.fixture` + `yield` + `finally: app.dependency_overrides.clear()`，保证每个测试用例环境完全隔离。
2. **跨目录导入 `day41-llm-service-integration/app.py` 报错 `ModuleNotFoundError`**
   - **原因**：目录名带有短横线 `-`，不能直接 `from day41-llm-service-integration import app`。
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
