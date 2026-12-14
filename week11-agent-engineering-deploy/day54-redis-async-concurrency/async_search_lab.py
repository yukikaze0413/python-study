r"""Day 54（第 11 周）动手练习：异步 I/O、`asyncio.gather` 与 `asyncio.Semaphore` 并发限制实验。

学习目标 / 业务背景：
    当 Research Agent 将复杂研究问题拆解为 10 个检索子查询时，如果逐条串行调用外部搜索 API，
    总耗时等于所有子查询耗时之和；如果无限制一次性全量并发，又极易打爆上游速率限制（HTTP 429）
    或触发连接池耗尽。本实验通过对比“串行 vs 无限制并发 vs Semaphore 限并发”三种策略的真实耗时、
    加速比与峰值并发数，并演练 `return_exceptions=True` 异常隔离，让你掌握生产级异步并发调度的核心手法。

前置依赖与运行方式：
    - 依赖：仅使用 Python 标准库 `asyncio`（Python 3.10+，无需额外 pip 安装）。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week11-agent-engineering-deploy\day54-redis-async-concurrency"
      python async_search_lab.py
      ```

任务清单（按推荐实现顺序）：
    1. `run_serial_searches(tasks)`：逐个 `await` 串行执行搜索，单条失败不中断后续任务。
    2. `run_concurrent_searches(tasks)`：使用 `asyncio.gather(..., return_exceptions=True)` 全量并发并统计峰值并发。
    3. `run_bounded_searches(tasks, max_concurrency=3)`：使用共享 `asyncio.Semaphore` 严格将峰值并发压在上限内。
    4. `print_benchmark_row(label, outcomes, elapsed, baseline_elapsed, max_seen)`：打印整齐的基准对比行（含加速比）。

核心工具与函数参数速查（API Reference）：
    1. `asyncio.run(coro: Coroutine[Any, Any, T], *, debug: bool | None = None) -> T`
       - 作用：创建事件循环、运行顶层协程直至完成并关闭循环；仅应在脚本入口调用一次，不可在已运行的事件循环内重复调用。
    2. `asyncio.sleep(delay: float, result: T = None) -> Coroutine[Any, Any, T]`
       - 参数：`delay` 挂起秒数；**非阻塞让出控制权**给事件循环调度其他协程（切勿在 `async def` 中误用 `time.sleep()`，那会冻结整个事件循环！）。
    3. `asyncio.gather(*aws: Awaitable[Any], return_exceptions: bool = False) -> Future[list[Any]]`
       - 参数：
         - `*aws`: 多个可等待对象（可用解包 `*(coro for ...)` 传入）；
         - `return_exceptions=False`（默认）：只要有一个协程抛异常，整个 `gather` 立刻抛异常，导致其他正常结果丢失；
         - `return_exceptions=True`：异常会作为普通对象留在对应位置返回（保持与输入 `tasks` 一一对应顺序），配合 `isinstance(res, BaseException)` 实现单点故障隔离！
       - 返回：与传入协程顺序严格一致的结果列表 `list`。
    4. `asyncio.Semaphore(value: int = 1)`
       - 参数：`value` 允许同时进入临界区的最大协程数（必须 `>= 0`，本实验要求 `> 0`）。
       - 用法：`async with sem:` 自动在进入前 `await sem.acquire()`，退出或抛异常时 `sem.release()`，保证配额绝不泄漏。
       - **常见大坑**：`Semaphore` 必须在外部创建一次并被所有 worker 共享！若在每个 worker 内部各自 `Semaphore(3)`，限流会完全失效！
    5. `time.perf_counter() -> float`
       - 作用：测量单次任务毫秒耗时与整组批处理墙钟总耗时（秒）。
    6. `zip(*iterables, strict: bool = False) -> Iterator[tuple[...]]`
       - 用法：`zip(tasks, raw_results, strict=True)` 将原始 `(query, delay)` 与 `gather` 返回值按位配对，
         当某位置返回异常对象时，能够拿到对应的 `query` 构造失败 `SearchOutcome`。
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass


@dataclass
class SearchOutcome:
    """单次搜索任务的标准化返回结构（兼容成功与失败）。"""

    query: str
    ok: bool
    latency_ms: float
    snippets: list[str]
    error: str | None = None


class ConcurrencyTracker:
    """用于在实验中统计真实峰值并发数，验证 Semaphore 是否生效。"""

    def __init__(self) -> None:
        self.current = 0
        self.max_seen = 0

    def enter(self) -> None:
        self.current += 1
        if self.current > self.max_seen:
            self.max_seen = self.current

    def exit(self) -> None:
        self.current -= 1


async def simulated_search(
    query: str,
    delay: float,
    tracker: ConcurrencyTracker | None = None,
) -> SearchOutcome:
    """模拟一个异步网络搜索工具调用。

    约定：
    - 若 query 中包含 "fail"，则在延迟后抛出 RuntimeError 模拟上游故障。
    - 否则返回带有 2 条模拟摘要的 SearchOutcome。
    """
    start = time.perf_counter()
    if tracker is not None:
        tracker.enter()
    try:
        await asyncio.sleep(delay)
        if "fail" in query.lower():
            raise RuntimeError(f"上游搜索接口异常: {query}")
        elapsed_ms = (time.perf_counter() - start) * 1000
        return SearchOutcome(
            query=query,
            ok=True,
            latency_ms=elapsed_ms,
            snippets=[
                f"[{query}] 论文综述片段 A",
                f"[{query}] 最新基准对比片段 B",
            ],
        )
    finally:
        if tracker is not None:
            tracker.exit()


async def run_serial_searches(
    tasks: list[tuple[str, float]],
) -> tuple[list[SearchOutcome], float]:
    """串行执行所有搜索任务，捕获单条失败而不中断后续任务。

    Args:
        tasks (list[tuple[str, float]]): 搜索子任务列表，每项为 `(query, delay_seconds)`，
            例如 `[("ZuCo benchmark", 0.6), ("fail_source", 0.3)]`。

    Returns:
        tuple[list[SearchOutcome], float]: 二元组 `(outcomes, total_elapsed_sec)`，
            其中 `outcomes` 顺序与 `tasks` 一致，失败任务封装为 `SearchOutcome(ok=False, snippets=[], error=...)`。

    Raises:
        无（单条搜索抛出的 `Exception` 应在循环内捕获并转为失败 `SearchOutcome`）。

    实现步骤与边界条件:
        1. 记录总起始时间 `t0 = time.perf_counter()`。
        2. 遍历 `for query, delay in tasks:`，单条开始前记录 `item_start = time.perf_counter()`：
           - 在 `try:` 中 `outcome = await simulated_search(query, delay)`；
           - 在 `except Exception as exc:` 中构造 `SearchOutcome(query=query, ok=False, latency_ms=(time.perf_counter() - item_start) * 1000, snippets=[], error=str(exc))`。
        3. 计算 `total_elapsed = time.perf_counter() - t0`，返回 `(outcomes, total_elapsed)`。
        4. 边界：`tasks` 为空列表时应安全返回 `([], elapsed)`。
    """
    # TODO: 记录起始时间 time.perf_counter()
    # TODO: 逐个 await simulated_search(query, delay)
    # TODO: 如果抛出 Exception，则构造 SearchOutcome(query=query, ok=False, ..., error=str(exc))
    # TODO: 返回 (outcomes, total_elapsed)
    raise NotImplementedError("请在 Day 54 练习中完成 run_serial_searches 的实现")


async def run_concurrent_searches(
    tasks: list[tuple[str, float]],
) -> tuple[list[SearchOutcome], float, int]:
    """使用 `asyncio.gather()` 无限制并发执行所有搜索任务，并隔离单点异常。

    Args:
        tasks (list[tuple[str, float]]): 搜索子任务列表 `[(query, delay_seconds), ...]`。

    Returns:
        tuple[list[SearchOutcome], float, int]: 三元组 `(outcomes, total_elapsed_sec, max_seen_concurrency)`，
            其中 `outcomes` 与输入 `tasks` 等长且顺序一一对应，`max_seen_concurrency` 来自 `ConcurrencyTracker.max_seen`。

    Raises:
        无（通过 `return_exceptions=True` 隔离全部上游异常）。

    实现步骤与边界条件:
        1. 创建 `tracker = ConcurrencyTracker()` 并记录起始时间 `t0 = time.perf_counter()`。
        2. 并发调度：`raw_results = await asyncio.gather(*(simulated_search(q, d, tracker) for q, d in tasks), return_exceptions=True)`。
        3. 用 `zip(tasks, raw_results)` 遍历结果：
           - 若 `isinstance(item, BaseException)`，封装为 `SearchOutcome(query=q, ok=False, latency_ms=d * 1000, snippets=[], error=str(item))`；
           - 否则直接追加该 `SearchOutcome`。
        4. 计算总耗时 `total_elapsed = time.perf_counter() - t0`，返回 `(outcomes, total_elapsed, tracker.max_seen)`。
    """
    # TODO: 实现无限制并发搜索与异常隔离
    # 提示: raw_results = await asyncio.gather(*(simulated_search(q, d, tracker) for q, d in tasks), return_exceptions=True)
    raise NotImplementedError("请在 Day 54 练习中完成 run_concurrent_searches 的实现")


async def run_bounded_searches(
    tasks: list[tuple[str, float]],
    max_concurrency: int = 3,
) -> tuple[list[SearchOutcome], float, int]:
    """使用 `asyncio.Semaphore` 严格限制最大并发数执行批量搜索。

    Args:
        tasks (list[tuple[str, float]]): 搜索子任务列表 `[(query, delay_seconds), ...]`。
        max_concurrency (int, optional): 允许同时运行的最大并发协程数，必须 `> 0`，默认 `3`。

    Returns:
        tuple[list[SearchOutcome], float, int]: 三元组 `(outcomes, total_elapsed_sec, max_seen_concurrency)`，
            其中 `max_seen_concurrency` 必然满足 `<= max_concurrency`。

    Raises:
        ValueError: 当 `max_concurrency <= 0` 时立即抛出。

    实现步骤与边界条件:
        1. 校验 `if max_concurrency <= 0: raise ValueError("max_concurrency 必须大于 0")`。
        2. 在函数顶层创建**共享**的 `sem = asyncio.Semaphore(max_concurrency)` 与 `tracker = ConcurrencyTracker()`。
        3. 定义内部协程 `async def _worker(query: str, delay: float) -> SearchOutcome:`，
           在 `async with sem:` 块内执行 `return await simulated_search(query, delay, tracker)`。
        4. 使用 `asyncio.gather(*(_worker(q, d) for q, d in tasks), return_exceptions=True)` 并发调度所有 worker。
        5. 将异常项统一封装为 `ok=False` 的 `SearchOutcome`，返回 `(outcomes, total_elapsed, tracker.max_seen)`。
        6. 关键边界：`async with sem:` 即使内部抛出 `RuntimeError` 也会自动释放信号量，不会造成死锁！
    """
    # TODO: 实现带 Semaphore 并发限制的批量搜索
    raise NotImplementedError("请在 Day 54 练习中完成 run_bounded_searches 的实现")


def print_benchmark_row(
    label: str,
    outcomes: list[SearchOutcome],
    elapsed: float,
    baseline_elapsed: float,
    max_seen: int,
) -> None:
    """格式化打印单组实验指标：耗时、加速比、成功/失败数与峰值并发数。

    Args:
        label (str): 实验策略标签（如 `"1. 串行执行"`、`"3. 限并发 (Semaphore=3)"`）。
        outcomes (list[SearchOutcome]): 本组实验全部任务的结果列表。
        elapsed (float): 本组实验总耗时（秒）。
        baseline_elapsed (float): 串行基线总耗时（秒），用于计算加速比 `baseline_elapsed / elapsed`。
        max_seen (int): 本组实验观测到的真实峰值并发数。

    Returns:
        None

    Raises:
        无（需防止 `elapsed <= 0` 触发 `ZeroDivisionError`）。

    实现步骤与边界条件:
        1. 统计 `ok_count = sum(1 for o in outcomes if o.ok)` 与 `fail_count = len(outcomes) - ok_count`。
        2. 计算 `speedup = (baseline_elapsed / elapsed) if elapsed > 0 else 0.0`。
        3. 使用对齐的 f-string 打印单行清晰报告，例如：
           `f"{label:<26} | 耗时: {elapsed:5.2f}s | 加速比: {speedup:4.2f}x | 成功/失败: {ok_count}/{fail_count} | 峰值并发: {max_seen}"`。
    """
    # TODO: 计算 ok_count、fail_count、speedup = baseline_elapsed / elapsed（注意防除零）
    # TODO: 打印一行清晰的对比统计信息
    raise NotImplementedError("请在 Day 54 练习中完成 print_benchmark_row 的实现")


async def main() -> None:
    sample_tasks: list[tuple[str, float]] = [
        ("EEG semantic decoding survey", 0.45),
        ("Brain-to-text transformer 2025", 0.55),
        ("LLM zero-shot EEG alignment", 0.35),
        ("fail_timeout_source_1", 0.40),
        ("ZuCo dataset benchmark", 0.60),
        ("Cross-subject EEG generalization", 0.50),
        ("LangGraph research agent architecture", 0.30),
        ("fail_rate_limit_source_2", 0.25),
        ("RAG citation grounding metrics", 0.65),
        ("MCP tool protocol specification", 0.45),
    ]

    print(f"准备执行 {len(sample_tasks)} 个搜索子任务（含 2 个模拟故障任务）...\n")

    serial_res, serial_t = await run_serial_searches(sample_tasks)
    conc_res, conc_t, conc_max = await run_concurrent_searches(sample_tasks)
    bounded_limit = 3
    bound_res, bound_t, bound_max = await run_bounded_searches(
        sample_tasks, max_concurrency=bounded_limit
    )

    print("=== 串行 vs 并发 vs 限并发 基准对比 ===")
    print_benchmark_row("1. 串行执行", serial_res, serial_t, serial_t, 1)
    print_benchmark_row("2. 无限制并发", conc_res, conc_t, serial_t, conc_max)
    print_benchmark_row(
        f"3. 限并发 (Semaphore={bounded_limit})",
        bound_res,
        bound_t,
        serial_t,
        bound_max,
    )

    # 自动化断言验证
    assert len(serial_res) == len(conc_res) == len(bound_res) == len(sample_tasks)
    assert sum(1 for r in bound_res if r.ok) == 8
    assert sum(1 for r in bound_res if not r.ok) == 2
    assert bound_max <= bounded_limit, f"峰值并发 {bound_max} 超过了上限 {bounded_limit}！"
    assert conc_t < serial_t * 0.4, "并发执行应当显著快于串行执行！"
    print("\n所有断言通过！Day 54 并发实验达标。")


if __name__ == "__main__":
    asyncio.run(main())
