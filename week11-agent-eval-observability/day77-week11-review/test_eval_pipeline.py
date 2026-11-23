"""Day 77 验收测试脚手架：基于 pytest 验证第 11 周整条评估与可观测流水线。

运行方式：
    pytest -v test_eval_pipeline.py

使用说明：
1. 确保你已完成 Day 71 ~ Day 76 各目录下的 `# TODO:` 实现。
2. 补全本文件中带有 `# TODO:` 标记的断言与测试逻辑。
3. 运行 `pytest -v test_eval_pipeline.py`，全部测试绿色通过（PASSED）即代表核心评估管道代码验收过关。
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

WEEK11_ROOT = Path(__file__).resolve().parent.parent


def _load_module(relative_file: str, module_name: str) -> ModuleType:
    """按路径加载带连字符目录中的 Python 模块，避免非法包名导致无法直接 import。"""
    target_path = WEEK11_ROOT / relative_file
    assert target_path.exists(), f"未找到模块文件: {target_path}"
    spec = importlib.util.spec_from_file_location(module_name, target_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_day71_dataset_and_runner() -> None:
    """验收 1：检查 30 任务测试集完整性与自动化评测 Runner。

    TODO:
    1. 加载 `day71-agent-eval-basics/eval_runner.py`。
    2. 检查 `day71-agent-eval-basics/eval_dataset_30.json` 是否存在：
       - 若存在，断言其任务数 >= 30、所有 task_id 唯一、且至少覆盖 4 个不同 category。
       - （注：在你正式验收时，请务必保证 eval_dataset_30.json 真实存在并满足 >= 30 条！）
    3. 使用 `mock_research_agent` 跑一次 `evaluate_single_task`，断言返回合理的 TaskEvalResult。
    """
    day71 = _load_module("day71-agent-eval-basics/eval_runner.py", "day71_eval_runner")
    assert hasattr(day71, "load_eval_dataset")
    assert hasattr(day71, "evaluate_single_task")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 77 验收时补全 test_day71_dataset_and_runner 的完整断言")


def test_day72_rag_metrics_accuracy_and_dedup() -> None:
    """验收 2：验证 Recall@K、Precision@K、MRR 指标计算准确性与重复文档去重。

    TODO:
    1. 加载 `day72-rag-eval-metrics/retrieval_eval.py`。
    2. 构造含同文档重复 Chunk 的样本：
       retrieved = ["doc_a", "doc_a", "doc_b", "doc_c"]
       relevant = ["doc_a", "doc_c"]
    3. 断言（使用 pytest.approx）：
       - Recall@2 == 0.5（去重后前 2 个为 doc_a, doc_b，仅命中 doc_a）
       - Recall@3 == 1.0（去重后前 3 个为 doc_a, doc_b, doc_c，全部命中）
       - Precision@2 == 0.5
       - Reciprocal Rank@3 == 1.0
    4. 验证 `evaluate_retrieval_dataset` 自动跳过 relevant_doc_ids 为空的拒答样本，并正确收集漏检失败案例。
    """
    day72 = _load_module("day72-rag-eval-metrics/retrieval_eval.py", "day72_retrieval_eval")
    assert hasattr(day72, "compute_recall_at_k")
    assert hasattr(day72, "compute_reciprocal_rank")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 77 验收时补全 test_day72_rag_metrics_accuracy_and_dedup 的完整断言")


def test_day73_answer_eval_and_citation_verification() -> None:
    """验收 3：验证回答质量评分流程与引用准确性核查能精准拦截伪造引用。

    TODO:
    1. 加载 `day73-answer-quality-eval/answer_eval.py`。
    2. 验证 `verify_citations`：
       - 合法引用 `[paper_dewave_2023]` 且存在于上下文中 -> `passed_citation_check` 为 True，`citation_precision == 1.0`。
       - 包含伪造引用 `[paper_fake_999]` -> `invalid_citations` 包含 `"paper_fake_999"`，`passed_citation_check` 为 False。
       - 包含 Markdown 链接 `[论文主页](https://example.com)` -> 不应被误判为伪造引用。
    3. 调用 `evaluate_answer_sample`（使用 `mock_judge_llm`），断言三项得分均在 1~5 之间且错误标签正确。
    """
    day73 = _load_module("day73-answer-quality-eval/answer_eval.py", "day73_answer_eval")
    assert hasattr(day73, "verify_citations")
    assert hasattr(day73, "evaluate_answer_sample")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 77 验收时补全 test_day73_answer_eval_and_citation_verification 的完整断言")


def test_day74_trace_collector_spans_and_error_capture() -> None:
    """验收 4：验证 Trace / Span / Generation 嵌套追踪与异常错误捕获。

    TODO:
    1. 加载 `day74-langfuse-tracing/tracing_lab.py`。
    2. 创建本地模式 `TraceCollector(enable_langfuse=False)`，分别运行正常与 `simulate_web_error=True` 两次任务。
    3. 断言：
       - `len(collector.traces) == 2`
       - 正常链路中包含至少 1 个 `"generation"` 和 1 个 `"span"`，且存在非空 `parent_id` 嵌套关系。
       - 异常降级链路中存在 `level == "ERROR"` 的 Observation（能精确定位失败工具）。
       - `render_trace_tree` 返回包含节点名与耗时的非空文本。
    """
    day74 = _load_module("day74-langfuse-tracing/tracing_lab.py", "day74_tracing_lab")
    assert hasattr(day74, "TraceCollector")
    assert hasattr(day74, "run_traced_research_agent")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 77 验收时补全 test_day74_trace_collector_spans_and_error_capture 的完整断言")


def test_day75_cost_and_latency_tracker() -> None:
    """验收 5：验证 Token 成本计算、工具计数、步骤耗时瓶颈定位与分位数统计。

    TODO:
    1. 加载 `day75-token-cost-latency/cost_latency_tracker.py`。
    2. 断言 `estimate_llm_cost_usd("gpt-4o-mini", input_tokens=1_000_000, output_tokens=1_000_000)`
       等于 `pytest.approx(0.75, rel=1e-6)`（按 0.15 + 0.60 计价）。
    3. 断言负数 Token 或 `cached_input_tokens > input_tokens` 会抛出 `ValueError`。
    4. 使用 `TaskMetricsTracker` 记录 2 次 LLM 调用和 2 次工具调用，验证 `bottleneck_step` 指向耗时最长的步骤。
    5. 验证 `compute_percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50)` == `pytest.approx(3.0)`。
    """
    day75 = _load_module("day75-token-cost-latency/cost_latency_tracker.py", "day75_cost_latency")
    assert hasattr(day75, "estimate_llm_cost_usd")
    assert hasattr(day75, "TaskMetricsTracker")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 77 验收时补全 test_day75_cost_and_latency_tracker 的完整断言")


def test_day76_report_generation(tmp_path: Path) -> None:
    """验收 6：验证 30 任务评估结果聚合与 Markdown 报告生成。

    TODO:
    1. 加载 `day76-agent-eval-report/generate_report.py`。
    2. 使用 `build_demo_30_task_run()` 写入 `tmp_path / "run.json"` 并通过 `load_benchmark_run` 读取。
    3. 调用 `aggregate_benchmark_metrics` 断言 `overall["total_tasks"] == 30`、`0 <= pass_rate <= 1`、
       且 `failure_breakdown` 非空并按频次降序排列。
    4. 调用 `render_evaluation_markdown` 断言生成的 Markdown 包含核心标题与指标数据。
    """
    day76 = _load_module("day76-agent-eval-report/generate_report.py", "day76_generate_report")
    assert hasattr(day76, "aggregate_benchmark_metrics")
    assert hasattr(day76, "render_evaluation_markdown")
    _ = json.dumps({"tmp_dir": str(tmp_path)})
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 77 验收时补全 test_day76_report_generation 的完整断言")
