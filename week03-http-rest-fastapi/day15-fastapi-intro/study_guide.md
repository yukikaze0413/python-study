# Day 15｜12 月 15 日：FastAPI 路由与任务 CRUD 实战

## 当天应掌握

- 能搭建清晰的 FastAPI 项目入口并熟练使用 `uvicorn` 启动与热重载开发服务器。
- 掌握路由装饰器（`@app.get`、`@app.post`、`@app.put`、`@app.patch`、`@app.delete`）以及 Path Parameter 和 Query Parameter 的声明方式。
- 能使用内置内存存储实现任务管理 API 的基础 CRUD 接口。
- 会使用 FastAPI 自动生成的交互式 API 文档 **Swagger UI (`/docs`)** 和 **ReDoc (`/redoc`)** 调试与验证所有接口。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 理解 FastAPI 核心特性、项目结构、路由定义、Path Parameter 与 Query Parameter |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 学习 GET/POST/PUT/DELETE 实现、OpenAPI 与 Swagger UI，完成 `app.py` 中的任务 CRUD 接口 |
| 14:00–14:45 | 45 分钟 | 启动 `uvicorn`，通过 Swagger UI (`/docs`) 逐个测试创建、查询、过滤、更新、删除与异常 ID 场景 |
| 14:45–15:15 | 30 分钟 | 整理路由与参数解析心得，填写 `notes.md`，完成 Git Commit |

---

## 核心知识精讲

### 1. 为什么 AI Agent 与现代 Python 后端首选 FastAPI？

FastAPI 是基于 **Starlette**（Web/ASGI 层）和 **Pydantic**（数据验证层）构建的现代 Python Web 框架：
1. **基于 Python 类型注解（Type Hints）**：写一次类型标注，同时获得自动数据转换、参数校验、编辑器补全和 OpenAPI 文档。
2. **原生异步（ASGI）支持**：特别适合 IO 密集型场景（如并发调用多个 LLM API、向量数据库检索、外部工具调用）。
3. **开箱即用的 Swagger UI**：启动服务后访问 `/docs` 就能可视化调试所有接口，省去早期手写文档和配 Postman 的大量工作。

### 2. 常见项目目录结构（从单文件演进到模块化）

今天练习我们先在单个 `app.py` 中打通全流程；随着业务变复杂（第 5 周及后续 Agent 项目），通常拆分为：

```text
task_api/
├── main.py          # 创建 FastAPI() 实例、注册路由、配置 lifespan
├── schemas.py       # Pydantic 请求/响应模型（Day 25 重点）
├── dependencies.py  # Depends() 公共依赖（Day 26 重点）
├── routers/         # 按资源拆分的 APIRouter（如 tasks.py）
├── services/        # 业务逻辑层
└── tests/           # pytest + TestClient 测试（Day 27 重点）
```

### 3. 路由、Path Parameter 与 Query Parameter（概念示例）

下面以一个迷你"书签（Bookmarks）"服务演示核心语法（与今天的任务管理练习不同）：

```python
from fastapi import FastAPI, HTTPException, status

app = FastAPI(title="Bookmark Demo API", version="0.1.0")

# 1. 基础 GET 路由
@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}

# 2. Path Parameter（路径参数）：出现在 URL 花括号中
# FastAPI 会自动把 URL 里的 "42" 转成 int；如果传入 "abc" 则自动返回 422！
@app.get("/bookmarks/{bookmark_id}")
def get_bookmark(bookmark_id: int) -> dict[str, object]:
    if bookmark_id <= 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bookmark {bookmark_id} not found",
        )
    return {"id": bookmark_id, "url": "https://fastapi.tiangolo.com"}

# 3. Query Parameter（查询参数）：函数参数不在路径中出现，即自动被识别为查询参数
# 示例请求：GET /bookmarks?tag=python&limit=5&offset=0
@app.get("/bookmarks")
def list_bookmarks(
    tag: str | None = None,
    limit: int = 10,
    offset: int = 0,
) -> dict[str, object]:
    return {"tag": tag, "limit": limit, "offset": offset, "items": []}

# 4. POST 与指定成功状态码 201 Created
@app.post("/bookmarks", status_code=status.HTTP_201_CREATED)
def create_bookmark(payload: dict[str, str]) -> dict[str, object]:
    return {"id": 1, **payload}
```

### 4. 路由注册顺序的重要性

FastAPI 按照**代码定义顺序**从上到下匹配路由！看这个经典例子：

```python
# 正确：固定路径写在动态路径之前
@app.get("/tasks/stats")
def get_task_stats():
    ...

@app.get("/tasks/{task_id}")
def get_task(task_id: int):
    ...
```

如果把 `/tasks/{task_id}` 写在 `/tasks/stats` 前面，访问 `/tasks/stats` 时 FastAPI 会把 `"stats"` 当作 `task_id` 尝试转成 `int`，直接报错 `422`！

### 5. 启动服务与使用 Swagger UI

在包含 `app.py` 的目录下运行：

```bash
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

参数说明：
- 第一个 `app`：Python 文件名 `app.py`。
- 第二个 `app`：文件里 `app = FastAPI(...)` 变量名。
- `--reload`：开发模式，修改并保存代码后自动重启（**切勿在生产环境开启**）。

启动成功后，在浏览器打开：
- **Swagger UI（交互式调试）**：http://127.0.0.1:8000/docs
- **ReDoc（只读美观文档）**：http://127.0.0.1:8000/redoc
- **OpenAPI JSON Schema**：http://127.0.0.1:8000/openapi.json

---

## 动手练习说明

请打开本目录下的 [app.py](./app.py)，参照你 Day 23 设计的接口文档，补全内存版**任务管理 CRUD API**。

### 任务要求
1. 完善以下 6 个路由（路径前缀使用 `/api/v1/tasks`，健康检查用 `/health`）：
   - `GET /health`：返回服务健康状态。
   - `POST /api/v1/tasks`（状态码 `201`）：接收任务 JSON 字典（今天先用 `dict[str, Any]`，明天 Day 25 正式升级为 Pydantic 模型），校验 `title` 非空，自动分配自增 `id` 与当前 UTC 时间，存入内存存储 `TASKS_DB` 并返回。
   - `GET /api/v1/tasks`：支持可选查询参数 `status`、`priority`、`q`（关键词不区分大小写匹配标题/描述）、`limit`（默认 10）、`offset`（默认 0），返回 `{"items": [...], "total": int, "limit": int, "offset": int}`。
   - `GET /api/v1/tasks/{task_id}`：按 ID 查询单条任务，不存在时抛出 `HTTPException(status_code=404, detail=...)`。
   - `PUT /api/v1/tasks/{task_id}`：更新指定 ID 的任务字段并刷新 `updated_at`，不存在时返回 `404`。
   - `DELETE /api/v1/tasks/{task_id}`（状态码 `204`）：删除指定 ID 的任务并返回空响应（`Response(status_code=204)` 或 `return None`），不存在时返回 `404`。
2. 启动服务后，打开 http://127.0.0.1:8000/docs ：
   - 使用 `Try it out` 创建至少 3 条不同状态/优先级的任务；
   - 测试列表筛选、搜索和分页；
   - 测试更新其中 1 条任务；
   - 测试查询不存在的 `task_id=999` 观察 `404` 响应；
   - 测试删除 1 条任务后再次查询确认返回 `404`。

> 思考：为什么今天用 `dict[str, Any]` 接收请求体后，Swagger UI 里只显示一个空对象 `{}`，而且我们要手写一堆 `if "title" not in payload`？带着这个痛点，明天学 Pydantic（Day 25）你就会豁然开朗！

---

## 常见坑与排错指南

1. **`uvicorn app:app` 报错 `Error loading ASGI app. Could not import module "app"`**
   - **原因**：当前终端工作目录不在 `app.py` 所在文件夹，或文件名不是 `app.py`。
   - **解决**：先 `cd day15-fastapi-intro`，确认 `ls` 能看到 `app.py`，再执行 `uvicorn app:app --reload`。
2. **`DELETE` 接口声明了 `status_code=204`，却 `return {"deleted": True}`**
   - **现象**：运行请求时 FastAPI / Starlette 报错 `AssertionError: Response content longer than Content-Length` 或 `RuntimeError: Response content must be empty for 204`。
   - **解决**：`204 No Content` 必须返回 `None` 或 `Response(status_code=status.HTTP_204_NO_CONTENT)`。
3. **用字典做内存存储时，修改后没触发重启导致旧数据残留，或热重载后数据全没了**
   - **原因**：`--reload` 会重启整个 Python 进程，内存中的全局字典会被重新初始化为空。这在开发内存版 API 时是完全正常的；第 5 周接入 PostgreSQL 后数据就会持久化。
4. **中文在浏览器或终端乱码 / OpenAPI 文档没更新**
   - **解决**：FastAPI 默认使用 UTF-8 JSON；若改了代码 Swagger UI 没变，检查终端是否有语法报错导致热重载失败，然后刷新浏览器页面。

---

## 自测问答（不看资料能讲出来才算过）

1. `uvicorn app:app --reload` 中冒号前后的两个 `app` 分别指什么？
2. FastAPI 是如何自动区分一个路由函数的参数是 Path Parameter、Query Parameter 还是 Request Body 的？
3. 如果同时有 `/tasks/me` 和 `/tasks/{task_id}` 两个路由，定义顺序应该怎样？写反了会发生什么？
4. 为什么 Swagger UI 不需要手写就能知道每个接口的路径和参数类型？它底层依赖的规范叫什么？
5. 在 `DELETE` 接口中，返回 `204 No Content` 时代码上需要注意什么？

---

## 延伸阅读

- FastAPI First Steps：https://fastapi.tiangolo.com/tutorial/first-steps/
- Path Parameters：https://fastapi.tiangolo.com/tutorial/path-params/
- Query Parameters：https://fastapi.tiangolo.com/tutorial/query-params/
- Uvicorn 官方文档：https://www.uvicorn.org/
