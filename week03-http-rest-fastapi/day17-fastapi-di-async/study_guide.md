# Day 17｜12 月 17 日：FastAPI 依赖注入与异步接口

## 当天应掌握

- 理解 **Dependency Injection（依赖注入，DI）** 的核心思想，并熟练使用 FastAPI 的 `Depends()` 抽取公共逻辑（分页参数、API Key 鉴权、存储/数据库会话）。
- 能理解 FastAPI 中 **同步路由（`def`）** 与 **异步路由（`async def`）** 的执行机制差异，知道什么时候该用 `async def`，什么时候该用 `def`，以及为什么不能在 `async def` 里调用阻塞 IO。
- 掌握 FastAPI 推荐的 **Lifespan（应用生命周期）** 上下文管理器，用于在服务启动和关闭时初始化/释放共享资源（如数据库连接池、`httpx.AsyncClient`）。
- 能为任务管理 API 添加公共依赖和异步接口，并用并发脚本验证异步非阻塞优势。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 理解依赖注入（DI）思想与 FastAPI `Depends()`（函数依赖、类依赖、子依赖、`yield` 依赖） |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 深入理解 `async def` vs `def`、事件循环阻塞陷阱与 `lifespan` 生命周期，完成 `app.py` 改造 |
| 14:00–14:45 | 45 分钟 | 为任务 API 接入分页依赖、API Key 认证依赖、Repository 依赖与异步接口，运行并观察日志 |
| 14:45–15:15 | 30 分钟 | 使用并发请求测试异步接口与阻塞对比，填写 `notes.md`，完成 Git Commit |

---

## 核心知识精讲

### 1. 什么是依赖注入（Dependency Injection）？

没有依赖注入时，如果 10 个接口都需要"校验请求头 `X-API-Key`"、"解析分页参数 `limit`/`offset`"、"获取数据库连接"，你只能在每个路由里复制粘贴相同的代码，而且写单元测试时很难把真实数据库替换成测试内存库。

**依赖注入的核心思想**：路由函数**不再自己去创建依赖对象**，而是通过函数参数**声明自己需要什么**，由 FastAPI 框架在请求到来时自动解析、执行并"注入"进来！

### 2. FastAPI `Depends()` 的四种常见用法（概念示例）

```python
from collections.abc import Generator
from typing import Annotated
from fastapi import Depends, FastAPI, Header, HTTPException, Query, status

app = FastAPI()

# 用法 1：函数依赖 —— 复用公共查询参数
def pagination_params(
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> dict[str, int]:
    return {"limit": limit, "offset": offset}


# 用法 2：鉴权依赖 —— 从 Header 提取并校验凭证
def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> str:
    if x_api_key != "secret-demo-key":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header",
        )
    return x_api_key


# 用法 3：带 yield 的依赖 —— 请求前打开资源，响应后自动清理（下周连 PostgreSQL 会大量使用！）
def get_db_session() -> Generator[str, None, None]:
    session = "FakeDBSession(opened)"
    try:
        yield session  # 路由函数执行期间拿到这个值
    finally:
        # 无论路由成功还是抛异常，这里一定会执行清理
        print("Closing DB session...")


# 在路由中通过 Annotated[..., Depends(...)] 注入，清晰又支持类型提示！
PaginationDep = Annotated[dict[str, int], Depends(pagination_params)]
ApiKeyDep = Annotated[str, Depends(require_api_key)]

@app.get("/demo/items")
def read_demo_items(
    pagination: PaginationDep,
    _api_key: ApiKeyDep,
    db: Annotated[str, Depends(get_db_session)],
):
    return {"pagination": pagination, "db": db}
```

> **测试超能力预览（Day 27 用得到）**：使用 `Depends()` 后，测试时可以通过 `app.dependency_overrides[get_repo] = get_test_repo` 一行代码把生产依赖替换成测试隔离依赖！

### 3. 同步路由（`def`）vs 异步路由（`async def`）—— 面试必考！

很多初学者误以为"给所有函数加上 `async def` 就会变快"——**这是一个极其危险的误区！**

FastAPI 底层（Starlette + AnyIO）的调度机制如下：
1. **如果你写 `async def`**：FastAPI 会直接在**主事件循环（Event Loop）**上运行它。
   - **适合**：内部调用支持 `await` 的异步库（如 `httpx.AsyncClient`、`asyncpg`、`redis.asyncio`、异步 OpenAI SDK `AsyncOpenAI`、`await asyncio.sleep(...)`）。
   - **绝对禁止**：在 `async def` 里调用**同步阻塞代码**（如 `time.sleep(5)`、同步 `requests.get()`、同步数据库驱动），因为这会**把整个事件循环卡死**，所有其他并发用户都得干等！
2. **如果你写普通 `def`**：FastAPI 会自动把它丢进外部**线程池（ThreadPool）**里并发执行，避免阻塞主事件循环。
   - **适合**：内部使用纯同步库（如 `requests`、普通同步 SQLAlchemy、内存字典操作或轻度 CPU 计算）。

**一句话决策法则**：
- 路由里需要 `await` 异步 IO 库 → 用 `async def`；
- 路由里用的是同步阻塞库（没有 `await`）→ 用普通 `def`；
- 极重度的 CPU 密集计算（如大图片编码、本地模型推理）→ 交给独立进程池或后台任务队列，不要堵在 Web 路由里。

### 4. Lifespan（应用生命周期管理）

在早期 FastAPI 教程中常看到 `@app.on_event("startup")` 和 `@app.on_event("shutdown")`，现在**官方已弃用**，推荐使用标准的异步上下文管理器 `lifespan`：

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
import httpx


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- 启动阶段（服务接收第一个请求前执行）---
    app.state.http_client = httpx.AsyncClient(timeout=10.0)
    print("应用启动：已初始化全局 AsyncClient")
    yield
    # --- 关闭阶段（Ctrl+C 或容器停止时优雅释放资源）---
    await app.state.http_client.aclose()
    print("应用关闭：已释放全局 AsyncClient")


app = FastAPI(lifespan=lifespan)
```

---

## 动手练习说明

请打开本目录下的 [app.py](./app.py)，把任务管理 API 重构为具备**依赖注入、Repository 抽象、Lifespan 生命周期和异步接口**的工程化版本。

### 任务要求
1. **Lifespan 生命周期 (`lifespan`)**：
   - 启动时初始化 `app.state.repo = InMemoryTaskRepository()`（并预置 1–2 条示例任务或空仓库，记录启动时间 `app.state.started_at`）；
   - 关闭时打印清晰日志（如关闭时任务总数）并做清理。
2. **实现 3 个核心公共依赖（配合 `Depends()`）**：
   - `get_task_repo(request: Request) -> InMemoryTaskRepository`：从 `request.app.state.repo` 获取仓库对象（绝不在路由里直接引用全局变量！）。
   - `PaginationParams`（类依赖或函数依赖）：统一封装并校验 `limit`（1–100，默认 10）与 `offset`（>=0，默认 0）。
   - `verify_api_key(x_api_key: Annotated[str | None, Header()] = None) -> str`：用于保护写操作（如 `POST` / `PATCH` / `DELETE`），当 `X-API-Key` 不等于预设密钥（如 `"dev-secret-key"`）时抛出 `401 Unauthorized`。
3. **补全任务管理 CRUD 路由**，通过 `Depends()` 注入仓库、分页参数和写操作鉴权。
4. **实现异步模拟接口**：
   - `POST /api/v1/tasks/{task_id}/analyze`（`async def`）：模拟调用外部异步 LLM 服务为任务生成摘要/建议（使用 `await asyncio.sleep(1.0)` 模拟 1 秒异步网络 IO，返回模拟分析结果）。
   - `GET /api/v1/demo/compare-async`：分别提供 `async def` 中 `await asyncio.sleep(1)` 端点，并运行文件底部的并发测试小脚本（或用 `asyncio.gather` 发 5 个并发请求），亲眼观察总耗时接近 **1 秒** 而不是 **5 秒**！

---

## 常见坑与排错指南

1. **在 `async def` 路由中误用 `time.sleep(2)` 导致并发全部串行**
   - **现象**：同时发起 5 个请求，第 1 个 2 秒返回，第 5 个花了 10 秒！
   - **原因**：`time.sleep` 阻塞了整个单线程事件循环。
   - **解决**：异步路由里必须使用 `await asyncio.sleep(2)`（或 `httpx.AsyncClient` 替代 `requests`）。
2. **`Header()` 参数名大小写与下划线转换**
   - **规则**：FastAPI 默认开启 `convert_underscores=True`，参数名 `x_api_key` 会自动匹配 HTTP 请求头 `X-API-Key`（HTTP Header 名不区分大小写）。
   - **坑点**：如果某代理网关要求 Header 里真的带下划线，需显式写 `Header(convert_underscores=False)`。
3. **忘记在 Swagger UI 里传 `X-API-Key` 导致一直返回 `401`**
   - **解决**：在 Swagger UI 对应接口展开后，填写 `x-api-key` 参数为 `"dev-secret-key"`，或使用 `APIKeyHeader` 让 Swagger 右上角出现全局 `Authorize` 按钮。
4. **`lifespan` 里忘了写 `yield`**
   - **报错**：`RuntimeError: generator didn't yield` 或服务无法启动。
   - **解决**：`@asynccontextmanager` 函数体内必须有且仅有一个 `yield`，`yield` 之前是 startup 逻辑，之后是 shutdown 逻辑。

---

## 自测问答（不看资料能讲出来才算过）

1. FastAPI 的 `Depends()` 解决了什么工程问题？如果一个请求中多个子依赖都依赖了同一个 `get_db`，默认情况下 `get_db` 在单次请求里会执行几次？（提示：了解 `use_cache=True`）
2. 同步路由 `def` 和异步路由 `async def` 在 FastAPI 底层分别是如何调度的？
3. 为什么在 `async def` 路由里调用 `requests.get()` 是一个典型反模式？应该怎么改？
4. 在 `lifespan` 中初始化一个全局 `httpx.AsyncClient` 并在关闭时 `aclose()`，相比每次请求新建一个客户端有什么好处？
5. 为什么说把数据存储封装到 Repository 并通过 `Depends(get_task_repo)` 注入，会让明天（Day 27）的自动化测试和下周（第 5 周）接入 PostgreSQL 变得非常轻松？

---

## 延伸阅读

- FastAPI Dependencies 官方教程：https://fastapi.tiangolo.com/tutorial/dependencies/
- FastAPI Async / Concurrency 官方指南（必读！）：https://fastapi.tiangolo.com/async/
- FastAPI Lifespan Events：https://fastapi.tiangolo.com/advanced/events/
- Python `asyncio` 官方文档：https://docs.python.org/3/library/asyncio.html
