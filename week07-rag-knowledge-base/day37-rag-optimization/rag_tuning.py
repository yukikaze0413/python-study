"""Day 37（第 7 周）动手练习：RAG 检索优化实验（Chunk 参数对比、BM25、Hybrid Search 与 Reranker）。

================================================================================
一、学习目标与业务背景
================================================================================
单纯的稠密向量检索（Dense Retrieval）擅长语义理解与跨语言匹配，但对精确术语、
超参数符号（如 `tau=0.07`、`18.4M`、`BLEU-1`）或生僻缩写常常“意思接近却漏掉精确数字”；
而传统 BM25 稀疏检索恰好相反。工业级 RAG 普遍采用“两阶段检索架构”：
第一阶段（粗排召回）：Dense + BM25 多路并行召回，用无参数量纲无关的 RRF（倒数排名融合）合并；
第二阶段（精排重排）：Reranker 对少量候选做精细交互打分，大幅提升 Top-3 精准度。
本练习同时提供不同 `chunk_size`/`overlap` 与 4 种检索策略的对照实验框架，
实现的 `BM25Retriever`、`DenseRetriever`、`reciprocal_rank_fusion` 将在 Day 38 量化评测中被直接复用！

================================================================================
二、前置依赖与运行方式
================================================================================
1. 前置任务：请先完成 Day 34 的 `chunker.py` 与 `embeddings_lab.py`。
2. 依赖安装：
       pip install rank-bm25 numpy python-dotenv openai
   注：未配置 Embedding API Key 时会自动回退到 `MockHashEmbedder` 跑通代码与 BM25/RRF 逻辑；
   配置真实 Embedding API Key 后对比实验效果更有区分度。
3. 运行命令（在当前目录执行）：
       python rag_tuning.py

================================================================================
三、任务清单
================================================================================
1. 实现 `tokenize_for_bm25()`：支持中英文与小数/连字符术语的轻量分词器。
2. 实现 `BM25Retriever.__init__()` 与 `search()`：基于 `rank_bm25.BM25Okapi` 构建稀疏检索并支持按章节过滤。
3. 实现 `DenseRetriever.search()`：复用 `batch_cosine_similarity()` 实现内存向量检索与章节过滤。
4. 实现 `reciprocal_rank_fusion()`：实现多路排序列表的 RRF 融合算法。
5. 实现 `LexicalOverlapReranker.rerank()`：零成本词覆盖率 + 短语命中基线精排器。
6. （可选进阶）实现 `LLMReranker.rerank()`：基于 LLM JSON 打分的语义精排器。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `rank_bm25.BM25Okapi(corpus: list[list[str]], k1: float = 1.5, b: float = 0.75, epsilon: float = 0.25)`
   - 参数说明：
     * `corpus` (`list[list[str]]`): 已分词的文档 token 二维列表（不能是空列表 `[]`，否则初始化除零报错！）。
     * `k1` (`float`, 默认 `1.5`): 控制词频（TF）饱和速度，值越大高频词权重越高。
     * `b` (`float`, 默认 `0.75`): 控制文档长度归一化强度（0 表示不做长度惩罚，1 表示完全归一化）。
   - 核心方法：
     * `bm25.get_scores(query: list[str]) -> np.ndarray`：输入分词后的查询词列表，返回长度等于 `len(corpus)`
       的 BM25 得分一维数组（浮点数，越大越相关；注意若查询词未命中任何文档，全为 `0.0`）。

2. `re.findall(pattern: str, string: str, flags: int = 0) -> list[str]`
   - 推荐中英文混合正则：`r"[a-z0-9]+(?:[._-][a-z0-9]+)*|[\\u4e00-\\u9fff]"`（需先对文本执行 `.lower()`）：
     * 左支匹配英文词、数字、小数（`2.0`、`0.07`）、连字符/下划线术语（`bleu-1`、`vq-vae`、`neurobridge-lm`）；
     * 右支按单字匹配常用汉字（`\\u4e00-\\u9fff`），无需额外安装 `jieba` 即可良好支持中文 BM25。

3. `numpy` 与 `batch_cosine_similarity(query_vec, doc_matrix)`
   - `np.asarray(vec, dtype=np.float32)` 将查询向量转为一维数组；
   - `batch_cosine_similarity(q_vec, self.doc_matrix)` 返回形状 `(N,)` 的余弦相似度分数数组。

4. `sorted(iterable, *, key: Callable, reverse: bool = True) -> list`
   - 典型用法：在过滤 `section_filter` 后，对 `(idx, score)` 或 `ScoredChunk` 按分数降序排序并截取 `[:top_k]`。

5. `set` 集合运算（`LexicalOverlapReranker`）
   - `q_tokens = set(tokenize_for_bm25(query))`
   - `doc_tokens = set(tokenize_for_bm25(cand.text))`
   - 交集覆盖率：`len(q_tokens & doc_tokens) / max(len(q_tokens), 1)`（用 `max(..., 1)` 防止空查询除零）。

6. `json.loads(s: str) -> Any`（可选 `LLMReranker`）
   - LLM 偶尔会返回被 Markdown 代码块包裹或格式损坏的 JSON，调用 `json.loads` 必须放在 `try...except`
     中并在失败时优雅降级返回原 `candidates[:top_k]`。
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

WEEK_DIR = Path(__file__).resolve().parent.parent
for sub in ("day34-rag-chunking-embeddings",):
    p = str(WEEK_DIR / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from chunker import chunk_document, load_text_document  # noqa: E402
from embeddings_lab import (  # noqa: E402
    BaseEmbedder,
    batch_cosine_similarity,
    build_embedder_from_env,
)


@dataclass
class ScoredChunk:
    """统一格式的检索候选切片，便于在 Dense / BM25 / RRF / Reranker 之间传递。"""

    chunk_id: str
    score: float
    text: str
    metadata: dict[str, Any]
    source_retriever: str = ""


def tokenize_for_bm25(text: str) -> list[str]:
    """中英文混合轻量分词器：英文/数字/小数/连字符术语转小写整体保留，中文按单字切分。

    Args:
        text (str): 待分词的原始文本或查询字符串。

    Returns:
        list[str]: 小写化的 token 列表（保留重复词以保留词频 TF 信息！）；空字符串返回 `[]`。
            示例: `"ZuCo 2.0 脑电解码 BLEU-1"` -> `["zuco", "2.0", "脑", "电", "解", "码", "bleu-1"]`

    实现步骤与边界条件：
        1. 先对 `text` 执行 `.lower()` 统一大小写。
        2. 使用 `re.findall(r"[a-z0-9]+(?:[._-][a-z0-9]+)*|[\\u4e00-\\u9fff]", text.lower())` 提取全部 token。
        3. 注意不要去重（BM25 需要统计每个词在文档中的出现频率 TF）。
    """
    # TODO: 使用正则 re.findall 实现中英文分词
    # 提示：模式可参考 r"[a-z0-9]+(?:[._-][a-z0-9]+)*|[\u4e00-\u9fff]"
    raise NotImplementedError("请在 tokenize_for_bm25 中实现中英文基础分词")


class BM25Retriever:
    """基于 rank_bm25.BM25Okapi 的稀疏关键词检索器。"""

    def __init__(self, chunks: list[dict[str, Any]]) -> None:
        """对全部切片文本分词并构建 BM25Okapi 倒排统计索引。

        Args:
            chunks (list[dict[str, Any]]): 切片字典列表，每条含 `"chunk_id"`、`"text"`、`"metadata"`。

        Raises:
            ImportError: 未安装 `rank-bm25` 时抛出（请执行 `pip install rank-bm25`）。

        实现步骤与边界条件：
            1. 在 `__init__` 内执行 `from rank_bm25 import BM25Okapi`。
            2. 若 `chunks` 为空，将 `self.bm25 = None`（避免空语料传给 `BM25Okapi` 报 `ZeroDivisionError`）。
            3. 否则计算 `tokenized_corpus = [tokenize_for_bm25(c["text"]) for c in chunks]`，
               构建 `self.bm25 = BM25Okapi(tokenized_corpus)`。
        """
        self.chunks = chunks
        # TODO: 对每条 chunk["text"] 调用 tokenize_for_bm25，构建 BM25Okapi 索引
        # 提示：from rank_bm25 import BM25Okapi
        self.bm25: Any = None
        raise NotImplementedError("请在 BM25Retriever.__init__ 中构建 BM25 索引")

    def search(
        self,
        query: str,
        top_k: int = 10,
        section_filter: str | None = None,
    ) -> list[ScoredChunk]:
        """执行 BM25 稀疏检索，支持可选的按章节名称精确过滤。

        Args:
            query (str): 查询文本。
            top_k (int, optional): 返回的最大切片数量，默认 `10`。
            section_filter (str | None, optional): 若非 `None`，仅保留 `chunk["metadata"].get("section") == section_filter` 的切片。

        Returns:
            list[ScoredChunk]: 按 BM25 得分降序排列的候选列表（`source_retriever="bm25"`）；
                若语料为空或 `top_k <= 0`，返回 `[]`。

        实现步骤与边界条件：
            1. 边界保护：若 `self.bm25 is None` 或 `not self.chunks` 或 `top_k <= 0`，返回 `[]`。
            2. 对 `query` 调用 `tokens = tokenize_for_bm25(query)`，计算 `scores = self.bm25.get_scores(tokens)`。
            3. 遍历 `(chunk, float(score))`：若指定了 `section_filter` 则先过滤不匹配的章节。
            4. 按 `score` 降序排序并取前 `top_k` 条，封装为 `ScoredChunk(..., source_retriever="bm25")` 返回。
        """
        # TODO: 实现 BM25 检索与可选元数据过滤
        # 提示：
        # 1. 对 query 分词得到 tokens，调用 self.bm25.get_scores(tokens)
        # 2. 若提供 section_filter，仅保留 chunk["metadata"].get("section") == section_filter
        # 3. 按得分降序取前 top_k 条，封装为 ScoredChunk(source_retriever="bm25")
        raise NotImplementedError("请在 BM25Retriever.search 中实现稀疏检索")


class DenseRetriever:
    """基于向量余弦相似度的内存稠密检索器（方便快速切换不同切分参数做实验）。"""

    def __init__(self, chunks: list[dict[str, Any]], embedder: BaseEmbedder) -> None:
        self.chunks = chunks
        self.embedder = embedder
        vectors = embedder.embed_texts([c["text"] for c in chunks])
        self.doc_matrix = np.asarray(vectors, dtype=np.float32)

    def search(
        self,
        query: str,
        top_k: int = 10,
        section_filter: str | None = None,
    ) -> list[ScoredChunk]:
        """执行稠密向量余弦相似度检索，支持可选的按章节名称过滤。

        Args:
            query (str): 自然语言查询文本。
            top_k (int, optional): 返回的最大切片数，默认 `10`。
            section_filter (str | None, optional): 若非 `None`，仅保留指定 `section` 的切片。

        Returns:
            list[ScoredChunk]: 按余弦相似度降序排列的候选列表（`source_retriever="dense"`）；
                若切片为空或 `top_k <= 0`，返回 `[]`。

        实现步骤与边界条件：
            1. 边界保护：若 `not self.chunks` 或 `top_k <= 0`，返回 `[]`。
            2. `q_vec = np.asarray(self.embedder.embed_query(query), dtype=np.float32)`。
            3. `scores = batch_cosine_similarity(q_vec, self.doc_matrix)`。
            4. 结合 `section_filter` 过滤后按分数降序截取前 `top_k` 条，封装为 `ScoredChunk(..., source_retriever="dense")` 返回。
        """
        # TODO: 实现稠密检索与可选 section_filter
        # 提示：
        # 1. q_vec = np.asarray(self.embedder.embed_query(query), dtype=np.float32)
        # 2. scores = batch_cosine_similarity(q_vec, self.doc_matrix)
        # 3. 结合 section_filter 过滤后按分数降序返回前 top_k 个 ScoredChunk(source_retriever="dense")
        raise NotImplementedError("请在 DenseRetriever.search 中实现稠密检索")


def reciprocal_rank_fusion(
    ranked_lists: list[list[ScoredChunk]],
    k: int = 60,
    top_k: int = 5,
) -> list[ScoredChunk]:
    """使用倒数排名融合（RRF）将多路异构检索器的排序结果合并为统一排序列表。

    数学公式：`score(d) = sum_{list} 1.0 / (k + rank)`，其中 `rank` 为文档在该路列表中的 1-based 排名。
    由于 RRF 仅依赖排名而非原始分数，天然免去了 Dense（`[-1, 1]`）与 BM25（`[0, +∞)`）的分数归一化难题。

    Args:
        ranked_lists (list[list[ScoredChunk]]): 多路检索器各自的降序结果列表，例如 `[dense_hits, bm25_hits]`。
        k (int, optional): RRF 平滑常数，默认 `60`（学术界与工业界经典经验值，必须 > 0）。
        top_k (int, optional): 融合后返回的最大条数，默认 `5`。

    Returns:
        list[ScoredChunk]: 按 RRF 综合得分降序排列的切片列表（`source_retriever="hybrid_rrf"`）；
            输入全空或 `top_k <= 0` 时返回 `[]`。

    Raises:
        ValueError: 当 `k <= 0` 时可抛出 `ValueError`。

    实现步骤与边界条件：
        1. 若 `k <= 0`，抛出 `ValueError`；若 `top_k <= 0`，返回 `[]`。
        2. 维护 `scores_map: dict[str, float] = {}` 与 `chunk_map: dict[str, ScoredChunk] = {}`。
        3. 遍历每一路 `ranked_list`，用 `seen_in_list: set[str]` 防止单路内重复 ID 重复加分，
           用 `enumerate(ranked_list, start=1)` 累加 `scores_map[cid] = scores_map.get(cid, 0.0) + 1.0 / (k + rank)`，
           并在 `chunk_map` 中记录对应的 `ScoredChunk`。
        4. 按 `scores_map` 值降序排序截取前 `top_k` 条，构造新的 `ScoredChunk(..., score=rrf_score, source_retriever="hybrid_rrf")` 返回。
    """
    # TODO: 实现 RRF 融合算法
    # 提示：
    # 1. 用 scores_map: dict[str, float] 累加每个 chunk_id 的 1.0 / (k + rank)
    # 2. 用 chunk_map: dict[str, ScoredChunk] 保存 chunk_id 对应的文本与 metadata
    # 3. 按 scores_map 值降序排序，截取前 top_k 条，source_retriever 标记为 "hybrid_rrf"
    raise NotImplementedError("请在 reciprocal_rank_fusion 中实现 RRF 算法")


class BaseReranker:
    """Reranker 基类。"""

    def rerank(
        self,
        query: str,
        candidates: list[ScoredChunk],
        top_k: int = 3,
    ) -> list[ScoredChunk]:
        raise NotImplementedError


class LexicalOverlapReranker(BaseReranker):
    """零 API 成本的基线重排器（用于先验证“两阶段粗排 + 精排”工程流程）。

    思路：结合粗排原始融合分 + 查询词在候选文本中的精确词覆盖率（Token Coverage）+ 完整短语加分。
    """

    def rerank(
        self,
        query: str,
        candidates: list[ScoredChunk],
        top_k: int = 3,
    ) -> list[ScoredChunk]:
        """对第一阶段粗排候选进行轻量词面精排，返回 Top-K 结果。

        Args:
            query (str): 用户查询文本。
            candidates (list[ScoredChunk]): 粗排阶段（如 Hybrid RRF）输出的候选列表。
            top_k (int, optional): 精排后保留的条数，默认 `3`。

        Returns:
            list[ScoredChunk]: 按精排新分数降序排列的切片列表（`source_retriever="reranked"`）；
                若 `candidates` 为空或 `top_k <= 0`，返回 `[]`。

        实现步骤与边界条件：
            1. 边界保护：若 `not candidates` 或 `top_k <= 0`，返回 `[]`。
            2. 提取查询词集合 `q_tokens = set(tokenize_for_bm25(query))` 与 `q_lower = query.strip().lower()`。
            3. 遍历每个候选 `cand`：
               - 计算词覆盖率 `coverage = len(q_tokens & set(tokenize_for_bm25(cand.text))) / max(len(q_tokens), 1)`；
               - 若 `q_lower` 非空且 `q_lower in cand.text.lower()`，额外加短语命中奖励 `phrase_bonus = 0.2`，否则 `0.0`；
               - 综合得分例如 `new_score = cand.score + 0.5 * coverage + phrase_bonus`（注意 RRF 分数量级约在 `0.01~0.03`，
                 覆盖率在 `0~1`，可适当缩放权重使两者均衡）。
            4. 按 `new_score` 降序排序截取前 `top_k` 条，构造新 `ScoredChunk(..., score=new_score, source_retriever="reranked")` 返回。
        """
        # TODO: 实现轻量精排打分
        # 提示：
        # 1. 将 query 分词得到 q_tokens（集合）
        # 2. 对每个 candidate 计算词覆盖率 coverage = len(q_tokens & doc_tokens) / max(len(q_tokens), 1)
        # 3. 若 query.lower() 完整子串出现在 candidate.text.lower()，额外加分（如 +0.2）
        # 4. 组合原始 score 与覆盖率，按新分数降序返回前 top_k 条（source_retriever="reranked"）
        raise NotImplementedError("请在 LexicalOverlapReranker.rerank 中实现重排逻辑")


class LLMReranker(BaseReranker):
    """（进阶推荐）调用轻量 LLM 对候选片段逐一评分（0~10）并重排序。"""

    def __init__(self, chat_client: Any) -> None:
        self.chat_client = chat_client

    def rerank(
        self,
        query: str,
        candidates: list[ScoredChunk],
        top_k: int = 3,
    ) -> list[ScoredChunk]:
        """（可选进阶）调用 Chat LLM 对候选片段语义相关性打分并重排。

        Args:
            query (str): 用户查询。
            candidates (list[ScoredChunk]): 粗排候选列表。
            top_k (int, optional): 返回条数，默认 `3`。

        Returns:
            list[ScoredChunk]: 按 LLM 相关性评分降序排列的切片列表（`source_retriever="llm_reranked"`）；
                若 LLM 返回非法 JSON 或调用异常，应**优雅降级**返回原始 `candidates[:top_k]`。

        实现步骤与边界条件：
            1. 将 `query` 与所有候选片段的 `chunk_id` + 截断正文拼入 Prompt，要求 LLM 仅输出纯 JSON 数组：
               `[{"chunk_id": "...", "relevance": 8.5}, ...]`。
            2. 调用 `self.chat_client.complete(messages, temperature=0.0)` 获取文本，尝试清理可能的
               ```` ```json ... ``` ```` 包裹后用 `json.loads()` 解析。
            3. 解析失败时捕获异常并直接返回 `candidates[:top_k]`；成功时按 `relevance` 降序返回前 `top_k` 条。
        """
        # TODO: 可选实现 LLM 重排
        # 提示：
        # 1. 把 query 和编号后的 candidates 摘要发给 LLM，要求仅返回 JSON 数组：
        #    [{"chunk_id": "...", "relevance": 8.5}, ...]
        # 2. 使用 json.loads 解析，解析失败时安全回退为原顺序
        # 3. 按 relevance 降序返回 top_k 条
        _ = json  # 占位，实现时可直接调用 json.loads
        raise NotImplementedError("可选进阶任务：实现基于 LLM 或 Cross-Encoder API 的重排")


def compare_chunk_configs(
    sample_path: Path,
    embedder: BaseEmbedder,
    queries: list[str],
    configs: list[tuple[int, int]] = [(300, 50), (600, 100), (1200, 150)],
) -> None:
    """实验 A：对比不同 (chunk_size, chunk_overlap) 对切片数量与检索结果的影响。"""
    doc = load_text_document(sample_path)
    print("\n" + "#" * 72)
    print("实验 A：不同 Chunk Size & Overlap 参数对比")
    print("#" * 72)

    for chunk_size, overlap in configs:
        dc_list = chunk_document(doc, chunk_size=chunk_size, chunk_overlap=overlap)
        chunk_dicts = [
            {"chunk_id": c.chunk_id, "text": c.text, "metadata": c.metadata}
            for c in dc_list
        ]
        retriever = DenseRetriever(chunk_dicts, embedder)
        print(f"\n--- Config: chunk_size={chunk_size}, overlap={overlap} (共 {len(chunk_dicts)} 块) ---")
        for q in queries:
            hits = retriever.search(q, top_k=2)
            top1 = hits[0] if hits else None
            if top1:
                preview = top1.text.replace("\n", " ")[:90]
                print(
                    f"  Q: {q[:45]}... -> Top1={top1.chunk_id} ({top1.score:.4f}) [{top1.metadata.get('section')}] | {preview}..."
                )


def compare_retrieval_strategies(
    chunks: list[dict[str, Any]],
    embedder: BaseEmbedder,
    queries: list[str],
) -> None:
    """实验 B：对比 Dense、BM25、Hybrid (RRF) 与 Hybrid + Rerank 的 Top-3 差异。"""
    dense = DenseRetriever(chunks, embedder)
    bm25 = BM25Retriever(chunks)
    reranker = LexicalOverlapReranker()

    print("\n" + "#" * 72)
    print("实验 B：Dense vs BM25 vs Hybrid (RRF) vs Hybrid + Rerank 对比")
    print("#" * 72)

    for q in queries:
        dense_hits = dense.search(q, top_k=8)
        bm25_hits = bm25.search(q, top_k=8)
        hybrid_hits = reciprocal_rank_fusion([dense_hits, bm25_hits], k=60, top_k=6)
        reranked_hits = reranker.rerank(q, hybrid_hits, top_k=3)

        print(f"\nQuery: {q}")
        print(f"  Dense  Top-3: {[c.chunk_id for c in dense_hits[:3]]}")
        print(f"  BM25   Top-3: {[c.chunk_id for c in bm25_hits[:3]]}")
        print(f"  Hybrid Top-3: {[c.chunk_id for c in hybrid_hits[:3]]}")
        print(f"  Rerank Top-3: {[c.chunk_id for c in reranked_hits[:3]]}")


def _run_experiments() -> None:
    # 1. 快速单元测试：验证分词与 RRF 逻辑
    tokens = tokenize_for_bm25("ZuCo 2.0 脑电解码 tau=0.07")
    assert "zuco" in tokens and "2.0" in tokens and "脑" in tokens

    a = ScoredChunk("c1", 0.9, "text1", {})
    b = ScoredChunk("c2", 0.8, "text2", {})
    fused = reciprocal_rank_fusion([[a, b], [b, a]], k=60, top_k=2)
    assert len(fused) == 2 and abs(fused[0].score - fused[1].score) < 1e-9

    sample_path = (
        WEEK_DIR / "day34-rag-chunking-embeddings" / "sample_papers" / "eeg_decoding_overview.txt"
    )
    embedder = build_embedder_from_env()

    test_queries = [
        # 精确术语与参数查询（BM25 & Hybrid 优势区）
        "What temperature tau is used in Stage 1 InfoNCE contrastive loss?",
        "How many trainable parameters does the Cross-Modal Semantic Adapter have (18.4M)?",
        # 语义与跨语言查询（Dense 优势区）
        "如果把真实脑电信号换成高斯白噪声测试，NeuroBridge-LM 的表现说明了什么？",
    ]

    compare_chunk_configs(sample_path, embedder, test_queries)

    doc = load_text_document(sample_path)
    base_chunks = [
        {"chunk_id": c.chunk_id, "text": c.text, "metadata": c.metadata}
        for c in chunk_document(doc, chunk_size=500, chunk_overlap=80)
    ]
    compare_retrieval_strategies(base_chunks, embedder, test_queries)


if __name__ == "__main__":
    _run_experiments()
