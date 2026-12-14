# 第 8 周最终验收清单（Day 56）

> **验收原则**：所有「必选达标项」必须亲手运行验证通过后方可勾选。如发现薄弱环节，请先修补后再进入第 9 周（LangGraph）。

---

## 一、核心功能验收（对应总计划 6 条验收标准）

### 1. 文档导入与解析
- [ ] 能成功导入 `sample_papers/eeg_decoding_overview.txt` 并提取正文与标题。
- [ ] （推荐）至少额外导入了 1 篇真实的 EEG 或 AI 论文 PDF，验证无乱码、无严重单词粘连。
- [ ] 每个切片均包含唯一 `chunk_id` 和完整元数据（`source`、`title`、`section`/`page`、`chunk_index`）。

### 2. 文本切分与 Embedding
- [ ] 实现可配置的 `chunk_size` 与 `chunk_overlap` 切分器，非法参数（如 `overlap >= chunk_size`）会明确报错。
- [ ] 成功调用真实 Embedding API 生成固定维度向量，并具备本地缓存避免重复调用浪费 Token。
- [ ] 手写 `cosine_similarity` 通过单元测试（正交、同向、反向、零向量校验）。

### 3. 向量数据库与检索
- [ ] 已将论文切片持久化写入 ChromaDB（`hnsw:space = cosine`）或 PostgreSQL + pgvector。
- [ ] 验证重启进程重新加载持久化目录后，记录数与检索结果保持一致。
- [ ] 支持 Top-K 查询与基于 Metadata（如 `section` 或 `source`）的条件过滤。
- [ ] 已实现至少一项检索优化（如 BM25 + 向量 RRF 混合检索、或 Reranker 重排）。

### 4. 带来源引用的 RAG 问答与 API 接口
- [ ] 端到端 RAG 流水线能输出结构化结果：回答正文 + 行内引用编号（`[1]`、`[2]`）+ 可追溯的来源元数据列表。
- [ ] 面对知识库外陷阱题时，能诚实拒答而不编造虚假数字。
- [ ] 已封装 FastAPI 问答接口（如 `POST /api/rag/query`、`GET /health`），通过 Swagger UI (`/docs`) 或 `curl` 实测返回 `200 OK`。

### 5. 20 题评估集构建
- [ ] 已完成 `eval_questions.json`，包含 **不少于 20 道**有效测试题（无残留 `TODO:` 占位文本）。
- [ ] 题型覆盖多样：包含事实数值题、方法原理/跨语言改写题、对比综合题、精确术语题，以及至少 3 道不可回答陷阱题。

### 6. 量化评估结果与文档整理
- [ ] 已运行 `eval_metrics.py`，得到至少 2 组配置对比的 `Recall@1`、`Recall@3`、`Recall@5` 与 `MRR@5`。
- [ ] 已对 20 题接口回答完成引用来源人工复核，记录了有据率（Faithfulness）与陷阱题拒答率。
- [ ] 已完成正式评估报告 `eval_report.md`、更新项目 README，并填写周复盘 `week_review.md`。

---

## 二、工程规范与安全自检

- [ ] 运行 `git status` 确认 `.env`（API Key）、`chroma_db/`、`__pycache__/`、临时缓存大文件均未被误提交。
- [ ] 代码无硬编码 API Key，全部通过环境变量读取。
- [ ] 所有核心 Python 文件可通过 `python -m compileall` 语法检查，无未修复的语法或导入错误。
- [ ] 本周已完成不少于 6 次有意义的 Git Commit。

---

## 三、第 8 周求职同步动作（可选但强烈建议）

- [ ] 已在招聘平台浏览 5 个 `LLM 应用开发 / RAG / AI Agent 实习生` 岗位。
- [ ] 已记录这些 JD 中高频出现的 RAG 技能关键词，对照检查自己本周是否覆盖。

---

## 验收结论

- **验收日期**：2027.01.17
- **验收状态**：[ ] 全部达标，进入第 9 周 LangGraph  /  [ ] 部分未达标，需补修：______________
