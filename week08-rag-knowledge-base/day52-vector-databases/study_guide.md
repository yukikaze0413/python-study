# Day 52｜1 月 13 日：向量数据库（Chroma / pgvector）

> **日期**：2027 年 1 月 13 日（周三）  
> **主题**：向量数据库基本概念、向量索引（ANN / HNSW / IVFFlat）、使用 Chroma 或 pgvector 插入向量并执行 Top-K 检索  
> **当天应掌握**：
> 1. 理解为什么生产环境不能只靠内存 NumPy 暴力扫描，理解向量数据库与 ANN 索引的作用。
> 2. 能使用 Chroma（或 pgvector）将论文切片、Embedding 和 Metadata 持久化入库，并执行 Top-K 相似度检索与元数据过滤。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习向量数据库核心概念、暴力检索 vs ANN 近似最近邻索引（HNSW、IVFFlat）、Chroma 与 pgvector 选型对比。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 动手编写 `vector_store.py`：初始化持久化 Chroma Collection，实现幂等写入（Upsert）、Top-K 检索与 Metadata 过滤。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 将多篇论文（示例论文 + 你补充的 1–2 篇 EEG PDF 论文）批量写入论文向量库，验证重启进程后数据依然持久存在。 |
| **14:45–15:15** | 30 分钟 | 测试不同查询与过滤条件下的检索结果，对比 pgvector SQL 写法，写 `notes.md` 并 Git Commit。 |

---

## 核心知识精讲

### 1. 为什么需要向量数据库？NumPy 暴力扫描不够吗？

昨天你在几十个切片上用 NumPy 做矩阵乘法几乎是瞬时的，但当知识库增长到 10 万篇论文（数百万个 Chunk）时，纯内存 NumPy 面临四个致命问题：
1. **计算复杂度 $O(N \cdot d)$**：每次查询都要和全部 $N$ 条向量算点积，延迟从毫秒飙升到秒级。
2. **持久化与增删改难**：新增一篇论文或删除一篇过期文档，很难高效地增量更新文件。
3. **过滤检索（Metadata Filtering）不便**：业务经常需要“只在 `year >= 2024` 且 `section == 'Experiments'` 的切片里查 Top-5”，手写维护成本高。
4. **并发与内存管理**：多请求并发查询、磁盘落盘与索引缓存需要数据库引擎支撑。

### 2. 向量索引核心概念：ANN（近似最近邻）

为了把百万级向量的检索耗时压到几毫秒，向量数据库采用 **ANN（Approximate Nearest Neighbor，近似最近邻）** 索引——以极小的召回精度损失（例如召回率 98% vs 100%）换取百倍速度提升。

面试最常问的两种索引：
1. **HNSW（Hierarchical Navigable Small World，分层可导航小世界图）**
   - **直觉类比**：类似地铁“快线 + 慢线”的多层导航图。顶层节点稀疏，一步跨越大半个向量空间快速逼近目标区域；逐层往下节点越来越密，精细找到最近邻。
   - **特点**：查询极快、召回率高，是目前 Chroma、Qdrant、Milvus、pgvector 的默认主力索引；缺点是**内存占用较高**，构建索引较慢。
2. **IVFFlat（Inverted File with Flat quantization，倒排聚类索引）**
   - **直觉类比**：先把所有向量用 K-Means 聚类成 `nlist` 个“图书馆书架”（聚类中心）；查询时只找最近的 `nprobe` 个书架暴力扫描。
   - **特点**：内存占用比 HNSW 小，构建快；缺点是需要先有数据才能训练聚类中心，且召回率对 `nprobe` 参数敏感。

### 3. Chroma vs pgvector：本阶段如何选型？

| 维度 | ChromaDB | PostgreSQL + pgvector |
|---|---|---|
| 部署门槛 | `pip install chromadb` 即可嵌入式运行，零运维 | 需安装带 pgvector 扩展的 PostgreSQL（推荐 Docker） |
| 适用场景 | 本地原型、学习阶段、中小规模知识库（万～百万级） | 已有 PostgreSQL 后端的生产系统（**第 9–12 周 Research Agent 架构**强烈推荐！） |
| 元数据过滤 | 内置 `where={"section": "5. Experiments"}` | 原生 SQL `WHERE` + `JOIN`，与业务表强一致事务！ |
| 距离指标 | `hnsw:space` 支持 `cosine` / `l2` / `ip` | `<=>`（余弦距离）、`<->`（L2 距离）、`<#>`（负内积） |

> **学习建议**：今天主线先用 **ChromaDB** 把可运行的论文向量库跑通；同时务必读懂下面的 **pgvector SQL 写法**（因为第 5 周已经学过 PostgreSQL，第 10–12 周部署 Research Agent 时可以用 PostgreSQL 一库搞定任务状态 + 论文向量！）。

### 4. ChromaDB 核心用法速览（概念演示）

```python
import chromadb

# 1. 创建持久化客户端（数据会保存在 ./chroma_data 目录）
client = chromadb.PersistentClient(path="./chroma_data")

# 2. 获取或创建集合，显式指定余弦距离（默认是 l2！）
collection = client.get_or_create_collection(
    name="demo_papers",
    metadata={"hnsw:space": "cosine"},
)

# 3. Upsert（存在则更新，不存在则插入，避免重复运行报错）
collection.upsert(
    ids=["doc1::chunk_0000"],
    embeddings=[[0.1, 0.2, 0.3]],
    documents=["NeuroBridge-LM uses VQ-VAE for discrete EEG tokenization."],
    metadatas=[{"source": "eeg_decoding_overview.txt", "section": "4. Methodology"}],
)

# 4. Top-K 检索（返回的是距离 distance，cosine 空间下 similarity = 1 - distance）
res = collection.query(
    query_embeddings=[[0.1, 0.2, 0.3]],
    n_results=3,
    where={"section": "4. Methodology"},  # 可选元数据过滤
)
```

### 5. pgvector 核心 SQL 对照（一定要看懂）

```sql
-- 1. 启用向量扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. 建表（维度需与 Embedding 模型完全一致，如 1536）
CREATE TABLE paper_chunks (
    chunk_id   TEXT PRIMARY KEY,
    source     TEXT NOT NULL,
    section    TEXT,
    content    TEXT NOT NULL,
    embedding  VECTOR(1536)
);

-- 3. 创建 HNSW 余弦距离索引
CREATE INDEX ON paper_chunks USING hnsw (embedding vector_cosine_ops);

-- 4. Top-K 检索（<=> 表示余弦距离，1 - distance 即余弦相似度）
SELECT chunk_id, source, content, 1 - (embedding <=> '[0.1, ...]'::vector) AS similarity
FROM paper_chunks
WHERE section = '5. Experiments and Results'
ORDER BY embedding <=> '[0.1, ...]'::vector
LIMIT 5;
```

---

## 动手练习说明

请打开本目录下的脚手架文件：[vector_store.py](./vector_store.py)。

### 依赖安装

```bash
pip install chromadb
```

### 你需要完成的功能（对应 `vector_store.py` 中的 `# TODO`）

1. **`PaperVectorStore.__init__(self, persist_dir: Path, collection_name: str = "eeg_papers")`**
   - 创建 `chromadb.PersistentClient(path=str(persist_dir))`。
   - 调用 `get_or_create_collection`，并**显式设置 `metadata={"hnsw:space": "cosine"}`**。
2. **`PaperVectorStore.upsert_chunks(self, chunks: list[dict], embeddings: list[list[float]]) -> int`**
   - 校验 `len(chunks) == len(embeddings)`。
   - 清洗 metadata（注意：**Chroma 的 metadata 值只允许 `str | int | float | bool`**，不能存 `None`、`list` 或嵌套 `dict`！）。
   - 调用 `collection.upsert(...)` 写入数据，保证多次重复运行同一篇论文不会报 Duplicate ID 错误，也不会重复叠加条数。
3. **`PaperVectorStore.query(self, query_embedding: list[float], top_k: int = 5, where: dict | None = None) -> list[RetrievedChunk]`**
   - 调用 `collection.query(...)`，支持可选 `where` 元数据过滤条件。
   - 将 Chroma 返回的嵌套二维结构（`ids[0]`, `documents[0]`, `metadatas[0]`, `distances[0]`）解包为干净的 `list[RetrievedChunk]`。
   - 将余弦距离 `distance` 转换为余弦相似度 `score = 1.0 - distance`。
4. **`PaperVectorStore.delete_by_source(self, source: str) -> None` 与 `count(self) -> int`**
   - 支持按文件名删除某篇旧论文的所有切片（论文更新重新入库时非常有用！），以及统计当前知识库总切片数。
5. **端到端验证持久化**
   - 运行脚本完成入库与检索后，**重新实例化一个新的 `PaperVectorStore` 指向同一个 `persist_dir`**，不重新插入数据直接执行查询，验证向量数据确实已经持久化落盘。

### 运行验证

```bash
python week08-rag-knowledge-base/day52-vector-databases/vector_store.py
```

---

## 常见坑与排错指南

1. **Chroma 默认距离指标是 `l2` 而非 `cosine`**
   - **现象**：创建 Collection 没写 `metadata={"hnsw:space": "cosine"}`，结果算出来的 `distance` 大于 1，甚至拿 `1 - distance` 算出负数。
   - **解决**：建集合时显式指定 `metadata={"hnsw:space": "cosine"}`。注意：**一旦集合已经创建，修改 `hnsw:space` 不会自动生效**，需要删除重建目录或换新 collection 名。

2. **Metadata 里混入 `None` 或嵌套列表导致 Chroma 抛出 `ValueError`**
   - **现象**：`Expected metadata value to be a str, int, float or bool, got None`。
   - **解决**：入库前写一个小辅助函数 `_sanitize_metadata(meta)`，把 `None` 过滤或转为 `""`，把列表转成逗号拼接字符串。

3. **`n_results` 大于当前 Collection 中的总文档数**
   - **现象**：集合里只有 3 条数据，查询 `n_results=5` 时 Chroma 报警告或异常。
   - **解决**：查询前取 `effective_k = min(top_k, self.count())`，集合为空时直接返回 `[]`。

4. **更换 Embedding 模型后往旧 Collection 里追加写入**
   - **现象**：`InvalidDimensionException: Embedding dimension 1024 does not match collection dimensionality 1536`。
   - **解决**：向量库集合名建议带上模型标识或维度（如 `eeg_papers_1536d`），换模型时重建集合。

---

## 自测问答（不看资料能讲出来才算过）

1. HNSW 索引为什么比暴力全表扫描快那么多？它的主要代价（Trade-off）是什么？
2. Chroma 查询返回的 `distance` 和我们昨天算的 `cosine_similarity` 有什么换算关系？
3. 在真实项目里，什么时候更适合直接用 PostgreSQL + pgvector，而不是单独引入一套独立的向量数据库？
4. 如果同一篇论文被修订后需要重新导入知识库，为什么要使用 `upsert` 或先 `delete_by_source` 再入库？如果直接 `add` 会发生什么问题？

---

## 延伸阅读

- ChromaDB 官方文档 — Usage Guide & Filtering：<https://docs.trychroma.com/docs/overview/getting-started>
- pgvector 官方 README（HNSW、IVFFlat 与操作符详解）：<https://github.com/pgvector/pgvector>
- Pinecone 学习中心 — HNSW 原理图解：<https://www.pinecone.io/learn/series/faiss/hnsw/>
