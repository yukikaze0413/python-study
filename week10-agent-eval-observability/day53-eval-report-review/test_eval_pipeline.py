r"""Day 53（第 10 周）验收测试脚手架：基于 pytest 端到端验证第 10 周评估与可观测流水线。

学习目标 / 业务背景：
    作为第 10 周（Day 49 ~ Day 53）的收官验收套件，本测试文件通过 `importlib.util` 动态加载
    本周各目录中的 6 个核心模块，要求你编写高信号量的自动化回归断言，确保数据集、RAG 指标、
    回答质量与引用核查、链路追踪、成本延迟统计以及 30 任务报告生成全链路正确无误。

前置依赖与运行方式：
    - 依赖：`pip install pytest`（已安装则直接运行）。
    - 前置条件：先完成 Day 49 ~ Day 53 各练习文件中的 `# TODO:` 实现，再逐个补全下方 6 个测试函数的断言并移除 `pytest.skip(...)`。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week10-agent-eval-observability\day53-eval-report-review"
      pytest -v test_eval_pipeline.py
      ```

任务清单（按模块顺序补全断言并移除 pytest.skip）：
    1. `test_day71_dataset_and_runner`：验收 Day 49 `eval_runner.py` 与 30 任务测试集完整性。
    2. `test_day72_rag_metrics_accuracy_and_dedup`：验收 Day 50 `retrieval_eval.py` 去重与 Recall/Precision/MRR 公式。
    3. `test_day73_answer_eval_and_citation_verification`：验收 Day 50 `answer_eval.py` 引用核查与三维度评分。
    4. `test_day74_trace_collector_spans_and_error_capture`：验收 Day 51 `tracing_lab.py` 嵌套 Trace 与异常捕获。
    5. `test_day75_cost_and_latency_tracker`：验收 Day 52 `cost_latency_tracker.py` 成本、异常校验、瓶颈与分位数。
    6. `test_day76_report_generation`：验收 Day 53 `generate_report.py` 指标聚合与 Markdown 报告渲染。

核心工具与函数参数速查（API Reference）：
    1. `importlib.util.spec_from_file_location(name: str, location: str | Path) -> ModuleSpec | None`
       - 作用：按文件路径动态创建模块加载规格，专门用于加载带连字符目录（如 `day49-agent-eval-basics`）中的 `.py` 文件。
       - 配合流程：`spec = spec_from_file_location(...)` -> `mod = module_from_spec(spec)` -> `sys.modules[name] = mod` -> `spec.loader.exec_module(mod)`。
       - 注意：必须先注册 `sys.modules[name] = mod` 再 `exec_module`，否则 Python 3.12+/3.14 中带 `from __future__ import annotations` 的 `@dataclass` 会因找不到 `cls.__module__` 报错；且被测模块应把脚本入口放在 `if __name__ == "__main__":` 内。
    2. `pytest.approx(expected: float, rel: float | None = 1e-6, abs: float | None = 1e-12)`
       - 作用：浮点数近似相等断言（如 `assert cost == pytest.approx(0.75, rel=1e-6)`），避免二进制浮点误差导致假失败。
    3. `pytest.raises(expected_exception: type[BaseException], *, match: str | Pattern | None = None)`
       - 用法：`with pytest.raises(ValueError): estimate_llm_cost_usd("gpt-4o-mini", -1, 100)`。
       - 作用：断言被测代码必然抛出指定异常；若未抛异常或抛出其他类型异常，测试立即失败。
    4. `pytest.skip(reason: str = "")`
       - 作用：临时跳过尚未补全的测试用例；**补全断言后务必删除本行**，否则验收时呈 SKIPPED 而非 PASSED！
    5. `tmp_path: pathlib.Path`（pytest 内置 Fixture）
       - 作用：为单个测试函数自动创建独立的临时目录并在测试结束后清理，非常适合写入临时 JSON 而不污染工作区。
    6. `hasattr(obj: object, name: str) -> bool`
       - 作用：检查动态加载的模块是否导出了预期函数或类。
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

WEEK10_ROOT = Path(__file__).resolve().parent.parent


def _load_module(relative_file: str, module_name: str) -> ModuleType:
    """按路径加载带连字符目录中的 Python 模块，避免非法包名导致无法直接 import。"""
    target_path = WEEK10_ROOT / relative_file
    assert target_path.exists(), f"未找到模块文件: {target_path}"
    spec = importlib.util.spec_from_file_location(module_name, target_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_day71_dataset_and_runner() -> None:
    """验收 1（Day 49）：检查 30 任务测试集完整性与自动化评测 Runner。

    Args:
        无。

    Returns:
        None

    Raises:
        AssertionError: 当测试集任务数、唯一性、分类覆盖度或单任务评测结果不满足要求时由 `assert` 触发。

    实现步骤与边界条件:
        1. 已加载 `day49-agent-eval-basics/eval_runner.py`。
        2. 定位 `WEEK10_ROOT / "day49-agent-eval-basics/eval_dataset_30.json"`（若尚未创建可先用模板校验函数逻辑，
           但正式验收前必须确保 `eval_dataset_30.json` 存在）：
           - 调用 `day49.load_eval_dataset(dataset_path)`；
           - 断言 `len(tasks) >= 30`、所有 `t.task_id` 唯一（`len({t.task_id for t in tasks}) == len(tasks)`）、
             且 `len({t.category for t in tasks}) >= 4`。
        3. 使用 `day49.evaluate_single_task(tasks[0], day49.mock_research_agent)` 执行单条评测，
           断言返回对象类型为 `day49.TaskEvalResult`、`status in {"passed", "failed", "error"}` 且 `latency_sec >= 0`。
        4. 补全后删除下方 `pytest.skip(...)`。
    """
    day49 = _load_module("day49-agent-eval-basics/eval_runner.py", "day49_eval_runner")
    assert hasattr(day49, "load_eval_dataset")
    assert hasattr(day49, "evaluate_single_task")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 53 验收时补全 test_day71_dataset_and_runner 的完整断言")


def test_day72_rag_metrics_accuracy_and_dedup() -> None:
    """验收 2（Day 50 检索评估）：验证 Recall@K、Precision@K、MRR 计算准确性与文档级去重。

    Args:
        无。

    Returns:
        None

    Raises:
        AssertionError: 当指标数值与手工验算不符、未去重、或未跳过空标注拒答题时触发。

    实现步骤与边界条件:
        1. 已加载 `day50-rag-and-answer-eval/retrieval_eval.py`。
        2. 构造含同文档重复 Chunk 的测试样本：
           `retrieved = ["doc_a", "doc_a", "doc_b", "doc_c"]`，`relevant = ["doc_a", "doc_c"]`。
        3. 使用 `pytest.approx(...)` 断言：
           - `compute_recall_at_k(retrieved, relevant, k=2) == pytest.approx(0.5)`（去重后前 2 个为 `doc_a, doc_b`）
           - `compute_recall_at_k(retrieved, relevant, k=3) == pytest.approx(1.0)`（去重后前 3 个为 `doc_a, doc_b, doc_c`）
           - `compute_precision_at_k(retrieved, relevant, k=2) == pytest.approx(0.5)`
           - `compute_reciprocal_rank(retrieved, relevant, k=3) == pytest.approx(1.0)`
        4. 调用 `evaluate_retrieval_dataset(day50_ret.build_demo_samples(), ks=(1, 3, 5), failure_check_k=5)`，
           断言 `summary.evaluated_queries == 4`、`summary.skipped_empty_ground_truth == 1` 且 `len(summary.failure_cases) >= 1`。
        5. 补全后删除下方 `pytest.skip(...)`。
    """
    day50_ret = _load_module("day50-rag-and-answer-eval/retrieval_eval.py", "day50_retrieval_eval")
    assert hasattr(day50_ret, "compute_recall_at_k")
    assert hasattr(day50_ret, "compute_reciprocal_rank")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 53 验收时补全 test_day72_rag_metrics_accuracy_and_dedup 的完整断言")


def test_day73_answer_eval_and_citation_verification() -> None:
    """验收 3（Day 50 回答评估）：验证回答质量评分流程与引用准确性核查能精准拦截伪造引用。

    Args:
        无。

    Returns:
        None

    Raises:
        AssertionError: 当引用拦截漏报/误报，或三维度评分与错误标签不符合预期时触发。

    实现步骤与边界条件:
        1. 已加载 `day50-rag-and-answer-eval/answer_eval.py`。
        2. 验证 `verify_citations` 的 3 种典型场景：
           - 合法引用 `[paper_dewave_2023]` 且存在于 `retrieved_contexts` -> `passed_citation_check is True` 且 `citation_precision == pytest.approx(1.0)`；
           - 包含伪造引用 `[paper_fake_999]` -> `"paper_fake_999" in res.invalid_citations` 且 `passed_citation_check is False`；
           - 包含 Markdown 链接 `[论文主页](https://example.com)` -> 不应被误提取到 `invalid_citations`。
        3. 使用 `mock_judge_llm` 对 `build_demo_samples()` 调用 `evaluate_answer_sample`，
           断言三项得分均在 `1 <= score <= 5` 范围内，且伪造引用样本的 `error_tags` 包含 `"invalid_citation"`、漏引用样本包含 `"missing_citation"`。
        4. 补全后删除下方 `pytest.skip(...)`。
    """
    day50_ans = _load_module("day50-rag-and-answer-eval/answer_eval.py", "day50_answer_eval")
    assert hasattr(day50_ans, "verify_citations")
    assert hasattr(day50_ans, "evaluate_answer_sample")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 53 验收时补全 test_day73_answer_eval_and_citation_verification 的完整断言")


def test_day74_trace_collector_spans_and_error_capture() -> None:
    """验收 4（Day 51 链路追踪）：验证 Trace / Span / Generation 嵌套追踪与异常错误捕获。

    Args:
        无。

    Returns:
        None

    Raises:
        AssertionError: 当 Trace 数量、嵌套父子关系、ERROR 节点标记或树状渲染不满足预期时触发。

    实现步骤与边界条件:
        1. 已加载 `day51-langfuse-tracing/tracing_lab.py`。
        2. 创建纯本地追踪器 `collector = day51.TraceCollector(enable_langfuse=False)`，
           分别以 `simulate_web_error=False` 与 `simulate_web_error=True` 运行两次 `run_traced_research_agent`。
        3. 断言：
           - `len(collector.traces) == 2`；
           - 正常 Trace 中包含至少 1 个 `obs_type == "generation"` 和 1 个 `obs_type == "span"`，
             且至少存在 1 个 `parent_id is not None` 的嵌套节点；
           - 异常降级 Trace 中存在至少 1 个 `level == "ERROR"` 且 `status_message` 非空的 Observation；
           - `day51.render_trace_tree(collector.traces[0])` 返回非空字符串且包含节点名称。
        4. 补全后删除下方 `pytest.skip(...)`。
    """
    day51 = _load_module("day51-langfuse-tracing/tracing_lab.py", "day51_tracing_lab")
    assert hasattr(day51, "TraceCollector")
    assert hasattr(day51, "run_traced_research_agent")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 53 验收时补全 test_day74_trace_collector_spans_and_error_capture 的完整断言")


def test_day75_cost_and_latency_tracker() -> None:
    """验收 5（Day 52 成本与延迟）：验证 Token 成本计算、非法输入校验、瓶颈定位与分位数统计。

    Args:
        无。

    Returns:
        None

    Raises:
        AssertionError: 当费用估算、异常抛出、最慢步骤识别或分位数计算不准确时触发。

    实现步骤与边界条件:
        1. 已加载 `day52-token-cost-latency/cost_latency_tracker.py`。
        2. 断言 `day52.estimate_llm_cost_usd("gpt-4o-mini", input_tokens=1_000_000, output_tokens=1_000_000) == pytest.approx(0.75, rel=1e-6)`。
        3. 使用 `with pytest.raises(ValueError):` 验证负数 Token 与 `cached_input_tokens > input_tokens` 均会抛出 `ValueError`。
        4. 实例化 `day52.TaskMetricsTracker("T_TEST", "deep_synthesis")`，记录 2 次 LLM 调用和 2 次工具调用（令某一步明显最慢），
           调用 `build_summary()` 断言 `bottleneck_step` 精确指向最耗时步骤且 `0.0 < bottleneck_ratio <= 1.0`。
        5. 断言 `day52.compute_percentile([1.0, 2.0, 3.0, 4.0, 5.0], 50) == pytest.approx(3.0)`。
        6. 补全后删除下方 `pytest.skip(...)`。
    """
    day52 = _load_module("day52-token-cost-latency/cost_latency_tracker.py", "day52_cost_latency")
    assert hasattr(day52, "estimate_llm_cost_usd")
    assert hasattr(day52, "TaskMetricsTracker")
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 53 验收时补全 test_day75_cost_and_latency_tracker 的完整断言")


def test_day76_report_generation(tmp_path: Path) -> None:
    """验收 6（Day 53 报告生成）：验证 30 任务评估结果聚合与 Markdown 报告生成。

    Args:
        tmp_path (Path): pytest 内置临时目录 Fixture，用于安全写入测试 JSON 文件。

    Returns:
        None

    Raises:
        AssertionError: 当聚合任务数、通过率范围、失败类型降序或报告关键内容缺失时触发。

    实现步骤与边界条件:
        1. 已加载 `day53-eval-report-review/generate_report.py`。
        2. 调用 `demo = day53.build_demo_30_task_run()`，写入 `run_file = tmp_path / "run.json"`（注意 `encoding="utf-8"`），
           再调用 `loaded = day53.load_benchmark_run(run_file)`。
        3. 调用 `stats = day53.aggregate_benchmark_metrics(loaded)`，断言：
           - `stats["overall"]["total_tasks"] == 30`；
           - `0.0 <= stats["overall"]["pass_rate"] <= 1.0`；
           - `stats["failure_breakdown"]` 非空，且相邻元素的 `count` 满足降序排列。
        4. 调用 `md = day53.render_evaluation_markdown(loaded, stats)`，断言返回非空字符串并包含核心章节标题与项目名/指标数据。
        5. 补全后删除下方 `pytest.skip(...)`。
    """
    day53 = _load_module("day53-eval-report-review/generate_report.py", "day53_generate_report")
    assert hasattr(day53, "aggregate_benchmark_metrics")
    assert hasattr(day53, "render_evaluation_markdown")
    _ = json.dumps({"tmp_dir": str(tmp_path)})
    # TODO: 补充完整断言逻辑（移除下方 pytest.skip）
    pytest.skip("请在 Day 53 验收时补全 test_day76_report_generation 的完整断言")
