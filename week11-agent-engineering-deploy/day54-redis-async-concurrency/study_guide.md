# Day 54｜2 月 8 日：Redis 缓存与异步并发控制实战

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 78｜2 月 8 日：Redis 基础

> **所属周**：第 12 周 · Agent 工程化与部署
> **日期**：2027 年 2 月 8 日（周一）
> **当天应掌握**：
> - 能连接 Redis（本地 Docker 容器或本地服务）。
> - 理解 Redis 核心概念、常见数据结构与 TTL 过期机制。
> - 能使用 Python `redis` 客户端完成读写、JSON 序列化与基础缓存封装。

---

## 今日时间表

| 时间段 | 学习内容 | 产出目标 |
|---|---|---|
| 09:00–10:00 | Redis 基本概念、Key-Value 模型、常用数据结构（String/Hash/List/Set/ZSet） | 理解为什么用 Redis、和 PostgreSQL 的分工 |
| 10:15–12:15 | 安装/启动 Redis（推荐 Docker）、使用 `redis-py` 连接、读写、设置 TTL、序列化 | 跑通客户端连接与基本 CRUD + TTL 实验 |
| 14:00–14:45 | 完成 `redis_cache.py` 缓存封装练习（Cache-Aside 模式 + Key 命名规范） | 所有 TODO 通过运行测试 |
| 14:45–15:15 | 总结 Redis 在 Agent 系统中的典型使用场景并记录笔记 | 完成 `notes.md` 与 Git Commit |

---

## 一、核心知识精讲

### 1. 什么是 Redis？它和 PostgreSQL 有什么区别？

**Redis（Remote Dictionary Server）** 是一个基于**内存**的高性能键值（Key-Value）存储系统。

在你的 Research Agent 架构中，PostgreSQL 和 Redis 不是替代关系，而是黄金搭档：

| 维度 | PostgreSQL | Redis |
|---|---|---|
| 存储介质 | 磁盘为主（配合缓冲池） | 内存为主（可选 RDB/AOF 持久化） |
| 读写延迟 | 毫秒级（ms） | 亚毫秒级（< 1ms） |
| 数据模型 | 关系表、强 Schema、复杂 JOIN/事务 | Key-Value 及多种内存数据结构 |
| 过期淘汰 | 需定时清理任务 | 原生支持每个 Key 独立的 **TTL** 自动过期 |
| Agent 项目分工 | 持久保存研究任务、报告、用户记录、向量索引 | 缓存搜索结果/Embedding、短期会话状态、限流计数器、任务状态热点缓存 |

> **关键认知**：不要把"不能丢的核心业务数据"只放在 Redis 里；把 Redis 当作**加速层**和**临时状态层**，即使 Redis 重启或清空，系统依然能从 PostgreSQL 或源接口恢复。

### 2. Redis 五大基础数据结构及 Agent 场景

1. **String（字符串）**：最常用。可存普通文本、JSON 序列化字符串、整数计数器（`INCR` / `DECR`）。
   - *场景*：缓存某条检索查询的 JSON 结果、记录某用户分钟级请求计数（限流）。
2. **Hash（哈希表）**：`key -> {field: value}`，类似 Python `dict`。
   - *场景*：存储任务实时进度（`task:123` -> `{status: "searching", step: "2/5", tokens: "1840"}`），可单独更新某个字段而不用覆盖整个对象。
3. **List（双向链表）**：支持左右推入/弹出（`LPUSH`/`RPUSH`/`LPOP`/`RPOP`）和按区间读取（`LRANGE`）。
   - *场景*：保存最近 N 条对话消息（配合 `LTRIM` 保留最近 20 条）、轻量级异步任务队列。
4. **Set（无序集合）**：元素自动去重，支持交集/并集/差集。
   - *场景*：记录某次调研中已经抓取过的 URL 集合（去重，避免 Agent 重复爬同一网页）。
5. **Sorted Set / ZSet（有序集合）**：每个成员带有一个 `score`（浮点数），按分数自动排序。
   - *场景*：滑动窗口限流（以时间戳作为 score）、热门搜索词排行榜、按优先级排序的待抓队列。

### 3. 快速启动本地 Redis（推荐 Docker）

```bash
# 启动一个本地开发用 Redis 7 容器（映射 6379 端口）
docker run -d --name study-redis -p 6379:6379 redis:7-alpine

# 进入容器内的 redis-cli 测试
docker exec -it study-redis redis-cli ping
# 返回 PONG 即表示正常
```

### 4. Redis Python Client（`redis-py`）基础用法

先安装依赖：

```bash
pip install redis
```

下面是一个概念演示片段（注意连接池、`decode_responses=True`、TTL 和 JSON 序列化）：

```python
import json
import redis

# 1. 创建客户端（默认底层自带连接池 ConnectionPool）
# decode_responses=True 会自动将 Redis 返回的 bytes 解码为 str
client = redis.Redis(
    host="127.0.0.1",
    port=6379,
    db=0,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)

# 2. 健康检查
assert client.ping() is True

# 3. 写入字符串并设置过期时间（TTL = 60 秒）
# 推荐使用 set(..., ex=60) 原子完成写入+过期，而不是先 set 再 expire
client.set("agent:demo:greeting", "hello redis", ex=60)
print("读取值:", client.get("agent:demo:greeting"))
print("剩余 TTL(秒):", client.ttl("agent:demo:greeting"))

# 4. 存取复杂 Python 对象（dict/list）需要先 JSON 序列化
payload = {"query": "EEG decoding", "hits": 5, "cached": True}
client.set("agent:demo:search:1", json.dumps(payload, ensure_ascii=False), ex=120)

raw = client.get("agent:demo:search:1")
if raw is not None:
    restored = json.loads(raw)
    print("反序列化结果:", restored)

# 5. Hash 与自增计数器演示
client.hset("agent:task:42", mapping={"status": "running", "step": "search"})
print("Hash 状态:", client.hgetall("agent:task:42"))

count = client.incr("agent:rate:user_1")
if count == 1:
    client.expire("agent:rate:user_1", 60)
print("当前窗口请求数:", count)
```

> **提示**：如果你在 FastAPI 异步路由中使用 Redis，`redis-py` 自带官方异步模块 `import redis.asyncio as aioredis`，API 几乎一致（只需加 `await`）。今天先用同步客户端彻底掌握核心语义，明天结合 `asyncio` 再过渡到异步会非常轻松。

### 5. Key 命名规范与缓存模式（Cache-Aside）

**Key 命名约定**（用冒号 `:` 分层，便于管理与排查）：

```text
<项目名>:<模块>:<业务含义>:<唯一标识>
例如：
research_agent:search_cache:a1b2c3d4
research_agent:session:usr_001:history
research_agent:ratelimit:tool_web_search:usr_001
```

对于长文本查询（例如整段中文问题），不要直接拼进 Key，应该做 **规范化 + SHA-256 哈希**（如 `hashlib.sha256(normalized_query.encode()).hexdigest()[:16]`），既避免空格/特殊字符问题，又控制 Key 长度。

**Cache-Aside（旁路缓存）标准读取流程**：

1. 根据输入构造缓存 Key。
2. 先查 Redis：`get(key)`。
3. **命中（Cache Hit）**：反序列化并直接返回，省去昂贵的外部 API/LLM/数据库调用。
4. **未命中（Cache Miss）**：执行原始函数（如调用搜索引擎或 RAG 检索），拿到结果后写回 Redis 并附带 **TTL**，再返回结果。

### 6. 缓存三大经典问题（面试高频，先建立概念）

- **缓存穿透**：大量请求查询根本不存在的数据，每次都绕过缓存打到数据库/外部 API。
  - *基础对策*：对合法但查无结果的查询也缓存一个短 TTL 的空值（如 `{"results": []}`，TTL=60s），并在入口做参数校验。
- **缓存击穿**：某个超级热点 Key 突然过期，瞬间大量并发请求同时回源。
  - *基础对策*：热点数据适当延长 TTL，或在回源处加互斥锁/请求合并。
- **缓存雪崩**：大量 Key 在同一秒集中过期，导致后端瞬间被打爆。
  - *基础对策*：给 TTL 加上随机抖动（Jitter），例如 `ttl + random.randint(0, 30)`。

---

## 二、动手练习说明

打开本目录下的脚手架文件：[redis_cache.py](./redis_cache.py)。

### 任务要求

你需要补全 `RedisCacheClient` 类和辅助函数中的所有 `# TODO`，实现一个可直接复用于 Research Agent 的轻量级缓存封装器：

1. **`build_cache_key(prefix, raw_key)`**：
   - 将 `raw_key` 去首尾空白并转小写后，计算 SHA-256 摘要前 16 位，返回 `f"{prefix}:{digest}"`。
2. **`RedisCacheClient.health_check()`**：
   - 调用 `ping()` 检查连接；如果捕获到 `redis.RedisError`，不要崩溃，而是返回 `False`。
3. **`RedisCacheClient.set_json(key, value, ttl_seconds, jitter_seconds=0)`**：
   - 将 Python 对象序列化为 JSON 字符串并写入 Redis，带过期时间 `ttl_seconds`。
   - 如果 `jitter_seconds > 0`，在基础 TTL 上增加 `random.randint(0, jitter_seconds)`，防止缓存雪崩。
   - 若 `ttl_seconds <= 0`，抛出 `ValueError`。
4. **`RedisCacheClient.get_json(key)`**：
   - 读取并反序列化 JSON；Key 不存在时返回 `None`；遇到 JSON 解析异常或 Redis 异常时做安全降级（打印/记录告警并返回 `None`）。
5. **`RedisCacheClient.delete(key)` 与 `get_ttl(key)`**：
   - 删除指定 Key 并返回是否删除成功（`bool`）；返回 Key 的剩余 TTL（秒）。
6. **`RedisCacheClient.get_or_set(key, loader, ttl_seconds)`**：
   - 实现标准 **Cache-Aside** 逻辑：先查缓存；命中则直接返回且不调用 `loader`；未命中则调用 `loader()` 获取结果、写入缓存并返回。
   - 统计 `hits` 和 `misses` 计数，便于观测缓存命中率！

### 边界条件与运行验证

- 确保本地 Redis 已运行（或通过环境变量 `REDIS_URL` 指定连接地址，例如 `redis://127.0.0.1:6379/0`）。
- 运行脚本：
  ```bash
  python redis_cache.py
  ```
- 验收效果：
  - 第一次调用 `get_or_set` 触发 `loader`（模拟 0.5s 搜索耗时），`misses == 1`。
  - 第二次相同查询直接命中缓存（耗时 < 10ms），`hits == 1`。
  - 等待 TTL 过期后再次查询，重新触发 `loader`。
  - 当传入一个不可达端口（如 `6399`）时，`health_check()` 返回 `False`，`get_json()` 优雅降级返回 `None` 而不抛出未捕获异常。

---

## 三、常见坑与排错指南

1. **`redis.exceptions.ConnectionError: Error 10061 / Connection refused`**
   - *原因*：本地没有启动 Redis 服务，或者端口不是 6379。
   - *排查*：执行 `docker ps` 确认容器是否在运行；确认 `-p 6379:6379` 已映射。
2. **读出来是 `b'{"a": 1}'`（bytes）而不是 `str`**
   - *原因*：初始化 `redis.Redis(...)` 时忘了传 `decode_responses=True`。
   - *解决*：在客户端初始化时统一开启 `decode_responses=True`，或在调用 `json.loads()` 前显式 `.decode("utf-8")`。
3. **写缓存忘了设 TTL，导致内存持续上涨**
   - *原因*：只写了 `client.set(k, v)` 没传 `ex=`。
   - *原则*：**所有缓存类 Key 必须有明确 TTL**，绝不让临时缓存无限常驻内存。
4. **`TypeError: Object of type datetime / BaseModel is not JSON serializable`**
   - *原因*：`json.dumps()` 默认不支持 `datetime` 或 Pydantic 模型。
   - *解决*：Pydantic v2 先调用 `.model_dump(mode="json")`；普通对象在 `json.dumps(..., default=str)` 中处理。
5. **在 Redis 宕机时导致整个 Agent 接口 500 崩溃**
   - *原因*：业务代码直接调用 `redis_client.get()` 且没有捕获 `redis.RedisError`。
   - *原则*：**缓存层故障应当降级（Fail Open）**，捕获 `RedisError` 记录日志并回源执行，不能因为缓存挂了让主业务不可用。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 在 Research Agent 项目中，哪些数据适合存 PostgreSQL，哪些适合存 Redis？请各举至少 2 个例子。
2. 为什么推荐用 `set(key, val, ex=60)` 而不是先 `set(key, val)` 再单独调用 `expire(key, 60)`？
3. 什么是 Cache-Aside（旁路缓存）模式？如果业务数据更新了，缓存里的旧数据怎么处理？
4. 缓存穿透、缓存击穿、缓存雪崩分别指什么？为什么给 TTL 加随机抖动可以缓解缓存雪崩？
5. 如果生产环境 Redis 突然短暂断连，你的缓存工具类应该怎么表现？

---

## 五、延伸阅读

- Redis 官方数据类型指南：https://redis.io/docs/latest/develop/data-types/
- `redis-py` 官方文档（连接池、超时与异步客户端）：https://redis.readthedocs.io/en/stable/connections.html
- Redis 缓存最佳实践（Key 过期与淘汰策略 `maxmemory-policy`）：https://redis.io/docs/latest/develop/reference/eviction/

---

## 模块 2：Day 79｜2 月 9 日：异步与并发

> **所属周**：第 12 周 · Agent 工程化与部署
> **日期**：2027 年 2 月 9 日（周二）
> **当天应掌握**：
> - 理解 Async I/O、并发（Concurrency）与并行（Parallelism）的区别。
> - 熟练使用 `asyncio.gather()` 与 `asyncio.Semaphore` 实现带并发限制的异步网络/搜索任务。
> - 通过基准实验量化串行与并发执行的耗时差异，理解并发上限的工程意义。

---

## 今日时间表

| 时间段 | 学习内容 | 产出目标 |
|---|---|---|
| 09:00–10:00 | Async I/O 原理、并发 vs 并行、Python GIL 与 `asyncio` 事件循环回顾 | 搞清 I/O 密集型与 CPU 密集型的技术选型 |
| 10:15–12:15 | `asyncio.gather()`、`return_exceptions`、`httpx.AsyncClient`、`asyncio.Semaphore` | 掌握异步并发请求与限流控制写法 |
| 14:00–14:45 | 完成 `async_search_lab.py`：实现串行、无限制并发、Semaphore 限并发搜索实验 | 跑通多搜索任务并发执行与异常隔离 |
| 14:45–15:15 | 比较串行 vs 并发 vs 限并发耗时，分析原因并记录笔记 | 完成 `notes.md` 与 Git Commit |

---

## 一、核心知识精讲

### 1. 为什么 AI Agent 极度需要 Async I/O？

一次 Research Agent 调研任务通常包含大量**等待外部网络响应**的时刻：
- 同时向搜索引擎发起 5 个子问题查询（每次 0.8s）；
- 同时抓取 6 篇候选网页正文（每次 1.0s）；
- 并行调用 Embedding 接口和 LLM 摘要接口（每次 1.5s–4s）。

如果串行执行，5 次搜索需要 `5 × 0.8s = 4.0s`；而使用 `asyncio` 并发执行，总耗时约等于**最慢那一次**（约 `0.8s`），整体延迟直接下降 70%–80%！

### 2. 并发（Concurrency）vs 并行（Parallelism）

| 概念 | 本质 | Python 常见实现 | 适用场景 |
|---|---|---|---|
| **并发（Concurrency）** | 单核/单线程通过切换任务"交替推进"，在等待 I/O 时不干等 | `asyncio`（协程）、`threading` | **I/O 密集型**：HTTP 请求、LLM API、数据库/Redis 查询 |
| **并行（Parallelism）** | 多核 CPU 真正"同一纳秒同时计算" | `multiprocessing`、`ProcessPoolExecutor` | **CPU 密集型**：大文档 PDF 解析、本地向量计算、加密压缩 |

> **关键认知**：Python（CPython）有 GIL（全局解释器锁），多线程无法在 CPU 密集型任务上跑满多核；但 `asyncio` 是**单线程协作式多任务**，所有协程都在同一个事件循环（Event Loop）上通过 `await` 主动让出控制权，**没有线程切换开销，非常适合高并发 I/O**。

### 3. `asyncio` 核心原语速览

```python
import asyncio
import time


async def fetch_item(item_id: int, delay: float) -> str:
    # 关键：必须用异步 sleep/IO，绝不能用阻塞的 time.sleep()！
    await asyncio.sleep(delay)
    return f"item-{item_id}"


async def demo_gather() -> None:
    start = time.perf_counter()

    # 1. asyncio.gather 并发调度多个协程，并按传入顺序返回结果列表
    results = await asyncio.gather(
        fetch_item(1, 0.5),
        fetch_item(2, 0.3),
        fetch_item(3, 0.6),
    )
    elapsed = time.perf_counter() - start
    print(f"结果: {results}，总耗时: {elapsed:.2f}s（约等于最慢任务 0.6s）")


asyncio.run(demo_gather())
```

### 4. `return_exceptions=True`：别让一个失败拖垮整批任务

默认情况下，`asyncio.gather(t1, t2, t3)` 中只要有一个任务抛异常，整个 `gather` 就会立刻抛出异常，你拿不到另外两个已经成功的结果。

在 Agent 多源搜索中，某个网页超时很正常，我们希望**成功的结果保留，失败的记录日志**：

```python
results = await asyncio.gather(
    *[search_one(q) for q in queries],
    return_exceptions=True,  # 异常作为对象返回，而不是中断 gather
)

successes = []
errors = []
for q, res in zip(queries, results):
    if isinstance(res, Exception):
        errors.append((q, str(res)))
    else:
        successes.append(res)
```

### 5. `asyncio.Semaphore`：为什么要限制并发数？

"能并发"不代表"应该同时发 500 个请求"！无限制并发会立刻引发灾难：
1. 触发上游搜索引擎 / LLM API 的 **429 Too Many Requests** 限流甚至封禁。
2. 耗尽本机文件描述符（Socket 端口）或连接池。
3. 下游数据库/服务被打满雪崩。

使用 **`asyncio.Semaphore(max_concurrency)`** 就像给游乐场设了固定数量的门票——最多只有 N 个协程能同时进入临界区，其余协程在 `async with sem:` 处异步排队等待：

```python
import asyncio


async def bounded_fetch(sem: asyncio.Semaphore, url: str) -> str:
    async with sem:  # 获取许可；退出 with 块自动释放
        await asyncio.sleep(0.5)
        return f"fetched:{url}"


async def main() -> None:
    sem = asyncio.Semaphore(3)  # 最多同时 3 个请求在飞
    urls = [f"https://example.com/{i}" for i in range(10)]
    results = await asyncio.gather(*(bounded_fetch(sem, u) for u in urls))
    print(f"完成 {len(results)} 个请求")
```

### 6. 并发 HTTP 请求：`httpx.AsyncClient` 复用连接池

在真实网络请求中，**千万不要**在循环里每次都 `async with httpx.AsyncClient()` 创建新客户端，这样无法复用 TCP/TLS 连接池。正确做法是在外层创建一个共享的 `AsyncClient`：

```python
import asyncio
import httpx


async def fetch_status(client: httpx.AsyncClient, sem: asyncio.Semaphore, url: str) -> tuple[str, int]:
    async with sem:
        resp = await client.get(url, timeout=5.0)
        return url, resp.status_code


async def batch_check(urls: list[str]) -> None:
    sem = asyncio.Semaphore(3)
    async with httpx.AsyncClient(follow_redirects=True) as client:
        results = await asyncio.gather(
            *(fetch_status(client, sem, u) for u in urls),
            return_exceptions=True,
        )
        print(results)
```

---

## 二、动手练习说明

打开本目录下的脚手架文件：[async_search_lab.py](./async_search_lab.py)。

### 任务要求

本实验模拟 Research Agent 同时执行 10 个子问题搜索（每个搜索耗时 0.3s–0.7s，且包含部分模拟故障查询），你需要补全 4 个核心异步函数：

1. **`run_serial_searches(queries)`**：
   - 使用普通 `for` 循环逐个 `await simulated_search(q)` 执行，遇到异常时捕获并记录失败结果（不要中断整个循环）。
   - 返回 `(results, elapsed_seconds)`。
2. **`run_concurrent_searches(queries)`**：
   - 使用 `asyncio.gather(..., return_exceptions=True)` 并发执行全部查询。
   - 将正常结果与异常结果统一转换为 `SearchOutcome` 列表（保持与输入 `queries` 一致的顺序）。
   - 返回 `(results, elapsed_seconds)`。
3. **`run_bounded_searches(queries, max_concurrency)`**：
   - 使用 `asyncio.Semaphore(max_concurrency)` 限制同一时刻正在执行的搜索数不超过 `max_concurrency`。
   - 同时用提供的 `ConcurrencyTracker` 验证运行期间观测到的真实最大并发数 `tracker.max_seen <= max_concurrency`！
   - 同样处理异常，返回 `(results, elapsed_seconds, max_seen)`。
4. **`print_benchmark_report(...)`**：
   - 格式化打印串行、无限制并发、限并发（例如 `max_concurrency=3`）的总耗时、加速比（`serial_time / concurrent_time`）、成功数/失败数和实测最大并发数。

### 扩展挑战（可选）

如果你已安装 `httpx`（`pip install httpx`），可以取消脚本底部可选实验的注释，尝试用共享 `httpx.AsyncClient` + `Semaphore(3)` 并发抓取 5 个真实公开网页（如 `https://httpbin.org/delay/1`）并对比耗时。

### 运行验证

```bash
python async_search_lab.py
```

验收指标：
- 串行总耗时约 4–5 秒；
- 无限制并发总耗时约 0.7 秒（加速比 5x 以上）；
- `max_concurrency=3` 时总耗时约 1.6–2.0 秒，且断言 `max_seen <= 3` 必须通过；
- 模拟失败的查询（如包含 `"timeout_case"`）被优雅隔离，其余正常查询结果全部完整返回。

---

## 三、常见坑与排错指南

1. **在 `async def` 里误用阻塞调用（`time.sleep`、`requests.get`、`psycopg2` 同步查询）**
   - *后果*：整个事件循环被卡死，看似写了 `asyncio.gather()`，实际退化成串行执行！
   - *排查*：如果并发耗时和串行差不多，第一时间检查内部有没有同步阻塞库。必要时对无法替换的同步函数用 `await asyncio.to_thread(sync_func, *args)` 放到线程池执行。
2. **忘记 `await`，只得到了 `<coroutine object ...>` 警告**
   - *报错*：`RuntimeWarning: coroutine '...' was never awaited`。
   - *解决*：所有 `async def` 函数调用后必须 `await`，或者传给 `asyncio.gather()` / `asyncio.create_task()`。
3. **把 `asyncio.Semaphore` 创建在函数内部（每个任务各一个 Semaphore）**
   - *后果*：每个任务都有独立的锁，并发限制彻底失效（`max_seen` 会直接冲到任务总数）。
   - *解决*：所有并发任务必须**共享同一个 `Semaphore` 实例**。
4. **在 FastAPI 中写了 `async def endpoint()` 却调用同步 LLM SDK**
   - *现象*：一个慢请求把整个 FastAPI 进程的其他并发请求全部卡住。
   - *解决*：在 FastAPI 异步路由中优先使用异步客户端（`AsyncOpenAI`、`httpx.AsyncClient`、`redis.asyncio`）；如果必须用同步 SDK，则把路由定义为普通 `def endpoint()`（FastAPI 会自动放入线程池）或使用 `asyncio.to_thread`。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 并发（Concurrency）和并行（Parallelism）有什么区别？为什么 LLM/搜索工具调用用 `asyncio` 就足够快，而不需要开多进程？
2. 如果在 `async def` 函数里不小心调用了 `requests.get()` 或 `time.sleep(2)`，会发生什么？如何解决？
3. `asyncio.gather()` 的 `return_exceptions=True` 有什么作用？如果不加会有什么风险？
4. 为什么生产环境中不能无限制地使用 `asyncio.gather()` 发起并发请求？`asyncio.Semaphore` 是怎么解决这个问题的？
5. 在 10 个各耗时 0.5 秒的任务中，串行、`Semaphore(3)`、无限制并发的理论总耗时大约分别是多少？

---

## 五、延伸阅读

- Python 官方 `asyncio` 协程与任务文档：https://docs.python.org/3/library/asyncio-task.html
- `asyncio.Semaphore` 同步原语文档：https://docs.python.org/3/library/asyncio-sync.html#asyncio.Semaphore
- FastAPI 并发与 `async def` 指南：https://fastapi.tiangolo.com/async/
- HTTPX 异步客户端官方文档：https://www.python-httpx.org/async/
