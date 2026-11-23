# Day 93｜2 月 23 日：SQL 与后端面试复习

> **所属周**：Week 14 — 简历、面试与实习投递  
> **学习目标（当天应掌握）**：
> - 能清晰解释完整的后端请求处理与数据库交互流程（从客户端 HTTP 请求到 FastAPI 路由、Pydantic 校验、业务逻辑、PostgreSQL/Redis 访问再到响应返回）。
> - 能手写常见 SQL（CRUD、多表 JOIN、聚合筛选、窗口函数），并能解释索引原理、事务 ACID 和常见后端面试问题。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出物 |
|---|---|---|
| 09:00–10:00 | SQL CRUD、JOIN 类型、索引（B-Tree / 联合索引 / 失效场景）、事务（ACID / 隔离级别） | 梳理数据库核心问答框架 |
| 10:15–12:15 | HTTP 协议、REST API 设计规范、FastAPI（依赖注入 / 异步路由 / 生命周期）、Pydantic 校验、Docker 容器化 | 结合 Research Agent 后端串讲全链路 |
| 14:00–14:45 | 完成 `sql_interview_drills.sql` 中 5 道 SQL 题，并填写 `backend_qa_sheet.md` 后端高频问答 | 可执行的 5 条 SQL + 后端答辩要点 |
| 14:45–15:15 | 整理面试笔记、高频易错 SQL 写法，记录到 `notes.md` | 面试速查表与 Git Commit |

---

## 核心知识精讲

### 1. SQL 执行顺序、JOIN 与聚合

很多同学会写 SQL，但面试官一问“为什么 `WHERE` 里不能用聚合函数 `COUNT(*)`”就卡壳。核心是**SQL 逻辑执行顺序**：

```text
FROM / JOIN  -->  WHERE  -->  GROUP BY  -->  HAVING  -->  SELECT  -->  DISTINCT  -->  ORDER BY  -->  LIMIT / OFFSET
```

- **`WHERE` vs `HAVING`**：`WHERE` 在分组前过滤行（不能使用聚合函数）；`HAVING` 在 `GROUP BY` 之后过滤分组结果。
- **常见 JOIN 对比**：
  - `INNER JOIN`：只保留两表都匹配的行。
  - `LEFT JOIN`：保留左表全部行，右表无匹配字段补 `NULL`（常用于“查所有任务，即使还没产生执行日志”或找“无匹配记录”：`WHERE right.id IS NULL`）。
  - **经典陷阱**：在 `LEFT JOIN` 中，把右表过滤条件放到 `WHERE` 会导致右表为 `NULL` 的行被过滤掉，退化成 `INNER JOIN`；应把右表限定条件写在 `ON` 子句里。

### 2. 数据库索引与事务（PostgreSQL 视角）

- **B-Tree 索引为什么快？**
  - 有序多路平衡搜索树，树高通常 3–4 层，千万级数据查找仅需 3–4 次磁盘 I/O，时间复杂度 `O(log N)`。
  - 不仅支持等值查询 `=`，还支持范围查询 `<, >, BETWEEN`、`ORDER BY` 和前缀匹配 `LIKE 'abc%'`。
- **联合索引与最左前缀原则**：
  - 建索引 `(user_id, status, created_at)`，查询条件包含 `user_id` 或 `(user_id, status)` 能命中；只查 `status` 通常无法有效利用该联合索引前缀。
- **常见索引失效场景**：
  - 对索引列做函数或运算：`WHERE DATE(created_at) = '2027-02-01'`（应改写为范围查询 `created_at >= '2027-02-01' AND created_at < '2027-02-02'`）。
  - 左模糊匹配：`LIKE '%agent'`。
  - 隐式类型转换（如字符串列传数字）。
  - 索引越多越好吗？**不是**——索引会占用磁盘空间，且每次 `INSERT / UPDATE / DELETE` 都需要维护索引结构，降低写入性能。
- **事务 ACID 与隔离级别**：
  - **A（原子性 Atomicity）**：要么全成功，要么全回滚。
  - **C（一致性 Consistency）**：事务前后满足约束与业务不变量（如余额不为负）。
  - **I（隔离性 Isolation）**：并发事务互不干扰。PostgreSQL 默认隔离级别是 **Read Committed（读已提交）**，底层通过 **MVCC（多版本并发控制）** 实现读写不阻塞。
  - **D（持久性 Durability）**：提交后写入 WAL（Write-Ahead Log）日志，断电不丢。

### 3. HTTP、REST API 与后端请求链路

当客户端发起 `POST /api/v1/research/tasks` 请求时，后端经历了什么？面试时可以按以下 6 步结构化作答：

```text
Client (HTTP/JSON)
  -> Nginx / 反向代理 (TLS 终止、限流、转发)
  -> Uvicorn (ASGI 服务器，事件循环接收请求)
  -> FastAPI 中间件 (CORS、Request-ID、耗时日志、鉴权)
  -> 路由分发 + Pydantic 反序列化与字段校验 (不合法直接返回 422)
  -> 依赖注入 (Depends 获取 DB Session / Redis Client / Current User)
  -> Service 业务逻辑 (写 PostgreSQL 任务表 / 读 Redis 缓存 / 触发 LangGraph 异步执行)
  -> Pydantic Response Model 序列化为 JSON + HTTP 状态码返回
```

- **HTTP 幂等性（Idempotency）**：多次发送相同请求，服务端资源最终状态一致。
  - `GET / PUT / DELETE` 应设计为幂等；
  - `POST` 默认非幂等（创建任务/订单），生产中常通过客户端传 `Idempotency-Key` 请求头 + Redis/数据库唯一约束防重复提交。
- **常见状态码必须张口就来**：
  - `200 OK` / `201 Created` / `202 Accepted`（异步创建研究任务非常合适）
  - `400 Bad Request` / `401 Unauthorized`（未认证）/ `403 Forbidden`（已认证无权限）/ `404 Not Found` / `422 Unprocessable Entity`（FastAPI Pydantic 校验失败）/ `429 Too Many Requests`（限流）
  - `500 Internal Server Error` / `502 Bad Gateway` / `504 Gateway Timeout`

### 4. FastAPI、Pydantic 与 Docker 面试重点

- **FastAPI 为什么快且适合 AI 应用？**
  - 基于 **Starlette**（异步 ASGI 框架）+ **Pydantic v2**（Rust 核心 `pydantic-core` 实现高速类型校验与序列化）。
  - 原生支持 `async/await`、SSE 流式响应（`StreamingResponse`）、自动生成 OpenAPI/Swagger 文档和清晰的类型注解。
- **FastAPI `def` 路由 vs `async def` 路由区别**：
  - `async def` 直接在主事件循环中运行，**严禁**在其中调用同步阻塞 I/O；
  - 普通 `def` 路由会被 FastAPI 自动放到线程池（ThreadPool）执行，避免阻塞事件循环。
- **FastAPI `Depends` 依赖注入的价值**：
  - 统一管理数据库 Session 生命周期（`yield db` + `finally: db.close()`）、认证鉴权、分页参数、测试时可用 `app.dependency_overrides` 轻松替换真实依赖为 Mock。

```python
# 示例：FastAPI 依赖注入管理数据库会话生命周期（概念示范）
from typing import Iterator

def get_db_session() -> Iterator[str]:
    session = "open_pg_session"
    try:
        yield session
    finally:
        # 无论请求成功还是抛异常，都会确保释放连接回连接池
        pass
```

- **Docker 与 Docker Compose 面试必知**：
  - **镜像（Image） vs 容器（Container）**：镜像是只读分层模板（类似类），容器是镜像的运行实例（类似对象，顶部加一层可写层）。
  - **为什么 Dockerfile 要先 `COPY requirements.txt` 并 `pip install`，再 `COPY . .`？** 利用 Docker **分层构建缓存（Layer Caching）**，业务代码改动不会导致每次重装依赖。
  - **Docker Compose 网络与数据卷**：同一 Compose 下服务之间直接通过**服务名**（如 `postgres:5432`、`redis:6379`）解析通信，不要写 `localhost`；PostgreSQL 数据必须挂载 `volume` 持久化，否则容器销毁数据丢失。

---

## 动手练习说明

今日包含两个实践任务，共 45 分钟：

1. **SQL 实战（[`sql_interview_drills.sql`](./sql_interview_drills.sql)）**：
   - 文件已给出模拟 Research Agent 后端的 3 张表结构（`users`、`research_tasks`、`tool_calls`）及测试数据。
   - 请补全其中 **5 道面试高频 SQL**（JOIN 统计、LEFT JOIN 找空记录、分组聚合 + HAVING、窗口函数取每组 Top-N、查询优化与索引设计）。
   - 如果本地已启动 PostgreSQL 或 Docker PostgreSQL，可以直接执行验证结果。
2. **后端高频问答演练（[`backend_qa_sheet.md`](./backend_qa_sheet.md)）**：
   - 不看资料，用自己的话把 8 道 HTTP / REST / FastAPI / Pydantic / Redis / Docker 高频面试题的回答要点写出来，并检查是否能结合你的 Research Agent 项目举出具体例子。

---

## 常见坑与排错指南

1. **SQL `COUNT(*)` vs `COUNT(col)` 混淆**
   - `COUNT(*)` 统计总行数（含 `NULL`）；`COUNT(col)` 忽略 `col IS NULL` 的行。在 `LEFT JOIN` 统计右表匹配条数时，必须用 `COUNT(right.id)`，如果写 `COUNT(*)` 会把无匹配的左表行误算成 `1`！
2. **忘记数据库 N+1 查询问题**
   - 先查 100 个任务列表（1 次 SQL），再在 `for` 循环里逐个查每个任务的工具调用记录（100 次 SQL）= 101 次数据库往返。
   - ✅ 解决：使用 `JOIN`、`WHERE task_id = ANY(...)` 批量查询，或 ORM 中的 `selectinload / joinedload` 预加载。
3. **容器内连数据库写 `localhost:5432` 报 `Connection refused`**
   - 容器的 `localhost` 指向容器自身，不是宿主机也不是另一个数据库容器。
   - ✅ 在 Docker Compose 网络中使用服务名 `postgres:5432`。
4. **Redis 当主数据库用或忘记设置过期时间（TTL）**
   - Redis 适合缓存、会话、限流计数、任务队列，核心业务数据仍应落盘到 PostgreSQL；缓存键务必设合理 TTL（并注意加随机抖动防止缓存雪崩）。

---

## 自测问答（不看资料能讲出来才算过）

1. 一条 SQL 中 `WHERE`、`GROUP BY`、`HAVING`、`ORDER BY` 的执行顺序是什么？`LEFT JOIN` 时把右表条件放 `ON` 和放 `WHERE` 有什么区别？
2. 什么是数据库事务的 ACID？PostgreSQL 默认的隔离级别是什么？
3. 客户端发送一个 `POST` 请求到你的 FastAPI 接口，请按顺序口述从收到请求到返回响应的完整处理流程。
4. FastAPI 中 `async def` 和普通 `def` 路由在并发执行机制上有什么区别？
5. 在 Dockerfile 编写时有哪些常见优化手段（构建缓存、镜像瘦身、非 root 运行）？

---

## 延伸阅读

- PostgreSQL 官方文档（Indexes）：<https://www.postgresql.org/docs/current/indexes.html>
- FastAPI 并发与 `async/await` 说明：<https://fastapi.tiangolo.com/zh/async/>
- Pydantic v2 官方文档：<https://docs.pydantic.dev/latest/>
- Dockerfile 最佳实践：<https://docs.docker.com/build/building/best-practices/>
