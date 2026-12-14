"""Day 34（第 7 周）动手练习：Embedding API 调用、余弦相似度与暴力语义检索。

================================================================================
一、学习目标与业务背景
================================================================================
传统关键词匹配无法解决中英文跨语言检索或同义词语义匹配（例如用中文问“如何去除眨眼伪迹”
检索英文 EEG 论文片段）。本练习带你从零理解语义检索的数学本质（余弦相似度与矩阵归一化
批量计算），封装支持本地向量缓存的 Embedding API 客户端（避免重复计费），并用纯 NumPy
跑通端到端 Top-K 语义检索。本文件的 `BaseEmbedder`、`batch_cosine_similarity` 与
`build_embedder_from_env` 将被 Day 35~38 全部后续实验直接复用！

================================================================================
二、前置依赖与运行方式
================================================================================
1. 前置任务：请先完成并运行本目录下的 `chunker.py`，生成 `output/eeg_chunks.jsonl`。
2. 依赖安装：
       pip install numpy python-dotenv openai
   注：未配置 API Key 时会自动回退到内置 `MockHashEmbedder` 验证全流程；配置真实
   Embedding API Key 后可体验真正的跨语言语义召回效果。
3. 环境变量（可选，支持 `.env` 文件或 Windows PowerShell）：
       $env:EMBEDDING_API_KEY = "sk-..."                     # 或复用 OPENAI_API_KEY
       $env:EMBEDDING_BASE_URL = "https://api.openai.com/v1" # 支持 SiliconFlow / DashScope 等兼容端点
       $env:EMBEDDING_MODEL = "text-embedding-3-small"       # 默认 text-embedding-3-small
4. 运行命令（在当前目录执行）：
       python embeddings_lab.py

================================================================================
三、任务清单
================================================================================
1. 实现 `cosine_similarity()`：计算两个一维向量的余弦相似度，校验维度一致与非零向量。
2. 实现 `batch_cosine_similarity()`：基于 L2 行归一化 + 矩阵乘法 `@` 一次性计算 (N,) 相似度。
3. 补全 `OpenAIEmbedder.__init__()` 与 `embed_texts()`：分批调用 Embedding API 并按 `index` 排序。
4. 实现 `load_chunks_from_jsonl()`：UTF-8 逐行加载 `chunker.py` 生成的切片 JSONL。
5. 实现 `get_or_build_embeddings()`：基于模型名与 `chunk_ids` 指纹的本地向量缓存读写。
6. 实现 `search_similar_chunks()`：基于查询向量计算 Top-K 最相关切片并按分值降序返回。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `numpy` 向量与矩阵运算核心 API（`import numpy as np`）
   - `np.asarray(a, dtype=np.float64 | np.float32) -> np.ndarray`
     * 将 Python `list[float]` 转为 NumPy 数组。单对计算建议 `np.float64` 减少精度误差；
       大矩阵缓存建议 `np.float32` 节省一半内存。
   - `np.linalg.norm(x, ord=None, axis=None, keepdims=False) -> float | np.ndarray`
     * `axis=None`：计算一维向量的 L2 范数（标量 `float`）。
     * `axis=1, keepdims=True`：对二维矩阵 `(N, d)` 逐行求 L2 范数，返回 `(N, 1)`，可直接用于广播除法
       `doc_matrix / norms`！
     * **防除零坑点**：若某一行范数为 0，直接相除会产生 `NaN`；建议先用
       `safe_norms = np.where(doc_norms == 0, 1.0, doc_norms)` 保护。
   - `np.dot(a, b)` 与矩阵乘法运算符 `@`
     * `normalized_docs @ normalized_query`：`(N, d) @ (d,) -> (N,)`，时间复杂度与向量化速度远优于 Python `for` 循环。
   - `np.argsort(a) -> np.ndarray`
     * 返回使数组**升序**排列的下标数组；取 Top-K 降序下标写法：`np.argsort(scores)[::-1][:k]`。
   - `arr.ndim`（维度数）、`arr.shape`（各轴尺寸元组）、`arr.tolist()`（转为原生 Python 列表，供 `json.dump` 保存）。

2. `abc.ABC` 与 `@abc.abstractmethod`
   - 作用：定义抽象基类 `BaseEmbedder`，强制所有子类必须实现 `embed_texts()`，无法直接实例化基类。

3. `openai.OpenAI(api_key: str, base_url: str | None = None)` 与 `client.embeddings.create(...)`
   - 签名：`client.embeddings.create(*, model: str, input: str | list[str], encoding_format: str = "float") -> CreateEmbeddingResponse`
   - 参数说明：
     * `model` (`str`): 向量模型名，如 `"text-embedding-3-small"`、`"BAAI/bge-m3"`。
     * `input` (`list[str]`): 本批待向量化的非空文本列表（单批不宜过大，默认 `batch_size=32`，
       且不允许包含空字符串 `""`，否则 API 返回 400 错误）。
   - 返回值：`resp.data` 为 `list[Embedding]`，每项属性：
     * `item.index` (`int`): 对应输入 `batch` 中的原始位置索引。
     * `item.embedding` (`list[float]`): 生成的浮点向量。
   - **注意事项**：务必按 `sorted(resp.data, key=lambda x: x.index)` 排序后再提取向量，防止网关乱序！

4. `dotenv.load_dotenv(dotenv_path=None, override: bool = False) -> bool`
   - 作用：自动向上查找并加载 `.env` 文件中的键值对到进程环境变量；`override=False` 表示不覆盖已手动设置的环境变量。

5. `json.loads(line)` / `json.load(fp)` / `json.dump(obj, fp, ensure_ascii=False)`
   - 注意事项：NumPy 数组 `np.ndarray` 不能直接 `json.dump`，必须先调用 `.tolist()` 转换为原生嵌套列表！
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
    """计算两个一维向量的余弦相似度：cos(a, b) = (a · b) / (||a||_2 * ||b||_2)。

    Args:
        vec_a (list[float] | np.ndarray): 一维向量 A，长度须 >= 1 且非零向量。
        vec_b (list[float] | np.ndarray): 一维向量 B，维度须与 `vec_a` 完全一致且非零向量。

    Returns:
        float: `[-1.0, 1.0]` 范围内的余弦相似度标量（1.0 同向，0.0 正交，-1.0 反向）。

    Raises:
        ValueError: 当任一输入不是一维向量、长度为 0、两个向量维度不一致，或任一向量为零向量时抛出。

    实现步骤与边界条件：
        1. 用 `a = np.asarray(vec_a, dtype=np.float64)`、`b = np.asarray(vec_b, dtype=np.float64)` 转换。
        2. 校验 `a.ndim == 1 and b.ndim == 1`、`a.size > 0` 以及 `a.shape == b.shape`，不满足抛出 `ValueError`。
        3. 计算 `norm_a = float(np.linalg.norm(a))`、`norm_b = float(np.linalg.norm(b))`；
           若 `norm_a == 0.0 or norm_b == 0.0`，`raise ValueError("零向量无法计算余弦相似度")`。
        4. 返回 `float(np.dot(a, b) / (norm_a * norm_b))`（可用 `float(np.clip(..., -1.0, 1.0))` 防止浮点溢出如 `1.0000000002`）。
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
    """使用向量化矩阵乘法批量计算单个查询向量与文档矩阵每一行的余弦相似度。

    Args:
        query_vec (np.ndarray): 形状为 `(d,)` 的一维查询向量。
        doc_matrix (np.ndarray): 形状为 `(N, d)` 的二维文档向量矩阵（N 为切片数，d 为向量维度）。

    Returns:
        np.ndarray: 形状为 `(N,)` 的一维浮点数组，第 `i` 个元素为 `query_vec` 与 `doc_matrix[i]` 的余弦相似度；
            若 `doc_matrix` 为空矩阵 `(0, d)`，返回形状 `(0,)` 的空数组。

    Raises:
        ValueError: 当 `query_vec.ndim != 1`、`doc_matrix.ndim != 2`、`doc_matrix.shape[1] != query_vec.shape[0]`，
            或 `query_vec` 为零向量时抛出。

    实现步骤与边界条件：
        1. 将输入转为 `np.float64` 数组，校验 `q.ndim == 1`、`docs.ndim == 2` 及 `docs.shape[1] == q.shape[0]`。
        2. 若 `docs.shape[0] == 0`，直接返回 `np.array([], dtype=np.float64)`。
        3. 计算 `q_norm = np.linalg.norm(q)`，为 0 时抛出 `ValueError`；`q_unit = q / q_norm`。
        4. 计算 `doc_norms = np.linalg.norm(docs, axis=1, keepdims=True)`，对零行用 `np.where(doc_norms == 0, 1.0, doc_norms)`
           避免出现 `NaN`（零文档行相似度自然为 0.0）。
        5. 计算并返回 `(docs / safe_doc_norms) @ q_unit`。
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
        """初始化 OpenAI 兼容 Embedding 客户端。

        Args:
            api_key (str): Embedding 服务 API 密钥，不能为空字符串。
            model_name (str, optional): 向量模型名称，默认 `"text-embedding-3-small"`。
            base_url (str | None, optional): 自定义兼容服务端点 URL（如 SiliconFlow / DashScope），
                默认 `None` 使用官方端点。

        Raises:
            ValueError: 当 `api_key` 为空时抛出。
        """
        if not api_key:
            raise ValueError("EMBEDDING_API_KEY 不能为空，请检查 .env 配置")
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = base_url
        # TODO: 初始化 OpenAI 客户端（from openai import OpenAI）
        # 提示：self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.client: Any = None

    def embed_texts(self, texts: list[str], batch_size: int = 32) -> list[list[float]]:
        """分批调用 OpenAI 兼容 Embedding API，返回与输入严格一一对应的浮点向量列表。

        Args:
            texts (list[str]): 待向量化的文本列表；所有元素 `.strip()` 后均须非空。
            batch_size (int, optional): 单次 API 请求最大文本条数（须 >= 1），默认 `32`。

        Returns:
            list[list[float]]: 与 `texts` 等长、顺序一致的二维浮点列表；当 `texts == []` 时返回 `[]`。

        Raises:
            ValueError: 当 `batch_size <= 0`、存在空/纯空白文本，或返回数量/维度不一致时抛出。
            RuntimeError: 当 `self.client` 未在 `__init__` 中初始化时抛出。
            openai.OpenAIError: API 鉴权失败、限流或网络异常时由 SDK 抛出。

        实现步骤与边界条件：
            1. 若 `not texts`，直接返回 `[]`；校验 `batch_size >= 1`。
            2. 清洗每条文本 `cleaned = [t.strip() for t in texts]`，若有任意空串则 `raise ValueError(...)`。
            3. 按步长 `batch_size` 分片循环：`for i in range(0, len(cleaned), batch_size):`，
               调用 `resp = self.client.embeddings.create(model=self.model_name, input=batch)`。
            4. 对 `resp.data` 按 `key=lambda item: item.index` 排序后收集 `item.embedding`。
            5. 校验总向量数 `len(all_vectors) == len(texts)` 且所有向量长度（维度）相同后返回。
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
    """逐行读取 Day 34 `chunker.py` 生成的 JSONL 切片文件。

    Args:
        jsonl_path (Path): JSONL 文件路径（例如 `output/eeg_chunks.jsonl`）。

    Returns:
        list[dict[str, Any]]: 切片字典列表，每项包含 `chunk_id`、`text`、`metadata`。

    Raises:
        FileNotFoundError: 文件不存在时抛出。
        json.JSONDecodeError: 某行 JSON 格式损坏时抛出。

    实现步骤与边界条件：
        1. 用 `with Path(jsonl_path).open("r", encoding="utf-8") as f:` 逐行读取。
        2. 跳过空行（`line = line.strip()` 为空则 `continue`），对非空行调用 `json.loads(line)` 加入列表返回。
    """
    # TODO: 逐行解析 JSONL 文件返回 list[dict]
    # 提示：使用 encoding="utf-8"，忽略空行
    raise NotImplementedError("请在 load_chunks_from_jsonl 中实现切片加载")


def get_or_build_embeddings(
    chunks: list[dict[str, Any]],
    embedder: BaseEmbedder,
    cache_path: Path,
) -> np.ndarray:
    """加载本地向量缓存；若缓存缺失、模型切换或切片集合变更，则重新生成并更新缓存。

    Args:
        chunks (list[dict[str, Any]]): 文档切片字典列表，每条含 `chunk_id` 与 `text`。
        embedder (BaseEmbedder): 当前使用的向量化器（如 `OpenAIEmbedder` 或 `MockHashEmbedder`）。
        cache_path (Path): 本地 JSON 缓存文件路径（例如 `output/eeg_embeddings_cache.json`）。

    Returns:
        np.ndarray: 形状为 `(len(chunks), dim)` 的 `np.float32` 向量矩阵；若 `chunks` 为空则返回形状 `(0, 0)` 数组。

    实现步骤与边界条件：
        1. 提取当前指纹列表 `chunk_ids = [c["chunk_id"] for c in chunks]`。
        2. 若 `cache_path.exists()`：以 UTF-8 读取 JSON，校验：
           `data.get("model_name") == embedder.model_name and data.get("chunk_ids") == chunk_ids`
           完全命中时直接返回 `np.asarray(data["embeddings"], dtype=np.float32)`（注意：切换模型或重切分后必须自动失效重建！）。
        3. 未命中缓存时调用 `embeddings = embedder.embed_texts([c["text"] for c in chunks])`。
        4. 调用 `cache_path.parent.mkdir(parents=True, exist_ok=True)`，将
           `{"model_name": embedder.model_name, "dimension": len(embeddings[0]) if embeddings else 0, "chunk_ids": chunk_ids, "embeddings": embeddings}`
           以 UTF-8 JSON 写入 `cache_path`。
        5. 返回 `np.asarray(embeddings, dtype=np.float32)`。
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
    """根据自然语言查询返回余弦相似度最高的 Top-K 切片列表。

    Args:
        query (str): 用户自然语言查询（支持中英文）。
        chunks (list[dict[str, Any]]): 与 `doc_embeddings` 行索引一一对应的切片列表。
        doc_embeddings (np.ndarray): 形状为 `(len(chunks), dim)` 的文档向量矩阵。
        embedder (BaseEmbedder): 与构建 `doc_embeddings` 相同的向量化器。
        top_k (int, optional): 期望返回的结果条数，默认 `3`。

    Returns:
        list[SearchResult]: 按 `score` 降序排列的检索结果列表，长度为 `min(top_k, len(chunks))`；
            当 `chunks` 为空或 `top_k <= 0` 时返回 `[]`。

    Raises:
        ValueError: 若 `len(chunks) != doc_embeddings.shape[0]` 时抛出。

    实现步骤与边界条件：
        1. 边界保护：若 `not chunks` 或 `top_k <= 0`，直接返回 `[]`；校验 `len(chunks) == doc_embeddings.shape[0]`。
        2. 调用 `query_vec = np.asarray(embedder.embed_query(query), dtype=np.float32)` 获取查询向量。
        3. 调用 `scores = batch_cosine_similarity(query_vec, doc_embeddings)` 计算全部余弦相似度。
        4. 使用 `top_indices = np.argsort(scores)[::-1][: min(top_k, len(chunks))]` 取降序 Top-K 索引。
        5. 封装为 `SearchResult(chunk_id=..., score=float(scores[idx]), text=..., metadata=...)` 列表返回。
    """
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

    # 2. 加载 Day 34 chunker.py 生成的切片
    day34_chunks_path = (
        Path(__file__).resolve().parent.parent
        / "day34-rag-chunking-embeddings"
        / "output"
        / "eeg_chunks.jsonl"
    )
    if not day34_chunks_path.exists():
        print(f"未找到 {day34_chunks_path}，请先完成并运行 Day 34 的 chunker.py！")
        return

    chunks = load_chunks_from_jsonl(day34_chunks_path)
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
