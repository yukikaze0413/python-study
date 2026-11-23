"""Day 54 练习脚手架：RAG 检索优化实验（Chunk 参数对比、元数据过滤、Hybrid Search 与 Reranker）。

运行方式：
    python rag_tuning.py

完成所有 TODO 后，本脚本将：
1. 实现支持中英文的 BM25 稀疏检索器；
2. 实现基于 RRF（Reciprocal Rank Fusion）的 Hybrid Search 融合；
3. 实现 Reranker 重排序接口（支持离线启发式基线与 LLM/API Reranker）；
4. 运行两项对照实验：
   - 实验 A：不同 Chunk Size / Overlap 切分对比
   - 实验 B：Dense vs BM25 vs Hybrid (RRF) vs Hybrid + Rerank 对比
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
for sub in ("day50-rag-fundamentals", "day51-embeddings-similarity"):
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
    """中英文混合轻量分词器：英文/数字/小数/连字符词转小写，中文按单字切分。

    示例：
        "ZuCo 2.0 脑电解码 BLEU-1" -> ["zuco", "2.0", "脑", "电", "解", "码", "bleu-1"]
    """
    # TODO: 使用正则 re.findall 实现中英文分词
    # 提示：模式可参考 r"[a-z0-9]+(?:[._-][a-z0-9]+)*|[\u4e00-\u9fff]"
    raise NotImplementedError("请在 tokenize_for_bm25 中实现中英文基础分词")


class BM25Retriever:
    """基于 rank_bm25.BM25Okapi 的稀疏关键词检索器。"""

    def __init__(self, chunks: list[dict[str, Any]]) -> None:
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
        """执行 BM25 检索，可选按 metadata['section'] 过滤。"""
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
        """执行稠密向量相似度检索，可选按 section 过滤。"""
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
    """使用倒数排名融合（RRF）合并多路检索结果。

    公式：score(d) = sum_{list} 1 / (k + rank) ，其中 rank 从 1 开始。

    Args:
        ranked_lists: 多路检索器的排序结果列表（例如 [dense_results, bm25_results]）。
        k: 平滑常数，默认 60。
        top_k: 融合后返回的条数。

    Returns:
        按 RRF 综合得分降序排列的 ScoredChunk 列表。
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
    """零 API 成本的基线重排器（用于先验证两阶段粗排+精排流程）。

    思路：结合候选原始融合排名分 + 查询词在文本中的精确覆盖率（exact phrase & token coverage）。
    """

    def rerank(
        self,
        query: str,
        candidates: list[ScoredChunk],
        top_k: int = 3,
    ) -> list[ScoredChunk]:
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
        WEEK_DIR / "day50-rag-fundamentals" / "sample_papers" / "eeg_decoding_overview.txt"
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
