# Day 64｜2 月 22 日：Python、SQL 与后端高频面试刷题

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 92｜2 月 22 日：Python 面试复习

> **所属周**：Week 14 — 简历、面试与实习投递  
> **学习目标（当天应掌握）**：
> - 能清晰、准确地解释常见 Python 基础知识（数据类型、可变性、装饰器、生成器、OOP、异步编程）。
> - 能在规定时间内独立完成 5 道基础面试代码题，并分析时间与空间复杂度。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出物 |
|---|---|---|
| 09:00–10:00 | Python 数据类型；列表、字典、集合底层特性与复杂度；可变对象与不可变对象 | 口述复述核心概念 |
| 10:15–12:15 | 函数（闭包、参数传递）、装饰器、生成器与迭代器、OOP（继承/MRO/魔术方法）、异步编程（asyncio / 事件循环） | 运行理解示例并自测 |
| 14:00–14:45 | 限时 45 分钟独立完成 `coding_drills.py` 中 5 道经典面试编程题 | 通过所有单元测试断言 |
| 14:45–15:15 | 整理错题、边界条件和复杂度分析，记录到 `notes.md` | 错题复盘与 Git Commit |

---

## 核心知识精讲

### 1. 数据类型、容器底层与时间复杂度

面试官问 `list / dict / set / tuple` 时，通常不是考“怎么用”，而是考**底层数据结构与操作复杂度**：

| 容器 | 底层结构（CPython） | 常见操作平均复杂度 | 典型使用场景 |
|---|---|---|---|
| `list` | 动态数组（存储对象指针） | 下标访问 `O(1)`，尾部 `append/pop` 均摊 `O(1)`，头部插入/删除 `O(n)`，`in` 查找 `O(n)` | 有序集合、栈 |
| `tuple` | 定长数组 | 下标访问 `O(1)`，不可变，内存更紧凑 | 不可变记录、作为字典键（元素均需可哈希） |
| `dict` | 哈希表（Python 3.7+ 保证插入有序） | 查找 / 插入 / 删除平均 `O(1)`，最坏 `O(n)` | 键值映射、缓存、计数 |
| `set` | 仅存键的哈希表 | 查找 / 插入 / 删除平均 `O(1)`，集合交并差 | 去重、快速成员判断 |

> **高频追问**：为什么 `dict` 的 key 必须是可哈希（hashable）的？  
> 因为哈希表依赖 `hash(key)` 定位桶位置。如果对象可变导致哈希值变化，再次查找就无法定位到原来的桶。因此 `int / str / tuple(内部全不可变)` 可以做 key，而 `list / dict / set` 不行。

### 2. 可变对象（Mutable）vs 不可变对象（Immutable）

- **不可变对象**：`int`, `float`, `str`, `tuple`, `frozenset`, `bytes`。修改实际上是创建新对象并重新绑定变量名。
- **可变对象**：`list`, `dict`, `set`, 自定义类实例。可以原地修改对象内容，变量引用（`id`）不变。
- **Python 参数传递机制**：既不是纯粹的值传递，也不是纯粹的引用传递，准确叫 **对象引用传递（Call by Object Reference / Call by Sharing）**。

```python
def demo_mutability() -> None:
    # 浅拷贝 vs 深拷贝
    import copy

    origin = [[1, 2], [3, 4]]
    shallow = origin.copy()       # 只拷贝外层列表，内层仍指向同一列表对象
    deep = copy.deepcopy(origin)  # 递归拷贝所有嵌套对象

    origin[0].append(99)
    print("shallow:", shallow)  # [[1, 2, 99], [3, 4]]
    print("deep:", deep)        # [[1, 2], [3, 4]]
```

- **`is` vs `==`**：`is` 比较对象身份（内存地址 `id(a) == id(b)`），判断 `None` 必须用 `x is None`；`==` 比较值是否相等（调用 `__eq__`）。

### 3. 函数、闭包、装饰器与生成器

- **闭包（Closure）**：内部函数引用了外部函数作用域的变量，即使外部函数已返回，该变量仍被保留在 `__closure__` 中。
- **装饰器（Decorator）**：本质是一个接收函数并返回新函数的高阶函数，用于在不修改原函数代码的前提下增强功能（日志、鉴权、重试、计时、缓存）。**面试必答点**：一定要使用 `@functools.wraps(func)` 保留原函数的 `__name__` 和 `__doc__`。

```python
import functools
import time
from typing import Callable, TypeVar, ParamSpec

P = ParamSpec("P")
R = TypeVar("R")


def timing_demo(func: Callable[P, R]) -> Callable[P, R]:
    """示例装饰器：统计函数耗时。"""
    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            cost_ms = (time.perf_counter() - start) * 1000
            print(f"[timing] {func.__name__} took {cost_ms:.2f}ms")
    return wrapper
```

- **迭代器与生成器（Generator）**：
  - 迭代器实现 `__iter__` 和 `__next__`。
  - 包含 `yield` 的函数调用后返回生成器对象，采用**惰性求值（Lazy Evaluation）**，每次 `next()` 执行到 `yield` 暂停并保存栈帧状态。
  - **为什么在 AI/后端工程里重要？** 流式读取超大日志文件、分批处理数据库游标、LLM Streaming 流式输出（SSE）都依赖生成器 / 异步生成器（`async def` + `yield`），内存占用为 `O(1)`。

### 4. 面向对象（OOP）高频考点

- **类属性 vs 实例属性**：类属性被所有实例共享；修改不可变类属性在实例上赋值会创建同名实例属性，而原地修改可变类属性会影响所有实例。
- **`@classmethod` vs `@staticmethod` vs 实例方法**：
  - 实例方法第一参数 `self`，操作实例状态；
  - `@classmethod` 第一参数 `cls`，常用于替代构造器（如 `User.from_dict(data)`）；
  - `@staticmethod` 无隐式首参，逻辑上归属该类的工具函数。
- **MRO（方法解析顺序）**：Python 3 使用 C3 线性化算法，可通过 `ClassName.mro()` 查看，`super()` 按 MRO 顺序调用下一个类的方法，而不是死板调用直接父类。
- **常用魔术方法**：`__init__`、`__repr__` / `__str__`、`__eq__` / `__hash__`、`__enter__` / `__exit__`（上下文管理器 `with`）。

### 5. 异步编程（asyncio）与 GIL

面试中 AI Agent / FastAPI 实习岗几乎必问异步编程：

- **GIL（全局解释器锁）**：在标准 CPython 中，同一时刻只有一个线程能执行 Python 字节码。因此：
  - **CPU 密集型**（科学计算、图像编码）：用 `multiprocessing` 多进程或 C/Rust 扩展（NumPy）。
  - **I/O 密集型**（调用 LLM API、数据库查询、HTTP 请求）：用 `asyncio` 协程或 `threading` 多线程（I/O 等待时会释放 GIL）。
- **协程核心机制**：`async def` 定义协程函数，`await` 挂起当前协程并把控制权交还给**事件循环（Event Loop）**，让事件循环去调度其他就绪协程。
- **并发执行多个异步任务**：用 `asyncio.gather()` 或 `asyncio.TaskGroup`（Python 3.11+），配合 `asyncio.Semaphore` 控制并发上限防止触发 LLM API 限流（429）。

```python
import asyncio


async def fetch_mock(task_id: int, delay: float) -> str:
    await asyncio.sleep(delay)  # 非阻塞等待；绝不能写成 time.sleep(delay)
    return f"task-{task_id}-done"


async def demo_gather() -> None:
    # 并发执行，总耗时约等于最慢任务，而不是累加
    results = await asyncio.gather(
        fetch_mock(1, 0.2),
        fetch_mock(2, 0.3),
        fetch_mock(3, 0.1),
    )
    print(results)
```

---

## 动手练习说明

打开同目录下的 [`coding_drills.py`](./coding_drills.py)，在 **45 分钟内独立完成 5 道高频 Python 面试编程题**（不要直接复制答案，先自己写再跑测试）：

1. **题 1：`two_sum_indices(nums, target)`** — 哈希表双数之和（`O(n)` 时间复杂度，禁止嵌套双循环）。
2. **题 2：`group_anagrams(words)`** — 字母异位词分组（考察 `dict` / `defaultdict` 与不可变 key 设计）。
3. **题 3：`retry_on_exception(max_retries, exceptions)`** — 带参数的重试装饰器（考察闭包、`functools.wraps`、异常处理，也是 Agent 调 LLM API 的真实工程题）。
4. **题 4：`chunked_stream(iterable, chunk_size)`** — 惰性分批生成器（考察 `yield`、边界校验、支持任意迭代器而不转全量 `list`）。
5. **题 5：`bounded_async_gather(coro_factories, max_concurrency)`** — 带并发上限控制的异步执行器（考察 `asyncio.Semaphore` 与 `asyncio.gather`，保持结果顺序一致）。

运行自测命令：
```powershell
python "d:\python study\week13-resume-interview-jobs\day64-python-sql-backend-interview\coding_drills.py"
```

---

## 常见坑与排错指南

1. **可变默认参数陷阱（经典必考坑）**
   - ❌ `def add_item(item, bucket=[]): bucket.append(item); return bucket`
   - 原因：默认参数表达式在函数**定义时**只求值一次，后续调用会共享同一个列表。
   - ✅ 正确写法：`def add_item(item, bucket=None): bucket = [] if bucket is None else bucket`。
2. **在 `async def` 协程里误用阻塞函数**
   - ❌ 在 FastAPI 异步路由里调用 `requests.get()` 或 `time.sleep()`。
   - 后果：整个事件循环被卡死，所有并发请求排队阻塞。
   - ✅ 改用 `httpx.AsyncClient` / `asyncio.sleep()`，或把无法改异步的阻塞函数放到 `asyncio.to_thread()` 中运行。
3. **装饰器忘记 `@functools.wraps(func)` 或吞掉返回值**
   - 忘记 `return func(*args, **kwargs)` 会导致被装饰函数始终返回 `None`；忘记 `wraps` 会破坏函数名、文档以及 FastAPI/pytest 的签名反射。
4. **遍历列表时原地删除元素**
   - ❌ `for x in nums: if x < 0: nums.remove(x)` 会导致下标错位跳过元素。
   - ✅ 使用列表推导式 `[x for x in nums if x >= 0]` 生成新列表，或倒序遍历。
5. **闭包延迟绑定（Late Binding）陷阱**
   - `[lambda: i for i in range(3)]` 调用全部返回 `2`，因为 `i` 在调用时才查找外层变量。
   - ✅ 使用默认参数捕获当前值：`[lambda i=i: i for i in range(3)]`。

---

## 自测问答（不看资料能讲出来才算过）

1. Python 的 `list`、`tuple`、`dict`、`set` 底层分别是什么？为什么 `dict` 查找平均是 `O(1)`？
2. 解释什么是可变对象和不可变对象；为什么函数的默认参数不应该设为 `[]` 或 `{}`？
3. 生成器和普通返回列表的函数有什么本质区别？在 LLM 流式响应中为什么推荐生成器？
4. 既然 Python 有 GIL，为什么用 `asyncio` 并发调用多个 LLM API 依然能大幅提速？
5. 如果你在 `async def` 中调用了一个同步的 `requests.get()`，会发生什么？如何解决？

---

## 延伸阅读

- Python 数据模型（Data Model）：<https://docs.python.org/zh-cn/3/reference/datamodel.html>
- Python `asyncio` 官方指南：<https://docs.python.org/zh-cn/3/library/asyncio.html>
- Python 官方时间复杂度表（TimeComplexity Wiki）：<https://wiki.python.org/moin/TimeComplexity>

---

## 模块 2：Day 93｜2 月 23 日：SQL 与后端面试复习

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
