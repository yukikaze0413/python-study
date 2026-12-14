"""Day 17（第 3 周）动手练习：FastAPI 依赖注入（Depends）、Lifespan 生命周期与异步接口。

学习目标 / 业务背景：
    当 API 规模增长后，不能把全局字典、分页校验和鉴权代码复制粘贴到每一个路由里。
    本练习引入 FastAPI 最核心的三大架构特性，并为 Day 18 的 `dependency_overrides` 自动化测试及
    后续替换为 PostgreSQL 数据库奠定基础：
    1. **Lifespan 生命周期**：使用 `@asynccontextmanager` 优雅管理应用启动初始化与关闭清理，把共享资源挂载到 `app.state`；
    2. **依赖注入（`Depends`）**：抽象出 `RepoDep`（数据仓库）、`PaginationDep`（公共分页）、`ApiKeyDep`（写操作鉴权）；
    3. **异步并发路由（`async def`）**：实现模拟 AI/LLM 异步分析任务的接口，并用 `httpx.AsyncClient` 实测并发加速效果。

前置依赖与运行方式（Windows PowerShell，在 day17-fastapi-di-async 目录执行）：
    1. 安装依赖：
       pip install fastapi uvicorn httpx "pydantic>=2.0"
    2. 启动服务：
       uvicorn app:app --reload --host 127.0.0.1 --port 8000
    3. 另开一个终端运行内置并发压测脚本（验证 5 个 1 秒异步请求总耗时接近 1 秒而非 5 秒）：
       python app.py --test-concurrency
    4. 本文件也是 Day 18 `test_api.py` 与 `smoke_acceptance_exercise.py` 的直接被测服务！

任务清单：
    1. 完善 `lifespan(app)`：补全启动与关闭日志（注意：不要在启动时塞入不可预测数据破坏 Day 18 空仓测试，
       或明确理解 `test_api.py` 通过覆盖 `get_task_repo` 注入空仓库实现隔离）。
    2. 实现 3 个公共依赖：`get_pagination`、`get_task_repo`、`verify_api_key`。
    3. 实现 5 个任务 CRUD 路由：`create_task`、`list_tasks`、`get_task`、`patch_task`、`delete_task`。
    4. 实现异步接口 `POST /api/v1/tasks/{task_id}/analyze` (`analyze_task_async`)。

核心工具与函数参数速查（API Reference）：
    1. @contextlib.asynccontextmanager + FastAPI(lifespan=lifespan)
       - 签名：`async def lifespan(app: FastAPI) -> AsyncIterator[None]:`
       - 机制：`yield` 之前的代码在服务启动接收请求前执行（适合初始化仓库、数据库连接池、LLM 客户端）；
         `yield` 之后的代码在服务优雅停机时执行（适合关闭连接池、输出关闭日志）。
       - `app.state`：FastAPI 提供的任意属性存储容器（如 `app.state.repo`、`app.state.started_at`）。

    2. fastapi.Depends(dependency: Callable | None = None, *, use_cache: bool = True)
       - 参数：
         - `dependency`：可调用依赖函数（支持 `def`、`async def`、生成器 `yield`）；
         - `use_cache=True`：同一次 HTTP 请求内若多个子依赖引用同一依赖，只执行一次并复用结果。
       - 现代组合写法：`RepoDep = Annotated[InMemoryTaskRepository, Depends(get_task_repo)]`。
       - 测试价值：Day 18 可通过 `app.dependency_overrides[get_task_repo] = lambda: fresh_repo` 零侵入替换为隔离测试仓库！

    3. fastapi.Request
       - 作用：声明 `request: Request` 参数即可在路由或依赖中访问底层请求对象；
         通过 `request.app.state.repo` 获取在 `lifespan` 中初始化的仓库实例。

    4. fastapi.Header(default=..., *, alias=None, convert_underscores: bool = True, description=None)
       - 关键机制：`convert_underscores=True`（默认）会自动把 Python 参数名 `x_api_key` 映射为 HTTP 请求头 `X-API-Key`（且 HTTP Header 不区分大小写）！
       - 认证失败标准状态码：`status.HTTP_401_UNAUTHORIZED`（401）。

    5. fastapi.Query / fastapi.Path / HTTPException / Response / status
       - `Query(ge=1, le=100)` 与 `Path(ge=1)`：自动拦截越界参数返回 422。
       - `HTTPException(status_code=401 | 404, detail=...)`：中断请求并返回标准 JSON 错误。
       - `Response(status_code=status.HTTP_204_NO_CONTENT)`：用于 `DELETE` 成功无响应体返回。

    6. asyncio.sleep(delay: float) & asyncio.gather(*aws)
       - **黄金法则**：在 `async def` 路由中等待 I/O 必须用 `await asyncio.sleep(...)` 或异步客户端（如 `httpx.AsyncClient`）；
         如果在 `async def` 路由中误写同步 `time.sleep(...)`，会彻底阻塞 FastAPI 的单线程事件循环，让所有并发请求排队串行！

    7. httpx.AsyncClient(base_url: str = "", timeout: float = 5.0)
       - 用法：`async with httpx.AsyncClient(base_url=..., timeout=15.0) as client:`
       - 方法：`await client.post(url, json=..., headers=...)` 返回 `httpx.Response`（含 `.status_code`、`.json()`、`.text`）。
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
# 2. 数据仓库抽象（为后续替换为 PostgreSQL 持久化仓库打好基础）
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
    """管理 FastAPI 应用启动初始化与优雅停机清理生命周期。

    Args:
        app (FastAPI): 当前 FastAPI 应用实例，可通过 `app.state` 挂载全局共享资源。

    Yields:
        None: 交出控制权，应用开始对外提供 HTTP 服务，直至收到停机信号后恢复执行清理逻辑。

    实现步骤与边界条件:
        1. 启动阶段（`yield` 之前）：
           - 已初始化 `app.state.repo = InMemoryTaskRepository()` 与 `app.state.started_at = datetime.now(timezone.utc)`；
           - 补全启动提示日志（如打印启动时间与初始任务数）；
           - （可选）可预置 1 条欢迎任务方便手工体验（注意：Day 18 的 `test_api.py` 会通过覆盖 `get_task_repo` 注入全新空仓，不受影响）。
        2. `yield` 暂停等待服务运行。
        3. 关闭阶段（`yield` 之后）：
           - 补全关闭清理日志，例如打印退出时 `app.state.repo.count()` 共有多少条任务。
    """
    # TODO: 补全启动逻辑
    app.state.repo = InMemoryTaskRepository()
    app.state.started_at = datetime.now(timezone.utc)
    yield
    # TODO: 补全关闭清理日志


app = FastAPI(
    title="Task Manager API (Day 17 - DI & Async)",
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
    """公共分页依赖：校验并将查询参数 `limit`/`offset` 封装为 `PaginationParams`。

    Args:
        limit (int, optional): 每页条数，范围 `1..100`，默认 `10`。
        offset (int, optional): 偏移量，必须 `>= 0`，默认 `0`。

    Returns:
        PaginationParams: 包含 `limit` 与 `offset` 属性的数据类实例。

    实现步骤与边界条件:
        1. 直接构造并返回 `PaginationParams(limit=limit, offset=offset)`。
    """
    # TODO: 返回 PaginationParams(limit=limit, offset=offset)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 get_pagination 依赖",
    )


def get_task_repo(request: Request) -> InMemoryTaskRepository:
    """从 `request.app.state` 读取共享任务仓库实例的依赖函数。

    Args:
        request (Request): FastAPI 自动注入的当前请求对象。

    Returns:
        InMemoryTaskRepository: 在 `lifespan` 启动阶段挂载到 `app.state.repo` 的仓库实例。

    实现步骤与边界条件:
        1. 直接返回 `request.app.state.repo`。
        2. 这样设计后，单元测试只需覆盖 `app.dependency_overrides[get_task_repo]` 即可注入隔离仓库！
    """
    # TODO: 返回 request.app.state.repo
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 get_task_repo 依赖",
    )


def verify_api_key(
    x_api_key: Annotated[str | None, Header(description="写操作认证密钥")] = None,
) -> str:
    """API Key 鉴权依赖，用于保护创建、修改、删除等写操作。

    Args:
        x_api_key (str | None, optional): 从请求头 `X-API-Key` 自动提取的密钥（FastAPI 自动将下划线转为连字符）。

    Returns:
        str: 校验通过的 API Key 字符串。

    Raises:
        HTTPException: `401 Unauthorized` 当 `x_api_key != API_SECRET_KEY`（含缺失 `None` 或错误密钥）时抛出，
            `detail="无效或缺失 X-API-Key 请求头"`。

    实现步骤与边界条件:
        1. 判断 `if x_api_key != API_SECRET_KEY:`（覆盖 `None`、空串、错误密钥所有情况），
           抛出 `HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效或缺失 X-API-Key 请求头")`。
        2. 校验通过后返回 `x_api_key`。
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
    """创建一条新任务（需要携带合法 `X-API-Key` 请求头）。

    Args:
        payload (TaskCreate): 经过 Pydantic 校验的新任务数据。
        repo (RepoDep): 注入的任务仓库实例。
        _api_key (ApiKeyDep): 鉴权依赖占位参数（认证失败由依赖直接返回 401，不会进入函数体）。

    Returns:
        dict[str, Any]: 新创建的完整任务字典（由 `TaskResponse` 序列化返回，状态码 201）。

    实现步骤与边界条件:
        1. 调用并返回 `repo.create(payload.model_dump())`。
    """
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
    """分页与筛选查询任务列表（复用 `PaginationDep` 与 `RepoDep`）。

    Args:
        repo (RepoDep): 注入的任务仓库实例。
        pagination (PaginationDep): 注入的分页参数对象（包含 `.limit` 与 `.offset`）。
        task_status (TaskStatus | None, optional): 按状态过滤（查询参数名 `status`）。
        priority (TaskPriority | None, optional): 按优先级过滤。

    Returns:
        dict[str, Any]: 符合 `TaskListResponse` 结构的字典：
            `{"items": list[dict], "total": int, "limit": int, "offset": int}`。

    实现步骤与边界条件:
        1. 调用 `tasks = repo.list_all()`，若 `task_status` 非空则过滤 `t["status"] == task_status`，
           若 `priority` 非空则过滤 `t["priority"] == priority`。
        2. 统计过滤后总数 `total = len(tasks)`，再按 `[pagination.offset : pagination.offset + pagination.limit]` 切片得到 `items`。
        3. 返回 `{"items": items, "total": total, "limit": pagination.limit, "offset": pagination.offset}`。
    """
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
    """根据 `task_id` 获取单条任务详情。

    Args:
        task_id (int): 路径参数，任务 ID（`>= 1`）。
        repo (RepoDep): 注入的任务仓库实例。

    Returns:
        dict[str, Any]: 对应的任务字典。

    Raises:
        HTTPException: `404 Not Found` 当 `repo.get(task_id)` 返回 `None` 时抛出。

    实现步骤与边界条件:
        1. 调用 `task = repo.get(task_id)`；若 `task is None`，抛出 `HTTPException(status_code=404, detail=f"Task {task_id} not found")`。
        2. 返回 `task`。
    """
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
    """部分更新指定任务（需要携带合法 `X-API-Key` 请求头）。

    Args:
        task_id (int): 路径参数，待更新任务 ID（`>= 1`）。
        payload (TaskUpdate): 部分更新字段模型。
        repo (RepoDep): 注入的任务仓库实例。
        _api_key (ApiKeyDep): 写操作 API Key 鉴权依赖。

    Returns:
        dict[str, Any]: 更新后的完整任务字典。

    Raises:
        HTTPException: `404 Not Found` 当 `repo.update(...)` 返回 `None` 时抛出。

    实现步骤与边界条件:
        1. 提取仅显式传入的更新字段：`patch_data = payload.model_dump(exclude_unset=True)`。
        2. 调用 `updated = repo.update(task_id, patch_data)`。
        3. 若 `updated is None`，抛出 `HTTPException(status_code=404, detail=f"Task {task_id} not found")`。
        4. 返回 `updated`。
    """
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
    """删除指定任务（需要携带合法 `X-API-Key` 请求头）。

    Args:
        task_id (int): 路径参数，待删除任务 ID（`>= 1`）。
        repo (RepoDep): 注入的任务仓库实例。
        _api_key (ApiKeyDep): 写操作 API Key 鉴权依赖。

    Returns:
        Response: `Response(status_code=status.HTTP_204_NO_CONTENT)`（空响应体）。

    Raises:
        HTTPException: `404 Not Found` 当 `repo.delete(task_id)` 返回 `False` 时抛出。

    实现步骤与边界条件:
        1. 调用 `deleted = repo.delete(task_id)`。
        2. 若 `not deleted`，抛出 `HTTPException(status_code=404, detail=f"Task {task_id} not found")`。
        3. 返回 `Response(status_code=status.HTTP_204_NO_CONTENT)`。
    """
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
    """异步接口练习：模拟异步调用外部 AI/LLM 服务分析任务并生成建议。

    Args:
        task_id (int): 路径参数，待分析的任务 ID（`>= 1`）。
        repo (RepoDep): 注入的任务仓库实例。
        delay_seconds (float, optional): 模拟外部异步调用延迟（秒，范围 `0.1..5.0`，默认 `1.0`）。

    Returns:
        dict[str, Any]: 建议包含以下键的分析响应字典：
            - `"task_id"` (`int`): 任务 ID
            - `"title"` (`str`): 任务标题
            - `"simulated_delay_seconds"` (`float`): 模拟等待秒数
            - `"suggestion"` (`str`): 模拟 AI 分析建议文本（例如结合 `task["priority"]` 与 `task["title"]` 生成）

    Raises:
        HTTPException: `404 Not Found` 当 `task_id` 不存在时抛出。

    实现步骤与边界条件:
        1. 先从 `repo.get(task_id)` 查找任务，不存在则立刻抛出 404（避免白等延迟！）。
        2. 使用 `await asyncio.sleep(delay_seconds)` 模拟非阻塞异步 I/O（**严禁调用 `time.sleep`！**）。
        3. 组装并返回包含 `task_id`、`title`、`simulated_delay_seconds`、`suggestion` 的字典。
        4. 验证：启动服务后运行 `python app.py --test-concurrency`，5 个 1 秒并发请求总耗时应约 1.0s~1.3s。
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
