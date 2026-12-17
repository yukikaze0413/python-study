"""Day 16（第 3 周）动手练习：将 Pydantic v2 模型集成到 FastAPI 任务管理 API。

学习目标 / 业务背景：
    告别 Day 15 手工校验 `dict` 的繁琐与漏洞，正式用 Pydantic v2 + FastAPI 声明式参数校验构建生产级接口：
    - 使用 `TaskCreate` / `TaskUpdate` 自动校验请求体并返回规范的 `422 Unprocessable Entity`；
    - 使用 `response_model=TaskResponse` 自动过滤服务端内部审计字段（防止内部数据泄露）；
    - 使用 `Annotated[T, Query(...)]` / `Annotated[T, Path(...)]` 声明参数别名与范围约束；
    - 使用 `payload.model_dump(exclude_unset=True)` 精准实现 PATCH 部分更新。

前置依赖与运行方式（Windows PowerShell，在 day16-typing-pydantic-validation 目录执行）：
    1. 安装依赖：
       pip install fastapi uvicorn "pydantic>=2.0"
    2. 先完成同目录 `schemas.py` 中的 TODO 并运行 `python schemas.py` 确认模型通过。
    3. 启动 FastAPI 服务：
       uvicorn app:app --reload --host 127.0.0.1 --port 8000
    4. 访问 Swagger UI 体验自动生成的 Schema、422 校验错误与 `response_model` 字段裁剪：
       http://127.0.0.1:8000/docs

任务清单：
    1. 实现 `POST /api/v1/tasks` (`create_task`)：用 `payload.model_dump()` 存库并验证 `response_model` 过滤内部字段。
    2. 实现 `GET /api/v1/tasks` (`list_tasks`)：按状态、优先级、关键词过滤并切片分页。
    3. 实现 `GET /api/v1/tasks/{task_id}` (`get_task`)：按 ID 查询详情，缺失返回 404。
    4. 实现 `PATCH /api/v1/tasks/{task_id}` (`patch_task`)：用 `exclude_unset=True` 部分更新并刷新 `updated_at`。
    5. 实现 `DELETE /api/v1/tasks/{task_id}` (`delete_task`)：删除任务并返回 `204 No Content`。

核心工具与函数参数速查（API Reference）：
    1. typing.Annotated[Type, Metadata]
       - 作用：FastAPI 官方推荐的现代参数元数据声明写法，将类型与校验规则合二为一且不影响 IDE 类型推断。
       - 示例：`limit: Annotated[int, Query(ge=1, le=100, description="每页条数")] = 10`

    2. fastapi.Query(default=..., *, alias=None, min_length=None, max_length=None, ge=None, le=None, description=None)
       - 关键参数：
         - `alias="status"`：当 Python 变量名与导入的 `fastapi.status` 冲突时，函数内命名 `task_status`，
           对外仍接收 `?status=todo` 查询参数！
         - `ge=1, le=100`：数值上下界约束，越界由 FastAPI 自动拦截返回 422。
         - `min_length=1, max_length=50`：关键词字符串长度约束。

    3. fastapi.Path(default=..., *, ge=None, le=None, description=None)
       - 用途：校验 URL 路径参数（如 `task_id >= 1`），请求 `/api/v1/tasks/0` 会自动返回 422。

    4. 路由参数 response_model=TaskResponse / TaskListResponse
       - 作用：FastAPI 在返回响应前会自动用 `response_model` 校验并**剔除未声明的多余键**（如 `internal_audit_note`），
         同时在 `/docs` 中生成精确的响应文档结构。

    5. BaseModel.model_dump(*, exclude_unset: bool = False, exclude_none: bool = False, mode: str = 'python') -> dict[str, Any]
       - **`exclude_unset=True`（PATCH 核心！）**：只导出客户端本次请求**显式传入**的字段，未传入的字段不会出现在字典中，
         避免把原有字段误覆盖为默认值 `None`！
       - 与 `exclude_none=True` 的区别：如果客户端显式传 `{"due_date": null}` 想清空截止日期，
         `exclude_unset=True` 会保留 `"due_date": None`，而 `exclude_none=True` 会错误地把它过滤掉！

    6. HTTPException / Response / status
       - 缺失资源：`raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task {task_id} not found")`
       - 删除成功：`return Response(status_code=status.HTTP_204_NO_CONTENT)`
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import FastAPI, HTTPException, Path, Query, Response, status

from schemas import (
    TaskCreate,
    TaskListResponse,
    TaskPriority,
    TaskResponse,
    TaskStatus,
    TaskUpdate,
)

app = FastAPI(
    title="Task Manager API (Day 16 - Pydantic v2)",
    description="使用 Pydantic v2 Request/Response Model 实现严格数据校验的任务管理服务",
    version="0.2.0",
)

TASKS_DB: dict[int, dict[str, Any]] = {}
_NEXT_ID: int = 1


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _allocate_id() -> int:
    global _NEXT_ID
    task_id = _NEXT_ID
    _NEXT_ID += 1
    return task_id


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "version": app.version}


@app.post(
    "/api/v1/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_task(payload: TaskCreate) -> dict[str, Any]:
    """创建新任务（自动通过 `TaskCreate` 校验输入，通过 `TaskResponse` 过滤输出）。

    Args:
        payload (TaskCreate): 已由 Pydantic 自动校验并清洗过的创建任务模型实例。

    Returns:
        dict[str, Any]: 存入 `TASKS_DB` 的完整任务记录字典（FastAPI 会自动按 `TaskResponse` 序列化并裁剪内部字段）。

    实现步骤与边界条件:
        1. 调用 `task_id = _allocate_id()` 与 `now = _now_utc()`。
        2. 用 `record = {"id": task_id, **payload.model_dump(), "created_at": now, "updated_at": now}` 组装任务字典。
        3. 故意向 `record` 写入一个服务端内部字段，例如 `"internal_audit_note": "only-for-backend-debug"`。
        4. 将 `record` 存入 `TASKS_DB[task_id] = record` 并直接返回 `record`。
        5. 在 Swagger UI 调接口观察：返回 JSON 中是否已被 `response_model=TaskResponse` 自动剔除了 `internal_audit_note`？
    """
    task_id = _allocate_id()
    now = _now_utc()
    record: dict[str, Any] = {
        "id": task_id,
        **payload.model_dump(),
        "created_at": now,
        "updated_at": now,
        "internal_audit_note": "only-for-backend-debug",
    }
    TASKS_DB[task_id] = record
    return record


@app.get(
    "/api/v1/tasks",
    response_model=TaskListResponse,
    tags=["tasks"],
)
def list_tasks(
    task_status: Annotated[TaskStatus | None, Query(alias="status", description="按状态过滤")] = None,
    priority: Annotated[TaskPriority | None, Query(description="按优先级过滤")] = None,
    q: Annotated[str | None, Query(min_length=1, max_length=50, description="关键词搜索")] = None,
    limit: Annotated[int, Query(ge=1, le=100, description="每页条数")] = 10,
    offset: Annotated[int, Query(ge=0, description="分页偏移量")] = 0,
) -> dict[str, Any]:
    """分页与多条件筛选查询任务列表。

    查询示例：
        `GET /api/v1/tasks?status=todo&priority=high&limit=10&offset=0`
        （由于 `alias="status"`，外部查询参数名是 `status` 而不是 `task_status`。）

    Args:
        task_status (TaskStatus | None): 按任务状态过滤（查询参数名 `status`）。
        priority (TaskPriority | None): 按优先级过滤。
        q (str | None): 关键词搜索，不区分大小写匹配 `title` 或 `description`。
        limit (int): 每页条数（1~100，默认 10，已由 FastAPI `Query` 自动校验）。
        offset (int): 分页偏移量（>=0，默认 0，已由 FastAPI `Query` 自动校验）。

    Returns:
        dict[str, Any]: 符合 `TaskListResponse` 结构的字典：
            `{"items": list[dict], "total": int, "limit": int, "offset": int}`。

    实现步骤与边界条件:
        1. 从 `list(TASKS_DB.values())` 获取任务列表，依次按 `task_status`、`priority`、`q`（忽略大小写）过滤。
           注意：`TaskStatus`/`TaskPriority` 继承了 `str`，既可与枚举值比也可与字符串值相等比较。
        2. 记录过滤后的 `total = len(filtered)`，再切片 `items = filtered[offset : offset + limit]`。
        3. 返回 `{"items": items, "total": total, "limit": limit, "offset": offset}`；无数据时返回 200 与空列表。
    """
    filtered = list(TASKS_DB.values())
    if task_status is not None:
        filtered = [task for task in filtered if task["status"] == task_status]
    if priority is not None:
        filtered = [task for task in filtered if task["priority"] == priority]
    if q is not None:
        keyword = q.strip().lower()
        if keyword:
            filtered = [
                task
                for task in filtered
                if keyword in task["title"].lower()
                or keyword in task["description"].lower()
            ]

    total = len(filtered)
    items = filtered[offset : offset + limit]
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.get(
    "/api/v1/tasks/{task_id}",
    response_model=TaskResponse,
    tags=["tasks"],
)
def get_task(
    task_id: Annotated[int, Path(ge=1, description="任务 ID，必须 >= 1")],
) -> dict[str, Any]:
    """根据 `task_id` 获取单条任务详情。

    Args:
        task_id (int): 路径参数，任务 ID（`>= 1`，非法值由 FastAPI 自动返回 422）。

    Returns:
        dict[str, Any]: 对应的任务记录字典（按 `TaskResponse` 裁剪输出）。

    Raises:
        HTTPException: `404 Not Found` 当 `task_id` 不存在于 `TASKS_DB` 时抛出。

    实现步骤与边界条件:
        1. 查询 `task = TASKS_DB.get(task_id)`；若为 `None`，抛出 404 `HTTPException`。
        2. 返回 `task`。
    """
    task = TASKS_DB.get(task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    return task


@app.patch(
    "/api/v1/tasks/{task_id}",
    response_model=TaskResponse,
    tags=["tasks"],
)
def patch_task(
    task_id: Annotated[int, Path(ge=1, description="任务 ID")],
    payload: TaskUpdate,
) -> dict[str, Any]:
    """部分更新任务（PATCH），仅覆盖客户端显式传入的字段。

    Args:
        task_id (int): 路径参数，待更新任务 ID（`>= 1`）。
        payload (TaskUpdate): 部分更新请求模型，所有字段可选。

    Returns:
        dict[str, Any]: 更新后的任务记录字典（`updated_at` 已刷新为最新 UTC 时间）。

    Raises:
        HTTPException:
            - `404 Not Found`：当 `task_id` 不存在于 `TASKS_DB` 时抛出。
            - `400 Bad Request`（可选策略）：当客户端传入空对象 `{}`（`update_data` 为空）时可返回 400 或直接返回原任务。

    实现步骤与边界条件:
        1. 查找 `task = TASKS_DB.get(task_id)`，不存在则抛出 404 `HTTPException`。
        2. 调用 `update_data = payload.model_dump(exclude_unset=True)`（切勿漏掉 `exclude_unset=True`，否则未传字段会覆盖成 `None`！）。
        3. 若 `not update_data`（空更新），决定返回 400 或直接返回原 `task`（并在学习笔记中记录你的设计选择）。
        4. 执行 `task.update(update_data)` 并更新 `task["updated_at"] = _now_utc()`，返回 `task`。
    """
    task = TASKS_DB.get(task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )

    update_data = payload.model_dump(exclude_unset=True)
    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided for update",
        )

    non_nullable_fields = {"title", "description", "status", "priority", "tags", "subtasks"}
    null_violations = [
        field
        for field, value in update_data.items()
        if field in non_nullable_fields and value is None
    ]
    if null_violations:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Non-nullable field(s) cannot be null: {', '.join(null_violations)}",
        )

    task.update(update_data)
    task["updated_at"] = _now_utc()
    return task


@app.delete(
    "/api/v1/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["tasks"],
)
def delete_task(
    task_id: Annotated[int, Path(ge=1, description="任务 ID")],
) -> Response:
    """删除指定 `task_id` 的任务。

    Args:
        task_id (int): 路径参数，待删除任务 ID（`>= 1`）。

    Returns:
        Response: `Response(status_code=status.HTTP_204_NO_CONTENT)`（无响应体）。

    Raises:
        HTTPException: `404 Not Found` 当 `task_id` 不存在于 `TASKS_DB` 时抛出。

    实现步骤与边界条件:
        1. 检查 `task_id` 是否在 `TASKS_DB` 中，不存在抛出 404 `HTTPException`。
        2. 从 `TASKS_DB` 删除该任务，返回 `Response(status_code=status.HTTP_204_NO_CONTENT)`。
    """
    if task_id not in TASKS_DB:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    del TASKS_DB[task_id]
    return Response(status_code=status.HTTP_204_NO_CONTENT)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
