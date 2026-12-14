r"""Day 53（第 10 周）动手练习：30 任务 Agent 评估报告自动生成脚手架。

学习目标 / 业务背景：
    将 Day 49 ~ Day 52 产出的端到端任务通过率、RAG 检索指标、回答质量打分、引用精确率、
    Token 成本与延迟分位数整合为一份**可对外展示、可放入 GitHub 作品集与面试复盘**的结构化
    Markdown 评估报告（`EVALUATION_REPORT.md`）。核心难点在于妥善处理缺失值（如边界拒答题
    没有 RAG Recall、运行报错题没有回答质量分）以及挑选覆盖不同根因的典型失败案例。

前置依赖与运行方式：
    - 依赖：仅使用 Python 标准库（Python 3.10+）。
    - 参考模板：排版结构请对照同目录下的 `evaluation_report_template.md`。
    - 数据来源：同目录存在 `benchmark_run_30.json` 时优先加载真实数据；否则自动生成并使用
      `demo_benchmark_run_30.json` 跑通整套流水线。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week10-agent-eval-observability\day53-eval-report-review"
      python generate_report.py
      ```

任务清单（按推荐实现顺序）：
    1. `load_benchmark_run(json_path)`：读取并校验 30 任务综合评测 JSON 文件结构。
    2. `aggregate_benchmark_metrics(run_data)`：聚合全局指标、RAG 检索、回答质量、分类表现与失败类型分布。
    3. `select_representative_failures(tasks, limit=3)`：优先按不同 `failure_type` 挑选典型失败案例。
    4. `render_evaluation_markdown(run_data, stats)`：渲染包含 6 大章节的完整 Markdown 评估报告。

核心工具与函数参数速查（API Reference）：
    1. `collections.Counter(iterable: Iterable[T] | None = None)`
       - 常用方法：`counter.most_common(n: int | None = None) -> list[tuple[T, int]]`。
       - 用法：对所有失败任务的 `failure_type` 计数，`most_common()` 自动按频次从高到低排序，用于构建 `failure_breakdown`。
    2. `safe_mean(values: Sequence[float | int | None]) -> float | None`（本文件内置辅助函数）
       - 参数：允许包含 `None` 的数值序列（如拒答题的 `recall_at_5=None` 或超时题的 `relevance_score=None`）。
       - 返回：过滤 `None` 后的算术均值；若全部为 `None` 返回 `None`（绝不把 `None` 当成 `0` 误拉低指标！）。
    3. `compute_percentile(values: Sequence[float], p: float) -> float`（本文件内置辅助函数，同 Day 52）
       - 参数：`values` 延迟序列，`p` 为 `50` 或 `95`。
       - 返回：线性插值分位数；空列表安全返回 `0.0`。
    4. `Path.read_text(encoding="utf-8")` / `Path.write_text(data, encoding="utf-8")`
       - 注意：Windows 下必须显式传 `encoding="utf-8"`，否则中文报告写入或 JSON 读取易报错。
    5. `json.loads(s: str) -> Any` 与 `json.dumps(obj, ensure_ascii=False, indent=2) -> str`
       - 异常：JSON 格式损坏抛 `json.JSONDecodeError`。
    6. `dict.get(key: str, default: Any = None) -> Any`
       - 用法：在渲染 `metadata` 或可能为 `None` 的指标时安全取值，避免缺少某个非关键元信息字段导致 `KeyError`；
         格式化可空浮点数时注意先判 `val is None` 再执行 `f"{val:.4f}"`（对 `None` 做 `.4f` 会报 `TypeError`！）。
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Any, Sequence


def compute_percentile(values: Sequence[float], p: float) -> float:
    """辅助分位数函数（复用 Day 52 线性插值实现）。"""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = (len(ordered) - 1) * (p / 100.0)
    lo, hi = math.floor(idx), math.ceil(idx)
    if lo == hi:
        return float(ordered[lo])
    return float(ordered[lo] + (ordered[hi] - ordered[lo]) * (idx - lo))


def safe_mean(values: Sequence[float | int | None]) -> float | None:
    """过滤 None 后计算均值；若无有效值返回 None。"""
    valid = [float(v) for v in values if v is not None]
    if not valid:
        return None
    return sum(valid) / len(valid)


def load_benchmark_run(json_path: Path) -> dict[str, Any]:
    """读取并校验 30 任务综合评测 JSON 文件。

    Args:
        json_path (Path): 评测数据 JSON 文件路径，预期顶层为字典并包含 `"metadata"`（dict）和 `"tasks"`（list）。

    Returns:
        dict[str, Any]: 校验通过的完整评测数据字典。

    Raises:
        FileNotFoundError: 当 `json_path` 不存在时抛出。
        ValueError: 当顶层不是字典、缺少 `"metadata"` 或 `"tasks"` 键、`"tasks"` 不是列表或 `"tasks"` 为空列表时抛出。

    实现步骤与边界条件:
        1. 调用 `json.loads(json_path.read_text(encoding="utf-8"))` 解析数据。
        2. 校验顶层为 `dict`，`"metadata"` 是 `dict`，`"tasks"` 是非空 `list`；任一不满足则抛出 `ValueError`。
        3. 若 `len(data["tasks"]) < 30`，打印醒目的警告提示（不要抛错，便于小样本调试），最后返回 `data`。
    """
    # TODO: 实现评测 JSON 加载、顶层字段与非空校验以及不足 30 条时的警告提示
    raise NotImplementedError("请在 Day 53 练习中实现 load_benchmark_run")


def aggregate_benchmark_metrics(run_data: dict[str, Any]) -> dict[str, Any]:
    """聚合 30 任务评测的全部核心维度指标。

    输入 `run_data["tasks"]` 中每条 task 字典预期包含以下字段（部分指标在异常或拒答题上可能为 `None`）：
        `task_id`, `category`, `passed`, `status`, `failure_type`, `latency_sec`,
        `total_tokens`, `cost_usd`, `tool_calls`,
        `recall_at_5`, `precision_at_5`, `reciprocal_rank`,
        `relevance_score`, `faithfulness_score`, `correctness_score`, `citation_precision`,
        `query`, `answer_preview`, `failure_detail`

    Args:
        run_data (dict[str, Any]): `load_benchmark_run` 返回的评测数据字典。

    Returns:
        dict[str, Any]: 包含 5 大聚合区块的统计字典：
            - `"overall"`: `{total_tasks, passed_tasks, failed_tasks, error_tasks, pass_rate,
              total_cost_usd, avg_cost_usd, avg_tokens, avg_tool_calls,
              avg_latency_sec, p50_latency_sec, p95_latency_sec}`
            - `"rag_metrics"`: `{evaluated_count, avg_recall_at_5, avg_precision_at_5, mrr_at_5}`
            - `"answer_quality"`: `{avg_relevance, avg_faithfulness, avg_correctness, avg_citation_precision}`
            - `"by_category"`: `{category_name: {total, passed, pass_rate, avg_latency_sec, avg_cost_usd}}`
            - `"failure_breakdown"`: `[{"failure_type": str, "count": int, "share_of_failures": float}, ...]`
              （必须按 `count` 降序排列）

    Raises:
        ValueError: 若 `run_data.get("tasks")` 为空列表，可抛出 `ValueError` 或安全返回零值结构（推荐统一保护除零）。

    实现步骤与边界条件:
        1. 对整体状态计数：`passed_tasks`（`t["passed"]` 为 True）、`failed_tasks`（`t["status"] == "failed"`）、
           `error_tasks`（`t["status"] == "error"`）；`pass_rate = round(passed_tasks / total_tasks, 4)`。
        2. 延迟与成本：提取 `latency_sec` 列表调用 `compute_percentile(..., 50)` 与 `compute_percentile(..., 95)`。
        3. RAG 与回答质量指标：**必须使用 `safe_mean()` 过滤 `None`**（例如拒答题的 `recall_at_5` 为 `None`，
           超时题的 `relevance_score` 为 `None`），并统计 `recall_at_5 is not None` 的条数作为 `evaluated_count`。
        4. 按 `category` 分组计算各分类的 `total`、`passed`、`pass_rate`、`avg_latency_sec`、`avg_cost_usd`。
        5. 收集所有未通过任务（`not t.get("passed")`）的 `failure_type or "unknown"`，使用 `Counter(...).most_common()`
           生成降序 `failure_breakdown`，其中 `share_of_failures = round(count / total_failures, 4)`。
    """
    # TODO: 实现全局、RAG、回答质量、分类表现与失败类型降序统计聚合
    # 提示：对可能为 None 的指标（如拒答题的 recall_at_5 或报错题的 relevance_score），使用 safe_mean() 过滤
    raise NotImplementedError("请在 Day 53 练习中实现 aggregate_benchmark_metrics")


def select_representative_failures(tasks: Sequence[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
    """挑选最多 `limit` 条最具代表性的失败案例用于写入报告 Case Study。

    Args:
        tasks (Sequence[dict[str, Any]]): 全部任务结果字典序列。
        limit (int, optional): 最多挑选的案例数量，默认 `3`（若 `<= 0` 返回空列表）。

    Returns:
        list[dict[str, Any]]: 挑选出的失败任务字典列表（长度 `<= limit`）。

    Raises:
        无。

    实现步骤与边界条件:
        1. 先过滤出所有未通过任务：`failed_tasks = [t for t in tasks if not t.get("passed")]`。
        2. 第一轮（多样性优先）：维护 `seen_types: set[str]`，按顺序遍历 `failed_tasks`，
           将每个尚未出现过的 `failure_type` 的首条失败任务选入 `selected`，直到达到 `limit`。
        3. 第二轮（顺序补足）：若第一轮选完仍不足 `limit` 条，从剩余未入选的失败任务中按原顺序补齐至 `limit` 条。
        4. 边界：全部任务均通过时返回 `[]`；失败总数少于 `limit` 时返回全部失败任务。
    """
    # TODO: 实现优先按 failure_type 去重、不足再顺序补足的典型失败案例筛选
    raise NotImplementedError("请在 Day 53 练习中实现 select_representative_failures")


def render_evaluation_markdown(run_data: dict[str, Any], stats: dict[str, Any]) -> str:
    """将实验配置、聚合指标、失败分类表和典型失败案例渲染为结构完整的 Markdown 评估报告。

    Args:
        run_data (dict[str, Any]): 原始评测数据（含 `"metadata"` 和 `"tasks"`）。
        stats (dict[str, Any]): `aggregate_benchmark_metrics(run_data)` 返回的统计字典。

    Returns:
        str: 结构清晰、可直接保存为 `EVALUATION_REPORT.md` 的完整 Markdown 文档字符串。

    Raises:
        无（应对可能为 `None` 的指标值提供兜底显示如 `"N/A"`，避免格式化 `None` 抛出 `TypeError`）。

    实现步骤与边界条件:
        请参照同目录下的 `evaluation_report_template.md`，依次渲染以下 6 个章节：
        1. **标题与实验配置元信息表**：展示 `project_name`、`run_version`、`eval_date`、`llm_model`、
           `embedding_model`、`dataset_name`、`knowledge_base_docs`、`top_k`。
        2. **核心指标总览表**：端到端通过率（如 `23/30 (76.67%)`）、RAG 指标（Recall@5 / Precision@5 / MRR@5）、
           回答质量（Relevance / Faithfulness / Correctness / Citation Precision）、成本与延迟（Mean / P50 / P95）。
        3. **分任务类别表现表**：列含类别、`通过数/总数`、通过率、平均耗时、平均成本。
        4. **失败类型分布表**：按 `stats["failure_breakdown"]` 降序展示失败类型、次数与占总失败比例。
        5. **典型失败案例剖析**：调用 `select_representative_failures(run_data["tasks"], limit=3)`，
           逐条展示 `task_id`、`category`、`failure_type`、`query`、`failure_detail` 与 `answer_preview`。
        6. **结论与下一版优化建议占位区**：留出待人工补充根因洞察与 V2 优化计划的结构化模板段落。
    """
    # TODO: 参照 evaluation_report_template.md 渲染完整 6 章节 Markdown 评估报告
    raise NotImplementedError("请在 Day 53 练习中实现 render_evaluation_markdown")


def build_demo_30_task_run() -> dict[str, Any]:
    """构造一份包含 30 条真实感数据的模拟评测结果，便于先验证报告生成脚本。"""
    categories = (
        ["single_paper_fact"] * 6
        + ["cross_paper_compare"] * 8
        + ["tool_search_hybrid"] * 6
        + ["deep_synthesis"] * 5
        + ["boundary_unanswerable"] * 5
    )
    failure_plan: dict[int, tuple[str, str]] = {
        7: ("retrieval_miss", "跨论文对比中第二篇论文未进入 Top-5 召回窗口"),
        11: ("incomplete_synthesis", "对比表格遗漏了实验数据集规模维度"),
        15: ("tool_error_or_timeout", "外部 web_search 接口 15s 超时触发降级"),
        18: ("invalid_citation", "回答中引用了未检索到的虚拟编号 [paper_99]"),
        22: ("hallucination", "综合报告中编造了上下文未出现的 BLEU-4 数值 41.2%"),
        24: ("retrieval_miss", "中文专业术语查询与英文论文标题向量相似度偏低"),
        28: ("failed_abstention", "知识库不存在相关实验，Agent 仍推测给出近似结论"),
    }

    tasks: list[dict[str, Any]] = []
    for idx, cat in enumerate(categories, start=1):
        is_abstain = cat == "boundary_unanswerable"
        failed_info = failure_plan.get(idx)
        passed = failed_info is None
        status = "passed" if passed else ("error" if failed_info[0] == "tool_error_or_timeout" else "failed")

        base_latency = {
            "single_paper_fact": 4.2,
            "cross_paper_compare": 9.5,
            "tool_search_hybrid": 12.8,
            "deep_synthesis": 19.6,
            "boundary_unanswerable": 3.8,
        }[cat]
        latency = round(base_latency + (idx % 4) * 0.7 + (8.0 if status == "error" else 0.0), 2)
        tokens = int(base_latency * 380)
        cost_usd = round(tokens / 1_000_000 * 0.35, 6)

        tasks.append(
            {
                "task_id": f"T{idx:03d}",
                "category": cat,
                "query": f"[Demo {cat}] 研究测试任务 #{idx:02d}",
                "passed": passed,
                "status": status,
                "failure_type": None if passed else failed_info[0],
                "failure_detail": "" if passed else failed_info[1],
                "latency_sec": latency,
                "total_tokens": tokens,
                "cost_usd": cost_usd,
                "tool_calls": 1 if cat in ("single_paper_fact", "boundary_unanswerable") else 3,
                "recall_at_5": None if is_abstain else (0.4 if (failed_info and failed_info[0] == "retrieval_miss") else 1.0),
                "precision_at_5": None if is_abstain else (0.2 if (failed_info and failed_info[0] == "retrieval_miss") else 0.4),
                "reciprocal_rank": None if is_abstain else (0.25 if (failed_info and failed_info[0] == "retrieval_miss") else 0.85),
                "relevance_score": None if status == "error" else (5 if passed else 3),
                "faithfulness_score": None if status == "error" else (5 if passed else (2 if failed_info[0] == "hallucination" else 4)),
                "correctness_score": None if status == "error" else (5 if passed else 2),
                "citation_precision": None if (is_abstain or status == "error") else (0.5 if (failed_info and failed_info[0] == "invalid_citation") else 1.0),
                "answer_preview": "模拟 Agent 回答摘要（接入真实评测 JSON 后将显示实际输出前 150 字）。",
            }
        )

    return {
        "metadata": {
            "project_name": "Research Agent (EEG Semantic Decoding)",
            "run_version": "v1.0-demo",
            "eval_date": "2027-02-06",
            "llm_model": "gpt-4o-mini",
            "embedding_model": "text-embedding-3-small",
            "dataset_name": "eval_dataset_30.json",
            "knowledge_base_docs": 15,
            "top_k": 5,
        },
        "tasks": tasks,
    }


if __name__ == "__main__":
    base_dir = Path(__file__).parent
    real_input = base_dir / "benchmark_run_30.json"

    if real_input.exists():
        run_payload = load_benchmark_run(real_input)
        print(f"已加载真实 30 任务评测数据: {real_input.name}")
    else:
        demo_path = base_dir / "demo_benchmark_run_30.json"
        demo_path.write_text(json.dumps(build_demo_30_task_run(), ensure_ascii=False, indent=2), encoding="utf-8")
        run_payload = load_benchmark_run(demo_path)
        print(f"未检测到 {real_input.name}，已使用模拟 30 任务数据: {demo_path.name}")

    stats = aggregate_benchmark_metrics(run_payload)
    report_md = render_evaluation_markdown(run_payload, stats)

    out_md = base_dir / "EVALUATION_REPORT.md"
    out_md.write_text(report_md, encoding="utf-8")
    print(f"评估报告已生成: {out_md}")
