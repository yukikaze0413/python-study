# 第 8 周复盘记录（RAG 检索增强生成）

**周期**：2027.01.11 — 2027.01.17  
**复盘日期**：2027.01.17（周日）

---

## 一、每周进度记录表

| 项目 | 记录 |
|---|---|
| 本周完成内容 | |
| 本周 GitHub 提交次数 | |
| 完成的练习数量 | |
| 本周项目进度（论文知识库） | |
| 仍然不理解的知识点 | |
| 遇到的主要 Bug | |
| 是否达到本周验收标准 | |
| 下周需要补充的内容 | |

---

## 二、第八周验收标准逐项勾选

- [ ] **文档导入**：能导入 EEG 论文（PDF / TXT）或其他技术文档，并解析出文本与元数据（`source`、`section`/`page`、`chunk_id`）。
- [ ] **切分与 Embedding**：实现可调参数的切分器（`chunk_size`、`chunk_overlap`），成功调用 Embedding 模型生成固定维度向量并验证余弦相似度。
- [ ] **向量检索**：将论文切片持久化存入 Chroma 或 pgvector，支持 Top-K 查询与基于 Metadata 的条件过滤。
- [ ] **带引用的 RAG 问答**：实现端到端 RAG 流水线（以及 FastAPI 接口），回答中附带可追溯的引用编号与原文来源；知识库无依据时能诚实拒答。
- [ ] **20 题评测集**：构建不少于 20 道标注了标准答案与相关 Chunk ID 的测试题。
- [ ] **检索评估结果**：计算并记录了至少 2 组配置（如不同 Chunk Size 或 Pure Vector vs Hybrid + Rerank）下的 Recall@K、MRR 与回答有据率，并整理成评估报告。

---

## 三、深度复盘思考题

1. **架构理解**：如果面试官让你画一张自己做的论文知识库 RAG 架构图（分为离线入库 Indexing 与在线问答 Querying 两条链路），你能在 2 分钟内讲清楚每一步的数据流吗？
2. **调优收获**：本周做 Chunk Size / Overlap、Metadata Filter、Hybrid Search 或 Rerank 对比时，哪一项改动对你的论文测试集提升最大？为什么？
3. **失败案例分析**：在 20 个测试题里，最典型的 2–3 个失败案例分别属于「切分断句丢失上下文」「检索未召回（Recall 失败）」「排序太靠后（MRR 低）」还是「上下文给了但 LLM 仍产生幻觉」？你准备如何改进？
4. **衔接下周（Week 9 LangGraph）**：如果下周要把这个论文知识库封装成一个 `search_papers` 工具交给 Research Agent 调用，接口的输入参数（如 `query`、`top_k`、`filter`）和返回结构（JSON 字段）应该怎么设计最利于 Agent 理解？
5. **求职市场观察**：本周查看了几个 LLM / RAG / Agent 实习生岗位 JD？JD 中最常出现的 RAG 技能关键词有哪些（例如 Hybrid Search、Rerank、Chunking、Eval、FastAPI）？
