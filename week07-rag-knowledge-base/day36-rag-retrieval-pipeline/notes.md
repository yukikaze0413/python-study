# Day 36 学习笔记｜1 月 13 日：端到端 RAG 检索生成与来源引用

**日期**：2027.01.14  
**今日投入时长**：___ 小时 ___ 分钟

---

## 一、今日学会的核心知识点

- 端到端 RAG 在线链路四个步骤的数据流：
  - 
- 带引用编号的 Context Assembly 与防幻觉 Prompt 设计要点：
  - 
- 今天测试的 3 类问题（事实题 / 方法题 / 陷阱题）表现如何：
  - 

## 二、仍然模糊 / 卡壳的地方

- 

## 三、报错与解决记录表

| 报错现象 / 异常类型 | 触发位置 | 根本原因 | 解决方法 |
|---|---|---|---|
| | | | |

## 四、Git Commit 记录

- Commit Hash：
- Commit Message（建议：`feat(week08): day53 implement end-to-end rag pipeline with citations`）：

## 五、明日待办（Day 54：RAG 优化）

- [ ] 安装 `rank-bm25`（用于明天实现 BM25 稀疏检索 + 向量检索的 Hybrid Search）。
- [ ] 从今天的问答测试里挑出 2 个检索不够准的 Bad Case，明天用不同 Chunk Size、Metadata Filter、Hybrid Search 和 Rerank 来对比改进效果。
