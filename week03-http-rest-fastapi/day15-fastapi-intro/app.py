"""Day 15（第 3 周）动手练习：FastAPI 入门 —— 内存版任务管理 CRUD API。

学习目标 / 业务背景：
    将 Day 14 设计的 REST API 蓝图落地为第一个可运行的 FastAPI Web 服务：
    - 掌握 FastAPI 应用初始化、路由装饰器（GET/POST/PUT/DELETE）、路径参数、查询参数与请求体解析；
    - 掌握使用 `HTTPException` 返回规范的 400/404 错误响应，使用 `Response(status_code=204)` 处理无响应体删除；
    - 体会未引入 Pydantic 之前“手动校验 dict 字段”的繁琐之处，为 Day 16 引入 Pydantic v2 做好铺垫。

前置依赖与运行方式（Windows PowerShell，在 day15-fastapi-intro 目录执行）：
    1. 安装依赖：
       pip install fastapi uvicorn
    2. 启动开发服务器（支持保存代码自动热重载）：
       uvicorn app:app --reload --host 127.0.0.1 --port 8000
    3. 启动后在浏览器访问自动生成的 Swagger 交互式文档并逐个测试接口：
       http://127.0.0.1:8000/docs

任务清单：
    1. 实现 `POST /api/v1/tasks` (`create_task`)：手动校验 payload 字段，生成 ID/时间戳并存入 `TASKS_DB`。
    2. 实现 `GET /api/v1/tasks` (`list_tasks`)：支持按状态、优先级、关键词过滤及 `limit`/`offset` 分页。
    3. 实现 `GET /api/v1/tasks/{task_id}` (`get_task`)：按 ID 查询单条任务，不存在返回 404。
    4. 实现 `PUT /api/v1/tasks/{task_id}` (`update_task`)：更新任务字段并刷新 `updated_at`，禁止篡改 `id`/`created_at`。
    5. 实现 `DELETE /api/v1/tasks/{task_id}` (`delete_task`)：删除任务并返回 `204 No Content`。

核心工具与函数参数速查（API Reference）：
    1. FastAPI(*, title: str = "FastAPI", description: str = "", version: str = "0.1.0", ...)
       - 参数：`title`、`description`、`version` 会自动展示在 `/docs` 与 `/openapi.json` 中。
       - 返回：ASGI 应用实例（供 `uvicorn app:app` 启动）。

    2. 路由装饰器：@app.get / @app.post / @app.put / @app.delete
       - 常用签名：`@app.post(path: str, *, status_code: int = 200, tags: list[str] | None = None)`
       - 参数：
         - `path`：路由路径，含 `{task_id}` 时会自动提取同名函数参数并按类型注解转换（传入非整数时 FastAPI 自动返回 422）；
         - `status_code`：成功响应的默认 HTTP 状态码（如 `status.HTTP_201_CREATED`、`status.HTTP_204_NO_CONTENT`）；
         - `tags`：在 Swagger UI 中对接口进行分组展示。

    3. fastapi.Body(default=..., *, embed: bool = False, description: str | None = None)
       - 参数：`default=...`（Python 省略号 `Ellipsis`）表示该请求体参数**必填**；若省略 `Body(...)`，FastAPI 会把普通参数误当作 Query 参数。
       - 注意：本练习暂时接收原始 `dict[str, Any]`，Day 16 会升级为强类型 Pydantic `BaseModel`。

    4. fastapi.HTTPException(status_code: int, detail: Any = None, headers: dict[str, str] | None = None)
       - 参数：`status_code` 为错误 HTTP 状态码（如 `400`、`404`）；`detail` 为返回给客户端的错误说明（自动包装为 `{"detail": ...}`）。
       - 用法：在路由内直接 `raise HTTPException(...)`，FastAPI 会拦截并立即返回对应的错误响应。

    5. fastapi.Response(content: bytes | str | None = None, status_code: int = 200, headers=None, media_type=None)
       - 用法：在 `DELETE` 接口返回 `Response(status_code=status.HTTP_204_NO_CONTENT)`。
       - 坑点：HTTP 协议规定 `204 No Content` 严禁携带任何响应体；直接返回 `dict` 或 `None` 搭配不当容易触发错误或序列化问题。

    6. fastapi.status 常量集合
       - 常用常量：`status.HTTP_200_OK`、`status.HTTP_201_CREATED`、`status.HTTP_204_NO_CONTENT`、
         `status.HTTP_400_BAD_REQUEST`、`status.HTTP_404_NOT_FOUND`、`status.HTTP_501_NOT_IMPLEMENTED`。

    7. datetime.now(timezone.utc).isoformat() -> str
       - 返回：带 UTC 时区偏移的 ISO 8601 时间字符串（例如 `"2026-12-15T08:30:00.123456+00:00"`）。
       - 注意：切勿使用已弃用的 `datetime.utcnow()`（它生成无时区信息的 naive datetime）。

    8. uvicorn.run(app: str | ASGIApp, *, host: str = "127.0.0.1", port: int = 8000, reload: bool = False)
       - 注意：开启 `reload=True` 时，第一个参数必须传模块导入字符串 `"app:app"` 而非对象 `app`。
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import Body, FastAPI, HTTPException, Response, status

app = FastAPI(
    title="Task Manager API (Day 15)",
    description="第 3 周 Day 15 练习：使用 FastAPI 实现基础任务管理 CRUD 接口",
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
    return {"status": "ok", "service": "task-manager-day15"}


@app.post(
    "/api/v1/tasks",
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_task(payload: dict[str, Any] = Body(...)) -> dict[str, Any]:
    """创建一条新任务并存入内存字典 `TASKS_DB`。

    Args:
        payload (dict[str, Any]): 客户端提交的 JSON 请求体字典，预期示例：
            ```json
            {
                "title": "学习 FastAPI 路由",
                "description": "完成 Day 15 CRUD 练习",
                "status": "todo",
                "priority": "high",
                "tags": ["fastapi", "week3"]
            }
            ```

    Returns:
        dict[str, Any]: 创建成功的完整任务字典，包含 `id`、`title`、`description`、
            `status`、`priority`、`tags`、`created_at`、`updated_at`。

    Raises:
        HTTPException:
            - `400 Bad Request`：当 `title` 缺失/非字符串/去空白后为空，或 `status` 不在 `VALID_STATUSES`、
              `priority` 不在 `VALID_PRIORITIES`、或 `tags` 不是列表时抛出。

    实现步骤与边界条件:
        1. 读取 `raw_title = payload.get("title")`，校验 `isinstance(raw_title, str)` 且 `raw_title.strip()` 非空；
           否则抛出 `HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="title 不能为空")`。
        2. 读取可选字段：`description`（默认 `""`）、`status`（默认 `"todo"`）、`priority`（默认 `"medium"`）、`tags`（默认 `[]`）。
        3. 校验 `task_status in VALID_STATUSES` 与 `priority in VALID_PRIORITIES`（以及 `isinstance(tags, list)`），非法则抛 400。
        4. 调用 `_allocate_id()` 与 `now = _now_iso()` 新建一个干净的任务字典（不要直接原地修改外部 `payload`！），
           存入 `TASKS_DB[task_id] = task` 并返回。
    """
    raw_title = payload.get("title")
    if not isinstance(raw_title, str) or not raw_title.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="title 不能为空",
        )

    description = payload.get("description", "")
    if not isinstance(description, str):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="description 必须是字符串",
        )

    task_status = payload.get("status", "todo")
    if not isinstance(task_status, str) or task_status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"status 必须是 {sorted(VALID_STATUSES)} 之一",
        )

    priority = payload.get("priority", "medium")
    if not isinstance(priority, str) or priority not in VALID_PRIORITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"priority 必须是 {sorted(VALID_PRIORITIES)} 之一",
        )

    tags = payload.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="tags 必须是字符串列表",
        )

    task_id = _allocate_id()
    now = _now_iso()
    task = {
        "id": task_id,
        "title": raw_title.strip(),
        "description": description.strip(),
        "status": task_status,
        "priority": priority,
        "tags": list(tags),
        "created_at": now,
        "updated_at": now,
    }
    TASKS_DB[task_id] = task
    return task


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
        `GET /api/v1/tasks?task_status=todo&priority=high&q=fastapi&limit=10&offset=0`

    Args:
        task_status (str | None, optional): 按任务状态精确过滤（`todo` / `in_progress` / `done`）。
        priority (str | None, optional): 按优先级精确过滤（`low` / `medium` / `high`）。
        q (str | None, optional): 搜索关键词，不区分大小写匹配 `title` 或 `description`。
        limit (int, optional): 每页条数，合法范围 `1 <= limit <= 100`，默认 `10`。
        offset (int, optional): 分页偏移量，必须 `>= 0`，默认 `0`。

    Returns:
        dict[str, Any]: 分页结构字典：
            `{"items": list[dict], "total": int, "limit": int, "offset": int}`
            其中 `total` 是**过滤后、切片前**的匹配总数；无匹配时也返回 `200` 与 `items=[]`。

    Raises:
        HTTPException: `400 Bad Request` 当 `limit` 不在 `1..100` 或 `offset < 0`（或传入非法枚举过滤值）时抛出。

    实现步骤与边界条件:
        1. 校验 `1 <= limit <= 100` 与 `offset >= 0`，非法抛出 400 `HTTPException`。
        2. 从 `list(TASKS_DB.values())` 获取所有任务。
        3. 若 `task_status` 不为 `None`，筛选 `task["status"] == task_status`；若 `priority` 不为 `None`，筛选 `task["priority"] == priority`。
        4. 若 `q` 不为 `None` 且 `q.strip()` 非空，将 `keyword = q.strip().lower()`，
           保留 `keyword in task["title"].lower() or keyword in task["description"].lower()` 的任务。
        5. 计算 `total = len(filtered)`，再切片 `items = filtered[offset : offset + limit]`。
        6. 返回 `{"items": items, "total": total, "limit": limit, "offset": offset}`。
    """
    if not (1 <= limit <= 100):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="limit 必须在 1 到 100 之间",
        )
    if offset < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="offset 必须大于等于 0",
        )
    if task_status is not None and task_status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"task_status 必须是 {sorted(VALID_STATUSES)} 之一",
        )
    if priority is not None and priority not in VALID_PRIORITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"priority 必须是 {sorted(VALID_PRIORITIES)} 之一",
        )

    filtered = list(TASKS_DB.values())
    if task_status is not None:
        filtered = [task for task in filtered if task["status"] == task_status]
    if priority is not None:
        filtered = [task for task in filtered if task["priority"] == priority]
    if q is not None and q.strip():
        keyword = q.strip().lower()
        filtered = [
            task
            for task in filtered
            if keyword in task["title"].lower() or keyword in task["description"].lower()
        ]

    total = len(filtered)
    items = filtered[offset : offset + limit]
    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/v1/tasks/{task_id}", tags=["tasks"])
def get_task(task_id: int) -> dict[str, Any]:
    """根据 `task_id` 获取单条任务详情。

    Args:
        task_id (int): 路径参数，任务唯一正整数 ID。

    Returns:
        dict[str, Any]: 对应的任务字典。

    Raises:
        HTTPException: `404 Not Found` 当 `task_id` 不存在于 `TASKS_DB` 时抛出
            `HTTPException(status_code=404, detail=f"Task {task_id} not found")`。

    实现步骤与边界条件:
        1. 使用 `task = TASKS_DB.get(task_id)` 查找任务。
        2. 若 `task is None`，抛出 404 `HTTPException`；否则返回 `task`。
    """
    task = TASKS_DB.get(task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )
    return task


@app.put("/api/v1/tasks/{task_id}", tags=["tasks"])
def update_task(
    task_id: int,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """更新指定 `task_id` 的任务字段并刷新 `updated_at`。

    Args:
        task_id (int): 路径参数，待更新的任务 ID。
        payload (dict[str, Any]): 包含更新字段的请求体字典（支持更新 `title`、`description`、`status`、`priority`、`tags`）。

    Returns:
        dict[str, Any]: 更新后的完整任务字典（`id` 与 `created_at` 保持不变，`updated_at` 更新为当前 UTC 时间）。

    Raises:
        HTTPException:
            - `404 Not Found`：当 `task_id` 不存在于 `TASKS_DB` 时抛出。
            - `400 Bad Request`：当传入的 `title`、`status`、`priority` 等字段不合法时抛出。

    实现步骤与边界条件:
        1. 先查找 `task = TASKS_DB.get(task_id)`，不存在则抛出 404 `HTTPException`。
        2. 仅允许更新白名单字段：`title`、`description`、`status`、`priority`、`tags`（忽略或禁止修改 `id` 和 `created_at`）。
        3. 若请求体包含 `title`/`status`/`priority`，按与 `create_task` 相同的规则校验，不合法抛 400（且不要在校验失败前局部修改原数据）。
        4. 应用更新并将 `task["updated_at"] = _now_iso()`，返回 `task`。
    """
    task = TASKS_DB.get(task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {task_id} not found",
        )

    updates: dict[str, Any] = {}

    if "title" in payload:
        raw_title = payload["title"]
        if not isinstance(raw_title, str) or not raw_title.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="title 不能为空",
            )
        updates["title"] = raw_title.strip()

    if "description" in payload:
        description = payload["description"]
        if not isinstance(description, str):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="description 必须是字符串",
            )
        updates["description"] = description.strip()

    if "status" in payload:
        task_status = payload["status"]
        if not isinstance(task_status, str) or task_status not in VALID_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"status 必须是 {sorted(VALID_STATUSES)} 之一",
            )
        updates["status"] = task_status

    if "priority" in payload:
        priority = payload["priority"]
        if not isinstance(priority, str) or priority not in VALID_PRIORITIES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"priority 必须是 {sorted(VALID_PRIORITIES)} 之一",
            )
        updates["priority"] = priority

    if "tags" in payload:
        tags = payload["tags"]
        if not isinstance(tags, list) or not all(isinstance(tag, str) for tag in tags):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="tags 必须是字符串列表",
            )
        updates["tags"] = list(tags)

    task.update(updates)
    task["updated_at"] = _now_iso()
    return task


@app.delete(
    "/api/v1/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["tasks"],
)
def delete_task(task_id: int) -> Response:
    """删除指定 `task_id` 的任务。

    Args:
        task_id (int): 路径参数，待删除的任务 ID。

    Returns:
        Response: 状态码为 `204 No Content` 的空响应对象 `Response(status_code=status.HTTP_204_NO_CONTENT)`。

    Raises:
        HTTPException: `404 Not Found` 当 `task_id` 不存在于 `TASKS_DB` 时抛出。

    实现步骤与边界条件:
        1. 检查 `task_id not in TASKS_DB`，若不存在抛出 404 `HTTPException`。
        2. 从 `TASKS_DB` 中删除该条目（`del TASKS_DB[task_id]` 或 `TASKS_DB.pop(task_id)`）。
        3. 返回 `Response(status_code=status.HTTP_204_NO_CONTENT)`（不要返回 dict 或字符串）。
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
