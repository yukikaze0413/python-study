"""Day 51 练习脚手架：Embedding API 调用、余弦相似度与暴力语义检索。

运行方式：
    python embeddings_lab.py

完成所有 TODO 后，本脚本将：
1. 验证手写余弦相似度与边界异常；
2. 读取 Day 50 生成的 eeg_chunks.jsonl 并调用 Embedding API 批量向量化（带本地缓存）；
3. 支持用自然语言查询检索 Top-K 最相关的论文文本块。
"""

from __future__ import annotations

import hashlib
import json
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from dotenv import load_dotenv


@dataclass
class SearchResult:
    """单条语义检索结果。"""

    chunk_id: str
    score: float
    text: str
    metadata: dict[str, Any]


def cosine_similarity(
    vec_a: list[float] | np.ndarray,
    vec_b: list[float] | np.ndarray,
) -> float:
    """计算两个一维向量的余弦相似度。

    Args:
        vec_a: 向量 A。
        vec_b: 向量 B。

    Returns:
        [-1.0, 1.0] 范围内的浮点数。

    Raises:
        ValueError: 当两个向量维度不一致、非一维，或任意一个为零向量时抛出。
    """
    # TODO: 使用 numpy 实现余弦相似度计算
    # 提示：
    # 1. 转换为 np.asarray(..., dtype=np.float64)
    # 2. 校验 a.ndim == 1, b.ndim == 1 且 a.shape == b.shape
    # 3. 计算 norm_a = np.linalg.norm(a), norm_b = np.linalg.norm(b)
    # 4. 若任一范数为 0，抛出 ValueError("零向量无法计算余弦相似度")
    # 5. 返回 float(np.dot(a, b) / (norm_a * norm_b))
    raise NotImplementedError("请在 cosine_similarity 中实现余弦相似度计算")


def batch_cosine_similarity(query_vec: np.ndarray, doc_matrix: np.ndarray) -> np.ndarray:
    """批量计算查询向量与文档向量矩阵中每一行的余弦相似度。

    Args:
        query_vec: 形状为 (d,) 的一维数组。
        doc_matrix: 形状为 (N, d) 的二维数组。

    Returns:
        形状为 (N,) 的相似度数组。
    """
    # TODO: 使用矩阵乘法实现高效批量余弦相似度
    # 提示：
    # 1. 检查 doc_matrix.ndim == 2 且 doc_matrix.shape[1] == query_vec.shape[0]
    # 2. 对 query_vec 和 doc_matrix 每一行做 L2 归一化（注意处理除零保护）
    # 3. 返回 normalized_docs @ normalized_query
    raise NotImplementedError("请在 batch_cosine_similarity 中实现矩阵相似度计算")


class BaseEmbedder(ABC):
    """Embedder 抽象基类，便于在真实 API 与本地 Mock 之间无缝切换。"""

    model_name: str

    @abstractmethod
    def embed_texts(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        """将一组文本批量映射为向量列表。"""

    def embed_query(self, query: str) -> list[float]:
        """将单条查询映射为向量。"""
        vectors = self.embed_texts([query], batch_size=1)
        return vectors[0]


class MockHashEmbedder(BaseEmbedder):
    """仅供离线自测代码框架使用的确定性假向量器（无真实语义能力，请勿用于正式检索）。"""

    def __init__(self, dim: int = 128) -> None:
        self.dim = dim
        self.model_name = f"mock-hash-{dim}d"

    def embed_texts(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        results: list[list[float]] = []
        for text in texts:
            vec = np.zeros(self.dim, dtype=np.float32)
            for token in text.lower().split():
                digest = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16)
                vec[digest % self.dim] += 1.0
            norm = float(np.linalg.norm(vec))
            if norm > 0:
                vec = vec / norm
            else:
                vec[0] = 1.0
            results.append(vec.tolist())
        return results


class OpenAIEmbedder(BaseEmbedder):
    """调用 OpenAI 兼容协议的 Embedding API（支持 OpenAI / SiliconFlow / DashScope 等）。"""

    def __init__(
        self,
        api_key: str,
        model_name: str = "text-embedding-3-small",
        base_url: str | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("EMBEDDING_API_KEY 不能为空，请检查 .env 配置")
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = base_url
        # TODO: 初始化 OpenAI 客户端（from openai import OpenAI）
        # 提示：self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.client: Any = None

    def embed_texts(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        """分批调用 Embedding API 返回浮点向量列表。

        Args:
            texts: 待向量化的非空文本列表。
            batch_size: 每批最大文本条数。

        Returns:
            与 texts 等长的二维浮点列表，每条向量维度一致。
        """
        # TODO: 实现分批调用 Embedding API
        # 提示：
        # 1. 空列表直接返回 []
        # 2. 对每条文本做简单清洗（如 strip()），若发现空字符串则抛出 ValueError
        # 3. 按 batch_size 切片循环调用：
        #    resp = self.client.embeddings.create(model=self.model_name, input=batch)
        # 4. 注意按 item.index 排序（确保顺序一致）再提取 item.embedding
        # 5. 校验最终返回向量数量 == len(texts)，且所有向量维度一致
        raise NotImplementedError("请在 OpenAIEmbedder.embed_texts 中实现 API 调用")


def load_chunks_from_jsonl(jsonl_path: Path) -> list[dict[str, Any]]:
    """读取 Day 50 生成的 JSONL 切片文件。"""
    # TODO: 逐行解析 JSONL 文件返回 list[dict]
    # 提示：使用 encoding="utf-8"，忽略空行
    raise NotImplementedError("请在 load_chunks_from_jsonl 中实现切片加载")


def get_or_build_embeddings(
    chunks: list[dict[str, Any]],
    embedder: BaseEmbedder,
    cache_path: Path,
) -> np.ndarray:
    """加载本地向量缓存；若缓存不存在或模型名称/条数不匹配，则重新生成并保存。

    Returns:
        形状为 (len(chunks), dim) 的 numpy float32 数组。
    """
    # TODO: 实现缓存读写逻辑
    # 提示：
    # 1. 如果 cache_path 存在，读取 JSON，检查：
    #    data["model_name"] == embedder.model_name
    #    and data["chunk_ids"] == [c["chunk_id"] for c in chunks]
    #    匹配则直接返回 np.asarray(data["embeddings"], dtype=np.float32)
    # 2. 否则调用 embedder.embed_texts([c["text"] for c in chunks])
    # 3. 保存 model_name, dimension, chunk_ids, embeddings 到 cache_path（确保父目录存在）
    # 4. 返回 np.asarray(embeddings, dtype=np.float32)
    raise NotImplementedError("请在 get_or_build_embeddings 中实现向量缓存逻辑")


def search_similar_chunks(
    query: str,
    chunks: list[dict[str, Any]],
    doc_embeddings: np.ndarray,
    embedder: BaseEmbedder,
    top_k: int = 3,
) -> list[SearchResult]:
    """根据自然语言查询返回最相似的 Top-K 切片。"""
    # TODO: 实现语义检索逻辑
    # 提示：
    # 1. query_vec = np.asarray(embedder.embed_query(query), dtype=np.float32)
    # 2. 调用 batch_cosine_similarity(query_vec, doc_embeddings) 得到 scores
    # 3. 取分数最高的 top_k 个索引（注意 top_k 可能大于 len(chunks)）
    # 4. 封装为 SearchResult 列表按 score 降序返回
    raise NotImplementedError("请在 search_similar_chunks 中实现 Top-K 检索")


def build_embedder_from_env() -> BaseEmbedder:
    """优先从环境变量创建真实 OpenAIEmbedder；未配置 Key 时回退到 MockHashEmbedder。"""
    load_dotenv()
    api_key = os.getenv("EMBEDDING_API_KEY") or os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("EMBEDDING_BASE_URL") or os.getenv("OPENAI_BASE_URL")
    model = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

    if api_key:
        print(f"使用真实 Embedding API: model={model}, base_url={base_url or 'default'}")
        return OpenAIEmbedder(api_key=api_key, model_name=model, base_url=base_url)

    print("[提示] 未检测到 EMBEDDING_API_KEY，当前回退到 MockHashEmbedder（仅验证流程）。")
    return MockHashEmbedder(dim=128)


def _run_self_checks() -> None:
    """运行数学校验与论文切片语义检索实验。"""
    # 1. 余弦相似度基础断言
    assert abs(cosine_similarity([1.0, 0.0], [1.0, 0.0]) - 1.0) < 1e-6
    assert abs(cosine_similarity([1.0, 0.0], [0.0, 1.0]) - 0.0) < 1e-6
    assert abs(cosine_similarity([1.0, 0.0], [-2.0, 0.0]) - (-1.0)) < 1e-6

    # 2. 加载 Day 50 切片
    day50_chunks_path = (
        Path(__file__).resolve().parent.parent
        / "day50-rag-fundamentals"
        / "output"
        / "eeg_chunks.jsonl"
    )
    if not day50_chunks_path.exists():
        print(f"未找到 {day50_chunks_path}，请先完成并运行 Day 50 的 chunker.py！")
        return

    chunks = load_chunks_from_jsonl(day50_chunks_path)
    embedder = build_embedder_from_env()
    cache_file = Path(__file__).parent / "output" / "eeg_embeddings_cache.json"
    doc_embeddings = get_or_build_embeddings(chunks, embedder, cache_file)
    print(f"向量矩阵形状: {doc_embeddings.shape}")

    test_queries = [
        "How does NeuroBridge-LM prevent codebook collapse in VQ-VAE?",
        "What BLEU-1 score did NeuroBridge-LM achieve on ZuCo 2.0?",
        "这篇论文是如何做脑电信号预处理和去除眨眼伪迹的？",
    ]

    for query in test_queries:
        print("\n" + "=" * 70)
        print(f"Query: {query}")
        results = search_similar_chunks(query, chunks, doc_embeddings, embedder, top_k=3)
        for rank, item in enumerate(results, start=1):
            section = item.metadata.get("section", "N/A")
            preview = item.text.replace("\n", " ")[:140]
            print(f"  #{rank} [{item.score:.4f}] {item.chunk_id} ({section}): {preview}...")


if __name__ == "__main__":
    _run_self_checks()
