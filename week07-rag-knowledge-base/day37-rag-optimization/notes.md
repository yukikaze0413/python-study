# Day 37 学习笔记｜1 月 14 日：RAG 优化：切分调优、Hybrid Search 与 Rerank

**日期**：2027.01.15  
**今日投入时长**：___ 小时 ___ 分钟

---

## 一、今日学会的核心知识点

- Chunk Size / Overlap 对检索质量的权衡规律：
  - 
- Hybrid Search（BM25 + Dense + RRF）为什么能补齐纯向量检索的短板：
  - 
- Bi-Encoder vs Cross-Encoder Reranker 的区别与两阶段召回架构：
  - 
- 今天实验记录（哪组配置在哪些查询上提升最明显）：
  - 

## 二、仍然模糊 / 卡壳的地方

- 

## 三、报错与解决记录表

| 报错现象 / 异常类型 | 触发位置 | 根本原因 | 解决方法 |
|---|---|---|---|
| | | | |

## 四、Git Commit 记录

- Commit Hash：
- Commit Message（建议：`feat(week08): day54 implement hybrid search rrf reranker and tuning experiments`）：

## 五、明日待办（Day 55：RAG 评估）

- [ ] 提前盘点你的知识库切片 ID，明天把 20 道测试题完整标注（问题 + 参考答案 + 标准相关 Chunk IDs + 题型分类）。
- [ ] 用自动化指标 Recall@K 与 MRR 验证今天不同优化策略的真实收益。
