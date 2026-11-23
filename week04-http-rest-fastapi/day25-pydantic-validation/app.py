"""Day 25 动手练习：将 Pydantic v2 模型集成到 FastAPI 任务管理 API。

启动方式（在 day25-pydantic-validation 目录执行）：
    uvicorn app:app --reload --host 127.0.0.1 --port 8000

访问 Swagger UI 验证自动生成的 Schema 和 422 校验错误：
    http://127.0.0.1:8000/docs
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
    title="Task Manager API (Day 25 - Pydantic v2)",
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
    """创建新任务（自动通过 TaskCreate 校验，通过 TaskResponse 过滤输出）。

    TODO 要求：
    1. 使用 _allocate_id() 和 _now_utc() 生成 id、created_at、updated_at。
    2. 使用 payload.model_dump() 组装任务记录并存入 TASKS_DB。
    3. 故意在记录里添加一个服务端内部字段，例如：
       "internal_audit_note": "only-for-backend-debug"
       然后启动服务观察：因为配置了 response_model=TaskResponse，
       客户端响应中是否自动剔除了该内部字段？
    """
    # TODO: 实现创建任务逻辑并返回记录字典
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
    task_status: Annotated[TaskStatus | None, Query(alias="status", description="按状态过滤")] = None,
    priority: Annotated[TaskPriority | None, Query(description="按优先级过滤")] = None,
    q: Annotated[str | None, Query(min_length=1, max_length=50, description="关键词搜索")] = None,
    limit: Annotated[int, Query(ge=1, le=100, description="每页条数")] = 10,
    offset: Annotated[int, Query(ge=0, description="分页偏移量")] = 0,
) -> dict[str, Any]:
    """分页与筛选查询任务列表。

    提示：注意 `status` 查询参数使用 alias="status"，所以客户端可以请求
    GET /api/v1/tasks?status=todo&priority=high&limit=10&offset=0。

    TODO 要求：
    1. 按 task_status、priority、q 对 TASKS_DB.values() 进行过滤。
    2. 统计过滤后的 total，并切片得到 items = filtered[offset : offset + limit]。
    3. 返回符合 TaskListResponse 结构的字典。
    """
    # TODO: 实现查询与分页逻辑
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
    task_id: Annotated[int, Path(ge=1, description="任务 ID，必须 >= 1")],
) -> dict[str, Any]:
    """获取单条任务详情。"""
    # TODO: 查找任务，不存在则抛出 404 HTTPException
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
    task_id: Annotated[int, Path(ge=1, description="任务 ID")],
    payload: TaskUpdate,
) -> dict[str, Any]:
    """部分更新任务（PATCH）。

    TODO 要求：
    1. 查找任务，不存在抛出 404 HTTPException。
    2. 调用 update_data = payload.model_dump(exclude_unset=True)。
    3. 如果 update_data 为空（客户端传了 {}），可返回 400 或直接返回原任务（并在笔记说明你的选择）。
    4. 将 update_data 合并到原任务字典，并更新 updated_at = _now_utc()。
    5. 返回更新后的任务字典。
    """
    # TODO: 实现 PATCH 部分更新逻辑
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
    task_id: Annotated[int, Path(ge=1, description="任务 ID")],
) -> Response:
    """删除任务。"""
    # TODO: 查找并删除任务，不存在抛出 404，成功返回 Response(status_code=204)
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 delete_task",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
