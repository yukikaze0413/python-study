"""Day 38（第 7 周）动手练习：RAG 检索与生成量化评估（Recall@K、Hit@K、MRR 与批测工具）。

================================================================================
一、学习目标与业务背景
================================================================================
“感觉改完之后回答好像更好了”是 RAG 工程优化的大忌。没有离线量化评测集与核心指标，
就无法科学判断调整 `chunk_size`、引入 BM25 或加入 Reranker 究竟是正向提升还是
暗中退化。本练习作为第 7 周 RAG 模块的收官验收，带你亲手实现信息检索三大核心指标
（Recall@K、Hit@K、MRR）、支持跨切分粒度的证据关键词真值解析，以及一键批量对比
Dense vs BM25 vs Hybrid (RRF) 并输出 Bad Case 清单的完整评测脚本。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 前置任务：请先完成：
   - Day 34 `../day34-rag-chunking-embeddings/chunker.py` 与 `embeddings_lab.py`
   - Day 37 `../day37-rag-optimization/rag_tuning.py`
   - 本目录下的评测集 `eval_questions.json`（若未新建则自动回退读取 `eval_questions_template.json`）
2. 依赖安装：
       pip install rank-bm25 numpy python-dotenv openai
3. 运行命令（在当前目录执行）：
       python eval_metrics.py
   运行成功后将打印三套检索策略的对比指标，并把完整评测明细导出到
   `output/retrieval_eval_results.json`。

================================================================================
三、任务清单
================================================================================
1. 实现 `compute_recall_at_k()`：计算单题 Recall@K（含保序去重与非法参数校验）。
2. 实现 `compute_hit_at_k()`：计算单题 Hit@K（Top-K 至少命中 1 条相关文档即为 1.0）。
3. 实现 `compute_reciprocal_rank()`：计算单题 Top-K 内的倒数排名 RR@K。
4. 实现 `resolve_relevant_chunk_ids()`：支持显式 `relevant_chunk_ids` 与跨切分尺寸的
   `expected_evidence_keywords` 两种真值解析模式。
5. 实现 `evaluate_retrieval_run()`：对整份评测集批量汇总平均 Recall@K、Hit@K、MRR 及漏检清单。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. 信息检索三大核心评估指标公式（均为单题计算，全体有效题取算术平均）
   - `Recall@K = |TopK ∩ Relevant| / |Relevant|`
     * 含义：所有相关切片中，有多少比例成功挤进了前 K 名（衡量“找得全不全”）。
     * 边界：`k < 1` 或 `relevant_ids` 为空时必须抛出 `ValueError`；结果范围 `[0.0, 1.0]`。
   - `Hit@K = 1.0 if len(TopK ∩ Relevant) > 0 else 0.0`
     * 含义：前 K 名里是否至少命中了 1 个相关切片（衡量“有没有捞到线索”），取值仅 `0.0` 或 `1.0`。
   - `Reciprocal Rank (RR@K) = 1.0 / rank`（首个相关切片的 1-based 排名 `rank <= K`，未命中则为 `0.0`）
     * `MRR@K`（Mean Reciprocal Rank）：对所有有效题的 `RR@K` 取平均值（衡量“第一个正确答案排得靠不靠前”）。
   - **去重铁律**：计算全部三项指标前，必须先调用 `deduplicate_preserve_order(retrieved_ids)[:k]`，
     防止重复 `chunk_id` 既占满 Top-K 坑位又导致交集计数失真！

2. Python `set` 集合运算
   - `set(top_k_ids) & relevant_ids`：计算两个集合的交集；`len(...)` 得到命中条数。
   - `bool(set(top_k_ids) & relevant_ids)` 或 `any(cid in relevant_ids for cid in top_k_ids)`：快速判断是否命中。
   - `set(explicit_ids).issubset(all_chunk_ids)`：校验手工标注的 `relevant_chunk_ids` 在当前切分结果中是否仍然有效。

3. `enumerate(iterable, start=1)`、`all(iterable)` 与 `any(iterable)`
   - `for rank, cid in enumerate(top_k_ids, start=1):` 精准获取 1-based 排名，遇到第一个命中立即 `return 1.0 / rank`。
   - `all(kw in lowered_text for kw in keywords)`：判断切片正文是否同时包含某题的全部证据关键词。

4. `json.load(fp)` 与 `json.dump(obj, fp, *, ensure_ascii=False, indent=2, default=asdict)`
   - `default=asdict` 技巧：当 `reports` 字典中包含 `PerQueryEval` dataclass 实例时，
     `json.dump(..., default=asdict)` 会自动把 dataclass 转为纯字典序列化，无需手动逐个转换！

5. `pathlib.Path.open(mode: str, encoding: str = "utf-8")` 与 `Path.mkdir(parents=True, exist_ok=True)`
   - Windows 环境下读写含中文评测题与报告的 JSON 必须显式传 `encoding="utf-8"`。
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

WEEK_DIR = Path(__file__).resolve().parent.parent
for sub in (
    "day34-rag-chunking-embeddings",
    "day37-rag-optimization",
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
        retrieved_ids (list[str]): 检索器按相关度降序返回的 `chunk_id` 列表（可能含重复项或长度小于 `k`）。
        relevant_ids (set[str]): 标准答案对应的非空相关 `chunk_id` 集合。
        k (int): 截断位置 K（必须 `>= 1`）。

    Returns:
        float: `[0.0, 1.0]` 范围内的召回率浮点数。

    Raises:
        ValueError: 当 `k < 1` 或 `len(relevant_ids) == 0` 时抛出。

    实现步骤与边界条件：
        1. 校验 `if k < 1: raise ValueError("k 必须 >= 1")` 与 `if not relevant_ids: raise ValueError("relevant_ids 不能为空")`。
        2. 调用 `top_k = deduplicate_preserve_order(retrieved_ids)[:k]` 取前 `k` 个去重后的 ID。
        3. 计算 `hits = len(set(top_k) & relevant_ids)` 并返回 `hits / len(relevant_ids)`。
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
    """计算单题的 Hit@K：去重后的 Top-K 内至少命中一个相关文档返回 1.0，否则返回 0.0。

    Args:
        retrieved_ids (list[str]): 检索器按排名返回的 `chunk_id` 列表。
        relevant_ids (set[str]): 非空相关 `chunk_id` 集合。
        k (int): 截断位置 K（必须 `>= 1`）。

    Returns:
        float: `1.0`（命中）或 `0.0`（未命中）。

    Raises:
        ValueError: 当 `k < 1` 或 `relevant_ids` 为空时抛出。

    实现步骤与边界条件：
        1. 校验 `k >= 1` 且 `len(relevant_ids) > 0`（否则抛出 `ValueError`）。
        2. 取 `top_k = deduplicate_preserve_order(retrieved_ids)[:k]`。
        3. 判断 `any(cid in relevant_ids for cid in top_k)`，为真返回 `1.0`，否则返回 `0.0`。
    """
    # TODO: 实现单题 Hit@K 计算
    raise NotImplementedError("请在 compute_hit_at_k 中实现 Hit@K")


def compute_reciprocal_rank(
    retrieved_ids: list[str],
    relevant_ids: set[str],
    k: int,
) -> float:
    """计算单题在 Top-K 内的倒数排名（Reciprocal Rank, RR@K）。

    若去重后前 K 条中第一个命中的相关文档位于第 `rank` 位（1-based），返回 `1.0 / rank`；
    若前 K 条均未命中任何相关文档，返回 `0.0`。

    Args:
        retrieved_ids (list[str]): 检索器按排名返回的 `chunk_id` 列表。
        relevant_ids (set[str]): 非空相关 `chunk_id` 集合。
        k (int): 截断位置 K（必须 `>= 1`）。

    Returns:
        float: `[0.0, 1.0]` 范围内的倒数排名（第 1 位命中得 `1.0`，第 2 位得 `0.5`，未命中得 `0.0`）。

    Raises:
        ValueError: 当 `k < 1` 或 `relevant_ids` 为空时抛出。

    实现步骤与边界条件：
        1. 校验 `k >= 1` 且 `len(relevant_ids) > 0`，不合法抛出 `ValueError`。
        2. `top_k = deduplicate_preserve_order(retrieved_ids)[:k]`。
        3. 遍历 `for rank, cid in enumerate(top_k, start=1):`，遇到第一个 `cid in relevant_ids` 立即 `return 1.0 / rank`。
        4. 循环结束仍未命中返回 `0.0`。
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
    """解析某道评测题在当前切片集合中的相关 chunk_id 真值集合。

    解析优先级：
    1. 不可回答题（`answerable=False`）直接返回空集合 `set()`（不参与检索召回率统计）；
    2. 若题目手工标注了 `relevant_chunk_ids` 且这些 ID 均存在于当前 `chunks` 中，直接使用该集合；
    3. 否则（如未标注 ID 或更换了 `chunk_size` 导致旧 ID 失效）回退使用 `expected_evidence_keywords`，
       自动匹配正文中包含对应证据关键词的切片作为相关真值集合。

    Args:
        eval_item (dict[str, Any]): 单道评测题字典，常见字段包括 `answerable`、
            `relevant_chunk_ids`、`expected_evidence_keywords`。
        chunks (list[dict[str, Any]]): 当前参与检索的文档切片列表（每条含 `chunk_id` 与 `text`）。

    Returns:
        set[str]: 当前 `chunks` 中与该题相关的 `chunk_id` 集合；不可回答或无匹配时返回 `set()`。

    实现步骤与边界条件：
        1. 若 `not eval_item.get("answerable", True)`：返回 `set()`。
        2. 构建 `valid_ids = {c["chunk_id"] for c in chunks}`；读取 `explicit = set(eval_item.get("relevant_chunk_ids") or [])`。
           若 `explicit` 非空且 `explicit.issubset(valid_ids)`，直接返回 `explicit`。
        3. 提取 `keywords = [kw.strip().lower() for kw in eval_item.get("expected_evidence_keywords", []) if str(kw).strip()]`；
           若 `not keywords` 返回 `set()`。
        4. 匹配所有小写正文包含全部 `keywords` 的切片（`all(kw in c["text"].lower() for kw in keywords)`）；
           若无切片同时包含全部关键词，可视需要退化为匹配任意关键词或保持严格匹配（并在注释中说明你的约定）。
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
    """对整份评测集批量汇总 Recall@K、Hit@K、MRR，并返回逐题明细与漏检 Bad Case 列表。

    Args:
        eval_items (list[dict[str, Any]]): 有效评测题目列表（每题含 `id`、`question`，可选 `category`、`answerable`）。
        predictions (dict[str, list[str]]): `{question_id: [retrieved_chunk_id_1, ...]}` 检索预测映射。
        chunks (list[dict[str, Any]]): 当前文档切片列表，用于解析各题的相关真值切片。
        ks (tuple[int, ...], optional): 需要统计的截断位 K 元组，默认 `(1, 3, 5)`（须非空且均 >= 1）。

    Returns:
        dict[str, Any]: 评测报告字典，必须包含以下 3 个顶层键：
            - `"summary"` (`dict[str, Any]`): 包含 `evaluated_count`、`skipped_count`、
              `recall_at_k`（如 `{"1": 0.4, "3": 0.75, "5": 0.9}` 或 `{1: ..., 3: ..., 5: ...}`）、
              `hit_at_k`、`mrr_at_<max_k>` 等汇总指标（注意若有效评估题数为 0，不可除以 0！）。
            - `"per_query"` (`list[PerQueryEval]`): 每道有效题的详细评分记录。
            - `"missed_questions"` (`list[dict[str, Any]]`): 在 `max(ks)` 内完全未命中的漏检题目列表，便于 Bad Case 分析。

    Raises:
        ValueError: 当 `ks` 为空或包含 `< 1` 的值时抛出。

    实现步骤与边界条件：
        1. 校验 `ks` 非空且所有 `k >= 1`，记 `max_k = max(ks)`。
        2. 遍历 `eval_items`：
           - 调用 `relevant_ids = resolve_relevant_chunk_ids(item, chunks)`；
           - 若 `not item.get("answerable", True)` 或 `not relevant_ids`，递增 `skipped_count` 并 `continue`；
           - 取 `retrieved = predictions.get(qid, [])`，对每个 `k in ks` 计算 `Recall@k`、`Hit@k`，并计算 `RR@max_k`；
           - 构造 `PerQueryEval` 加入 `per_query`；若 `recall_at_k[max_k] == 0.0`，将该题摘要加入 `missed_questions`。
        3. 对 `per_query` 求平均（当 `evaluated_count == 0` 时均值置 `0.0`，避免除零），可用 `round(..., 4)` 保留 4 位小数。
        4. 返回 `{"summary": summary, "per_query": per_query, "missed_questions": missed_questions}`。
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
        WEEK_DIR / "day34-rag-chunking-embeddings" / "sample_papers" / "eeg_decoding_overview.txt"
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
