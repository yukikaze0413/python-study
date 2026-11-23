"""Day 27 动手练习：使用 pytest + FastAPI TestClient 编写任务管理 API 自动化测试。

运行方式（在 day27-api-testing-errors 目录执行）：
    pytest -v test_api.py

前置准备：
    1. 请先完成 ../day26-fastapi-di-async/app.py 中的所有 TODO（或将下方 APP_DIR 指向你自己的最终版任务 API 目录）。
    2. 确保已安装依赖：pip install fastapi httpx pytest
"""

from __future__ import annotations

import sys
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# 将 Day 26 目录加入 sys.path 以便导入 app、依赖与仓库类
APP_DIR = Path(__file__).resolve().parent.parent / "day26-fastapi-di-async"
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
    """为每个测试用例提供完全隔离的 TestClient。

    TODO 要求：
    1. 创建一个全新的 fresh_repo = InMemoryTaskRepository()。
    2. 使用 app.dependency_overrides[get_task_repo] = lambda: fresh_repo 覆盖默认仓库依赖。
    3. 在 try ... finally 结构中使用 `with TestClient(app) as test_client: yield test_client`，
       确保触发 lifespan 且测试结束后执行 app.dependency_overrides.clear()。
    """
    # TODO: 替换下方代码，按上述要求实现带依赖隔离的 TestClient fixture
    with TestClient(app) as test_client:
        yield test_client


# ============================================================================
# 一、系统与基础创建测试
# ============================================================================


def test_01_health_check(client: TestClient) -> None:
    """测试 GET /health 返回 200 且包含 status='ok' 与 task_count。"""
    # TODO: 发送 GET /health，断言状态码为 200，且响应 JSON 中 status == "ok"
    pytest.fail("TODO: 请实现 test_01_health_check")


def test_02_create_task_success(client: TestClient) -> None:
    """测试携带有效 X-API-Key 创建任务成功（201 Created）。"""
    # TODO:
    # 1. POST /api/v1/tasks，传入 {"title": "编写 API 测试", "priority": "high"} 与 headers=AUTH_HEADERS
    # 2. 断言状态码为 201
    # 3. 断言返回 JSON 中包含 id、title、status == "todo"、priority == "high"、created_at、updated_at
    pytest.fail("TODO: 请实现 test_02_create_task_success")


def test_03_create_task_without_api_key_returns_401(client: TestClient) -> None:
    """测试缺少或错误的 X-API-Key 时创建任务被拒绝（401 Unauthorized）。"""
    # TODO:
    # 1. 不带 headers 发送 POST /api/v1/tasks，断言返回 401
    # 2. 带错误 key {"X-API-Key": "wrong-key"} 发送 POST /api/v1/tasks，断言返回 401
    pytest.fail("TODO: 请实现 test_03_create_task_without_api_key_returns_401")


# ============================================================================
# 二、输入数据验证（422）测试
# ============================================================================


def test_04_create_task_blank_title_returns_422(client: TestClient) -> None:
    """测试标题为空字符串或纯空格时 Pydantic 校验拦截返回 422。"""
    # TODO: 分别发送 {"title": ""} 和 {"title": "   "}，断言状态码均为 422
    pytest.fail("TODO: 请实现 test_04_create_task_blank_title_returns_422")


def test_05_create_task_invalid_enum_or_extra_field_returns_422(client: TestClient) -> None:
    """测试非法优先级枚举值与未定义多余字段均返回 422。"""
    # TODO:
    # 1. 发送 {"title": "任务A", "priority": "urgent"} -> 断言 422
    # 2. 发送 {"title": "任务B", "is_admin": True} -> 断言 422（验证 extra="forbid"）
    pytest.fail("TODO: 请实现 test_05_create_task_invalid_enum_or_extra_field_returns_422")


# ============================================================================
# 三、列表查询、筛选、分页与单条详情测试
# ============================================================================


def test_06_list_tasks_empty_returns_200(client: TestClient) -> None:
    """测试空仓库时列表接口返回 200（而非 404）且 items 为空列表、total 为 0。"""
    # TODO: GET /api/v1/tasks，断言 status_code == 200，items == []，total == 0
    pytest.fail("TODO: 请实现 test_06_list_tasks_empty_returns_200")


def test_07_list_tasks_filter_and_pagination(client: TestClient) -> None:
    """测试按 status/priority 筛选以及 limit/offset 分页。"""
    # TODO:
    # 1. 先创建 3 条不同 status / priority 的任务
    # 2. 请求 GET /api/v1/tasks?priority=high，断言只返回高优先级任务
    # 3. 请求 GET /api/v1/tasks?limit=2&offset=1，断言 total == 3 且 len(items) == 2
    # 4. 请求非法分页 GET /api/v1/tasks?limit=200，断言返回 422
    pytest.fail("TODO: 请实现 test_07_list_tasks_filter_and_pagination")


def test_08_get_task_by_id_and_not_found(client: TestClient) -> None:
    """测试单条任务查询成功（200）及不存在 ID 返回 404，非法 ID（0 或负数）返回 422。"""
    # TODO:
    # 1. 创建 1 条任务后，GET /api/v1/tasks/{task_id} 断言 200 且 title 匹配
    # 2. GET /api/v1/tasks/9999 断言 404
    # 3. GET /api/v1/tasks/0 断言 422
    pytest.fail("TODO: 请实现 test_08_get_task_by_id_and_not_found")


# ============================================================================
# 四、更新（PATCH）与删除（DELETE）测试
# ============================================================================


def test_09_patch_task_partial_update(client: TestClient) -> None:
    """测试 PATCH 部分更新只修改传入字段，未传字段保持不变。"""
    # TODO:
    # 1. 创建任务（title="旧标题", description="保留描述", status="todo"）
    # 2. PATCH /api/v1/tasks/{id}，仅传 {"status": "done"}（带上 AUTH_HEADERS）
    # 3. 断言 status_code == 200，status == "done"，且 title 与 description 未被清空
    pytest.fail("TODO: 请实现 test_09_patch_task_partial_update")


def test_10_patch_missing_task_returns_404(client: TestClient) -> None:
    """测试更新不存在的任务返回 404。"""
    # TODO: PATCH /api/v1/tasks/9999（带上 AUTH_HEADERS），断言返回 404
    pytest.fail("TODO: 请实现 test_10_patch_missing_task_returns_404")


def test_11_delete_task_and_delete_again_returns_404(client: TestClient) -> None:
    """测试删除任务返回 204 无响应体，之后再次查询或重复删除均返回 404。"""
    # TODO:
    # 1. 创建 1 条任务
    # 2. DELETE /api/v1/tasks/{id}（带 AUTH_HEADERS），断言 204 且 resp.content == b""
    # 3. 再次 GET /api/v1/tasks/{id}，断言 404
    # 4. 再次 DELETE /api/v1/tasks/{id}（带 AUTH_HEADERS），断言 404
    pytest.fail("TODO: 请实现 test_11_delete_task_and_delete_again_returns_404")


# ============================================================================
# 五、异步接口测试
# ============================================================================


def test_12_async_analyze_task_endpoint(client: TestClient) -> None:
    """测试异步分析接口 POST /api/v1/tasks/{id}/analyze 正常与 404 场景。"""
    # TODO:
    # 1. 创建 1 条任务，调用 POST /api/v1/tasks/{id}/analyze?delay_seconds=0.1，
    #    断言返回 200 且包含 task_id 与分析结果字段
    # 2. 对不存在的 ID 调用 POST /api/v1/tasks/9999/analyze?delay_seconds=0.1，断言返回 404
    pytest.fail("TODO: 请实现 test_12_async_analyze_task_endpoint")
