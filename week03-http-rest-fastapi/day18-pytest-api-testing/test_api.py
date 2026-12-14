"""Day 18（第 3 周）动手练习：使用 `pytest` + FastAPI `TestClient` 编写 API 自动化测试。

学习目标 / 业务背景：
    无需手工启动 `uvicorn` 进程，直接通过 FastAPI 官方的 `TestClient`（底层基于 `httpx`）
    在内存进程中高速测试全部 HTTP 路由、鉴权拦截（401）、Pydantic 校验（422）、CRUD 状态码、
    分页筛选与异步接口；并通过 `app.dependency_overrides` 保证每条测试用例拥有完全独立的空仓库，
    做到零数据串扰、任意顺序执行都能稳定通过！

前置依赖与运行方式（Windows PowerShell，在 day18-pytest-api-testing 目录执行）：
    1. 前置条件：先完成 `../day17-fastapi-di-async/app.py` 中的所有 TODO。
    2. 安装依赖：
       pip install fastapi httpx pytest
    3. 运行 API 自动化测试套件：
       python -m pytest -v test_api.py

任务清单：
    1. 完善 `client` Fixture：使用 `app.dependency_overrides[get_task_repo]` 为每条测试注入全新 `InMemoryTaskRepository`，并在 `finally` 中清空覆写。
    2. 依次实现 `test_01_health_check` ~ `test_12_async_analyze_task_endpoint` 共 12 条端到端 API 测试用例。

核心工具与函数参数速查（API Reference）：
    1. fastapi.testclient.TestClient(app, base_url: str = "http://testserver", raise_server_exceptions: bool = True)
       - **重要坑点**：必须使用上下文管理器 `with TestClient(app) as test_client:`！
         如果直接写 `client = TestClient(app)` 而不用 `with`，FastAPI 的 `lifespan` 启动事件不会触发，
         导致 `request.app.state.started_at` 等属性不存在而报错 `AttributeError`！
       - HTTP 请求方法（返回 `httpx.Response` 对象）：
         - `client.get(url, *, params=None, headers=None)`
         - `client.post(url, *, json=None, headers=None)`
         - `client.patch(url, *, json=None, headers=None)`
         - `client.delete(url, *, headers=None)`

    2. httpx.Response 常用断言属性与方法
       - `resp.status_code: int`（例如 `200`、`201`、`204`、`401`、`404`、`422`）。
       - `resp.json() -> Any`：解析 JSON 响应体（注意 `204 No Content` 无响应体，不要对 204 调用 `.json()`！）。
       - `resp.content: bytes`：原始响应字节（测试 `204` 时断言 `resp.content == b""`）。
       - `resp.text: str`：原始文本，调试断言失败时打印很方便。

    3. app.dependency_overrides: dict[Callable, Callable]
       - 作用：FastAPI 专为测试设计的依赖替换注册表。
       - 标准写法：
         ```python
         fresh_repo = InMemoryTaskRepository()
         app.dependency_overrides[get_task_repo] = lambda: fresh_repo
         try:
             with TestClient(app) as test_client:
                 yield test_client
         finally:
             app.dependency_overrides.clear()
         ```
       - 坑点：忘记在 `finally` 中调用 `app.dependency_overrides.clear()` 会导致依赖覆写泄漏到其他测试文件！

    4. @pytest.fixture + yield 清理模式
       - 机制：`yield` 之前是 Setup（初始化资源并交给测试函数），`yield` 之后（尤其是 `finally` 块）是 Teardown（即使测试失败也保证执行清理）。

    5. pytest.fail(reason: str = "") -> NoReturn
       - 作用：显式让当前测试用例失败并输出提示（脚手架中的占位调用，实现测试逻辑后将其删除）。
"""

from __future__ import annotations

import sys
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# 将 Day 17 目录加入 sys.path 以便导入 app、依赖与仓库类
APP_DIR = Path(__file__).resolve().parent.parent / "day17-fastapi-di-async"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from app import (  # noqa: E402
    API_SECRET_KEY,
    InMemoryTaskRepository,
    app,
    get_task_repo,
)

AUTH_HEADERS = {"X-API-Key": API_SECRET_KEY}


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """为每个测试用例提供完全状态隔离的 `TestClient` Fixture。

    Yields:
        TestClient: 绑定了独立空仓库并已触发 `lifespan` 生命周期的测试客户端。

    实现步骤与边界条件:
        1. 创建一个全新的 `fresh_repo = InMemoryTaskRepository()`。
        2. 注册依赖覆写：`app.dependency_overrides[get_task_repo] = lambda: fresh_repo`。
        3. 在 `try ... finally` 中使用 `with TestClient(app) as test_client: yield test_client`，
           保证进入时触发 `lifespan` 初始化 `app.state.started_at`，退出时在 `finally` 中调用
           `app.dependency_overrides.clear()` 彻底清理覆写状态。
    """
    # TODO: 替换下方代码，按上述要求实现带依赖隔离的 TestClient fixture
    with TestClient(app) as test_client:
        yield test_client


# ============================================================================
# 一、系统与基础创建测试
# ============================================================================


def test_01_health_check(client: TestClient) -> None:
    """测试 `GET /health` 返回 200 且包含 `status == "ok"` 与 `task_count`。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 发送 `resp = client.get("/health")`。
        2. 断言 `resp.status_code == 200`。
        3. 解析 `data = resp.json()`，断言 `data["status"] == "ok"` 且 `"task_count" in data`（空仓应为 `0`）。
    """
    # TODO: 发送 GET /health，断言状态码为 200，且响应 JSON 中 status == "ok"
    pytest.fail("TODO: 请实现 test_01_health_check")


def test_02_create_task_success(client: TestClient) -> None:
    """测试携带有效 `X-API-Key` 创建任务成功（`201 Created`）。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 发送 `POST /api/v1/tasks`，传入 `json={"title": "编写 API 测试", "priority": "high"}` 与 `headers=AUTH_HEADERS`。
        2. 断言 `resp.status_code == 201`。
        3. 断言返回 JSON 中 `id >= 1`、`title == "编写 API 测试"`、`status == "todo"`、`priority == "high"`，
           且包含 `"created_at"` 与 `"updated_at"` 字段。
    """
    # TODO: 实现正常创建任务断言
    pytest.fail("TODO: 请实现 test_02_create_task_success")


def test_03_create_task_without_api_key_returns_401(client: TestClient) -> None:
    """测试缺少或错误的 `X-API-Key` 时创建任务被拒绝（`401 Unauthorized`）。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 不带 `headers` 发送 `POST /api/v1/tasks`（携带合法 JSON 体），断言 `status_code == 401`。
        2. 携带错误密钥 `headers={"X-API-Key": "wrong-key"}` 再次发送，断言 `status_code == 401`。
    """
    # TODO: 验证缺失与错误 API Key 均返回 401
    pytest.fail("TODO: 请实现 test_03_create_task_without_api_key_returns_401")


# ============================================================================
# 二、输入数据验证（422）测试
# ============================================================================


def test_04_create_task_blank_title_returns_422(client: TestClient) -> None:
    """测试标题为空字符串或纯空格时被 Pydantic 校验拦截并返回 422。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 携带 `headers=AUTH_HEADERS`（确保先通过鉴权，再测 422！），分别发送 `{"title": ""}` 与 `{"title": "   "}`。
        2. 断言两次请求的状态码均为 `422`。
    """
    # TODO: 分别发送 {"title": ""} 和 {"title": "   "}，断言状态码均为 422
    pytest.fail("TODO: 请实现 test_04_create_task_blank_title_returns_422")


def test_05_create_task_invalid_enum_or_extra_field_returns_422(client: TestClient) -> None:
    """测试非法优先级枚举值与未定义多余字段均返回 422。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 携带 `headers=AUTH_HEADERS`，发送 `{"title": "任务A", "priority": "urgent"}` -> 断言 `422`。
        2. 携带 `headers=AUTH_HEADERS`，发送 `{"title": "任务B", "is_admin": True}` -> 断言 `422`（验证 `extra="forbid"`）。
    """
    # TODO: 验证非法枚举和额外未定义字段均返回 422
    pytest.fail("TODO: 请实现 test_05_create_task_invalid_enum_or_extra_field_returns_422")


# ============================================================================
# 三、列表查询、筛选、分页与单条详情测试
# ============================================================================


def test_06_list_tasks_empty_returns_200(client: TestClient) -> None:
    """测试空仓库时列表接口返回 200（而非 404）且 `items == []`、`total == 0`。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端（依赖 `client` fixture 注入空仓！）。

    实现步骤与边界条件:
        1. 发送 `GET /api/v1/tasks`，断言 `status_code == 200`。
        2. 断言返回 JSON 中 `items == []` 且 `total == 0`。
    """
    # TODO: GET /api/v1/tasks，断言 status_code == 200，items == []，total == 0
    pytest.fail("TODO: 请实现 test_06_list_tasks_empty_returns_200")


def test_07_list_tasks_filter_and_pagination(client: TestClient) -> None:
    """测试按 `status`/`priority` 筛选以及 `limit`/`offset` 分页与越界拦截。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. Arrange：带 `AUTH_HEADERS` 创建 3 条不同 `status`/`priority` 的任务（例如含 1 条 `priority="high"`）。
        2. Act & Assert（筛选）：请求 `GET /api/v1/tasks?priority=high`，断言仅返回高优先级任务且 `total` 准确。
        3. Act & Assert（分页）：请求 `GET /api/v1/tasks?limit=2&offset=1`，断言 `total == 3` 且 `len(items) == 2`。
        4. Act & Assert（非法分页）：请求 `GET /api/v1/tasks?limit=200`，断言返回 `422`。
    """
    # TODO: 实现筛选、分页与越界参数断言
    pytest.fail("TODO: 请实现 test_07_list_tasks_filter_and_pagination")


def test_08_get_task_by_id_and_not_found(client: TestClient) -> None:
    """测试单条任务查询成功（200）、不存在 ID 返回 404，以及非法 ID（0）返回 422。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 创建 1 条任务并提取 `task_id`，请求 `GET /api/v1/tasks/{task_id}`，断言 `200` 且 `title` 匹配。
        2. 请求 `GET /api/v1/tasks/9999`，断言 `404`。
        3. 请求 `GET /api/v1/tasks/0`，断言 `422`（由 `Path(ge=1)` 拦截）。
    """
    # TODO: 实现单条详情 200 / 404 / 422 断言
    pytest.fail("TODO: 请实现 test_08_get_task_by_id_and_not_found")


# ============================================================================
# 四、更新（PATCH）与删除（DELETE）测试
# ============================================================================


def test_09_patch_task_partial_update(client: TestClient) -> None:
    """测试 PATCH 部分更新只修改传入字段，未传字段保持不变。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 创建任务：`{"title": "旧标题", "description": "保留描述", "status": "todo"}`。
        2. 发送 `PATCH /api/v1/tasks/{task_id}`，仅传 `json={"status": "done"}` 并带 `headers=AUTH_HEADERS`。
        3. 断言 `status_code == 200`、`status == "done"`，且 `title == "旧标题"`、`description == "保留描述"` 未被清空。
    """
    # TODO: 实现 PATCH 部分更新断言
    pytest.fail("TODO: 请实现 test_09_patch_task_partial_update")


def test_10_patch_missing_task_returns_404(client: TestClient) -> None:
    """测试更新不存在的任务返回 `404 Not Found`。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 发送 `PATCH /api/v1/tasks/9999`，传入 `json={"status": "done"}` 与 `headers=AUTH_HEADERS`。
        2. 断言 `status_code == 404`。
    """
    # TODO: PATCH /api/v1/tasks/9999（带上 AUTH_HEADERS），断言返回 404
    pytest.fail("TODO: 请实现 test_10_patch_missing_task_returns_404")


def test_11_delete_task_and_delete_again_returns_404(client: TestClient) -> None:
    """测试删除任务返回 `204 No Content` 且无响应体，之后查询或重复删除均返回 404。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 创建 1 条任务并提取 `task_id`。
        2. 发送 `DELETE /api/v1/tasks/{task_id}`（带 `AUTH_HEADERS`），断言 `status_code == 204` 且 `resp.content == b""`。
        3. 再次 `GET /api/v1/tasks/{task_id}`，断言 `404`。
        4. 再次 `DELETE /api/v1/tasks/{task_id}`（带 `AUTH_HEADERS`），断言 `404`。
    """
    # TODO: 实现删除 204 与删除后 404 断言
    pytest.fail("TODO: 请实现 test_11_delete_task_and_delete_again_returns_404")


# ============================================================================
# 五、异步接口测试
# ============================================================================


def test_12_async_analyze_task_endpoint(client: TestClient) -> None:
    """测试异步分析接口 `POST /api/v1/tasks/{id}/analyze` 正常响应与 404 场景。

    Args:
        client (TestClient): 隔离的 FastAPI 测试客户端。

    实现步骤与边界条件:
        1. 创建 1 条任务，调用 `POST /api/v1/tasks/{task_id}/analyze?delay_seconds=0.1`（缩短延迟加速测试），
           断言 `status_code == 200` 且返回 JSON 中 `task_id == task_id` 并包含分析结果字段。
        2. 对不存在 ID 调用 `POST /api/v1/tasks/9999/analyze?delay_seconds=0.1`，断言 `404`。
    """
    # TODO: 实现异步分析接口 200 与 404 断言
    pytest.fail("TODO: 请实现 test_12_async_analyze_task_endpoint")
