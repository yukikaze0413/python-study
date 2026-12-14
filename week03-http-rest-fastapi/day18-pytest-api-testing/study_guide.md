# Day 18｜12 月 18 日：pytest 单元测试、API 接口测试与本周验收

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 18｜12 月 10 日：pytest 单元测试

## 学习目标（当天应掌握）

- 理解自动化单元测试（Unit Testing）的价值，掌握测试编写的 **AAA 模式**（Arrange-Act-Assert）。
- 熟练使用 `pytest` 发现、筛选并执行测试，读懂测试失败报告。
- 掌握核心测试技巧：普通断言（`assert`）、异常断言（`pytest.raises`）、夹具复用（`@pytest.fixture`）、内置临时目录（`tmp_path`）以及参数化测试（`@pytest.mark.parametrize`）。
- 能为任务管理器编写至少 10 个覆盖正常流程、边界条件与异常路径的有效测试用例。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 理解单元测试概念、测试用例设计思路（正常/边界/异常）与断言机制 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 学习 `pytest`、fixture、`pytest.raises`、`tmp_path` 与 `@pytest.mark.parametrize`，完成 `test_task_service.py` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 为自己的 Task Manager 项目编写完整测试集（目标 >= 10 个有效用例）并全部跑绿 |
| 14:45–15:15 | 30 分钟 | 复盘测试覆盖场景，补漏边界用例，填写 `notes.md` 并 Commit |

---

## 核心知识精讲

### 1. 为什么不能只靠“手动运行 + 肉眼看 print”测试？

当你只有 30 行代码时，手动敲命令测试似乎很快；但一旦项目变成多模块工程，每次修改一个功能后：
- 你根本记不住之前有哪些边界情况（空标题、重复 ID、文件不存在、JSON 损坏）。
- 改好新 Bug 的同时，悄悄弄坏了旧功能（这叫**回归 Regression**）。

**单元测试（Unit Test）** 就是用代码去自动验证代码中最小独立单元（函数、方法、类）的行为是否符合预期。以后每次重构或加新功能，只需敲一行 `pytest`，1 秒钟就能给出明确的“全部通过”或“哪一行坏了”的反馈。

### 2. pytest 发现规则与 AAA 测试结构

先安装 pytest：`pip install pytest`。

pytest 自动发现测试遵循非常直观的命名约定：
- **测试文件**：以 `test_*.py` 或 `*_test.py` 命名。
- **测试函数**：以 `test_` 开头。
- **测试类**（可选）：以 `Test` 开头，且不要定义 `__init__`。

编写每个测试函数时，强烈推荐遵循 **AAA 三段式结构**：

```python
def calculate_discount(price: float, rate: float) -> float:
    if price < 0 or not (0 <= rate <= 1):
        raise ValueError("无效的价格或折扣率")
    return round(price * (1 - rate), 2)


def test_calculate_discount_normal():
    # Arrange（准备测试数据与前置条件）
    price = 100.0
    rate = 0.2

    # Act（执行被测行为）
    result = calculate_discount(price, rate)

    # Assert（验证结果是否符合预期）
    assert result == 80.0
```

> **pytest 的魔法**：只需要写 Python 原生的 `assert`，失败时 pytest 会自动展开表达式左右两边的值，精准指出差异，无需背诵 `assertEqual`、`assertTrue` 等繁琐方法名。

### 3. 测试异常：`pytest.raises`

高质量的测试不仅要测“传对参数能成功”，更要测“传错参数是否按约定抛出了正确的异常类型和提示信息”：

```python
import pytest


def test_calculate_discount_negative_price():
    # 只要 with 代码块里没有抛出 ValueError，这条测试就会失败！
    with pytest.raises(ValueError, match="无效的价格"):
        calculate_discount(-10.0, 0.2)
```

### 4. `@pytest.fixture`：复用测试前置准备与测试隔离

如果 10 个测试都需要先创建一个初始化好的 `TaskService`，把重复代码复制 10 遍既难维护又容易互相污染状态。`fixture` 专门用来提供**干净、可复用、每次测试独立重新构建**的测试数据或对象：

```python
import pytest


@pytest.fixture
def sample_users() -> list[dict[str, str]]:
    """每次测试函数执行前都会重新返回一个全新列表，互不污染。"""
    return [
        {"name": "Alice", "role": "dev"},
        {"name": "Bob", "role": "qa"},
    ]


def test_user_count(sample_users: list[dict[str, str]]) -> None:
    # 只需把 fixture 函数名作为参数名声明，pytest 会自动注入！
    assert len(sample_users) == 2


def test_add_user_does_not_affect_other_tests(sample_users: list[dict[str, str]]) -> None:
    sample_users.append({"name": "Charlie", "role": "pm"})
    assert len(sample_users) == 3
```

**极其好用的内置 Fixture：`tmp_path`**
测试文件读写（如保存/加载 `tasks.json`）时，**绝对不要**直接读写你项目根目录的真实数据文件！pytest 内置了一个叫 `tmp_path` 的 fixture（类型是 `pathlib.Path`），每次测试都会提供一个全新的临时文件夹，测完自动隔离：

```python
from pathlib import Path


def test_write_and_read_file(tmp_path: Path) -> None:
    data_file = tmp_path / "demo.txt"
    data_file.write_text("hello pytest", encoding="utf-8")
    assert data_file.read_text(encoding="utf-8") == "hello pytest"
```

### 5. `@pytest.mark.parametrize`：参数化测试

当你想用 5 组不同的输入（比如空字符串、纯空格、超长标题等）去验证同一个逻辑时，不要写 5 个几乎一模一样的测试函数，使用参数化装饰器即可自动展开成 5 个独立用例：

```python
import pytest


@pytest.mark.parametrize(
    "price, rate, expected",
    [
        (100.0, 0.0, 100.0),
        (100.0, 0.5, 50.0),
        (100.0, 1.0, 0.0),
        (99.9, 0.1, 89.91),
    ],
)
def test_calculate_discount_cases(price: float, rate: float, expected: float) -> None:
    assert calculate_discount(price, rate) == expected
```

### 6. pytest 常用命令行参数速查

```bash
# 运行当前目录下所有测试，并显示每个用例详细名称（-v = verbose）
pytest -v

# 只运行指定测试文件
pytest test_task_service.py -v

# 按关键字筛选运行（例如只跑函数名包含 delete 的测试）
pytest -k "delete" -v

# 遇到第一个失败立刻停止（排错时很实用）
pytest -x

# 允许在终端显示被测代码中的 print 输出
pytest -s
```

---

## 动手练习说明

本目录下为你准备了两个配套文件：

1. [task_service.py](./task_service.py)：一个结构清晰、带类型标注与自定义异常的任务管理服务模块（已实现大部分核心 CRUD 和持久化逻辑，并预留了 1 个 `search_tasks` 的 `# TODO` 供你体验 TDD）。
2. [test_task_service.py](./test_task_service.py)：pytest 测试脚手架，内含 1 个可直接跑通的示例测试和 10+ 个待实现的 `# TODO` 测试任务，涵盖：
   - 定义 `empty_service` 与 `populated_service` 两个 `@pytest.fixture`。
   - 测试新增、查询、按状态/优先级过滤、标记完成、删除等核心流程。
   - 使用 `pytest.raises` 测试不存在的任务 ID、非法标题、非法优先级、损坏 JSON 等异常场景。
   - 使用 `@pytest.mark.parametrize` 批量测试多组非法输入与状态流转。
   - 使用 `tmp_path` 测试 `save_to_json` / `load_from_json` 的完整读写往返。
   - 先在 `test_task_service.py` 写好 `search_tasks` 的测试（看到红灯），再回到 `task_service.py` 实现 `search_tasks`（看到绿灯）！

**运行验证命令**：
```bash
cd week03-git-testing-engineering/day18-pytest-api-testing
pytest -v
```

---

## 常见坑与排错指南

1. **坑 1：运行 `pytest` 提示 `collected 0 items`**
   - **原因**：文件名没有以 `test_` 开头（比如叫 `unit_tests.py`），或者测试函数名没有以 `test_` 开头。
   - **解决**：统一使用 `test_<模块名>.py` 和 `def test_<行为>_<预期>():`。
2. **坑 2：运行 `pytest` 报 `ModuleNotFoundError: No module named 'src'` 或找不到同目录模块**
   - **原因**：直接执行 `pytest` 时，`sys.path` 里不一定包含当前工作目录。
   - **解决**：使用 `python -m pytest -v` 运行（会自动把当前目录加入 `sys.path`），或者在项目根目录配置 `pyproject.toml` 的 `[tool.pytest.ini_options] pythonpath = ["."]`。
3. **坑 3：多个测试之间互相影响（单独跑通过，一起跑就失败）**
   - **原因**：共用了全局变量、类属性，或者读写了同一个本地磁盘文件。
   - **解决**：所有状态都通过 function 级别的 `@pytest.fixture` 现造现用；所有文件 I/O 一律使用 `tmp_path`。
4. **坑 4：写了 `pytest.raises(Exception)` 范围太宽**
   - **隐患**：即使代码因为拼写错误抛了 `NameError` 或 `TypeError`，宽泛的 `Exception` 也会把它吃掉并误判“测试通过”！
   - **解决**：永远断言最具体的异常类（如 `pytest.raises(TaskNotFoundError)`），必要时加上 `match="..."` 校验错误消息。

---

## 自测问答（不看资料能讲出来才算过）

1. 什么是测试的 AAA 模式？为什么强调每个测试只验证一件明确的事情？
2. `@pytest.fixture` 是如何传递给测试函数的？它相比全局变量有什么优势？
3. 测试文件保存和读取功能时，为什么推荐使用 pytest 内置的 `tmp_path` 而不是项目里的 `tasks.json`？
4. 什么时候应该使用 `@pytest.mark.parametrize`？写出它的基本装饰器语法。
5. 设计一个功能的测试用例时，通常应该从哪三个维度（至少说出三类场景）思考覆盖率？

---

## 延伸阅读

- pytest 官方入门文档：https://docs.pytest.org/en/stable/getting-started.html
- pytest Fixtures 官方教程：https://docs.pytest.org/en/stable/how-to/fixtures.html
- pytest Parametrize 官方文档：https://docs.pytest.org/en/stable/how-to/parametrize.html
- pytest `tmp_path` 文档：https://docs.pytest.org/en/stable/how-to/tmp_path.html

---

## 模块 2：Day 27｜12 月 19 日：API 测试与错误处理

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

请打开本目录下的 [test_api.py](./test_api.py)，为你在 Day 26（`../day17-fastapi-di-async/app.py`）中完成的任务管理 API 编写一套完整的自动化测试套件（包含 **12 个测试函数骨架**，超过本周"至少 10 个 API 测试"的验收标准）。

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

---

## 模块 3：Day 28｜12 月 20 日：第四周验收

## 当天应掌握（本周总验收目标）

今天是第 4 周的**周日验收与复盘日**。根据总计划原则：**如果没有达到本周的验收标准，不要为了赶进度而直接跳过薄弱知识点**。

到今天结束时，你必须能够独立确认以下 5 项硬指标全部达标：
1. **能运行 FastAPI 服务**：能用 `uvicorn` 正常启动任务管理 API 并访问 `/docs`（Swagger UI）。
2. **实现完整 CRUD**：创建、列表筛选分页、单条详情、更新、删除全部运行无误。
3. **使用 Pydantic 验证输入**：Request Model / Response Model 分离，非法输入稳定拦截为 `422`。
4. **至少 10 个 API 测试**：`pytest` 运行全部通过，覆盖正常流程、422、404、401 等场景。
5. **能解释一次完整的 HTTP 请求处理过程**：不看笔记，能像面试回答一样完整讲清客户端到 FastAPI 再回到客户端的全链路。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 逐个检查任务管理 API 的所有接口、状态码、Pydantic 模型、依赖注入与错误处理 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 完善最终版任务管理 API，完成本目录 `exercise.py` 端到端冒烟测试脚本并跑通真实运行中的服务 |
| 14:00–14:45 | 45 分钟 | 运行全量 `pytest` 测试套件、逐项检查 Swagger UI (`/docs`) 文档与 `acceptance_checklist.md` |
| 14:45–15:15 | 30 分钟 | 填写 `week_review.md` 与 `notes.md`，整理仓库并提交推送到 GitHub |

---

## 核心知识精讲：串起第 4 周全景（面试级口述模板）

本周最后一个验收标准是**"能解释一次完整的 HTTP 请求处理过程"**。下面为你梳理一条端到端的执行链路，**请理解它，然后合上页面用自己的话复述出来**：

```text
[1] Client (浏览器 / requests / httpx / 前端)
    │  构造 HTTP Request:
    │  POST /api/v1/tasks HTTP/1.1
    │  Headers: Content-Type: application/json, X-API-Key: dev-secret-key
    │  Body: {"title": "准备第5周 SQL", "priority": "high"}
    ▼
[2] 网络传输 (DNS 解析 -> TCP 三次握手 -> 若 HTTPS 则 TLS 握手)
    ▼
[3] ASGI Server (Uvicorn 监听 127.0.0.1:8000)
    │  解析原始字节流为 ASGI scope / receive / send 事件，交给 FastAPI(Starlette)
    ▼
[4] FastAPI 路由匹配 (Method + Path)
    │  匹配不到路径 -> 404 Not Found
    │  路径对但方法不对 -> 405 Method Not Allowed
    ▼
[5] 依赖注入解析 Depends()
    │  依次执行 verify_api_key (失败直接抛 401)、get_task_repo 等依赖
    ▼
[6] 参数提取与 Pydantic v2 校验
    │  解析 Path / Query / Header / JSON Body 并做类型转换与规则校验
    │  校验不通过 -> 自动返回 422 Unprocessable Entity（路由函数不执行）
    ▼
[7] 执行路由函数 (async def 在主事件循环 / def 在线程池)
    │  调用 Repository / Service 完成业务逻辑（读写存储）
    │  业务异常（如 ID 不存在）-> 抛出 HTTPException (404) 或自定义异常
    ▼
[8] 响应序列化与过滤 (response_model=TaskResponse)
    │  按响应模型校验并剔除内部敏感字段 -> 序列化为 JSON 字节流 + 状态码 201 + 响应头
    ▼
[9] Uvicorn 将 HTTP Response 报文发回给 Client，Client 解析状态码与 JSON Body
```

### 单元测试 (`TestClient`) vs 冒烟测试 (`exercise.py` 对真实运行服务发请求)

- **单元测试（Day 27 `TestClient`）**：在进程内模拟 ASGI 调用，极快、隔离度高，用来验证每个接口和边界逻辑。
- **端到端冒烟测试（Day 28 `exercise.py`）**：真正用 `uvicorn` 把服务跑在 `http://127.0.0.1:8000` 上，再用外部 HTTP 客户端（`requests`）按真实用户流程从头走到尾（健康检查 → 鉴权失败 → 校验失败 → 创建 → 查询 → 更新 → 异步分析 → 删除 → 404），验证网络端口、序列化、OpenAPI 文档和整体集成没有任何遗漏！

---

## 动手练习说明

今天的验收包含两项动手产出：

### 1. 端到端 API 冒烟测试脚本：[exercise.py](./exercise.py)
补全 `exercise.py` 中的 `# TODO`，使其能够对**真实启动在 `http://127.0.0.1:8000` 的任务管理 FastAPI 服务**执行自动化端到端验收：
1. `check_health_and_docs(base_url)`：验证 `GET /health` 返回 `200`，且 `GET /openapi.json` 返回合法 OpenAPI 规范 JSON（包含 `/api/v1/tasks` 路径）。
2. `check_auth_and_validation(base_url)`：验证不带 API Key 创建任务返回 `401`，非法请求体（如空标题）返回 `422`。
3. `check_full_crud_lifecycle(base_url, api_key)`：完整跑通 **POST(201) → GET列表(200) → GET单条(200) → PATCH(200) → DELETE(204) → 再次GET(404)**，每步断言状态码与关键字段。
4. `check_async_endpoint(base_url, api_key)`：创建临时任务并调用异步分析接口，验证返回 `200` 后清理该临时任务。
5. 运行脚本并打印清晰的逐项 PASS/FAIL 汇总报告：
   ```bash
   # 终端 1：启动你的最终版任务管理 API（例如 day17-fastapi-di-async/app.py）
   uvicorn app:app --host 127.0.0.1 --port 8000

   # 终端 2：运行 Day 28 端到端验收脚本
   python exercise.py
   ```

### 2. 完整验收核对与周复盘
1. 逐条勾选 [acceptance_checklist.md](./acceptance_checklist.md)。
2. 填写 [../week_review.md](../week_review.md) 中的本周进度表与深度复盘思考题。
3. 使用 `git status` 检查没有提交 `__pycache__`、`.pytest_cache`、`.venv` 等垃圾文件，然后执行规范的 Git Commit 并 `git push` 到 GitHub。

---

## 常见坑与排错指南

1. **运行 `exercise.py` 时报错 `ConnectionRefusedError` / `requests.exceptions.ConnectionError`**
   - **原因**：还没有在另一个终端启动 `uvicorn app:app --port 8000`，或者端口号不一致。
   - **解决**：先确认浏览器能打开 http://127.0.0.1:8000/health ，再运行 `exercise.py`。
2. **冒烟测试执行完后，仓库里残留了测试数据**
   - **最佳实践**：端到端测试脚本创建的资源尽量在测试结束后通过 `DELETE` 清理（可以使用 `try ... finally`），保持运行环境整洁。
3. **Git 提交前把 `.pytest_cache`、`__pycache__` 或临时密钥一起提交了**
   - **解决**：运行 `git status` 和 `git diff --staged` 仔细检查待提交文件列表，确认 `.gitignore` 正常工作。
4. **口述 HTTP 流程时只背术语，讲不出具体细节**
   - **自查方法**：拿一个具体请求举例，比如 `PATCH /api/v1/tasks/3` Body `{"status": "done"}`，一步步说出它在你的 `app.py` 里依次经过了哪几行代码！

---

## 自测问答（第 4 周模拟面试速查）

1. 请完整解释一次 `POST /api/v1/tasks` 请求从客户端发出到 FastAPI 返回 `201` 响应的全过程。
2. `PUT` 和 `PATCH` 有什么区别？在 FastAPI + Pydantic v2 中你如何优雅地实现 `PATCH`？
3. FastAPI 中 `def` 路由和 `async def` 路由各适用于什么场景？如果误在 `async def` 中调用同步阻塞库会带来什么后果？
4. 你在任务管理 API 中用到了哪些 `Depends()` 依赖？它们在单元测试中带来了什么好处？
5. 如果第 5 周要把现在的内存仓库换成 PostgreSQL 数据库，你的哪些文件需要改动，哪些层（路由签名、Pydantic 模型、测试用例）基本可以不动？

---

## 延伸阅读

- FastAPI Deployment 概念概览（理解 Uvicorn 与进程模型）：https://fastapi.tiangolo.com/deployment/concepts/
- FastAPI Larger Applications（多文件 `APIRouter` 拆分，第 5 周项目可用）：https://fastapi.tiangolo.com/tutorial/bigger-applications/
- OpenAPI 规范简介：https://swagger.io/specification/
