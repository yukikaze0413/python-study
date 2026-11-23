"""Day 52 练习脚手架：向量数据库封装（ChromaDB 持久化入库与 Top-K 检索）。

运行方式：
    python vector_store.py

完成所有 TODO 后，本脚本将：
1. 初始化持久化 ChromaDB 向量库（使用 cosine 距离空间）；
2. 将 Day 50/51 的论文切片与向量幂等写入（Upsert）；
3. 支持 Top-K 相似度检索、Metadata 条件过滤以及按来源删除；
4. 验证进程重新加载同一目录后，向量数据依然可读。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# 允许复用 Day 51 的 Embedder 与数据加载工具（不强制，亦可自行导入）
DAY51_DIR = Path(__file__).resolve().parent.parent / "day51-embeddings-similarity"
if str(DAY51_DIR) not in sys.path:
    sys.path.insert(0, str(DAY51_DIR))


@dataclass
class RetrievedChunk:
    """向量库返回的标准化检索结果。"""

    chunk_id: str
    score: float  # 余弦相似度，越大越相似（约在 [-1, 1]）
    text: str
    metadata: dict[str, Any]


def sanitize_metadata(metadata: dict[str, Any]) -> dict[str, str | int | float | bool]:
    """清洗 metadata 以满足 ChromaDB 对值类型的限制（仅允许 str/int/float/bool）。

    Args:
        metadata: 原始元数据字典。

    Returns:
        清洗后的扁平元数据字典。
    """
    # TODO: 实现 metadata 清洗
    # 提示：
    # 1. 遍历 metadata.items()
    # 2. 若 value is None，跳过或转为空字符串 ""
    # 3. 若 isinstance(value, (str, int, float, bool))，直接保留
    # 4. 若是 list/tuple，用 ", ".join(map(str, value)) 转为字符串
    # 5. 其他复杂对象用 str(value) 转换
    raise NotImplementedError("请在 sanitize_metadata 中实现元数据清洗")


class PaperVectorStore:
    """基于 ChromaDB 的本地持久化论文向量库封装。"""

    def __init__(
        self,
        persist_dir: Path,
        collection_name: str = "eeg_papers",
    ) -> None:
        self.persist_dir = Path(persist_dir)
        self.collection_name = collection_name
        # TODO: 初始化 chromadb.PersistentClient 与 cosine 距离 Collection
        # 提示：
        # 1. import chromadb
        # 2. self.persist_dir.mkdir(parents=True, exist_ok=True)
        # 3. self.client = chromadb.PersistentClient(path=str(self.persist_dir))
        # 4. self.collection = self.client.get_or_create_collection(
        #        name=collection_name,
        #        metadata={"hnsw:space": "cosine"},
        #    )
        self.client: Any = None
        self.collection: Any = None
        raise NotImplementedError("请在 PaperVectorStore.__init__ 中初始化 ChromaDB")

    def count(self) -> int:
        """返回当前集合中的切片总数。"""
        # TODO: 返回 self.collection.count()
        raise NotImplementedError("请在 count 中返回集合记录数")

    def upsert_chunks(
        self,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> int:
        """将切片文本、向量及元数据幂等写入向量库。

        Args:
            chunks: 包含 chunk_id, text, metadata 字段的字典列表。
            embeddings: 与 chunks 一一对应的向量列表。

        Returns:
            本次成功写入的切片数量。
        """
        # TODO: 实现校验与 upsert 写入
        # 提示：
        # 1. 若 chunks 为空，直接返回 0
        # 2. 校验 len(chunks) == len(embeddings)，否则抛出 ValueError
        # 3. 提取 ids, documents, metadatas（对每条 metadata 调用 sanitize_metadata）
        # 4. 调用 self.collection.upsert(ids=..., embeddings=..., documents=..., metadatas=...)
        # 5. 返回 len(chunks)
        raise NotImplementedError("请在 upsert_chunks 中实现向量写入")

    def query(
        self,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[RetrievedChunk]:
        """按查询向量检索 Top-K 相关切片，可选 Metadata 过滤条件。

        Args:
            query_embedding: 查询向量。
            top_k: 期望返回条数。
            where: Chroma 格式的元数据过滤字典，例如 {"section": "4. Methodology"}。

        Returns:
            按相似度降序排列的 RetrievedChunk 列表。
        """
        # TODO: 实现 Top-K 检索与结果解包
        # 提示：
        # 1. 先检查 total = self.count()；若 total == 0 或 top_k <= 0，返回 []
        # 2. effective_k = min(top_k, total)
        # 3. 调用 self.collection.query(
        #        query_embeddings=[query_embedding],
        #        n_results=effective_k,
        #        where=where,
        #        include=["documents", "metadatas", "distances"],
        #    )
        # 4. 解包 raw["ids"][0], raw["documents"][0], raw["metadatas"][0], raw["distances"][0]
        # 5. 将 cosine distance 换算为 score = 1.0 - float(dist)，封装为 RetrievedChunk 列表
        raise NotImplementedError("请在 query 中实现 Top-K 向量检索")

    def delete_by_source(self, source: str) -> None:
        """按文档来源文件名删除对应切片（用于文档更新后重建索引）。"""
        # TODO: 调用 self.collection.delete(where={"source": source})
        raise NotImplementedError("请在 delete_by_source 中实现按来源删除")


# =============================================================================
# 可选对照参考：pgvector 建表与查询 SQL 模板（供 PostgreSQL 用户扩展）
# =============================================================================
PGVECTOR_SCHEMA_SQL = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS paper_chunks (
    chunk_id   TEXT PRIMARY KEY,
    source     TEXT NOT NULL,
    title      TEXT,
    section    TEXT,
    content    TEXT NOT NULL,
    embedding  VECTOR(1536) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_paper_chunks_hnsw
    ON paper_chunks USING hnsw (embedding vector_cosine_ops);
"""


def _run_self_checks() -> None:
    """运行入库、幂等写入、重启持久化加载及过滤检索验证。"""
    from embeddings_lab import (
        build_embedder_from_env,
        get_or_build_embeddings,
        load_chunks_from_jsonl,
    )

    chunks_path = (
        Path(__file__).resolve().parent.parent
        / "day50-rag-fundamentals"
        / "output"
        / "eeg_chunks.jsonl"
    )
    if not chunks_path.exists():
        print(f"未找到 {chunks_path}，请先运行 Day 50 的 chunker.py 生成切片！")
        return

    chunks = load_chunks_from_jsonl(chunks_path)
    embedder = build_embedder_from_env()
    cache_path = DAY51_DIR / "output" / "eeg_embeddings_cache.json"
    doc_embeddings = get_or_build_embeddings(chunks, embedder, cache_path)

    # 集合名绑定模型标识，避免不同维度模型冲突
    safe_model = embedder.model_name.replace("/", "_").replace("-", "_")
    persist_dir = Path(__file__).parent / "chroma_db"
    collection_name = f"eeg_papers_{safe_model}"

    store = PaperVectorStore(persist_dir=persist_dir, collection_name=collection_name)
    inserted = store.upsert_chunks(chunks, doc_embeddings.tolist())
    count_after_first = store.count()
    # 验证幂等性：再次 upsert 不应增加记录数
    store.upsert_chunks(chunks, doc_embeddings.tolist())
    assert store.count() == count_after_first == inserted, "upsert 应具备幂等性，不应重复叠加！"
    print(f"向量库写入成功，总切片数: {store.count()} (目录: {persist_dir})")

    # 模拟进程重启：重新实例化一个指向相同目录的 store 直接查询
    reloaded_store = PaperVectorStore(persist_dir=persist_dir, collection_name=collection_name)
    assert reloaded_store.count() == inserted, "持久化目录重新加载后记录数应保持一致"

    query_text = "What datasets were used to evaluate NeuroBridge-LM?"
    q_vec = embedder.embed_query(query_text)

    print(f"\n[全局检索] Query: {query_text}")
    for i, item in enumerate(reloaded_store.query(q_vec, top_k=3), start=1):
        print(
            f"  #{i} score={item.score:.4f} | {item.chunk_id} | section={item.metadata.get('section')}"
        )

    # 验证 Metadata 过滤
    target_section = "5. Experiments and Results"
    print(f"\n[过滤检索 where section='{target_section}']")
    filtered = reloaded_store.query(q_vec, top_k=3, where={"section": target_section})
    for i, item in enumerate(filtered, start=1):
        assert item.metadata.get("section") == target_section
        print(f"  #{i} score={item.score:.4f} | {item.chunk_id} | {item.text[:100]}...")


if __name__ == "__main__":
    _run_self_checks()
