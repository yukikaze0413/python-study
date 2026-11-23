"""Day 24 动手练习：FastAPI 入门 —— 内存版任务管理 CRUD API。

启动方式（在当前目录执行）：
    uvicorn app:app --reload --host 127.0.0.1 --port 8000

启动后访问交互式文档：
    http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Response, status

app = FastAPI(
    title="Task Manager API (Day 24)",
    description="第 4 周 Day 24 练习：使用 FastAPI 实现基础任务管理 CRUD 接口",
    version="0.1.0",
)

# 内存数据存储：key 为任务 ID，value 为任务字典
TASKS_DB: dict[int, dict[str, Any]] = {}
_NEXT_ID: int = 1

VALID_STATUSES = {"todo", "in_progress", "done"}
VALID_PRIORITIES = {"low", "medium", "high"}


def _now_iso() -> str:
    """返回当前 UTC 时间的 ISO 8601 字符串。"""
    return datetime.now(timezone.utc).isoformat()


def _allocate_id() -> int:
    """分配下一个自增任务 ID。"""
    global _NEXT_ID
    task_id = _NEXT_ID
    _NEXT_ID += 1
    return task_id


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    """健康检查端点，确认服务正常运行。"""
    return {"status": "ok", "service": "task-manager-day24"}


@app.post(
    "/api/v1/tasks",
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_task(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """创建一条新任务。

    预期请求体示例：
        {
            "title": "学习 FastAPI 路由",
            "description": "完成 Day 24 CRUD 练习",
            "status": "todo",
            "priority": "high",
            "tags": ["fastapi", "week4"]
        }

    TODO 要求：
    1. 检查 payload 中的 "title" 是否存在、是否为非空字符串（strip 后不为空）；
       若不合法，抛出 HTTPException(status_code=400, detail="title 不能为空")。
    2. 读取可选字段 description (默认 "")、status (默认 "todo")、
       priority (默认 "medium")、tags (默认 [])。
    3. 校验 status 是否在 VALID_STATUSES 中，priority 是否在 VALID_PRIORITIES 中；
       不合法时抛出 400 HTTPException。
    4. 使用 _allocate_id() 与 _now_iso() 组装完整任务字典，存入 TASKS_DB 并返回。
    """
    # TODO: 按上述说明实现任务创建逻辑
    # 提示：注意不要直接修改外部传入的 payload 字典，新建一个干净的 task 字典存入 TASKS_DB。
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 create_task",
    )


@app.get("/api/v1/tasks", tags=["tasks"])
def list_tasks(
    task_status: str | None = None,
    priority: str | None = None,
    q: str | None = None,
    limit: int = 10,
    offset: int = 0,
) -> dict[str, Any]:
    """查询任务列表，支持按状态/优先级过滤、关键词搜索及分页。

    查询示例：
        GET /api/v1/tasks?task_status=todo&priority=high&q=fastapi&limit=10&offset=0

    TODO 要求：
    1. 校验 limit (建议 1 <= limit <= 100) 与 offset (offset >= 0)，非法抛出 400。
    2. 从 TASKS_DB.values() 获取所有任务列表。
    3. 若传入 task_status，过滤 task["status"] == task_status。
    4. 若传入 priority，过滤 task["priority"] == priority。
    5. 若传入 q，对 title 和 description 做不区分大小写的包含匹配。
    6. 计算过滤后的总数 total，再按 [offset : offset + limit] 切片得到 items。
    7. 返回 {"items": items, "total": total, "limit": limit, "offset": offset}。
    """
    # TODO: 实现过滤、搜索与分页逻辑
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 list_tasks",
    )


@app.get("/api/v1/tasks/{task_id}", tags=["tasks"])
def get_task(task_id: int) -> dict[str, Any]:
    """根据 task_id 获取单条任务详情。

    TODO 要求：
    1. 在 TASKS_DB 中查找 task_id。
    2. 若不存在，抛出 HTTPException(status_code=404, detail=f"Task {task_id} not found")。
    3. 存在则直接返回该任务字典。
    """
    # TODO: 实现单条任务查询
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 get_task",
    )


@app.put("/api/v1/tasks/{task_id}", tags=["tasks"])
def update_task(
    task_id: int,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """更新指定 task_id 的任务。

    TODO 要求：
    1. 先检查 task_id 是否在 TASKS_DB 中，不存在抛出 404 HTTPException。
    2. 允许更新 title、description、status、priority、tags（不允许修改 id 和 created_at）。
    3. 对传入的 title / status / priority 做合法性检查（同 create_task）。
    4. 更新任务字段并把 updated_at 刷新为 _now_iso()，返回更新后的任务字典。
    """
    # TODO: 实现任务更新逻辑
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 update_task",
    )


@app.delete(
    "/api/v1/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["tasks"],
)
def delete_task(task_id: int) -> Response:
    """删除指定 task_id 的任务。

    TODO 要求：
    1. 若 task_id 不存在于 TASKS_DB，抛出 404 HTTPException。
    2. 从 TASKS_DB 中删除该任务。
    3. 返回 Response(status_code=status.HTTP_204_NO_CONTENT)。
    """
    # TODO: 实现任务删除逻辑
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="TODO: 请完成 delete_task",
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
