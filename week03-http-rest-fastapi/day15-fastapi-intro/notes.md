# Day 15 学习笔记｜12 月 15 日：FastAPI 路由与任务 CRUD 实战

**日期**：2026 年 12 月 16 日

---

## 1. 今日学会的核心知识点

- **FastAPI 核心特性与启动命令**：
  - FastAPI 基于 **Starlette**（ASGI Web 层）与 **Pydantic**（数据验证层），依托 Python 类型注解一次声明即可同时获得参数转换、校验与自动 OpenAPI 文档。
  - 启动开发服务器命令：`uvicorn app:app --reload --host 127.0.0.1 --port 8000`
    - 冒号前 `app` 指模块文件名 `app.py`，冒号后 `app` 指文件内 `app = FastAPI(...)` 实例名。
    - `--reload` 开启代码变更自动热重载（仅开发环境使用；且在代码内调用 `uvicorn.run(..., reload=True)` 时必须传模块导入字符串 `"app:app"`；热重载会重启进程并清空内存字典 `TASKS_DB`）。
- **路由装饰器、三类参数识别与匹配顺序**：
  - 使用 `@app.get` / `@app.post` / `@app.put` / `@app.delete` 声明路由，通过 `status_code` 指定成功状态码（如 `status.HTTP_201_CREATED`、`status.HTTP_204_NO_CONTENT`），通过 `tags` 在 Swagger UI 中分组展示。
  - **Path Parameter（路径参数）**：出现在 URL `{task_id}` 中的同名参数，按类型注解自动转换（如 `/api/v1/tasks/abc` 无法转为 `int` 时由 FastAPI 自动返回 `422`）。
  - **Query Parameter（查询参数）**：未出现在路径中的普通函数参数自动识别为查询参数（如 `task_status`、`priority`、`q`、`limit`、`offset`）。
  - **Request Body（请求体）**：暂用 `payload: dict[str, Any] = Body(...)` 声明必填请求体（`...` 表示必填；省略 `Body(...)` 时容易被误判为查询参数）。
  - **路由定义顺序**：FastAPI 按代码定义顺序自上而下匹配，固定路径（如 `/tasks/stats`）必须写在动态路径（`/tasks/{task_id}`）前面，否则固定段会被当成 `task_id` 解析并报 `422`。
- **内存版任务管理 CRUD 接口实现要点（`app.py`）**：
  - **`POST /api/v1/tasks`（`201 Created`）**：全部字段校验通过后再调用 `_allocate_id()` 与 `_now_iso()`（使用带 UTC 时区的 `datetime.now(timezone.utc).isoformat()`，避免已弃用的 naive `datetime.utcnow()`），防止失败请求白白消耗自增 ID；新建干净的任务字典存入 `TASKS_DB`，对 `tags` 使用 `list(tags)` 浅拷贝，避免外部修改列表污染内存数据。
  - **`GET /api/v1/tasks`（`200 OK`）**：校验 `1 <= limit <= 100`、`offset >= 0` 以及合法的枚举过滤值；先按 `task_status`、`priority` 与不区分大小写的关键词 `q`（匹配 `title` 或 `description`，纯空白视作不过滤）筛选，在**切片前**计算 `total = len(filtered)`，再切片 `items = filtered[offset : offset + limit]`；无匹配记录时返回 `200` 与 `items=[]`，不返回 `404`。
  - **`GET /api/v1/tasks/{task_id}`（`200 OK` / `404 Not Found`）**：按 ID 查找，不存在时 `raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task {task_id} not found")`。
  - **`PUT /api/v1/tasks/{task_id}`（`200 OK` / `400` / `404`）**：仅放行白名单字段（`title`、`description`、`status`、`priority`、`tags`），忽略对 `id` 和 `created_at` 的篡改；采用**原子校验后更新**策略——先把通过校验的字段暂存到 `updates` 字典，全部通过后再 `task.update(updates)` 并刷新 `updated_at`，确保后半段校验失败时不会局部污染原数据。
  - **`DELETE /api/v1/tasks/{task_id}`（`204 No Content` / `404`）**：不存在抛 `404`；删除成功后返回空响应 `Response(status_code=status.HTTP_204_NO_CONTENT)`（HTTP 规范规定 `204` 严禁携带任何响应体）。
- **OpenAPI 与 Swagger UI (`/docs`) 体验**：
  - FastAPI 自动根据路由定义与类型注解生成符合 **OpenAPI** 规范的 `/openapi.json`，开箱即用提供交互式文档 **Swagger UI (`/docs`)** 与只读文档 **ReDoc (`/redoc`)**，配合 `fastapi.testclient.TestClient` 可在不手动起进程的情况下自动化回归全部接口与状态码。
- **手写 `dict[str, Any]` 校验请求体的痛点（为 Day 16 Pydantic 铺垫）**：
  - `create_task` 和 `update_task` 中存在大量重复的 `isinstance`、默认值、枚举、列表元素类型判断代码，极易遗漏 `None` 或不可哈希类型等边界情况。
  - Swagger UI 无法从 `dict[str, Any]` 推断字段结构，请求体示例只显示空对象 `{}`，客户端看不到必填项、字段类型和枚举范围；同时缺少 `response_model` 自动裁剪内部字段的能力。

---

## 2. 仍然模糊 / 卡壳的地方

- **可选字段缺省与类型边界**：初写 `create_task` 时容易直接写 `payload.get("description").strip()` 或忘记给 `priority`/`tags` 设默认值，客户端只传 `{"title": "..."}` 时就会抛 `AttributeError` 或误返 `400`；处理原始 `dict` 时必须对每个字段同时考虑“未传 / 传 `None` / 类型错误”三种情况。
- **集合成员判断前的类型检查**：对 `VALID_STATUSES` / `VALID_PRIORITIES` 执行 `x not in VALID_STATUSES` 前，如果未先判断 `isinstance(x, str)`，客户端传入 `["todo"]` 或 `{}` 等不可哈希类型时会直接触发 `500 TypeError` 而非 `400`。
- **更新接口的原子性与字段白名单**：如果边校验字段边直接修改 `task[field]`，当后续字段校验失败抛出 `400` 时原记录已被局部改写；同时必须通过白名单防止 Mass Assignment（意外覆盖 `id`、`created_at`）。
- **查询参数命名冲突问题**：由于导入了 `from fastapi import status`，路由函数参数改名为 `task_status`（导致 URL 变成 `?task_status=todo`）；明日 Day 16 需要重点掌握用 `Annotated[TaskStatus | None, Query(alias="status")]` 兼顾代码不冲突与对外标准参数名 `?status=todo`。

---

## 3. 报错与解决记录表

| 报错现象 / 异常类型 | 原因分析 | 解决方法 |
|---|---|---|
| `ModuleNotFoundError: No module named 'fastapi'` | 当前 Python 环境尚未安装第 3 周依赖 `fastapi`、`uvicorn` | 执行 `pip install fastapi uvicorn httpx` 安装运行与测试依赖 |
| `AttributeError: 'NoneType' object has no attribute 'strip'` | `create_task` 初版直接对 `payload.get("description")`、`payload.get("status")` 调用 `.strip()`，且未给 `priority`/`tags` 提供默认值 | 改为 `payload.get("description", "")`、`payload.get("status", "todo")` 等显式默认值，并在 `.strip()` 前校验 `isinstance(..., str)` |
| `TypeError: unhashable type: 'list'`（潜在边界） | 客户端传入 `{"status": ["todo"]}` 或 `{"priority": {}}` 时，直接做 `in VALID_STATUSES` 集合查找 | 先校验 `not isinstance(val, str)` 再判断 `val not in VALID_STATUSES`，统一返回 `400` |
| 校验失败导致原任务被局部改写（更新边界） | 在 `update_task` 中边校验边直接修改 `task[...]`，后续字段报错前已改动前面字段 | 将待更新字段先收集到临时字典 `updates`，全部校验通过后再一次性 `task.update(updates)` 并更新 `updated_at` |
| `204 No Content` 返回字典触发响应长度报错（易错点） | HTTP 规范禁止 `204` 响应携带任何 Body，返回 `dict` 会被 Starlette/ASGI 拦截 | 显式返回 `Response(status_code=status.HTTP_204_NO_CONTENT)` |

---

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day15): 完成 FastAPI 内存版任务管理 CRUD 练习与学习笔记`）
- 提交的文件：
  - `week03-http-rest-fastapi/day15-fastapi-intro/app.py`
  - `week03-http-rest-fastapi/day15-fastapi-intro/notes.md`

---

## 5. 明日待办（Day 16：类型标注、Pydantic v2 与 FastAPI 数据验证）

- [ ] 启动 Day 15 服务并在 Swagger UI (`http://127.0.0.1:8000/docs`) 手动演练增删改查与 `400`/`404`/`422` 响应，直观对比 `dict[str, Any]` 在文档中的局限
- [ ] 完成 `day16-typing-pydantic-validation` 中的 `pydantic_basics_exercise.py` 与 `schemas.py`（`Field` 约束、嵌套 `SubTask`、`@field_validator` 标签清洗与时区安全截止时间校验）
- [ ] 在 Day 16 `app.py` 中用 Pydantic v2 的 Request / Response Model 替换今天手写的 `dict` 校验，体验 `response_model` 字段裁剪、`Query(alias="status")` 以及 `model_dump(exclude_unset=True)` 的 PATCH 部分更新
