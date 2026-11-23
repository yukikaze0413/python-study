"""Day 26 动手练习：FastAPI 依赖注入（Depends）、Lifespan 生命周期与异步接口。

启动方式（在 day26-fastapi-di-async 目录执行）：
    uvicorn app:app --reload --host 127.0.0.1 --port 8000

并发测试异步接口（启动服务后另开一个终端运行）：
    python app.py --test-concurrency
"""

from __future__ import annotations

import asyncio
import sys
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Path, Query, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field

API_SECRET_KEY = "dev-secret-key"


# ============================================================================
# 1. Pydantic 模型
# ============================================================================


class TaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"


class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    status: TaskStatus
    priority: TaskPriority
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    total: int
    limit: int
    offset: int


# ============================================================================
# 2. 数据仓库抽象（为第 5 周替换为 PostgreSQL 打好基础）
# ============================================================================


class InMemoryTaskRepository:
    """内存版任务仓库。"""

    def __init__(self) -> None:
        self._tasks: dict[int, dict[str, Any]] = {}
        self._next_id: int = 1

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        task = {
            "id": self._next_id,
            **data,
            "created_at": now,
            "updated_at": now,
        }
        self._tasks[self._next_id] = task
        self._next_id += 1
        return task

    def list_all(self) -> list[dict[str, Any]]:
        return list(self._tasks.values())

    def get(self, task_id: int) -> dict[str, Any] | None:
        return self._tasks.get(task_id)

    def update(self, task_id: int, patch: dict[str, Any]) -> dict[str, Any] | None:
        task = self._tasks.get(task_id)
        if task is None:
            return None
        task.update(patch)
        task["updated_at"] = datetime.now(timezone.utc)
        return task

    def delete(self, task_id: int) -> bool:
        return self._tasks.pop(task_id, None) is not None

    def count(self) -> int:
        return len(self._tasks)


# ============================================================================
# 3. 应用生命周期（Lifespan）
# ============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """TODO: 实现应用启动与关闭生命周期逻辑。

    要求：
    1. 启动时：
       - 初始化 app.state.repo = InMemoryTaskRepository()
       - 记录启动时间 app.state.started_at = datetime.now(timezone.utc)
       - （可选）预置 1 条欢迎任务，方便启动后直接 GET /api/v1/tasks 看到数据
       - 打印启动提示日志
    2. yield 交出控制权让应用处理请求
    3. 关闭时：
       - 打印关闭日志（例如退出时仓库内共有多少条任务）
    """
    # TODO: 补全启动逻辑
    app.state.repo = InMemoryTaskRepository()
    app.state.started_at = datetime.now(timezone.utc)
    yield
    # TODO: 补全关闭清理日志


app = FastAPI(
    title="Task Manager API (Day 26 - DI & Async)",
    description="使用 Depends() 依赖注入、Lifespan 与 async 路由的任务管理服务",
    version="0.3.0",
    lifespan=lifespan,
)


# ============================================================================
# 4. 公共依赖（Dependencies）
# ============================================================================


@dataclass
class PaginationParams:
    """分页参数封装对象。"""

    limit: int
    offset: int


def get_pagination(
    limit: Annotated[int, Query(ge=1, le=100, description="每页条数")] = 10,
    offset: Annotated[int, Query(ge=0, description="偏移量")] = 0,
) -> PaginationParams:
    """公共分页依赖。"""
    # TODO: 返回 PaginationParams(limit=limit, offset=offset)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 get_pagination 依赖",
    )


def get_task_repo(request: Request) -> InMemoryTaskRepository:
    """从 app.state 获取任务仓库依赖。"""
    # TODO: 返回 request.app.state.repo
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 get_task_repo 依赖",
    )


def verify_api_key(
    x_api_key: Annotated[str | None, Header(description="写操作认证密钥")] = None,
) -> str:
    """API Key 鉴权依赖，用于保护创建/修改/删除等写操作。

    TODO 要求：
    - 若 x_api_key != API_SECRET_KEY，抛出 401 HTTPException，
      detail="无效或缺失 X-API-Key 请求头"
    - 校验通过则返回 x_api_key
    """
    # TODO: 实现 API Key 校验
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 verify_api_key 依赖",
    )


RepoDep = Annotated[InMemoryTaskRepository, Depends(get_task_repo)]
PaginationDep = Annotated[PaginationParams, Depends(get_pagination)]
ApiKeyDep = Annotated[str, Depends(verify_api_key)]


# ============================================================================
# 5. API 路由（同步与异步混排示例）
# ============================================================================


@app.get("/health", tags=["system"])
def health_check(request: Request, repo: RepoDep) -> dict[str, Any]:
    """健康检查：展示如何通过依赖读取仓库统计与应用启动时间。"""
    started_at: datetime = request.app.state.started_at
    return {
        "status": "ok",
        "started_at": started_at.isoformat(),
        "task_count": repo.count(),
    }


@app.post(
    "/api/v1/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_task(
    payload: TaskCreate,
    repo: RepoDep,
    _api_key: ApiKeyDep,
) -> dict[str, Any]:
    """创建任务（需要 X-API-Key 请求头）。"""
    # TODO: 调用 repo.create(payload.model_dump()) 并返回
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 create_task",
    )


@app.get(
    "/api/v1/tasks",
    response_model=TaskListResponse,
    tags=["tasks"],
)
def list_tasks(
    repo: RepoDep,
    pagination: PaginationDep,
    task_status: Annotated[TaskStatus | None, Query(alias="status")] = None,
    priority: Annotated[TaskPriority | None, Query()] = None,
) -> dict[str, Any]:
    """分页查询任务列表（复用 PaginationDep 与 RepoDep）。"""
    # TODO:
    # 1. 从 repo.list_all() 获取任务列表，按 task_status / priority 过滤
    # 2. 使用 pagination.offset 和 pagination.limit 切片
    # 3. 返回 TaskListResponse 对应字典
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 list_tasks",
    )


@app.get(
    "/api/v1/tasks/{task_id}",
    response_model=TaskResponse,
    tags=["tasks"],
)
def get_task(
    task_id: Annotated[int, Path(ge=1)],
    repo: RepoDep,
) -> dict[str, Any]:
    """获取单条任务。"""
    # TODO: 调用 repo.get(task_id)，不存在抛出 404
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 get_task",
    )


@app.patch(
    "/api/v1/tasks/{task_id}",
    response_model=TaskResponse,
    tags=["tasks"],
)
def patch_task(
    task_id: Annotated[int, Path(ge=1)],
    payload: TaskUpdate,
    repo: RepoDep,
    _api_key: ApiKeyDep,
) -> dict[str, Any]:
    """部分更新任务（需要 X-API-Key 请求头）。"""
    # TODO: 使用 payload.model_dump(exclude_unset=True) 调用 repo.update，不存在抛出 404
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 patch_task",
    )


@app.delete(
    "/api/v1/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["tasks"],
)
def delete_task(
    task_id: Annotated[int, Path(ge=1)],
    repo: RepoDep,
    _api_key: ApiKeyDep,
) -> Response:
    """删除任务（需要 X-API-Key 请求头）。"""
    # TODO: 调用 repo.delete(task_id)，返回 False 则抛出 404，否则返回 204 Response
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 delete_task",
    )


@app.post("/api/v1/tasks/{task_id}/analyze", tags=["async-demo"])
async def analyze_task_async(
    task_id: Annotated[int, Path(ge=1)],
    repo: RepoDep,
    delay_seconds: Annotated[float, Query(ge=0.1, le=5.0)] = 1.0,
) -> dict[str, Any]:
    """异步接口练习：模拟异步调用外部 AI/LLM 服务分析任务耗时。

    TODO 要求：
    1. 从 repo 查找 task_id，不存在抛出 404。
    2. 使用 `await asyncio.sleep(delay_seconds)` 模拟异步网络 IO（切勿用 time.sleep！）。
    3. 返回包含 task_id、title、simulated_delay_seconds 和一条模拟分析建议的字典。
    """
    # TODO: 实现异步任务分析接口
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 analyze_task_async",
    )


async def _run_concurrency_demo(base_url: str = "http://127.0.0.1:8000", n: int = 5) -> None:
    """并发发起 n 次异步分析请求，验证总耗时接近 1 秒而非 n 秒。"""
    async with httpx.AsyncClient(base_url=base_url, timeout=15.0) as client:
        # 先创建 1 条测试任务
        create_resp = await client.post(
            "/api/v1/tasks",
            json={"title": "异步并发测试任务", "priority": "high"},
            headers={"X-API-Key": API_SECRET_KEY},
        )
        if create_resp.status_code != 201:
            print(f"前置创建任务失败 ({create_resp.status_code}): {create_resp.text}")
            return
        task_id = create_resp.json()["id"]

        start = time.perf_counter()
        responses = await asyncio.gather(
            *(client.post(f"/api/v1/tasks/{task_id}/analyze?delay_seconds=1.0") for _ in range(n))
        )
        elapsed = time.perf_counter() - start
        statuses = [r.status_code for r in responses]
        print(f"并发发送 {n} 个 1 秒异步请求 -> 状态码: {statuses} -> 总耗时: {elapsed:.2f}s")


if __name__ == "__main__":
    if "--test-concurrency" in sys.argv:
        asyncio.run(_run_concurrency_demo())
    else:
        import uvicorn

        uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
