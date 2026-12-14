"""Day 35（第 7 周）动手练习：向量数据库封装（ChromaDB 持久化入库与 Top-K 检索）。

================================================================================
一、学习目标与业务背景
================================================================================
Day 34 使用内存 NumPy 矩阵做暴力检索适合实验验证，但真实知识库需要数据持久化、
增量幂等更新（Upsert）、基于 HNSW 近似最近邻（ANN）的快速检索以及按章节/来源
做 Metadata 条件过滤。本练习使用轻量级嵌入式向量数据库 ChromaDB 封装 `PaperVectorStore`，
并将持久化库保存在 `chroma_db/` 目录下，供 Day 36 端到端 RAG 流水线直接加载使用。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 前置任务：请先完成并运行 Day 34 的 `chunker.py` 与 `embeddings_lab.py`，
   确保 `../day34-rag-chunking-embeddings/output/eeg_chunks.jsonl` 已生成。
2. 依赖安装：
       pip install chromadb numpy python-dotenv openai
3. 运行命令（在当前目录执行，未配置 API Key 时自动使用 MockHashEmbedder 完成测试）：
       python vector_store.py

================================================================================
三、任务清单
================================================================================
1. 实现 `sanitize_metadata()`：清洗元数据以严格满足 ChromaDB 仅支持标量值的约束。
2. 实现 `PaperVectorStore.__init__()`：初始化 `chromadb.PersistentClient` 与 `cosine` 距离集合。
3. 实现 `PaperVectorStore.count()`：返回当前集合中已入库的切片总数。
4. 实现 `PaperVectorStore.upsert_chunks()`：校验长度一致、清洗元数据并幂等写入向量库。
5. 实现 `PaperVectorStore.query()`：支持 Top-K 相似度检索、Metadata `where` 过滤及距离转相似度。
6. 实现 `PaperVectorStore.delete_by_source()`：按来源文件名清理旧切片以支持增量重建。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `chromadb.PersistentClient(path: str = "./chroma") -> ClientAPI`
   - 参数说明：`path` (`str`) 为本地持久化存储目录路径（务必传 `str(self.persist_dir)`）。
   - 作用：自动创建 SQLite + HNSW 索引文件；进程重启后用相同 `path` 即可无损恢复全部向量数据。

2. `client.get_or_create_collection(name: str, metadata: dict[str, Any] | None = None) -> Collection`
   - 参数说明：
     * `name` (`str`): 集合名（3~63 字符，仅字母/数字/下划线/连字符；本脚本已按模型名隔离集合避免维度冲突）。
     * `metadata` (`dict | None`): **极关键参数！**ChromaDB 默认使用 `"l2"`（欧氏距离），
       做文本余弦相似度检索必须显式传 `metadata={"hnsw:space": "cosine"}`！
   - 注意事项：集合创建后无法直接更改 `hnsw:space`，如需修改必须删除 `chroma_db/` 目录或新建集合。

3. `collection.upsert(*, ids: list[str], embeddings: list[list[float]], documents: list[str], metadatas: list[dict[str, str | int | float | bool]]) -> None`
   - 参数说明：4 个列表必须等长且非空；`ids` 必须全局唯一。
   - 作用：同 `id` 已存在则覆盖更新，不存在则插入（幂等写入，优于 `add()` 避免重复写入报错）。
   - **常见异常**：
     * 任一 metadata 值为 `None`、`list` 或嵌套 `dict` 时抛出 `ValueError`（因此必须先过 `sanitize_metadata()`）。
     * 向量维度与已有集合不一致时抛出 `InvalidDimensionException`。

4. `collection.query(*, query_embeddings: list[list[float]], n_results: int = 10, where: dict[str, Any] | None = None, include: list[str] = ["documents", "metadatas", "distances"]) -> QueryResult`
   - 参数说明：
     * `query_embeddings` (`list[list[float]]`): **批量二维列表**，单条查询也必须包成 `[query_embedding]`！
     * `n_results` (`int`): 返回条数，务必用 `min(top_k, self.count())` 避免大于库内总数时报错/告警。
     * `where` (`dict | None`): 元数据过滤条件，如 `{"section": "5. Experiments and Results"}` 或 `{"$and": [...]}`。
     * `include` (`list[str]`): 控制返回哪些字段（`ids` 永远自动返回）。
   - 返回值结构（**二维嵌套字典，必须取 `[0]` 解包**）：
     * `raw["ids"][0]` (`list[str]`)
     * `raw["documents"][0]` (`list[str]`)
     * `raw["metadatas"][0]` (`list[dict]`)
     * `raw["distances"][0]` (`list[float]`): **余弦距离 `distance = 1.0 - cosine_similarity`**（范围 `[0, 2]`，越小越相似！），
       必须换算为 `score = 1.0 - float(dist)`（越大越相似）！

5. `collection.count() -> int` 与 `collection.delete(*, ids: list[str] | None = None, where: dict[str, Any] | None = None) -> None`
   - `count()` 返回当前集合文档总数；`delete(where={"source": source})` 删除匹配过滤条件的全部切片。
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# 允许复用 Day 34 的 Embedder 与数据加载工具（不强制，亦可自行导入）
DAY34_DIR = Path(__file__).resolve().parent.parent / "day34-rag-chunking-embeddings"
if str(DAY34_DIR) not in sys.path:
    sys.path.insert(0, str(DAY34_DIR))


@dataclass
class RetrievedChunk:
    """向量库返回的标准化检索结果。"""

    chunk_id: str
    score: float  # 余弦相似度，越大越相似（约在 [-1, 1]）
    text: str
    metadata: dict[str, Any]


def sanitize_metadata(metadata: dict[str, Any]) -> dict[str, str | int | float | bool]:
    """清洗元数据字典以满足 ChromaDB 对值类型的严格限制（仅允许 str / int / float / bool）。

    Args:
        metadata (dict[str, Any]): 原始切片元数据字典（可能包含 `None`、列表、元组或嵌套对象）。

    Returns:
        dict[str, str | int | float | bool]: 清洗后的扁平字典，所有键为 `str`，所有值均被 ChromaDB 合法接受。

    实现步骤与边界条件：
        1. 遍历 `metadata.items()`，将键统一转为 `str(k)`。
        2. 若 `value is None`：跳过该键（或转为 `""`，推荐直接跳过避免无意义过滤字段）。
        3. 若 `isinstance(value, (str, int, float, bool))`：直接保留原值（注意 Python 中 `bool` 也是 `int` 子类）。
        4. 若 `isinstance(value, (list, tuple))`：用 `", ".join(str(x) for x in value)` 拼接为字符串。
        5. 其他任意复杂对象（如 `dict`、`Path`、`datetime`）：用 `str(value)` 转为字符串。
        6. 注意边界：ChromaDB 要求非空 metadata 时至少保留 1 个键值对（如果清洗后为空，写入时可视需要补默认键或保持空字典由上层处理）。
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
        """初始化持久化 ChromaDB 客户端并获取/创建 cosine 距离空间的 Collection。

        Args:
            persist_dir (Path): 本地持久化存储目录路径（不存在时自动创建）。
            collection_name (str, optional): 集合名称，默认 `"eeg_papers"`。
                建议将模型名拼入集合名，避免不同向量维度模型共用同一集合导致冲突。

        Raises:
            ImportError: 当尚未安装 `chromadb` 时抛出（请执行 `pip install chromadb`）。
            ValueError: 当 `collection_name` 不符合 ChromaDB 命名规范时由底层抛出。

        实现步骤与边界条件：
            1. 导入 `import chromadb`。
            2. 调用 `self.persist_dir.mkdir(parents=True, exist_ok=True)` 确保目录存在。
            3. `self.client = chromadb.PersistentClient(path=str(self.persist_dir))`。
            4. `self.collection = self.client.get_or_create_collection(name=collection_name, metadata={"hnsw:space": "cosine"})`。
        """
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
        """返回当前集合中已持久化的切片总数。

        Returns:
            int: 集合内的记录条数（空集合返回 `0`）。
        """
        # TODO: 返回 self.collection.count()
        raise NotImplementedError("请在 count 中返回集合记录数")

    def upsert_chunks(
        self,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> int:
        """将切片文本、向量及清洗后的元数据幂等写入向量库（存在同 chunk_id 则覆盖更新）。

        Args:
            chunks (list[dict[str, Any]]): 切片字典列表，每条必须包含 `"chunk_id"`、`"text"`，可选 `"metadata"`。
            embeddings (list[list[float]]): 与 `chunks` 等长且一一对应的浮点向量列表。

        Returns:
            int: 本次成功 upsert 的切片数量（`chunks` 为空时返回 `0`）。

        Raises:
            ValueError: 当 `len(chunks) != len(embeddings)` 时抛出。

        实现步骤与边界条件：
            1. 若 `not chunks`：直接返回 `0`（避免向 Chroma 传空列表报错）。
            2. 若 `len(chunks) != len(embeddings)`：`raise ValueError("chunks 与 embeddings 长度不一致")`。
            3. 提取 `ids = [str(c["chunk_id"]) for c in chunks]`、
               `documents = [str(c["text"]) for c in chunks]`、
               `metadatas = [sanitize_metadata(c.get("metadata", {})) for c in chunks]`。
            4. 调用 `self.collection.upsert(ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas)`。
            5. 返回 `len(chunks)`。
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
        """按查询向量检索 Top-K 相关切片，支持可选的 Metadata 条件过滤。

        Args:
            query_embedding (list[float]): 一维查询浮点向量（维度须与入库向量一致）。
            top_k (int, optional): 期望返回的最大切片数量，默认 `5`。
            where (dict[str, Any] | None, optional): Chroma 格式的元数据过滤字典，
                例如 `{"section": "5. Experiments and Results"}`，默认 `None` 表示全库检索。

        Returns:
            list[RetrievedChunk]: 按余弦相似度 `score` 降序排列的检索结果列表；
                空库或 `top_k <= 0` 时返回 `[]`。

        实现步骤与边界条件：
            1. 查询 `total = self.count()`；若 `total == 0` 或 `top_k <= 0`，直接返回 `[]`。
            2. 计算 `effective_k = min(top_k, total)`（避免 `n_results` 超过集合记录总数）。
            3. 调用 `self.collection.query(query_embeddings=[query_embedding], n_results=effective_k, where=where, include=["documents", "metadatas", "distances"])`。
            4. 安全解包二维返回结果（先判断 `raw["ids"]` 与 `raw["ids"][0]` 非空）：
               `ids = raw["ids"][0]`, `docs = raw["documents"][0]`, `metas = raw["metadatas"][0]`, `dists = raw["distances"][0]`。
            5. 将 cosine distance 换算为相似度 `score = 1.0 - float(dist)`，封装为 `RetrievedChunk` 列表返回
               （注意 `meta or {}` 防止元数据为 `None`）。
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
        """按文档来源文件名删除对应全部切片（常用于源文档更新前清理旧索引）。

        Args:
            source (str): 切片 `metadata["source"]` 对应的文件名，例如 `"eeg_decoding_overview.txt"`。

        Returns:
            None

        实现步骤与边界条件：
            调用 `self.collection.delete(where={"source": source})`（若 `source` 为空串可直接忽略或抛出 `ValueError`）。
        """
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
        / "day34-rag-chunking-embeddings"
        / "output"
        / "eeg_chunks.jsonl"
    )
    if not chunks_path.exists():
        print(f"未找到 {chunks_path}，请先运行 Day 34 的 chunker.py 生成切片！")
        return

    chunks = load_chunks_from_jsonl(chunks_path)
    embedder = build_embedder_from_env()
    cache_path = DAY34_DIR / "output" / "eeg_embeddings_cache.json"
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
