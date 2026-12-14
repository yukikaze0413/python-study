r"""Day 50（第 10 周）动手练习：RAG 检索质量评估脚手架（Recall@K、MRR、Precision@K 与失败案例日志）。

学习目标 / 业务背景：
    RAG 系统回答不好，往往一半问题出在“检索没召回”而非“模型不会答”。本练习聚焦信息检索
    （IR）四大核心定量指标——Recall@K、Precision@K、MRR@K 与 Hit Rate@K，并专门解决论文
    RAG 场景中的典型坑点：**同一篇论文多个 Chunk 霸榜导致重复计数**与**边界拒答题无标准答案文档**，
    同时自动沉淀检索失败案例供后续人工归因与回归对比。

前置依赖与运行方式：
    - 依赖：仅使用 Python 标准库（Python 3.10+）。
    - 上游关联：完成内置 Demo 验算后，可接入你的本地论文 Retriever 与 Day 49 的 `eval_dataset_30.json`。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week10-agent-eval-observability\day50-rag-and-answer-eval"
      python retrieval_eval.py
      ```

任务清单（按推荐实现顺序）：
    1. `deduplicate_preserve_order(doc_ids)`：保序去除重复文档 ID（严禁打乱检索相关性排名）。
    2. `compute_recall_at_k(retrieved_doc_ids, relevant_doc_ids, k)`：计算文档级 Recall@K。
    3. `compute_precision_at_k(retrieved_doc_ids, relevant_doc_ids, k)`：计算文档级 Precision@K。
    4. `compute_reciprocal_rank(retrieved_doc_ids, relevant_doc_ids, k)`：计算 Top-K 倒数排名（RR）。
    5. `compute_hit_rate_at_k(retrieved_doc_ids, relevant_doc_ids, k)`：计算单条查询的 Hit@K（0.0 或 1.0）。
    6. `evaluate_retrieval_dataset(samples, ks=(1, 3, 5), failure_check_k=5)`：批量聚合多组 K 值均值并收集漏检失败案例。
    7. `format_markdown_report(summary, dataset_label)`：将指标汇总表与失败案例渲染为 Markdown 报告。

核心工具与函数参数速查（API Reference）：
    1. `dict.fromkeys(iterable: Iterable[K], value: V = None) -> dict[K, V]`
       - 参数：`iterable` 任意可迭代对象（如 `doc_ids`）。
       - 返回：按元素首次出现顺序去重后的字典（Python 3.7+ 语言规范保证插入顺序）。
       - 用法：`list(dict.fromkeys(doc_ids))` 是保序去重的经典惯用法，复杂度 O(n)；切勿用 `list(set(doc_ids))`（会破坏排名顺序！）。
    2. `set(iterable) -> set` 与集合交集 `set_a & set_b` / `set_a.intersection(other)`
       - 参数：`iterable` 列表/序列。
       - 返回：无序唯一元素集合；`&` 返回两集合共同元素组成的新集合，成员测试 `x in relevant_set` 为 O(1)。
       - 注意：空集合必须写 `set()`，不可写 `{}`（后者是空字典）。
    3. `enumerate(iterable: Iterable[T], start: int = 0) -> Iterator[tuple[int, T]]`
       - 参数：`start=1` 可直接生成从 1 开始的排名 `rank`，非常契合 Reciprocal Rank（`1.0 / rank`）计算。
       - 返回：`(索引, 元素)` 元组迭代器。
    4. `round(number: float, ndigits: int | None = None) -> float`
       - 参数：`ndigits=4` 用于将各项平均指标保留 4 位小数存入 `metrics_by_k[k]`。
    5. `dataclasses.asdict(obj: Any) -> dict[str, Any]`
       - 参数：`obj` 为 dataclass 实例（如 `FailureCase`）。
       - 返回：嵌套普通字典，便于 `save_failure_cases` 序列化为 JSON。
    6. `json.dumps(obj, *, ensure_ascii: bool = True, indent: int | None = None) -> str`
       - 参数：`ensure_ascii=False, indent=2` 保证中文问题与归因字段可读。
    7. `Path.write_text(data: str, encoding: str | None = None) -> int`
       - 参数：`encoding="utf-8"` 写入 `.md` / `.json` 输出文件，防止 Windows 默认编码引发乱码。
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
    """保持原始相关性排名顺序，对文档 ID 序列进行文档级去重。

    Args:
        doc_ids (Sequence[str]): 检索器返回的文档 ID 序列（可能因一篇论文切分为多个 Chunk 而包含重复 ID），
            例如 `["doc1", "doc2", "doc1", "doc3"]`。

    Returns:
        list[str]: 仅保留每个文档 ID 首次出现位置的新列表，例如 `["doc1", "doc2", "doc3"]`。
            输入为空序列时返回 `[]`。

    Raises:
        无。

    实现步骤与边界条件:
        1. 使用 `dict.fromkeys(doc_ids)` 或维护 `seen: set[str]` 按顺序收集首次出现的元素。
        2. 严禁使用 `list(set(doc_ids))`，因为集合无序会破坏 Top-K 切片与 MRR 排名结果！
        3. 边界：空列表返回 `[]`；全部相同 ID（如 `["a", "a", "a"]`）应返回 `["a"]`。
    """
    # TODO: 实现保持原始排名顺序的文档级去重
    raise NotImplementedError("请在 Day 50 练习中实现 deduplicate_preserve_order")


def compute_recall_at_k(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询的文档级 Recall@K。

    公式：`|dedup(retrieved)[:k] ∩ set(relevant)| / |set(relevant)|`

    Args:
        retrieved_doc_ids (Sequence[str]): 按相关性从高到低排序的检索返回文档 ID 序列。
        relevant_doc_ids (Sequence[str]): 标准相关文档 ID 序列（Ground Truth），非空。
        k (int): 截断窗口大小（必须为正整数 `k > 0`）。

    Returns:
        float: 召回率，取值范围 `[0.0, 1.0]`。

    Raises:
        ValueError: 当 `k <= 0` 或去重后的 `relevant_doc_ids` 为空集合时抛出
            （对于边界拒答题，调用方应在批量聚合阶段提前过滤）。

    实现步骤与边界条件:
        1. 校验 `k <= 0` -> 抛出 `ValueError("k 必须大于 0")`。
        2. `relevant_set = set(relevant_doc_ids)`；若 `not relevant_set` -> 抛出 `ValueError`。
        3. 先调用 `deduplicate_preserve_order(retrieved_doc_ids)[:k]` 获取去重后的 Top-K 文档集合。
        4. 返回 `len(set(top_k) & relevant_set) / len(relevant_set)`。
        5. 边界：当去重后检索结果不足 `k` 条时，Python 切片 `[:k]` 会安全取全部，不会越界；检索为空时返回 `0.0`。
    """
    # TODO: 实现文档级 Recall@K 计算与参数校验
    raise NotImplementedError("请在 Day 50 练习中实现 compute_recall_at_k")


def compute_precision_at_k(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询的文档级 Precision@K。

    公式：`|dedup(retrieved)[:k] ∩ set(relevant)| / k`

    Args:
        retrieved_doc_ids (Sequence[str]): 按相关性从高到低排序的检索返回文档 ID 序列。
        relevant_doc_ids (Sequence[str]): 标准相关文档 ID 序列。
        k (int): 截断窗口大小（必须为正整数 `k > 0`）。

    Returns:
        float: 精确率，取值范围 `[0.0, 1.0]`。

    Raises:
        ValueError: 当 `k <= 0` 时抛出。

    实现步骤与边界条件:
        1. 若 `k <= 0`，抛出 `ValueError`。
        2. 对 `retrieved_doc_ids` 调用 `deduplicate_preserve_order` 并切片取前 `k` 个。
        3. 计算 `hits = len(set(top_k) & set(relevant_doc_ids))`，返回 `hits / k`。
        4. 注意分母固定为 `k`（而非 `len(top_k)`），这样在检索返回不足 `k` 篇或全空时能真实反映精度不足。
    """
    # TODO: 实现文档级 Precision@K 计算
    raise NotImplementedError("请在 Day 50 练习中实现 compute_precision_at_k")


def compute_reciprocal_rank(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询在 Top-K 内的 Reciprocal Rank（倒数排名，用于求 MRR@K）。

    Args:
        retrieved_doc_ids (Sequence[str]): 按相关性排序的检索返回文档 ID 序列。
        relevant_doc_ids (Sequence[str]): 标准相关文档 ID 序列。
        k (int): 截断窗口大小（必须为正整数 `k > 0`）。

    Returns:
        float: 若去重后前 `k` 个文档中第一个命中的相关文档位于第 `rank` 位（从 1 开始），
            返回 `1.0 / rank`；若前 `k` 个均未命中，返回 `0.0`。

    Raises:
        ValueError: 当 `k <= 0` 时抛出。

    实现步骤与边界条件:
        1. 若 `k <= 0`，抛出 `ValueError`。
        2. 将 `relevant_doc_ids` 转为 `set`，对 `retrieved_doc_ids` 保序去重后取前 `k` 个。
        3. 使用 `for rank, doc_id in enumerate(top_k, start=1):` 遍历，首个命中 `doc_id in relevant_set` 时立刻返回 `1.0 / rank`。
        4. 循环结束仍未命中则返回 `0.0`。
    """
    # TODO: 实现 Top-K Reciprocal Rank 计算
    raise NotImplementedError("请在 Day 50 练习中实现 compute_reciprocal_rank")


def compute_hit_rate_at_k(
    retrieved_doc_ids: Sequence[str],
    relevant_doc_ids: Sequence[str],
    k: int,
) -> float:
    """计算单条查询的 Hit@K（Top-K 是否命中至少 1 篇相关文档）。

    Args:
        retrieved_doc_ids (Sequence[str]): 按相关性排序的检索返回文档 ID 序列。
        relevant_doc_ids (Sequence[str]): 标准相关文档 ID 序列。
        k (int): 截断窗口大小（必须为正整数 `k > 0`）。

    Returns:
        float: 若去重后的 Top-K 至少命中 1 篇相关文档返回 `1.0`，否则返回 `0.0`。

    Raises:
        ValueError: 当 `k <= 0` 时抛出。

    实现步骤与边界条件:
        1. 若 `k <= 0`，抛出 `ValueError`。
        2. 可直接复用 `deduplicate_preserve_order(retrieved_doc_ids)[:k]` 与 `set(relevant_doc_ids)` 判断交集是否非空
           （或等价地判断 `compute_reciprocal_rank(...) > 0.0`）。
    """
    # TODO: 实现单条查询的 Hit@K 计算
    raise NotImplementedError("请在 Day 50 练习中实现 compute_hit_rate_at_k")


def evaluate_retrieval_dataset(
    samples: Sequence[RetrievalSample],
    ks: Sequence[int] = (1, 3, 5),
    failure_check_k: int = 5,
) -> RetrievalSummary:
    """对整个查询集合计算多组 K 的平均检索指标，并自动收集检索失败案例。

    Args:
        samples (Sequence[RetrievalSample]): 待评估的检索样本序列（可混合包含无标准文档的边界拒答题）。
        ks (Sequence[int], optional): 需要评估的截断窗口列表，默认 `(1, 3, 5)`。
        failure_check_k (int, optional): 判定检索漏检并记录 `FailureCase` 所使用的窗口大小，默认 `5`。

    Returns:
        RetrievalSummary: 批量评估汇总对象，其中：
            - `evaluated_queries`: 有效评测查询数（`len(relevant_doc_ids) > 0`）。
            - `skipped_empty_ground_truth`: 被自动跳过的空标注样本数（如边界拒答题）。
            - `metrics_by_k`: 形如 `{k: {"recall_at_k": float, "precision_at_k": float, "mrr_at_k": float, "hit_rate_at_k": float}}`，
              各项均值保留 4 位小数。
            - `failure_cases`: 在 `failure_check_k` 下 `recall < 1.0` 的 `FailureCase` 列表。

    Raises:
        ValueError: 当 `ks` 中存在 `<= 0` 的值或 `failure_check_k <= 0` 时抛出。

    实现步骤与边界条件:
        1. 将 `samples` 拆分为 `valid_samples`（`len(s.relevant_doc_ids) > 0`）并记录 `skipped_empty_ground_truth`。
        2. 边界处理：若 `valid_samples` 为空，返回 `evaluated_queries=0`、空 `metrics_by_k` 与空 `failure_cases`（防除零）。
        3. 对每个 `k in ks`，分别计算所有有效样本的 `recall_at_k`、`precision_at_k`、`reciprocal_rank`、`hit_rate_at_k` 均值，
           使用 `round(..., 4)` 存入 `metrics_by_k[k]`。
        4. 对每条有效样本在 `failure_check_k` 下检查：
           - 去重截取 `top_k = deduplicate_preserve_order(s.retrieved_doc_ids)[:failure_check_k]`；
           - 计算 `recall` 与 `rr`；若 `recall < 1.0`，计算保持顺序的 `missing_doc_ids = [d for d in s.relevant_doc_ids if d not in set(top_k)]`；
           - 构造 `FailureCase` 追加至 `failure_cases`。
    """
    # TODO: 实现多组 K 值批量评估、拒答题过滤与失败案例收集
    raise NotImplementedError("请在 Day 50 练习中实现 evaluate_retrieval_dataset")


def format_markdown_report(summary: RetrievalSummary, dataset_label: str = "论文知识库") -> str:
    """将检索评估汇总表与失败案例清单格式化为可读的 Markdown 文本。

    Args:
        summary (RetrievalSummary): `evaluate_retrieval_dataset` 返回的批量评估汇总对象。
        dataset_label (str, optional): 报告标题中展示的数据集名称，默认 `"论文知识库"`。

    Returns:
        str: 完整的 Markdown 字符串，至少包含以下两部分：
            1. 指标汇总表：列为 `K | Recall@K | Precision@K | MRR@K | Hit Rate@K`（建议按 `sorted(summary.metrics_by_k)` 排序）。
            2. 失败案例清单表：列为 `Task ID | Query | Missing Docs | Recall@K | RR | 初步归因`（无失败案例时输出友好提示行）。

    Raises:
        无。

    实现步骤与边界条件:
        1. 在顶部简要写明标题（含 `dataset_label`）、有效查询数与跳过拒答题数。
        2. 拼接 Markdown 表格时使用 `f"{val:.4f}"` 对齐浮点精度；将 `missing_doc_ids` 用 `", ".join(...)` 转为字符串。
        3. 若 `case.query` 中可能包含竖线 `|`，可做 `.replace("|", "\\|")` 防止破坏 Markdown 表格列结构。
    """
    # TODO: 将 RetrievalSummary 渲染为 Markdown 指标表与失败案例清单
    raise NotImplementedError("请在 Day 50 练习中实现 format_markdown_report")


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
