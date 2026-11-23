# Day 79｜2 月 9 日：异步与并发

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
