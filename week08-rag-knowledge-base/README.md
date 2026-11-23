# 第 8 周：RAG 检索增强生成（论文知识库）

- **所属阶段**：第三阶段 · LLM API、工具调用与 RAG（收官周）
- **日期范围**：2027.01.11 — 2027.01.17（Day 50 — Day 56）
- **本周目标**：掌握文档处理、Embedding、向量检索、RAG 检索优化与量化评估，独立完成一个可运行的**论文知识库（以 EEG 相关论文为示例语料，支持扩展任意学术论文 PDF/TXT）**。
- **求职并行提示**：按整体计划，从第 8 周起开始浏览招聘网站上的 `LLM 应用开发实习生`、`RAG 开发实习生`、`AI Agent 开发实习生` JD，了解真实面试对 RAG（切分策略、混合检索、重排、幻觉治理、评估指标）的高频考察点。

---

## 本周学习地图（Day 50 — Day 56）

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日复盘 |
|---|---|---|---|---|---|
| Day 50 | 01 月 11 日 | RAG 基本原理与文档切分 | [study_guide.md](./day50-rag-fundamentals/study_guide.md) | [chunker.py](./day50-rag-fundamentals/chunker.py) · [eeg_decoding_overview.txt](./day50-rag-fundamentals/sample_papers/eeg_decoding_overview.txt) | [notes.md](./day50-rag-fundamentals/notes.md) |
| Day 51 | 01 月 12 日 | Embedding 与语义相似度 | [study_guide.md](./day51-embeddings-similarity/study_guide.md) | [embeddings_lab.py](./day51-embeddings-similarity/embeddings_lab.py) | [notes.md](./day51-embeddings-similarity/notes.md) |
| Day 52 | 01 月 13 日 | 向量数据库（Chroma / pgvector） | [study_guide.md](./day52-vector-databases/study_guide.md) | [vector_store.py](./day52-vector-databases/vector_store.py) | [notes.md](./day52-vector-databases/notes.md) |
| Day 53 | 01 月 14 日 | 端到端 RAG 检索生成流程 | [study_guide.md](./day53-rag-retrieval-pipeline/study_guide.md) | [rag_pipeline.py](./day53-rag-retrieval-pipeline/rag_pipeline.py) | [notes.md](./day53-rag-retrieval-pipeline/notes.md) |
| Day 54 | 01 月 15 日 | RAG 优化：切分、过滤、混合检索与重排 | [study_guide.md](./day54-rag-optimization/study_guide.md) | [rag_tuning.py](./day54-rag-optimization/rag_tuning.py) | [notes.md](./day54-rag-optimization/notes.md) |
| Day 55 | 01 月 16 日 | RAG 量化评估（Recall@K、MRR 与 20 题评测集） | [study_guide.md](./day55-rag-evaluation/study_guide.md) | [eval_metrics.py](./day55-rag-evaluation/eval_metrics.py) · [eval_questions_template.json](./day55-rag-evaluation/eval_questions_template.json) | [notes.md](./day55-rag-evaluation/notes.md) |
| Day 56 | 01 月 17 日 | 第八周验收与评估报告 | [study_guide.md](./day56-week8-review/study_guide.md) | [acceptance_checklist.md](./day56-week8-review/acceptance_checklist.md) · [eval_report_template.md](./day56-week8-review/eval_report_template.md) | [notes.md](./day56-week8-review/notes.md) |

> 周日复盘请填写根目录下的 [week_review.md](./week_review.md)。

---

## 本周推荐资源

### 核心文档（来自总计划）
- **LlamaIndex 官方文档**：<https://docs.llamaindex.ai/>（重点阅读 Loading、Chunking、Indexing、Querying 与 Evaluation 概念）
- **Hugging Face Learn**：<https://huggingface.co/learn/>（重点了解 Embedding 模型、MTEB 榜单与 Cross-Encoder Reranker 原理）
- **pgvector 官方仓库**：<https://github.com/pgvector/pgvector>（PostgreSQL 向量扩展，重点看 HNSW / IVFFlat 索引与 `<=>` 余弦距离）

### 实用补充参考
- **ChromaDB 官方文档**：<https://docs.trychroma.com/>（本地零运维向量库，适合快速开发与原型验证）
- **OpenAI Embeddings Guide**：<https://platform.openai.com/docs/guides/embeddings>（理解 Embedding API、维度、Token 限制与常见使用模式）
- **PyMuPDF (fitz) / pypdf 文档**：<https://pymupdf.readthedocs.io/> / <https://pypdf.readthedocs.io/>（读取学术论文 PDF 必备）
- **Ragas 文档（进阶参考）**：<https://docs.ragas.io/>（了解 Faithfulness、Context Recall 等 RAG 评估维度）

---

## 建议环境依赖（按需安装）

```bash
# 基础解析与数值计算
pip install pypdf pymupdf numpy pydantic python-dotenv

# LLM & Embedding 客户端（OpenAI 兼容接口）
pip install openai httpx

# 向量数据库（二选一，建议先用 chromadb，再对照学习 pgvector）
pip install chromadb
# 若使用 PostgreSQL + pgvector：
# pip install psycopg[binary] pgvector

# Day 54 混合检索 / FastAPI 集成（可选）
pip install rank-bm25 fastapi uvicorn
```

> **提示**：切勿把 API Key 硬编码到 `.py` 文件中！请统一放在项目根目录的 `.env` 文件并通过 `python-dotenv` 加载，且确认 `.env` 已在 `.gitignore` 中被忽略。

---

## 第八周最终验收标准

周日（Day 56）验收时必须逐条自查，**未达标则先补齐薄弱环节，不要直接跳过**：

- [ ] 能导入论文（PDF 或 TXT/Markdown）或其他文档，提取正文与基础元数据（文件名、页码/章节等）。
- [ ] 能进行可配置的文本切分（Chunk Size、Overlap）并调用 Embedding 模型完成向量化。
- [ ] 能将文档块及元数据写入向量数据库（Chroma 或 pgvector），并完成 Top-K 相似度检索。
- [ ] 能组装检索上下文并生成**带来源引用**（文档名、页码/Chunk ID）的回答；检索不到依据时能明确拒答而非编造。
- [ ] 已构建至少 **20 个测试问题**的评估集（覆盖事实查询、方法对比、实验数据、跨段推理与不可回答问题）。
- [ ] 已产出包含 **Recall@K、MRR** 等指标及参数对比数据的基础检索评估报告，并完成 Git 提交与 README 整理。
