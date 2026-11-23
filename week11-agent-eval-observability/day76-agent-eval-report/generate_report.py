"""Day 76 动手练习：30 任务 Agent 评估报告自动生成脚手架。

使用说明：
1. 完成下方带有 `# TODO:` 标记的数据加载、指标聚合、失败分类与 Markdown 渲染函数。
2. 先使用内置的 `build_demo_30_task_run()` 跑通整套报告生成流程，检查产出的 `EVALUATION_REPORT.md` 排版与数值。
3. 再将输入 JSON 替换为你真实 Research Agent 执行 30 个任务后汇总的评测数据文件，产出最终可展示报告。

运行方式：
    python generate_report.py
"""

from __future__ import annotations

import json
import math
from collections import Counter
from pathlib import Path
from typing import Any, Sequence


def compute_percentile(values: Sequence[float], p: float) -> float:
    """辅助分位数函数（可复用 Day 75 实现）。"""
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

    TODO:
    1. 解析 JSON，确认顶层包含 `metadata` 和 `tasks`（list）。
    2. 校验 `tasks` 非空，若任务数 < 30 打印警告提醒。
    3. 返回完整字典。
    """
    raise NotImplementedError("请在 Day 76 练习中实现 load_benchmark_run")


def aggregate_benchmark_metrics(run_data: dict[str, Any]) -> dict[str, Any]:
    """聚合 30 任务评测的全部核心维度指标。

    输入每条 task 字典预期包含字段（部分指标在异常或拒答题上可能为 None）：
        task_id, category, passed, status, failure_type, latency_sec,
        total_tokens, cost_usd, tool_calls,
        recall_at_5, precision_at_5, reciprocal_rank,
        relevance_score, faithfulness_score, correctness_score, citation_precision,
        query, answer_preview, failure_detail

    TODO:
    计算并返回包含以下键的统计字典：
    - overall: {
        total_tasks, passed_tasks, failed_tasks, error_tasks, pass_rate,
        total_cost_usd, avg_cost_usd, avg_tokens, avg_tool_calls,
        avg_latency_sec, p50_latency_sec, p95_latency_sec
      }
    - rag_metrics: {
        evaluated_count, avg_recall_at_5, avg_precision_at_5, mrr_at_5
      }
    - answer_quality: {
        avg_relevance, avg_faithfulness, avg_correctness, avg_citation_precision
      }
    - by_category: {
        category_name: {total, passed, pass_rate, avg_latency_sec, avg_cost_usd}
      }
    - failure_breakdown: [
        {"failure_type": str, "count": int, "share_of_failures": float}, ...
      ]  # 按 count 降序排列
    """
    # 提示：对可能为 None 的指标（如拒答题的 recall_at_5 或报错题的 relevance_score），使用 safe_mean() 过滤
    raise NotImplementedError("请在 Day 76 练习中实现 aggregate_benchmark_metrics")


def select_representative_failures(tasks: Sequence[dict[str, Any]], limit: int = 3) -> list[dict[str, Any]]:
    """挑选最多 `limit` 条最具代表性的失败案例用于写入报告 Case Study。

    TODO:
    优先挑选 `failure_type` 互不相同的失败任务（覆盖检索漏检、幻觉/引用错、超时等不同根因），
    若不足 `limit` 条再按顺序补足其他失败任务。
    """
    raise NotImplementedError("请在 Day 76 练习中实现 select_representative_failures")


def render_evaluation_markdown(run_data: dict[str, Any], stats: dict[str, Any]) -> str:
    """将实验配置、聚合指标、失败分类表和典型失败案例渲染为结构完整的 Markdown 评估报告。

    TODO:
    参照同目录下的 `evaluation_report_template.md`，生成包含以下章节的 Markdown 文本：
    1. 标题与实验配置元信息表（模型、日期、测试集、论文库规模等）
    2. 核心指标总览表（端到端成功率、RAG 指标、回答质量、成本与延迟）
    3. 分任务类别表现表（`通过数/总数`、通过率、平均耗时、平均成本）
    4. 失败类型分布表（按频次降序，含占比）
    5. 典型失败案例剖析（调用 `select_representative_failures` 展示前 3 条）
    6. 待人工补充的结论与优化建议占位区
    """
    raise NotImplementedError("请在 Day 76 练习中实现 render_evaluation_markdown")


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
