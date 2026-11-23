"""Day 72 动手练习：RAG 检索质量评估脚手架（Recall@K、MRR、Precision@K 与失败案例日志）。

使用说明：
1. 完成下方带有 `# TODO:` 标记的指标函数与批量评估逻辑。
2. 先运行内置示例数据集验证指标公式的正确性（含断言自检）。
3. 再接入你的本地论文知识库 Retriever 与 Day 71 构建的 30 任务测试集，输出真实检索评估表。

运行方式：
    python retrieval_eval.py
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Sequence


@dataclass
class RetrievalSample:
    """单条检索评测样本。"""

    task_id: str
    query: str
    relevant_doc_ids: list[str]
    retrieved_doc_ids: list[str]  # 按相关性从高到低排序的返回文档 ID（可能含重复 Chunk 对应的同文档 ID）


@dataclass
class FailureCase:
    """检索未完全召回的失败案例记录。"""

    task_id: str
    query: str
    k: int
    relevant_doc_ids: list[str]
    retrieved_top_k: list[str]
    missing_doc_ids: list[str]
    recall_at_k: float
    reciprocal_rank: float
    suspected_reason: str = ""  # 人工复盘后填写：如 术语失配 / Chunk断裂 / 同文档霸榜 / 需查询改写


@dataclass
class RetrievalSummary:
    """批量检索评估汇总结果。"""

    evaluated_queries: int
    skipped_empty_ground_truth: int
    metrics_by_k: dict[int, dict[str, float]] = field(default_factory=dict)
    failure_cases: list[FailureCase] = field(default_factory=list)


def deduplicate_preserve_order(doc_ids: Sequence[str]) -> list[str]:
    """保持原始排序对文档 ID 列表去重。

    TODO:
    例如输入 ["doc1", "doc2", "doc1", "doc3"] -> 返回 ["doc1", "doc2", "doc3"]。
    注意：不要使用 list(set(doc_ids))，因为它会打乱相关性排名顺序！
    """
    raise NotImplementedError("请在 Day 72 练习中实现 deduplicate_preserve_order")


def compute_recall_at_k(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询的文档级 Recall@K。

    公式：|dedup(retrieved)[:k] ∩ set(relevant)| / |set(relevant)|

    TODO:
    1. 若 k <= 0，抛出 ValueError。
    2. 将 relevant_doc_ids 转为集合；若为空集合，抛出 ValueError（调用方应预先过滤拒答题）。
    3. 对 retrieved_doc_ids 先调用 `deduplicate_preserve_order`，再截取前 k 个。
    4. 计算交集大小除以相关文档总数并返回 float。
    """
    raise NotImplementedError("请在 Day 72 练习中实现 compute_recall_at_k")


def compute_precision_at_k(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询的文档级 Precision@K。

    公式：|dedup(retrieved)[:k] ∩ set(relevant)| / k

    TODO:
    1. 若 k <= 0，抛出 ValueError。
    2. 对 retrieved_doc_ids 去重并截取前 k 个。
    3. 计算命中数量除以 k 并返回 float。
    """
    raise NotImplementedError("请在 Day 72 练习中实现 compute_precision_at_k")


def compute_reciprocal_rank(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询在 Top-K 内的 Reciprocal Rank（倒数排名）。

    规则：
    - 在去重后的前 k 个文档中，找到第一个属于 relevant_doc_ids 的文档位置 rank（从 1 开始计数）。
    - 若找到，返回 1.0 / rank；若前 k 个全未命中，返回 0.0。

    TODO:
    实现上述逻辑，并在 k <= 0 时抛出 ValueError。
    """
    raise NotImplementedError("请在 Day 72 练习中实现 compute_reciprocal_rank")


def compute_hit_rate_at_k(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询的 Hit@K（命中至少 1 篇相关文档返回 1.0，否则返回 0.0）。

    TODO:
    实现单条查询的 Hit@K 计算（k <= 0 时抛出 ValueError）。
    """
    raise NotImplementedError("请在 Day 72 练习中实现 compute_hit_rate_at_k")


def evaluate_retrieval_dataset(
    samples: Sequence[RetrievalSample],
    ks: Sequence[int] = (1, 3, 5),
    failure_check_k: int = 5,
) -> RetrievalSummary:
    """对整个查询集合计算多组 K 的平均指标，并收集检索失败案例。

    TODO:
    1. 过滤掉 `len(sample.relevant_doc_ids) == 0` 的样本并统计 `skipped_empty_ground_truth`。
    2. 对每个 k in ks，遍历有效样本分别计算：
       - recall_at_k
       - precision_at_k
       - mrr_at_k（各样本 reciprocal_rank 的均值）
       - hit_rate_at_k
       结果保留 4 位小数存入 `metrics_by_k[k]`。
    3. 对每个有效样本在 `failure_check_k` 下检查：
       如果 `recall < 1.0`，计算 `missing_doc_ids` 并构造 `FailureCase` 追加到 `failure_cases`。
    4. 返回 `RetrievalSummary`。
    """
    raise NotImplementedError("请在 Day 72 练习中实现 evaluate_retrieval_dataset")


def format_markdown_report(summary: RetrievalSummary, dataset_label: str = "论文知识库") -> str:
    """将检索评估汇总表与失败案例格式化为 Markdown 文本。

    TODO:
    生成包含以下两部分的 Markdown 字符串：
    1. 指标汇总表：列为 `K | Recall@K | Precision@K | MRR@K | Hit Rate@K`
    2. 失败案例清单表：列为 `Task ID | Query | Missing Docs | Recall@K | RR | 初步归因`
    """
    raise NotImplementedError("请在 Day 72 练习中实现 format_markdown_report")


def save_failure_cases(failure_cases: Sequence[FailureCase], output_path: Path) -> None:
    """将检索失败案例保存为 JSON 文件，便于后续人工归因和回归对比。"""
    payload = [asdict(case) for case in failure_cases]
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def build_demo_samples() -> list[RetrievalSample]:
    """构造一组模拟论文知识库检索样本（含同文档重复 Chunk、完全命中、部分漏检、完全漏检及拒答题）。"""
    return [
        RetrievalSample(
            task_id="T001",
            query="DeWave 使用了什么离散编码模块和公开数据集？",
            relevant_doc_ids=["paper_dewave_2023"],
            retrieved_doc_ids=["paper_dewave_2023", "paper_dewave_2023", "paper_zuco_2018", "paper_bart_2020", "paper_eeg_2022"],
        ),
        RetrievalSample(
            task_id="T002",
            query="对比 EEG-To-Text 与 DeWave 是否依赖眼动对齐",
            relevant_doc_ids=["paper_eeg_to_text_2022", "paper_dewave_2023"],
            retrieved_doc_ids=["paper_zuco_2018", "paper_dewave_2023", "paper_dewave_2023", "paper_eeg_to_text_2022", "paper_other_1"],
        ),
        RetrievalSample(
            task_id="T003",
            query="EEG-to-Text 中 Teacher Forcing 争议的代表性批评有哪些？",
            relevant_doc_ids=["paper_eeg_eval_critique_2024"],
            retrieved_doc_ids=["paper_eeg_to_text_2022", "paper_dewave_2023", "paper_zuco_2018", "paper_bart_2020", "paper_other_2"],
        ),
        RetrievalSample(
            task_id="T004",
            query="汇总多篇 EEG 语义解码代表作的跨被试泛化方案",
            relevant_doc_ids=["paper_eeg_to_text_2022", "paper_dewave_2023", "paper_eeg_eval_critique_2024"],
            retrieved_doc_ids=["paper_dewave_2023", "paper_other_1", "paper_eeg_to_text_2022", "paper_other_2", "paper_other_3"],
        ),
        RetrievalSample(
            task_id="T005",
            query="NeuroQuantum-2026 火星 EEG 解码 BLEU-4 得分是多少？",
            relevant_doc_ids=[],  # 边界拒答题：无标准相关文档，应被跳过
            retrieved_doc_ids=["paper_other_1", "paper_other_2"],
        ),
    ]


if __name__ == "__main__":
    demo_samples = build_demo_samples()
    summary = evaluate_retrieval_dataset(demo_samples, ks=(1, 3, 5), failure_check_k=5)

    # 基础手工验算校验（实现正确后以下断言应全部通过）
    assert summary.evaluated_queries == 4
    assert summary.skipped_empty_ground_truth == 1

    md_table = format_markdown_report(summary, dataset_label="Demo 论文知识库")
    print(md_table)

    out_dir = Path(__file__).parent
    save_failure_cases(summary.failure_cases, out_dir / "retrieval_failures.json")
    (out_dir / "retrieval_eval_table.md").write_text(md_table, encoding="utf-8")
    print(f"\n已保存失败案例日志与检索评估表至: {out_dir}")
