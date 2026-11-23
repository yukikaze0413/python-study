"""Day 55 练习脚手架：RAG 检索与生成量化评估（Recall@K、Hit@K、MRR 与批测工具）。

运行方式：
    python eval_metrics.py

完成所有 TODO 后，本脚本将：
1. 通过内置单元测试验证 Recall@K、Hit@K、MRR 计算的数学正确性；
2. 加载 20 题评测集（eval_questions.json 或模板文件）；
3. 支持基于 Chunk ID 匹配与基于证据关键词（跨 Chunk Size 对比）两种真值判定方式；
4. 批量评估 Dense vs BM25 vs Hybrid (RRF) 的检索指标并导出评测结果 JSON。
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

WEEK_DIR = Path(__file__).resolve().parent.parent
for sub in (
    "day50-rag-fundamentals",
    "day51-embeddings-similarity",
    "day54-rag-optimization",
):
    p = str(WEEK_DIR / sub)
    if p not in sys.path:
        sys.path.insert(0, p)


@dataclass
class PerQueryEval:
    """单题检索评估明细。"""

    question_id: str
    category: str
    question: str
    retrieved_ids: list[str]
    relevant_ids: list[str]
    recall_at_k: dict[int, float]
    hit_at_k: dict[int, float]
    reciprocal_rank: float


def deduplicate_preserve_order(items: list[str]) -> list[str]:
    """列表去重并保持原有顺序（用于防止重复 chunk_id 污染 Recall/MRR）。"""
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def compute_recall_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int,
) -> float:
    """计算单题的 Recall@K = |Top-K ∩ Relevant| / |Relevant|。

    Args:
        retrieved_ids: 检索器按排名返回的 chunk_id 列表。
        relevant_ids: 标准答案相关的非空 chunk_id 集合。
        k: 截断位置 K（必须 >= 1）。

    Returns:
        [0.0, 1.0] 范围内的召回率。

    Raises:
        ValueError: 当 k < 1 或 relevant_ids 为空时抛出。
    """
    # TODO: 实现单题 Recall@K 计算
    # 提示：
    # 1. 校验 k >= 1 且 len(relevant_ids) > 0
    # 2. 先用 deduplicate_preserve_order(retrieved_ids)[:k] 取前 k 个不重复 ID
    # 3. 计算命中交集大小 / len(relevant_ids)
    raise NotImplementedError("请在 compute_recall_at_k 中实现 Recall@K")


def compute_hit_at_k(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int,
) -> float:
    """计算单题的 Hit@K：Top-K 内至少命中一个相关文档返回 1.0，否则返回 0.0。"""
    # TODO: 实现单题 Hit@K 计算
    raise NotImplementedError("请在 compute_hit_at_k 中实现 Hit@K")


def compute_reciprocal_rank(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int,
) -> float:
    """计算单题在 Top-K 内的倒数排名（Reciprocal Rank）。

    若第一个命中的相关文档位于第 rank 位（1-based），返回 1.0 / rank；否则返回 0.0。
    """
    # TODO: 实现单题 Reciprocal Rank 计算
    # 提示：
    # 1. 校验 k >= 1 且 len(relevant_ids) > 0
    # 2. 对去重后的 top_k = deduplicate_preserve_order(retrieved_ids)[:k] 遍历 enumerate(..., start=1)
    # 3. 遇到第一个 cid in relevant_ids 时立即返回 1.0 / rank
    # 4. 循环结束仍未命中返回 0.0
    raise NotImplementedError("请在 compute_reciprocal_rank 中实现 RR")


def resolve_relevant_chunk_ids(
    eval_item: dict[str, Any],
    chunks: list[dict[str, Any]],
) -> set[str]:
    """获取某题的相关 chunk_id 集合。

    优先使用评测集中手工标注的 relevant_chunk_ids；
    若列表为空但提供了 expected_evidence_keywords（例如切换了 Chunk Size 时），
    则自动匹配同时包含这些证据关键词的切片作为相关集合。
    """
    # TODO: 实现相关切片解析逻辑
    # 提示：
    # 1. 若 not eval_item.get("answerable", True): 返回 set()
    # 2. 若 eval_item.get("relevant_chunk_ids") 非空且均存在于当前 chunks 中，直接返回 set(...)
    # 3. 否则读取 keywords = [kw.lower() for kw in eval_item.get("expected_evidence_keywords", []) if kw.strip()]
    #    匹配正文小写后包含所有 keywords（或至少一个，可按你的标注约定清晰注释）的 chunk_id
    raise NotImplementedError("请在 resolve_relevant_chunk_ids 中实现相关切片解析")


def evaluate_retrieval_run(
    eval_items: list[dict[str, Any]],
    predictions: dict[str, list[str]],
    chunks: list[dict[str, Any]],
    ks: tuple[int, ...] = (1, 3, 5),
) -> dict[str, Any]:
    """对整份测试集汇总计算 Recall@K、Hit@K、MRR，并返回逐题明细与漏检列表。

    Args:
        eval_items: 评测题目列表。
        predictions: {question_id: [retrieved_chunk_id_1, ...]} 映射。
        chunks: 当前使用的文档切片列表。
        ks: 需要统计的 K 值元组，例如 (1, 3, 5)。

    Returns:
        包含 summary、per_query 和 missed_questions 的字典。
    """
    # TODO: 实现全量评测汇总
    # 提示：
    # 1. 仅对 answerable=True 且 relevant_ids 非空的题目计算检索指标（并统计跳过题数）
    # 2. 对每道题调用 compute_recall_at_k, compute_hit_at_k, compute_reciprocal_rank(..., k=max(ks))
    # 3. 汇总平均 Recall@k、平均 Hit@k、MRR@max(ks)
    # 4. 收集 Recall@max(ks) == 0 的题目作为 missed_questions 方便排查 Bad Case
    raise NotImplementedError("请在 evaluate_retrieval_run 中实现批量评估汇总")


def check_abstention(answer: str, is_grounded: bool) -> bool:
    """简单启发式判断模型对不可回答问题是否诚实拒答。"""
    if not is_grounded:
        return True
    refusal_markers = (
        "无法回答",
        "未提及",
        "没有提供",
        "不包含该信息",
        "cannot answer",
        "not mentioned",
        "does not contain",
        "insufficient information",
    )
    lowered = answer.lower()
    return any(marker in lowered for marker in refusal_markers)


def load_eval_dataset(path: Path) -> list[dict[str, Any]]:
    """加载 JSON 评测集文件。"""
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, dict) and "questions" in data:
        return list(data["questions"])
    if isinstance(data, list):
        return data
    raise ValueError(f"无法识别的评测集格式: {path}")


def _run_unit_tests() -> None:
    """内置数学断言：先确保指标函数 100% 准确，再跑论文检索实验。"""
    relevant = {"A", "B"}
    retrieved = ["X", "B", "Y", "A", "Z"]

    assert abs(compute_recall_at_k(retrieved, relevant, k=1) - 0.0) < 1e-9
    assert abs(compute_recall_at_k(retrieved, relevant, k=3) - 0.5) < 1e-9
    assert abs(compute_recall_at_k(retrieved, relevant, k=5) - 1.0) < 1e-9

    assert abs(compute_hit_at_k(retrieved, relevant, k=1) - 0.0) < 1e-9
    assert abs(compute_hit_at_k(retrieved, relevant, k=3) - 1.0) < 1e-9

    # 第一个相关文档 B 在第 2 位 -> RR = 1/2 = 0.5
    assert abs(compute_reciprocal_rank(retrieved, relevant, k=5) - 0.5) < 1e-9
    assert abs(compute_reciprocal_rank(["X", "Y", "Z"], relevant, k=3) - 0.0) < 1e-9
    print("[PASS] Recall@K、Hit@K、MRR 单元测试全部通过！")


def _run_benchmark() -> None:
    """对比 Dense / BM25 / Hybrid RRF 在当前评测集上的量化指标。"""
    _run_unit_tests()

    # 优先读取你完善后的 eval_questions.json，否则回退读取模板文件
    custom_eval = Path(__file__).parent / "eval_questions.json"
    template_eval = Path(__file__).parent / "eval_questions_template.json"
    eval_path = custom_eval if custom_eval.exists() else template_eval

    items = load_eval_dataset(eval_path)
    active_items = [
        it for it in items if not str(it.get("question", "")).startswith("TODO:")
    ]
    print(f"加载评测集: {eval_path.name} (总条目 {len(items)}，已填写有效题 {len(active_items)})")

    if not active_items:
        print("尚未填写任何有效测试题，请先完善 eval_questions.json！")
        return

    from chunker import chunk_document, load_text_document
    from embeddings_lab import build_embedder_from_env
    from rag_tuning import BM25Retriever, DenseRetriever, reciprocal_rank_fusion

    sample_path = (
        WEEK_DIR / "day50-rag-fundamentals" / "sample_papers" / "eeg_decoding_overview.txt"
    )
    doc = load_text_document(sample_path)
    chunks = [
        {"chunk_id": c.chunk_id, "text": c.text, "metadata": c.metadata}
        for c in chunk_document(doc, chunk_size=500, chunk_overlap=80)
    ]

    embedder = build_embedder_from_env()
    dense = DenseRetriever(chunks, embedder)
    bm25 = BM25Retriever(chunks)

    preds_dense: dict[str, list[str]] = {}
    preds_bm25: dict[str, list[str]] = {}
    preds_hybrid: dict[str, list[str]] = {}

    for item in active_items:
        qid = item["id"]
        q = item["question"]
        d_hits = dense.search(q, top_k=10)
        b_hits = bm25.search(q, top_k=10)
        h_hits = reciprocal_rank_fusion([d_hits, b_hits], k=60, top_k=10)
        preds_dense[qid] = [c.chunk_id for c in d_hits]
        preds_bm25[qid] = [c.chunk_id for c in b_hits]
        preds_hybrid[qid] = [c.chunk_id for c in h_hits]

    reports: dict[str, Any] = {}
    for name, preds in (
        ("Dense Only", preds_dense),
        ("BM25 Only", preds_bm25),
        ("Hybrid (RRF)", preds_hybrid),
    ):
        report = evaluate_retrieval_run(active_items, preds, chunks, ks=(1, 3, 5))
        reports[name] = report
        print(f"\n=== {name} ===")
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))

    out_dir = Path(__file__).parent / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "retrieval_eval_results.json"
    with out_file.open("w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=2, default=asdict)
    print(f"\n完整评测结果已保存到: {out_file}")


if __name__ == "__main__":
    _run_benchmark()
