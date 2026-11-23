"""Day 75 动手练习：Token 统计、API 成本估算、工具调用次数与步骤延迟剖析脚手架。

使用说明：
1. 根据你实际使用的模型核对或补充 `MODEL_PRICING_PER_1M` 单价表（单位：USD / 1M tokens）。
2. 完成下方带有 `# TODO:` 标记的成本计算、单任务监控器、分位数统计与分组对比表函数。
3. 运行内置模拟数据集验证各类任务（单篇查询 / 跨论文对比 / 深度报告）的成本与耗时剖析输出，
   再接入你的 Research Agent 收集真实 30 任务性能数据。

运行方式：
    python cost_latency_tracker.py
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
    """计算单次 LLM 调用的预估美元成本。

    TODO:
    1. 参数校验：
       - `input_tokens`, `output_tokens`, `cached_input_tokens` 均不能小于 0。
       - `cached_input_tokens` 不能大于 `input_tokens`。
       不合法时抛出 ValueError。
    2. 在 `pricing_table`（默认 `MODEL_PRICING_PER_1M`）中查找 `model`，找不到则抛出 KeyError。
    3. 计算未命中缓存的输入 Token：`uncached_input = input_tokens - cached_input_tokens`。
    4. 缓存单价若为 None，则使用 `pricing.input_per_1m_usd`。
    5. 按公式计算并返回美元费用（float）。
    """
    raise NotImplementedError("请在 Day 75 练习中实现 estimate_llm_cost_usd")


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
        """记录一次模型调用，自动计算成本并累计到步骤耗时中。

        TODO:
        1. 调用 `estimate_llm_cost_usd(...)` 计算 `cost_usd`。
        2. 构造 `LLMCallMetric` 并追加到 `self.llm_calls`。
        3. 将 `latency_sec` 累加到 `self.step_latencies[step_name]`（如果调用方没有重复使用 profile_step）。
        4. 返回该 `LLMCallMetric`。
        """
        raise NotImplementedError("请在 Day 75 练习中实现 TaskMetricsTracker.record_llm_call")

    def record_tool_call(self, tool_name: str, latency_sec: float, success: bool = True) -> ToolCallMetric:
        """记录一次工具调用的耗时与成败，并累加到步骤耗时字典（键名如 `tool:{tool_name}`）。

        TODO:
        实现上述记录逻辑并返回 `ToolCallMetric`。
        """
        raise NotImplementedError("请在 Day 75 练习中实现 TaskMetricsTracker.record_tool_call")

    @contextmanager
    def profile_step(self, step_name: str) -> Iterator[None]:
        """上下文管理器：使用 `time.perf_counter()` 测量代码块耗时并累加至 `self.step_latencies[step_name]`。

        TODO:
        使用 `try ... finally` 确保即使步骤内抛异常也能正确记录已消耗时间。
        """
        raise NotImplementedError("请在 Day 75 练习中实现 TaskMetricsTracker.profile_step")

    def build_summary(self, total_latency_override: float | None = None) -> TaskMetricsSummary:
        """汇总本任务的 Token、费用、工具调用次数与耗时瓶颈。

        TODO:
        1. 汇总 `total_input_tokens`, `total_output_tokens`, `total_tokens`, `total_cost_usd`, `total_cost_cny`。
        2. 统计每个工具的调用次数 `tool_call_breakdown`。
        3. 计算 `total_latency_sec`：
           - 若传入 `total_latency_override`，使用该值；
           - 否则取 `sum(self.step_latencies.values())`（若为空则取 `time.perf_counter() - self._task_start`）。
        4. 从 `self.step_latencies` 中找出耗时最长的步骤作为 `bottleneck_step` 并计算其占总耗时的比例 `bottleneck_ratio`。
        5. 返回 `TaskMetricsSummary`。
        """
        raise NotImplementedError("请在 Day 75 练习中实现 TaskMetricsTracker.build_summary")


def compute_percentile(values: Sequence[float], percentile: float) -> float:
    """计算给定数值序列的分位数（0 <= percentile <= 100），不依赖第三方库。

    TODO:
    1. 若 `values` 为空，抛出 ValueError；若 `percentile` 不在 [0, 100]，抛出 ValueError。
    2. 对 `values` 排序，使用线性插值法计算分位数：
       `idx = (len(sorted_vals) - 1) * (percentile / 100.0)`
       `lower = math.floor(idx)`, `upper = math.ceil(idx)`
       返回插值结果。
    """
    raise NotImplementedError("请在 Day 75 练习中实现 compute_percentile")


def analyze_benchmark_costs(summaries: Sequence[TaskMetricsSummary]) -> dict[str, Any]:
    """按全局及任务类别（category）汇总成本、Token、工具次数与延迟分位数（Mean / P50 / P95）。

    TODO:
    返回一个字典，包含：
    - overall: {task_count, total_cost_usd, avg_cost_usd, avg_tokens, avg_tool_calls,
                avg_latency_sec, p50_latency_sec, p95_latency_sec, top_bottlenecks}
    - by_category: 每个类别对应的同类统计指标字典
    """
    raise NotImplementedError("请在 Day 75 练习中实现 analyze_benchmark_costs")


def format_cost_markdown_table(analysis: dict[str, Any]) -> str:
    """将按类别分析的成本与延迟统计结果渲染为 Markdown 对比表。

    TODO:
    输出列：`任务类别 | 样本数 | 平均 Token | 平均成本(USD) | 平均工具数 | 平均延迟(s) | P95 延迟(s)`
    最后附一行总计/全局统计。
    """
    raise NotImplementedError("请在 Day 75 练习中实现 format_cost_markdown_table")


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
