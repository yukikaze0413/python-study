r"""Day 52（第 10 周）动手练习：Token 统计、API 成本估算、工具调用次数与步骤延迟剖析脚手架。

学习目标 / 业务背景：
    生产级 Agent 不仅要“答得对”，还要“算得清账、查得出瓶颈”。在多轮思考与工具循环中，
    一次深度研究任务可能消耗数万 Token、耗时 20+ 秒。本练习要求构建一套轻量级成本与性能剖析器，
    精确计算含 Prompt Caching 折扣的 LLM API 费用、统计各工具调用频次、定位最耗时瓶颈步骤
    （Bottleneck Step），并按任务类别汇总 Mean / P50 / P95 延迟分布与 Markdown 对比表。

前置依赖与运行方式：
    - 依赖：仅使用 Python 标准库（Python 3.10+，手写线性插值分位数，不依赖 numpy）。
    - 可按你实际调用的模型更新下方 `MODEL_PRICING_PER_1M` 单价表（单位：USD / 1M tokens）。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week10-agent-eval-observability\day52-token-cost-latency"
      python cost_latency_tracker.py
      ```

任务清单（按推荐实现顺序）：
    1. `estimate_llm_cost_usd(model, input_tokens, output_tokens, cached_input_tokens=0, pricing_table=None)`：精确估算单次 LLM 美元费用。
    2. `TaskMetricsTracker.record_llm_call(...)`：记录单次 LLM 调用明细并累加步骤延迟。
    3. `TaskMetricsTracker.record_tool_call(...)`：记录单次工具调用明细与成败，并累加步骤延迟。
    4. `TaskMetricsTracker.profile_step(step_name)`：上下文管理器，用 `perf_counter()` 精准统计代码块耗时。
    5. `TaskMetricsTracker.build_summary(total_latency_override=None)`：生成单任务汇总并定位最耗时瓶颈步骤。
    6. `compute_percentile(values, percentile)`：纯标准库线性插值分位数计算（P50 / P95）。
    7. `analyze_benchmark_costs(summaries)`：汇总全局与按 `category` 分组的成本、Token、工具与延迟分位数。
    8. `format_cost_markdown_table(analysis)`：将统计字典渲染为 Markdown 对比表。

核心工具与函数参数速查（API Reference）：
    1. `@dataclass(frozen=True)`
       - 参数：`frozen=True` 生成不可变数据类（如 `ModelPricing`），防止运行时意外篡改模型单价表。
       - 异常：尝试修改属性会抛出 `dataclasses.FrozenInstanceError`（`AttributeError` 子类）。
    2. `time.perf_counter() -> float`
       - 用途：高精度单调计时器；用于 `profile_step` 的 `t0 = time.perf_counter()` 与 `elapsed = time.perf_counter() - t0`。
    3. `@contextlib.contextmanager`
       - 用法：在 `profile_step` 中配合 `try: yield finally: ...` 确保即使代码块抛出异常也能准确累加已消耗时间。
    4. `math.floor(x: float) -> int` 与 `math.ceil(x: float) -> int`
       - 参数：`x` 为浮点下标 `idx = (n - 1) * (percentile / 100.0)`。
       - 返回：`floor` 向下取整，`ceil` 向上取整；用于线性插值 `lo_val + (hi_val - lo_val) * (idx - lo)`。
    5. `max(iterable, *, key: Callable = ..., default: Any = ...)`
       - 用法：`max(self.step_latencies.items(), key=lambda kv: kv[1])` 快速定位耗时最长的 `(bottleneck_step, latency)`。
       - 注意：对空字典调用 `max()` 且未提供 `default` 会抛出 `ValueError`，务必先判断 `if self.step_latencies:`。
    6. `dict.get(key: K, default: V = None) -> V`
       - 用法：`self.step_latencies[step_name] = self.step_latencies.get(step_name, 0.0) + latency_sec` 实现安全累加。
    7. `collections.Counter`（可按需在函数内导入或用字典计数）
       - 用法：统计 `top_bottlenecks` 出现频次或 `tool_call_breakdown` 各工具调用次数，`Counter.most_common(k)` 返回降序列表。
    8. `sorted(iterable, *, key=None, reverse=False) -> list`
       - 参数：不原地修改原序列，返回排序后的新列表，用于分位数计算与按类别名排序输出。
"""

from __future__ import annotations

import json
import math
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterator, Sequence


@dataclass(frozen=True)
class ModelPricing:
    """单模型价格定义（单位：美元 / 百万 Tokens）。"""

    input_per_1m_usd: float
    output_per_1m_usd: float
    cached_input_per_1m_usd: float | None = None  # 若不支持缓存折扣，则等同于 input_per_1m_usd


# 参考单价表（USD / 1M tokens，学习时请按所选厂商最新官网价格调整）
MODEL_PRICING_PER_1M: dict[str, ModelPricing] = {
    "gpt-4o-mini": ModelPricing(input_per_1m_usd=0.15, output_per_1m_usd=0.60, cached_input_per_1m_usd=0.075),
    "gpt-4o": ModelPricing(input_per_1m_usd=2.50, output_per_1m_usd=10.00, cached_input_per_1m_usd=1.25),
    "deepseek-chat": ModelPricing(input_per_1m_usd=0.27, output_per_1m_usd=1.10, cached_input_per_1m_usd=0.07),
    "qwen-plus": ModelPricing(input_per_1m_usd=0.40, output_per_1m_usd=1.20, cached_input_per_1m_usd=0.20),
}


@dataclass
class LLMCallMetric:
    """单次 LLM API 调用的 Token、费用与延迟记录。"""

    step_name: str
    model: str
    input_tokens: int
    output_tokens: int
    cached_input_tokens: int
    latency_sec: float
    cost_usd: float


@dataclass
class ToolCallMetric:
    """单次工具调用的延迟与状态记录。"""

    tool_name: str
    latency_sec: float
    success: bool = True


@dataclass
class TaskMetricsSummary:
    """单个 Agent 任务的完整成本与延迟汇总。"""

    task_id: str
    category: str
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    total_cost_usd: float
    total_cost_cny: float
    llm_call_count: int
    tool_call_count: int
    tool_call_breakdown: dict[str, int]
    total_latency_sec: float
    step_latency_breakdown: dict[str, float]
    bottleneck_step: str
    bottleneck_ratio: float  # 最耗时步骤占总耗时的比例（0.0 ~ 1.0）


def estimate_llm_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cached_input_tokens: int = 0,
    pricing_table: dict[str, ModelPricing] | None = None,
) -> float:
    """计算单次 LLM API 调用的预估美元成本（支持 Prompt Caching 折扣计价）。

    Args:
        model (str): 模型标识（如 `"gpt-4o-mini"`、`"deepseek-chat"`）。
        input_tokens (int): 本次调用总输入 Token 数（包含命中缓存的部分，必须 `>= 0`）。
        output_tokens (int): 本次调用输出 Token 数（必须 `>= 0`）。
        cached_input_tokens (int, optional): 输入 Token 中命中 Prompt Cache 的数量，默认 `0`
            （必须满足 `0 <= cached_input_tokens <= input_tokens`）。
        pricing_table (dict[str, ModelPricing] | None, optional): 自定义单价表；为 `None` 时默认使用 `MODEL_PRICING_PER_1M`。

    Returns:
        float: 本次调用预估美元成本（USD），精确浮点值（无需过早粗略截断，避免累加误差）。
            示例：`estimate_llm_cost_usd("gpt-4o-mini", 1_000_000, 1_000_000)` -> `0.75`。

    Raises:
        ValueError: 当任意 Token 数为负数，或 `cached_input_tokens > input_tokens` 时抛出。
        KeyError: 当 `model` 未在单价表中注册时抛出。

    实现步骤与边界条件:
        1. 参数校验：`if input_tokens < 0 or output_tokens < 0 or cached_input_tokens < 0` 或
           `cached_input_tokens > input_tokens`，立即抛出 `ValueError`。
        2. `table = pricing_table if pricing_table is not None else MODEL_PRICING_PER_1M`，查找 `table[model]`（未命中抛出 `KeyError`）。
        3. 计算 `uncached_input = input_tokens - cached_input_tokens`。
        4. `cached_price = pricing.cached_input_per_1m_usd if pricing.cached_input_per_1m_usd is not None else pricing.input_per_1m_usd`。
        5. 按公式计算：
           `(uncached_input * pricing.input_per_1m_usd + cached_input_tokens * cached_price + output_tokens * pricing.output_per_1m_usd) / 1_000_000`。
    """
    # TODO: 实现参数校验与支持缓存折扣的 LLM 美元成本计算
    raise NotImplementedError("请在 Day 52 练习中实现 estimate_llm_cost_usd")


class TaskMetricsTracker:
    """用于追踪单个 Agent 任务全过程 Token、费用、工具调用与步骤延迟的统计器。"""

    def __init__(
        self,
        task_id: str,
        category: str,
        usd_to_cny: float = 7.25,
        pricing_table: dict[str, ModelPricing] | None = None,
    ) -> None:
        self.task_id = task_id
        self.category = category
        self.usd_to_cny = usd_to_cny
        self.pricing_table = pricing_table or MODEL_PRICING_PER_1M
        self.llm_calls: list[LLMCallMetric] = []
        self.tool_calls: list[ToolCallMetric] = []
        self.step_latencies: dict[str, float] = {}
        self._task_start: float = time.perf_counter()

    def record_llm_call(
        self,
        step_name: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency_sec: float,
        cached_input_tokens: int = 0,
    ) -> LLMCallMetric:
        """记录一次 LLM 调用，自动计算成本并将耗时累加到步骤耗时字典。

        Args:
            step_name (str): 步骤名称（如 `"planner_llm"`、`"synthesizer_llm"`）。
            model (str): 使用的模型名称。
            input_tokens (int): 输入 Token 数。
            output_tokens (int): 输出 Token 数。
            latency_sec (float): 本次 LLM 调用耗时（秒，建议校验 `>= 0`）。
            cached_input_tokens (int, optional): 缓存命中输入 Token 数，默认 `0`。

        Returns:
            LLMCallMetric: 新创建并已入库的单次 LLM 调用记录对象。

        Raises:
            ValueError / KeyError: 由 `estimate_llm_cost_usd` 触发的参数或未知模型异常。

        实现步骤与边界条件:
            1. 调用 `estimate_llm_cost_usd(model, input_tokens, output_tokens, cached_input_tokens, self.pricing_table)` 计算 `cost_usd`。
            2. 构造 `LLMCallMetric` 并追加到 `self.llm_calls`。
            3. 将 `latency_sec` 累加至 `self.step_latencies[step_name]`（支持同一步骤多轮循环累加）。
            4. 返回该 `LLMCallMetric`。
        """
        # TODO: 实现单次 LLM 调用成本估算、明细记录与步骤耗时累加
        raise NotImplementedError("请在 Day 52 练习中实现 TaskMetricsTracker.record_llm_call")

    def record_tool_call(self, tool_name: str, latency_sec: float, success: bool = True) -> ToolCallMetric:
        """记录一次工具调用的耗时与成败，并累加到步骤耗时字典。

        Args:
            tool_name (str): 工具名称（如 `"rag_search"`、`"web_search"`）。
            latency_sec (float): 本次工具执行耗时（秒）。
            success (bool, optional): 工具是否执行成功，默认 `True`。

        Returns:
            ToolCallMetric: 新创建的工具调用记录对象。

        Raises:
            无。

        实现步骤与边界条件:
            1. 构造 `ToolCallMetric(tool_name=tool_name, latency_sec=latency_sec, success=success)` 并追加到 `self.tool_calls`。
            2. 将 `latency_sec` 累加至 `self.step_latencies[f"tool:{tool_name}"]`（避免与 LLM 步骤重名，便于瓶颈定位）。
            3. 返回该 `ToolCallMetric`。
        """
        # TODO: 实现工具调用记录与 `tool:{tool_name}` 步骤延迟累加
        raise NotImplementedError("请在 Day 52 练习中实现 TaskMetricsTracker.record_tool_call")

    @contextmanager
    def profile_step(self, step_name: str) -> Iterator[None]:
        """上下文管理器：测量任意代码块耗时并累加至 `self.step_latencies[step_name]`。

        Args:
            step_name (str): 被测量的步骤名称（如 `"rerank"`、`"prompt_build"`）。

        Yields:
            None

        Raises:
            原样向上传播代码块内部抛出的任何异常，同时保证耗时仍被准确记录。

        实现步骤与边界条件:
            1. 进入前记录 `start = time.perf_counter()`。
            2. 使用 `try: yield finally: elapsed = time.perf_counter() - start` 将 `elapsed` 累加到 `self.step_latencies[step_name]`。
            3. 注意：若某步骤既用 `profile_step("x")` 又调用了 `record_llm_call("x", ...)`，可能会重复累计耗时，
               实际工程中应注意区分步骤名或避免双重计数。
        """
        # TODO: 使用 time.perf_counter() 与 try...finally 实现代码块耗时剖析
        raise NotImplementedError("请在 Day 52 练习中实现 TaskMetricsTracker.profile_step")

    def build_summary(self, total_latency_override: float | None = None) -> TaskMetricsSummary:
        """汇总本任务的 Token、费用、工具调用次数与耗时瓶颈。

        Args:
            total_latency_override (float | None, optional): 若并发执行导致墙钟总耗时小于各步骤串行耗时之和，
                可通过该参数显式传入真实墙钟总耗时（秒）；默认 `None`。

        Returns:
            TaskMetricsSummary: 单任务完整成本与性能汇总对象，包含：
                - Token 汇总：`total_input_tokens`, `total_output_tokens`, `total_tokens`
                - 费用汇总：`total_cost_usd`（建议保留 6 位小数）, `total_cost_cny`（`total_cost_usd * self.usd_to_cny`，保留 6 位小数）
                - 调用计数：`llm_call_count`, `tool_call_count`, `tool_call_breakdown`
                - 延迟与瓶颈：`total_latency_sec`, `step_latency_breakdown`, `bottleneck_step`, `bottleneck_ratio`

        Raises:
            无（空调用记录下应安全返回 0 值且 `bottleneck_step="none"`、`bottleneck_ratio=0.0`，不抛异常）。

        实现步骤与边界条件:
            1. 累加 `self.llm_calls` 的输入/输出 Token 与美元费用，并按 `self.usd_to_cny` 折算人民币。
            2. 遍历 `self.tool_calls` 统计每个 `tool_name` 的调用次数存入 `tool_call_breakdown`。
            3. 计算 `total_latency_sec`：
               - 若 `total_latency_override is not None`，采用该值；
               - 否则若 `self.step_latencies` 非空，取 `sum(self.step_latencies.values())`；
               - 否则回退取 `time.perf_counter() - self._task_start`。
            4. 若 `self.step_latencies` 非空，使用 `max(self.step_latencies.items(), key=lambda kv: kv[1])` 找到最耗时步骤，
               计算 `bottleneck_ratio = round(max_lat / total_latency_sec, 4)`（若 `total_latency_sec <= 0` 则为 `0.0`）。
            5. 将 `step_latency_breakdown` 中每个耗时保留 3~4 位小数，返回 `TaskMetricsSummary`。
        """
        # TODO: 汇总单任务全部 Token、费用、工具统计与瓶颈步骤分析
        raise NotImplementedError("请在 Day 52 练习中实现 TaskMetricsTracker.build_summary")


def compute_percentile(values: Sequence[float], percentile: float) -> float:
    """使用线性插值法计算数值序列的任意分位数（纯标准库，不依赖 numpy）。

    Args:
        values (Sequence[float]): 非空浮点数/整数序列，例如 `[1.0, 2.0, 3.0, 4.0, 5.0]`。
        percentile (float): 目标分位点，必须满足 `0.0 <= percentile <= 100.0`（如 `50` 表示 P50，`95` 表示 P95）。

    Returns:
        float: 线性插值计算出的分位数值。示例：
            - `compute_percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50)` -> `3.0`
            - `compute_percentile([10.0], 95)` -> `10.0`

    Raises:
        ValueError: 当 `values` 为空，或 `percentile < 0` / `percentile > 100` 时抛出。

    实现步骤与边界条件:
        1. 校验 `not values` 或 `not (0.0 <= percentile <= 100.0)` -> 抛出 `ValueError`。
        2. 排序 `sorted_vals = sorted(float(v) for v in values)`。
        3. 计算浮点位置 `idx = (len(sorted_vals) - 1) * (percentile / 100.0)`，
           取 `lower = math.floor(idx)` 与 `upper = math.ceil(idx)`。
        4. 若 `lower == upper`，返回 `sorted_vals[lower]`；否则返回
           `sorted_vals[lower] + (sorted_vals[upper] - sorted_vals[lower]) * (idx - lower)`。
    """
    # TODO: 实现带合法性校验的线性插值分位数计算
    raise NotImplementedError("请在 Day 52 练习中实现 compute_percentile")


def analyze_benchmark_costs(summaries: Sequence[TaskMetricsSummary]) -> dict[str, Any]:
    """按全局与任务类别（category）聚合成本、Token、工具调用次数与延迟分位数（Mean / P50 / P95）。

    Args:
        summaries (Sequence[TaskMetricsSummary]): 多个任务的汇总记录序列。

    Returns:
        dict[str, Any]: 包含 `"overall"` 与 `"by_category"` 两个顶层键的统计字典：
            ```python
            {
                "overall": {
                    "task_count": int,
                    "total_cost_usd": float,
                    "avg_cost_usd": float,
                    "avg_tokens": float,
                    "avg_tool_calls": float,
                    "avg_latency_sec": float,
                    "p50_latency_sec": float,
                    "p95_latency_sec": float,
                    "top_bottlenecks": list[tuple[str, int]],  # 如 [("synthesizer_llm", 4), ...]
                },
                "by_category": {
                    "<category>": { ... 同上结构 ... }
                },
            }
            ```

    Raises:
        无（当 `summaries` 为空时应返回安全的空/全 0 结构，避免除零或分位数 ValueError）。

    实现步骤与边界条件:
        1. 建议提取内部辅助函数 `_summarize_group(group: Sequence[TaskMetricsSummary]) -> dict[str, Any]`，
           同时服务于 `overall` 与每个 `category`，消除重复代码。
        2. 对每个分组提取延迟列表，调用 `compute_percentile(latencies, 50)` 与 `compute_percentile(latencies, 95)`。
        3. 统计各任务 `bottleneck_step` 出现次数，按频次降序取前 3 作为 `top_bottlenecks`。
        4. 按 `s.category` 分组遍历 `summaries`，分别调用 `_summarize_group` 写入 `by_category`。
    """
    # TODO: 实现全局与按任务类别的成本、Token、工具次数及 Mean/P50/P95 延迟聚合
    raise NotImplementedError("请在 Day 52 练习中实现 analyze_benchmark_costs")


def format_cost_markdown_table(analysis: dict[str, Any]) -> str:
    """将按类别分析的成本与延迟统计结果渲染为 Markdown 对比表。

    Args:
        analysis (dict[str, Any]): `analyze_benchmark_costs` 返回的统计字典（含 `"overall"` 和 `"by_category"`）。

    Returns:
        str: Markdown 表格字符串，列头为：
            `任务类别 | 样本数 | 平均 Token | 平均成本(USD) | 平均工具数 | 平均延迟(s) | P95 延迟(s)`
            按类别展示各行，并在最后追加一行全局汇总（如 `**总计 / 全局**`）。

    Raises:
        无。

    实现步骤与边界条件:
        1. 构造表头与对齐分隔行（例如 `|---|---:|---:|---:|---:|---:|---:|`）。
        2. 按 `sorted(analysis["by_category"].items())` 遍历每个类别，格式化数值：
           - 平均 Token 可用 `f"{avg_tokens:.0f}"`；
           - 平均成本可用 `f"${avg_cost_usd:.5f}"`；
           - 平均工具数可用 `f"{avg_tool_calls:.2f}"`；
           - 延迟可用 `f"{lat:.2f}"`。
        3. 在末尾追加 `analysis["overall"]` 的全局总计行并返回换行拼接的字符串。
    """
    # TODO: 将成本与延迟分析结果渲染为对齐的 Markdown 对比表
    raise NotImplementedError("请在 Day 52 练习中实现 format_cost_markdown_table")


def simulate_sample_workload() -> list[TaskMetricsSummary]:
    """生成 6 条不同复杂度的模拟任务指标，便于离线测试统计与对比表。"""
    specs = [
        ("T001", "single_paper_fact", "gpt-4o-mini", [(900, 120, 0.8), (1800, 260, 1.9)], [("rag_search", 0.45)]),
        ("T002", "single_paper_fact", "gpt-4o-mini", [(850, 110, 0.7), (1650, 240, 1.7)], [("rag_search", 0.38)]),
        ("T003", "cross_paper_compare", "gpt-4o-mini", [(1100, 180, 1.0), (4200, 520, 3.6)], [("rag_search", 0.62), ("rag_search", 0.58)]),
        ("T004", "cross_paper_compare", "gpt-4o", [(1200, 200, 1.2), (4800, 650, 4.9)], [("rag_search", 0.70), ("web_search", 2.30)]),
        ("T005", "deep_synthesis", "gpt-4o", [(1300, 260, 1.5), (6500, 1100, 8.4), (7900, 420, 3.8)], [("rag_search", 0.85), ("web_search", 3.10), ("rag_search", 0.75)]),
        ("T006", "deep_synthesis", "gpt-4o", [(1400, 280, 1.6), (7200, 1350, 9.8), (8800, 500, 4.2)], [("rag_search", 0.90), ("web_search", 4.50), ("rag_search", 0.80)]),
    ]
    summaries: list[TaskMetricsSummary] = []
    for task_id, category, model, llm_list, tool_list in specs:
        tracker = TaskMetricsTracker(task_id=task_id, category=category)
        for idx, (inp, out, lat) in enumerate(llm_list):
            step = "planner_llm" if idx == 0 else ("synthesizer_llm" if idx == 1 else "refiner_llm")
            tracker.record_llm_call(step_name=step, model=model, input_tokens=inp, output_tokens=out, latency_sec=lat)
        for tname, tlat in tool_list:
            tracker.record_tool_call(tool_name=tname, latency_sec=tlat, success=True)
        summaries.append(tracker.build_summary())
    return summaries


if __name__ == "__main__":
    task_summaries = simulate_sample_workload()
    analysis = analyze_benchmark_costs(task_summaries)
    md_report = format_cost_markdown_table(analysis)

    print("=== 成本与延迟分析表 ===")
    print(md_report)

    out_dir = Path(__file__).parent
    (out_dir / "cost_latency_analysis.json").write_text(
        json.dumps(
            {"analysis": analysis, "tasks": [asdict(s) for s in task_summaries]},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\n分析结果已保存至: {out_dir / 'cost_latency_analysis.json'}")
