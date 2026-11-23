"""Day 79 练习脚手架：异步 I/O、asyncio.gather 与 Semaphore 并发限制实验。

无需额外外部依赖即可运行（纯标准库 asyncio）：
    python async_search_lab.py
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

    参数:
        tasks: [(query, delay_seconds), ...]
    返回:
        (SearchOutcome 列表, 总耗时秒数)
    """
    # TODO: 记录起始时间 time.perf_counter()
    # TODO: 逐个 await simulated_search(query, delay)
    # TODO: 如果抛出 Exception，则构造 SearchOutcome(query=query, ok=False, ..., error=str(exc))
    # TODO: 返回 (outcomes, total_elapsed)
    raise NotImplementedError("请完成 run_serial_searches 的实现")


async def run_concurrent_searches(
    tasks: list[tuple[str, float]],
) -> tuple[list[SearchOutcome], float, int]:
    """使用 asyncio.gather() 无限制并发执行所有搜索任务。

    要求：
    1. 创建一个 ConcurrencyTracker 传入每个 simulated_search。
    2. 使用 asyncio.gather(..., return_exceptions=True) 并发执行。
    3. 遍历返回结果：若是 Exception，封装为 ok=False 的 SearchOutcome；否则直接保留。
    4. 返回 (outcomes, total_elapsed, tracker.max_seen)。
    """
    # TODO: 实现无限制并发搜索与异常隔离
    # 提示: raw_results = await asyncio.gather(*(simulated_search(q, d, tracker) for q, d in tasks), return_exceptions=True)
    raise NotImplementedError("请完成 run_concurrent_searches 的实现")


async def run_bounded_searches(
    tasks: list[tuple[str, float]],
    max_concurrency: int = 3,
) -> tuple[list[SearchOutcome], float, int]:
    """使用 asyncio.Semaphore 限制最大并发数。

    要求：
    1. 若 max_concurrency <= 0，抛出 ValueError。
    2. 在函数顶层创建共享的 sem = asyncio.Semaphore(max_concurrency) 和 tracker = ConcurrencyTracker()。
    3. 定义内部异步包装函数 _worker(query, delay)：
       在 `async with sem:` 内调用 `await simulated_search(query, delay, tracker)`。
    4. 使用 asyncio.gather(..., return_exceptions=True) 调度全部 _worker。
    5. 统一转换异常为失败 SearchOutcome，返回 (outcomes, total_elapsed, tracker.max_seen)。
    """
    # TODO: 实现带 Semaphore 并发限制的批量搜索
    raise NotImplementedError("请完成 run_bounded_searches 的实现")


def print_benchmark_row(
    label: str,
    outcomes: list[SearchOutcome],
    elapsed: float,
    baseline_elapsed: float,
    max_seen: int,
) -> None:
    """格式化打印单组实验指标：耗时、加速比、成功/失败数、峰值并发数。"""
    # TODO: 计算 ok_count、fail_count、speedup = baseline_elapsed / elapsed（注意防除零）
    # TODO: 打印一行清晰的对比统计信息
    raise NotImplementedError("请完成 print_benchmark_row 的实现")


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
    print("\n所有断言通过！Day 79 并发实验达标。")


if __name__ == "__main__":
    asyncio.run(main())
