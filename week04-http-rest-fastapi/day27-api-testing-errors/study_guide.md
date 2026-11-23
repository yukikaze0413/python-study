# Day 27｜12 月 19 日：API 测试与错误处理

## 当天应掌握

- 熟练使用 FastAPI 提供的 **`TestClient`**（基于 `httpx`）结合 **`pytest`** 编写无需启动独立服务器的自动化接口测试。
- 掌握测试隔离原则：使用 `pytest.fixture`、`with TestClient(app) as client:`（触发 `lifespan`）以及 `app.dependency_overrides` 保证每个测试互不污染。
- 掌握 FastAPI 的标准错误处理机制：`HTTPException`、自定义异常处理器（`@app.exception_handler`）以及 `RequestValidationError` 的定制。
- 能为任务管理 API 编写覆盖 **CRUD 全流程、错误输入（422）、鉴权失败（401）、资源不存在（404）** 的至少 10 个自动化测试用例，并整理完善的 API 文档。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 学习 `TestClient` 原理、API 自动化测试设计、`HTTPException` 与自定义异常处理器 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 编写覆盖 CRUD、错误输入（422）、不存在资源（404）、未授权（401）的测试用例，完成 `test_api.py` |
| 14:00–14:45 | 45 分钟 | 运行 `pytest -v`，修复暴露出的接口 Bug 或边界错误处理漏洞，确保至少 10 个测试全部绿色通过 |
| 14:45–15:15 | 30 分钟 | 整理并核对 Swagger/OpenAPI 文档与接口说明，填写 `notes.md`，完成 Git Commit |

---

## 核心知识精讲

### 1. 为什么要用 `TestClient` 做自动化测试，而不是只靠 Swagger 手动点？

每次修改代码后手动打开 Swagger 点一遍 6 个接口，既耗时又容易漏测边界条件（如空标题、重复删除、超范围分页）。
FastAPI 提供的 `TestClient` 可以**直接在内存中调用 ASGI 应用**，速度极快（跑 20 个接口测试通常不到 0.5 秒），并且天然融入 `pytest` 与 GitHub Actions CI！

### 2. `TestClient` 与测试隔离（概念示例）

下面以"笔记 API"为例演示标准测试写法（特别留意 `with TestClient(app) as client:` 和 `dependency_overrides`）：

```python
import pytest
from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

# 假设这是被测应用（真实项目中从 app.py 导入）
demo_app = FastAPI()

@demo_app.get("/notes/{note_id}")
def get_note(note_id: int):
    if note_id != 1:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Note {note_id} not found",
        )
    return {"id": 1, "title": "Hello"}


@pytest.fixture
def client():
    # 重要：必须使用 with 上下文管理器，才会触发 FastAPI 的 lifespan 启动与关闭事件！
    with TestClient(demo_app) as test_client:
        yield test_client


def test_get_existing_note(client: TestClient) -> None:
    resp = client.get("/notes/1")
    assert resp.status_code == 200
    assert resp.json()["title"] == "Hello"


def test_get_missing_note_returns_404(client: TestClient) -> None:
    resp = client.get("/notes/999")
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"].lower()
```

**利用 `dependency_overrides` 实现完美测试隔离**：
如果你的 `app` 使用 `Depends(get_task_repo)` 注入数据仓库，那么在 `pytest.fixture` 里可以给**每一个测试函数**注入一个全新的空 `InMemoryTaskRepository()`，测试结束后再 `app.dependency_overrides.clear()`：

```python
@pytest.fixture
def client():
    fresh_repo = InMemoryTaskRepository()
    app.dependency_overrides[get_task_repo] = lambda: fresh_repo
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
```

这样测试 A 创建的数据绝不会泄漏到测试 B，彻底消灭"单个测试能过，一起跑就挂"的测试污染问题！

### 3. `HTTPException` 与自定义全局异常处理器

1. **业务预期错误（主动抛出 `HTTPException`）**：
   - 资源找不到 → `raise HTTPException(status_code=404, detail="Task 99 not found")`
   - 未认证 → `raise HTTPException(status_code=401, detail="Invalid API Key", headers={"WWW-Authenticate": "ApiKey"})`
   - 冲突 → `raise HTTPException(status_code=409, detail="Task title already exists")`

2. **自定义领域异常 + 全局异常处理器（`@app.exception_handler`）**：
   当项目变大时，业务逻辑层（Service/Repo）最好抛出**业务异常**（如 `TaskNotFoundError`），再由 FastAPI 统一转换为标准 HTTP 响应，解耦业务逻辑与 HTTP 协议：

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class TaskNotFoundError(Exception):
    def __init__(self, task_id: int) -> None:
        self.task_id = task_id


app = FastAPI()


@app.exception_handler(TaskNotFoundError)
async def task_not_found_handler(request: Request, exc: TaskNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={
            "error_code": "TASK_NOT_FOUND",
            "message": f"Task with id={exc.task_id} was not found",
            "path": str(request.url.path),
        },
    )
```

### 4. API 测试用例设计矩阵（防遗漏）

为任何 REST API 写测试时，按以下 5 个维度拆解，轻松覆盖高质量用例：
1. **Happy Path（正常主流程）**：创建 → 列表查询 → 单条详情 → 更新 → 删除 → 再次查询确认 404。
2. **筛选、搜索与分页**：按状态/优先级过滤、空列表返回 200、`limit`/`offset` 切片与 `total` 总数准确性。
3. **输入校验边界（422）**：空字符串/纯空格标题、超长文本、非法枚举值、未知多余字段、路径参数 `task_id=0` 或 `task_id=abc`、非法分页 `limit=999`。
4. **认证与权限（401 / 403）**：写接口缺少 `X-API-Key` 或传错 Key。
5. **资源不存在与幂等边界（404）**：GET / PATCH / DELETE 不存在的 ID，以及重复删除同一个 ID。

---

## 动手练习说明

请打开本目录下的 [test_api.py](./test_api.py)，为你在 Day 26（`../day26-fastapi-di-async/app.py`）中完成的任务管理 API 编写一套完整的自动化测试套件（包含 **12 个测试函数骨架**，超过本周"至少 10 个 API 测试"的验收标准）。

### 任务要求
1. 先确认 Day 26 的 `app.py` 已完成全部 TODO（或者把你的最终版任务 API 接入 `test_api.py` 顶部导入处）。
2. 在 `test_api.py` 中：
   - 完善 `client` fixture，使用 `app.dependency_overrides[get_task_repo]` 为每个测试提供全新独立的内存仓库；
   - 实现全部 12 个测试用例（覆盖健康检查、创建、鉴权 401、参数校验 422、列表过滤与分页、单条详情、404、PATCH 部分更新、DELETE 与二次删除 404、异步分析接口）；
   - （加分项）回到你的 `app.py`，为某类业务错误补充一个自定义 `@app.exception_handler` 或统一错误返回格式，并写测试验证。
3. 运行测试命令，确保全部绿色通过：
   ```bash
   pytest -v test_api.py
   ```
4. 检查 Swagger 文档（`/docs`）：
   - 确认每个路由都有清晰的 `tags`、`summary` / docstring、请求体示例和响应模型；
   - 核对 Day 23 的 `api_spec_template.md`，确保接口文档与实际实现完全一致。

---

## 常见坑与排错指南

1. **报错 `ModuleNotFoundError: No module named 'httpx'`**
   - **原因**：FastAPI 的 `TestClient` 底层依赖 `httpx` 库。
   - **解决**：执行 `pip install httpx pytest`。
2. **直接写 `client = TestClient(app)` 而没用 `with` 语句，导致 `AttributeError: 'State' object has no attribute 'repo'`**
   - **原因**：不用 `with TestClient(app) as client:` 时，Starlette **不会**触发 `lifespan` 启动事件，因此 `app.state.repo` 根本没初始化！
   - **解决**：始终使用 `with TestClient(app) as client:`。
3. **测试之间互相影响（单独跑通过，全部一起跑失败）**
   - **原因**：多个测试共享了同一个全局 `TASKS_DB` 或同一个 `InMemoryTaskRepository` 实例，导致 ID 计数和记录条数累加。
   - **解决**：在函数级（默认 `scope="function"`）fixture 中每次实例化全新 Repository，并通过 `dependency_overrides` 注入。
4. **测试异步接口时忘了 `TestClient` 本身就是同步调用的**
   - **提示**：用 `TestClient` 测试 `async def` 路由时，测试函数直接写普通 `def test_xxx(client)` 即可，不需要 `async def` 或 `pytest-asyncio`；只有使用 `httpx.AsyncClient` 时才需要异步测试框架。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么在测试带 `lifespan` 的 FastAPI 应用时必须用 `with TestClient(app) as client:`？
2. `app.dependency_overrides` 的作用是什么？为什么测试完成后必须在 `finally` 里调用 `clear()`？
3. 在 FastAPI 中，`HTTPException`（例如 404）和 Pydantic 校验失败（422）分别在请求生命周期的哪个阶段触发？
4. 如果后端代码内部抛出了一个未捕获的 `ZeroDivisionError`，`TestClient` 默认会直接把 Python 异常抛出来还是返回 `500`？如何通过 `TestClient(app, raise_server_exceptions=False)` 测试 `500` 响应？
5. 列出你认为一个生产级 CRUD API 至少必须覆盖的 5 类测试用例。

---

## 延伸阅读

- FastAPI Testing 官方指南：https://fastapi.tiangolo.com/tutorial/testing/
- Testing Dependencies with Overrides：https://fastapi.tiangolo.com/advanced/testing-dependencies/
- Handling Errors（HTTPException 与自定义异常处理器）：https://fastapi.tiangolo.com/tutorial/handling-errors/
- pytest Fixtures 官方文档：https://docs.pytest.org/en/stable/how-to/fixtures.html
