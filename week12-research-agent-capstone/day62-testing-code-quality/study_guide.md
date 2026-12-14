# Day 62｜2 月 18 日：端到端自动化测试套件与代码质量

> **日期**：2027.02.19  
> **所属阶段**：第 13 周 — Research Agent 项目完善  
> **当天应掌握**：掌握为 FastAPI + LLM Agent 项目编写可重复、不依赖外网的 `pytest` 自动化测试套件（覆盖 API、Agent 主流程与异常失败场景），并用测试驱动修复核心代码缺陷。

---

## 一、时间安排

| 时间段 | 核心任务 | 产出检查 |
|---|---|---|
| **09:00–10:00** | 复习 `pytest` fixtures、`monkeypatch`、`TestClient` 与异步测试；盘点现有项目测试覆盖盲区 | 列出 API / Agent / RAG / DB / 异常 5 类测试矩阵 |
| **10:15–12:15** | 编写 API 测试、Agent 多步工作流测试（含恢复）以及异常场景测试（工具超时、幻觉引用、DB 异常） | 完成 `test_capstone_suite.py` 并集成到项目 `tests/` 目录 |
| **14:00–14:45** | 运行完整 `pytest -v`（可选加 `pytest-cov` 查看核心模块覆盖率）以及代码静态检查（`ruff`） | 确认核心测试全部通过，定位失败用例根因 |
| **14:45–15:15** | 修复测试暴露出的主要问题，清理死代码与未处理异常，提交 Git | `git commit -m "test: add comprehensive API, workflow and failure-mode tests"` |

---

## 二、核心知识精讲

### 1. 测试 LLM / Agent 应用的最大误区：直接在单测里调真实 OpenAI API

很多初学者写 Agent 测试时直接调用真实 LLM 和真实外网搜索，很快会遇到 4 个问题：
- **慢**：跑 20 个用例花 10 分钟，根本不想经常跑。
- **贵**：每次改一行代码跑一遍 CI 都要花钱。
- **不稳定（Flaky）**：今天 LLM 换了句措辞、或者 ArXiv 临时超时，测试就莫名其妙挂了。
- **测不到异常分支**：你很难让真实的 OpenAI 服务器“按你的要求在 10:05 准时返回 HTTP 429”来测试你的重试逻辑！

**正确工程实践（测试金字塔）**：
1. **70% 单元测试 & 组件集成测试（确定性、毫秒级、零外网依赖）**：
   - 使用 **依赖注入（Dependency Injection）** 或 `FakeLLM` / `FakeTool` 替换真实外部调用。
   - 重点验证：**FastAPI 参数校验、状态码、工作流状态转移、重试与降级、引用核验、数据库事务与断点恢复**。
2. **20% 离线评估集测试（30+ 真实研究任务评测）**：
   - 在专门的 `eval/` 脚本中按需运行真实 LLM，配合 Langfuse 记录准确率、延迟与 Token 成本（不放在每次提交必跑的 `pytest` 里）。
3. **10% 端到端冒烟测试（Smoke Test）**：
   - 标记 `@pytest.mark.e2e`，默认跳过，发布前或验收时通过 `pytest -m e2e` 跑 1~2 条真实链路。

### 2. FastAPI `dependency_overrides` 黄金模式

FastAPI 内置了极其优雅的测试依赖替换机制——不需要粗暴地 `monkeypatch` 全局变量，直接覆盖 `Depends(...)` 即可：

```python
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

app = FastAPI()


def get_service():
    return {"mode": "real_prod_service"}


@app.get("/ping")
def ping(svc=Depends(get_service)):
    return {"status": "ok", "mode": svc["mode"]}


def test_ping_with_override():
    # 测试时临时替换为 Fake 依赖
    app.dependency_overrides[get_service] = lambda: {"mode": "fake_test_service"}
    try:
        client = TestClient(app)
        resp = client.get("/ping")
        assert resp.status_code == 200
        assert resp.json()["mode"] == "fake_test_service"
    finally:
        # 务必在 teardown 中清理，避免污染其他测试用例！
        app.dependency_overrides.clear()
```

### 3. 异常与失败模式测试（Failure-Mode Testing）

面试官非常喜欢问：“你的 Agent 测试了哪些异常情况？”下面 5 类异常场景必须覆盖：
1. **输入非法（422 Unprocessable Entity）**：`topic` 为空字符串、过短（< 3 字符）或超长（> 500 字符）。
2. **资源不存在（404 Not Found）**：查询不存在的 `task_id` 报告或状态。
3. **非法状态操作（409 Conflict）**：对已经 `completed` 的任务再次发起 `POST /resume`。
4. **工具超时 / 瞬时限流**：Fake 工具前两次抛出超时，验证自动重试或降级到备选工具。
5. **模型输出幻觉引用 / 畸形 JSON**：Fake LLM 返回了包含不存在引用 `[S99]` 的报告，验证后置校验器准确标记 `is_trustworthy=False` 或拦截告警。

### 4. 代码质量快速自检三件套

在跑完 `pytest` 后，推荐顺手跑两行静态质量检查（1 分钟消灭低级坏味道）：
```bash
# 安装轻量极速 linter/formatter：pip install ruff
ruff check app/ tests/
ruff format --check app/ tests/
```

---

## 三、动手练习说明

请完成同目录下的 [test_capstone_suite.py](./test_capstone_suite.py)（内置了一个精简版可独立运行的 FastAPI + Fake Service 迷你契约应用，供你练习完整的 `pytest` 自动化测试写法，之后将同样结构复制到你的正式项目 `tests/` 目录）：

### 核心要求
请补全以下 3 组共 9 个测试用例与 Fixtures：
1. **Fixtures**：
   - `fresh_store` / `client`：每个测试用例开始前构造干净的 Fake 仓储与 `TestClient`，确保测试之间**零状态污染**（`finally` 中清理 `dependency_overrides`）。
2. **Group 1 — API 契约测试**：
   - `test_health_endpoint`：验证 `/health` 返回 200 与服务状态；
   - `test_create_and_fetch_research_task`：提交 EEG Semantic Decoding 研究任务，校验返回 `201`、`task_id`、随后查询详情与最终报告包含引用；
   - `test_create_task_validation_error`：空 `topic` 或过短 `topic` 必须返回 `422`；
   - `test_get_nonexistent_task_returns_404`：查询不存在的 `task_id` 返回 `404`。
3. **Group 2 — Agent 工作流与断点恢复测试**：
   - `test_workflow_multi_step_and_citations`：验证多步规划步骤数 >= 2、收集到多来源证据且引用合法；
   - `test_resume_interrupted_task_succeeds`：预先构造一个处于 `interrupted` 状态的半成品任务，调用 `POST /api/v1/research/{task_id}/resume`，验证其仅补跑剩余步骤并最终变为 `completed`；
   - `test_resume_completed_task_returns_409`：对已 `completed` 的任务调用恢复接口，必须返回 `409 Conflict`。
4. **Group 3 — 异常与失败模式测试（参数化测试）**：
   - `test_tool_failure_triggers_fallback_or_graceful_error`：使用 `@pytest.mark.parametrize` 分别测试“主工具故障触发降级仍成功”和“所有工具崩溃时任务安全标记为 `failed` 而非 500 未捕获异常”；
   - `test_hallucinated_citation_flagged_untrustworthy`：模拟 Synthesizer 编造了不存在的 `[S99]`，验证返回结果中 `is_trustworthy is False` 且 `hallucinated_ids` 包含 `"S99"`。

运行命令：
```bash
pytest -v test_capstone_suite.py
```

---

## 四、常见坑与排错指南

1. **坑 1：测试之间共享了同一个内存数据库/字典，导致单独跑通过、一起跑失败**
   - **原因**：测试用例 A 创建的数据影响了测试用例 B 的条数断言。
   - **解决**：使用函数级（默认 `scope="function"`）fixture，每个用例重新初始化干净的 Store / 内存 SQLite。
2. **坑 2：忘了清理 `app.dependency_overrides`**
   - **原因**：前一个用例覆盖了错误注入的 Fake Service，后面用例全都在用坏的 Service。
   - **解决**：使用 `yield` fixture，在 `yield` 之后固定执行 `app.dependency_overrides.clear()`。
3. **坑 3：异步测试报错 `async def functions are not natively supported`**
   - **解决**：安装 `pytest-asyncio` 并在 `pyproject.toml` 配置 `asyncio_mode = "auto"`，或在用例上加 `@pytest.mark.asyncio`。
4. **坑 4：Mock 写得过死（Over-mocking），测的只是“Mock 本身”而不是业务代码**
   - **解决**：只 Mock **I/O 边界**（LLM HTTP 请求、外部搜索 API、MCP 网络调用），不要 Mock 你自己写的规划清洗函数、引用校验器、状态机和 SQL Repository。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 为什么自动化测试套件里不应该直接调用真实的 OpenAI / DeepSeek API？那真实 LLM 的效果质量应该怎么测？
2. FastAPI 的 `app.dependency_overrides` 是什么原理？为什么必须在 fixture teardown 里执行 `.clear()`？
3. 针对 Research Agent，除了“正常流程能跑通”，你最优先写的 4 个异常测试场景是什么？
4. 什么是“测试隔离（Test Isolation）”？举一个测试互相污染导致 Flaky Test 的例子。

---

## 六、延伸阅读

- [FastAPI — Testing Official Guide](https://fastapi.tiangolo.com/tutorial/testing/)
- [pytest — How to Use Fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [pytest — Parametrizing Fixtures and Test Functions](https://docs.pytest.org/en/stable/how-to/parametrize.html)
- [Ruff — An Extremely Fast Python Linter & Formatter](https://docs.astral.sh/ruff/)
