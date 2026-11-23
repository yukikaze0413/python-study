# Day 51｜1 月 12 日：Embedding 与语义相似度

> **日期**：2027 年 1 月 12 日（周二）  
> **主题**：Embedding、向量空间、语义相似度、Cosine Similarity 与向量维度  
> **当天应掌握**：
> 1. 理解一段自然语言文本是如何被映射为高维浮点向量（Embedding）的。
> 2. 能调用 Embedding 模型 API 为论文切片生成向量，并独立计算余弦相似度完成基础相似文本检索。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Embedding 本质、向量空间、语义相似度（对比关键词匹配与语义匹配）、向量维度与归一化概念。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 学习调用 OpenAI 兼容的 Embedding API、手写 Cosine Similarity 与向量矩阵相似度搜索，完成 `embeddings_lab.py`。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 读取 Day 50 的论文切片，为所有文本块批量生成 Embedding 并缓存到本地（避免重复花钱调 API）。 |
| **14:45–15:15** | 30 分钟 | 构造 5–8 个中英文查询测试相似文本检索，观察语义召回效果与边界，写 `notes.md` 并 Git Commit。 |

---

## 核心知识精讲

### 1. 什么是 Embedding？为什么它能表达“语义”？

传统的关键词搜索（如 SQL `LIKE '%EEG%'`）只能做字面匹配：如果论文里写的是 `"electroencephalography"` 或 `"scalp brain signals"`，搜 `"脑电信号"` 或 `"EEG"` 就会漏掉。

**Embedding（嵌入向量）** 是由深度学习模型（如 `text-embedding-3-small`、`BGE-M3`、`Qwen3-Embedding`）生成的固定长度浮点数组，例如长度 `d = 1536` 或 `1024`：

```text
"non-invasive scalp EEG decoding"  ──▶  [0.0142, -0.0831, 0.0495, ..., 0.0217]  (1536 维)
"无创头皮脑电信号解码"              ──▶  [0.0158, -0.0794, 0.0510, ..., 0.0198]  (距离很近!)
"今天晚饭吃红烧肉还是番茄炒蛋"       ──▶  [-0.0621, 0.0412, -0.0913, ..., -0.033] (距离很远!)
```

在训练阶段，Embedding 模型通过海量“语义相近句对”的对比学习（Contrastive Learning，就像昨天示例论文里的 InfoNCE 损失！），把**意思相近的文本拉近，意思无关的文本推远**。于是，语义相似度就被转化成了高维向量空间里的几何距离问题。

### 2. 三种常见距离 / 相似度度量

给定两个 $d$ 维向量 $\mathbf{a}, \mathbf{b} \in \mathbb{R}^d$：

1. **余弦相似度（Cosine Similarity）——文本检索最常用**：
   $$\text{cosine}(\mathbf{a}, \mathbf{b}) = \frac{\mathbf{a} \cdot \mathbf{b}}{\|\mathbf{a}\|_2 \, \|\mathbf{b}\|_2} \in [-1, 1]$$
   - 只关心两个向量的**方向夹角**，不受向量模长影响。值越接近 `1` 表示越相似，`0` 表示正交（无关），`-1` 表示语义相反。
   - **重要技巧**：如果向量已经做了 L2 归一化（$\|\mathbf{a}\|_2 = \|\mathbf{b}\|_2 = 1$），那么**余弦相似度严格等于点积 $\mathbf{a} \cdot \mathbf{b}$**，计算速度大幅提升！
2. **欧氏距离（Euclidean / L2 Distance）**：
   $$d_{L2}(\mathbf{a}, \mathbf{b}) = \|\mathbf{a} - \mathbf{b}\|_2$$
   - 越小越相似。对于单位向量，有恒等式 $\|\mathbf{a}-\mathbf{b}\|_2^2 = 2 - 2\cos(\mathbf{a}, \mathbf{b})$，排序结果与余弦相似度完全一致。
3. **点积（Dot Product / Inner Product）**：
   $$\mathbf{a} \cdot \mathbf{b} = \sum_{i=1}^{d} a_i b_i$$
   - 当模型输出已归一化（如 OpenAI `text-embedding-3-*` 默认返回单位向量）时，点积即余弦相似度。

```python
import numpy as np

# 概念示例：验证归一化后的点积 == 余弦相似度
v1 = np.array([3.0, 4.0])
v2 = np.array([6.0, 8.0])  # 与 v1 同方向，但长度是 2 倍

cos_sim = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
print(f"Cosine similarity: {cos_sim:.4f}")  # 1.0000（方向完全一致）
```

### 3. 向量维度（Dimension）与模型选择

| 常见 Embedding 模型 | 典型维度 | 特点与适用场景 |
|---|---:|---|
| OpenAI `text-embedding-3-small` | 1536（支持降维如 512） | 便宜、中英文表现均衡，API 接入极简 |
| OpenAI `text-embedding-3-large` | 3072 | 精度更高，存储和内存占用翻倍 |
| `BAAI/bge-m3`（开源 / 硅基流动 / 阿里云等 API） | 1024 | 极强多语言能力（中英跨语检索优秀），支持长文本 |
| 智谱 `embedding-3` / 通义 `text-embedding-v3` | 1024 / 2048 | 国内直连稳定，兼容 OpenAI SDK 协议 |

**黄金法则（千万别踩的坑）**：
- **入库（Indexing）和查询（Querying）必须使用完全相同的 Embedding 模型和相同的维度！** 不同模型的向量空间互不兼容，混用算出来的相似度毫无意义。
- 批量调用 API 时要注意**单次请求的条数上限与 Token 上限**（通常每批 16–64 条切片），并做好结果缓存，避免每次调试代码都重新向量化浪费 Token。

### 4. 用 NumPy 批量计算矩阵余弦相似度

当有 $N$ 个论文切片向量构成矩阵 $M \in \mathbb{R}^{N \times d}$，用户查询向量为 $q \in \mathbb{R}^{d}$ 时，不要用低效的 Python `for` 循环逐一计算，直接用 NumPy 矩阵向量乘法一步算出全部得分：

```python
import numpy as np

# 概念示例：矩阵批量余弦相似度
# matrix 形状: (N, d), query 形状: (d,)
def demo_batch_cosine(query: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    q_norm = query / (np.linalg.norm(query) + 1e-12)
    m_norms = matrix / (np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-12)
    return m_norms @ q_norm  # 返回形状 (N,) 的相似度数组
```

---

## 动手练习说明

请打开本目录下的脚手架文件：[embeddings_lab.py](./embeddings_lab.py)。

### 准备工作

在项目根目录的 `.env` 文件中配置你的 OpenAI 兼容 Embedding 接口（支持 OpenAI、DeepSeek 兼容代理、SiliconFlow、DashScope 等任意兼容协议）：

```env
EMBEDDING_API_KEY=你的_api_key
EMBEDDING_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=text-embedding-3-small
```

> 若暂时没有配置好 API Key，脚手架内置了一个 `MockHashEmbedder` 供你先验证数学逻辑和程序流程，**但今天的实战任务必须接通真实 Embedding API**（Hash 向量没有真正的语义理解能力）。

### 你需要完成的功能（对应 `embeddings_lab.py` 中的 `# TODO`）

1. **`cosine_similarity(vec_a: list[float] | np.ndarray, vec_b: list[float] | np.ndarray) -> float`**
   - 手写单个向量的余弦相似度计算，注意处理**零向量**（范数为 0 时抛出 `ValueError` 或安全返回 `0.0`）以及**维度不一致**（必须抛出 `ValueError`）。
2. **`OpenAIEmbedder.embed_texts(self, texts: list[str], batch_size: int = 32) -> list[list[float]]`**
   - 使用 `openai.OpenAI(api_key=..., base_url=...)` 客户端，按 `batch_size` 分批调用 `client.embeddings.create(model=..., input=batch)`。
   - 保持返回列表与输入 `texts` 严格一一对应，遇到空列表直接返回 `[]`。
   - 打印（或记录）返回向量的维度，校验每个向量维度一致。
3. **`load_chunks_from_jsonl(jsonl_path: Path) -> list[dict]` & `save_embeddings_cache(...)` / `load_embeddings_cache(...)`**
   - 读取 Day 50 生成的 `eeg_chunks.jsonl`，将生成的向量与 `chunk_id`、模型名称、维度一起缓存到本地文件（`.json` 或 `.npz`），下次运行命中缓存时免去重复调 API。
4. **`search_similar_chunks(query: str, chunks: list[dict], embeddings: np.ndarray, embedder: BaseEmbedder, top_k: int = 3) -> list[SearchResult]`**
   - 将 `query` 转为向量，使用矩阵运算批量计算与 `embeddings` 的余弦相似度，按分数**从高到低**排序，返回 Top-K 的 `SearchResult`。
5. **跨语言与语义改写测试**
   - 用英文论文切片，尝试用**中文问题**（如：“这篇论文如何防止码本坍塌 codebook collapse？”、“NeuroBridge-LM 在 ZuCo 2.0 上的 BLEU-1 分数是多少？”）和**同义改写英文问题**检索，观察真实 Embedding 模型的跨语语义对齐能力。

### 运行验证

```bash
python week08-rag-knowledge-base/day51-embeddings-similarity/embeddings_lab.py
```

---

## 常见坑与排错指南

1. **混用不同 Embedding 模型的缓存文件**
   - **现象**：切换了 Embedding 模型（比如从 `bge-m3` 换成 `text-embedding-3-small`），运行时报错 `ValueError: shapes (25,1024) and (1536,) not aligned`。
   - **解决**：在缓存文件中同时保存 `model_name` 和 `dimension`，加载缓存前检查是否与当前配置匹配，不匹配则重新生成。

2. **输入包含空字符串 `""` 导致 Embedding API 返回 400 Bad Request**
   - **现象**：部分 API 提供商拒绝空字符串或纯空白字符串作为 `input`。
   - **解决**：在调用 `embed_texts` 前先过滤或校验空文本，并用 `text.replace("\n", " ").strip()` 做轻量预处理。

3. **忘记处理零向量导致 `NaN` 污染排序**
   - **现象**：相似度里出现 `nan`，结果排序完全错乱（`np.argsort` 把 `nan` 排在最末尾，取倒序时 `nan` 反而变成 Top-1！）。
   - **解决**：分母加保护判断，或对零范数显式报错/置零。

4. **把相似度分数的绝对阈值写死（如硬编码 `score > 0.8`）**
   - **现象**：换一个 Embedding 模型后发现所有得分都在 `0.45–0.65` 之间，导致检索返回空结果。
   - **解决**：不同 Embedding 模型的余弦相似度分布区间差异很大（例如 `text-embedding-3-small` 常见相关分在 0.4–0.7，而某些 BGE 模型在 0.6–0.85），必须先在自己的验证集上观察分布再决定阈值。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么在文本相似度检索中通常使用余弦相似度（Cosine Similarity）而不是直接比较向量元素之差？
2. 如果所有向量都做了 L2 归一化（单位向量），余弦相似度、点积和欧氏距离之间有什么数学关系？
3. 为什么在线查询（Query）和离线入库（Document）绝对不能使用两个不同的 Embedding 模型？
4. 当知识库里有 100 万个 1536 维 `float32` 向量时，光存这些原始向量大约需要多少 GB 内存？为什么暴力扫描（Brute-force）这时会变慢？（为明天 Day 52 向量数据库做铺垫！）

---

## 延伸阅读

- OpenAI 官方文档 — Embeddings：<https://platform.openai.com/docs/guides/embeddings>
- Hugging Face — MTEB（Massive Text Embedding Benchmark）排行榜：<https://huggingface.co/spaces/mteb/leaderboard>
- Hugging Face Learn — Semantic Search 章节：<https://huggingface.co/learn/nlp-course/chapter5/6>
