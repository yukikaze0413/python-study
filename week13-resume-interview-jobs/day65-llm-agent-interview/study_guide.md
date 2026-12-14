# Day 65｜2 月 23 日：LLM 与 Agent 系统设计核心面试问答

> **所属周**：Week 14 — 简历、面试与实习投递  
> **学习目标（当天应掌握）**：
> - 能清晰解释 Transformer、Token、Embedding、Context Window 等大模型核心基础概念（工程应用视角，不陷入复杂公式推导）。
> - 能完整画并口述一个基础 AI Agent 的端到端工程架构。
> - 能准确比较 **Prompt Engineering、Function Calling、RAG、LangGraph、MCP** 的用途、边界与协作方式。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出物 |
|---|---|---|
| 09:00–10:00 | Transformer（自注意力与自回归生成）、Token、Embedding、Context Window | 能用通俗语言 1 分钟讲清每个概念 |
| 10:15–12:15 | Prompt Engineering、Function Calling、RAG、LangGraph、MCP 核心原理与工程取舍 | 梳理完整 Agent 架构图与技术对比 |
| 14:00–14:45 | 完成 `agent_qa_drill.md` 中的技术对比矩阵与 10 道高频 Agent 面试题 | 书面口述提纲 |
| 14:45–15:15 | 整理知识点、查漏补缺并同步更新 `notes.md` | 面试速记卡与 Git Commit |

---

## 核心知识精讲

### 1. LLM 工程基础概念（面试官希望听到的表述）

- **Transformer（面向应用开发者的 30 秒讲法）**：
  - 核心机制是 **Self-Attention（自注意力）**：让序列中每个 Token 都能动态计算与其他 Token 的相关性权重，捕捉长距离上下文依赖，并支持训练阶段并行计算。
  - 当前主流通用大语言模型（GPT、Claude、Qwen、DeepSeek）采用 **Decoder-only** 架构，通过**自回归（Auto-regressive）**方式基于前文预测下一个 Token（Next-Token Prediction）。
- **Token**：
  - 模型切分文本的最小计费与计算单元（通过 BPE 等子词分词器生成）。通常 1 个英文单词约 1.3 个 Token，1 个常用汉字约 1–2 个 Token。
  - **工程意义**：决定 API 成本（输入/输出单价不同，输出更贵）、生成延迟（TTFT 首字延迟 + 每秒输出 Token 数）以及是否超出上下文上限。
- **Embedding（向量嵌入）**：
  - 将文本映射到高维稠密浮点向量空间（如 1024 / 1536 维），**语义相近的文本在向量空间距离更近**（常用余弦相似度 Cosine Similarity 度量）。
  - **工程注意**：建库和查询必须使用**同一个 Embedding 模型**；切换模型必须重新建索引。
- **Context Window（上下文窗口）**：
  - 单次请求中“输入（System Prompt + 历史消息 + RAG 检索片段 + 工具定义与结果）+ 输出”所能容纳的最大 Token 数。
  - **经典误区**：上下文窗口很大（如 128K）不等于可以无脑把所有文档全塞进去——会导致成本飙升、延迟增加，以及 **Lost in the Middle（中间信息遗忘/注意力稀释）**，因此仍需要 RAG 和上下文摘要/裁剪。

### 2. Prompt Engineering 与 Function Calling

- **Prompt Engineering 核心手段**：
  - 角色与目标明确（System Prompt）、结构化输出约束（JSON Schema / Pydantic Structured Outputs）、Few-shot 示例、思维链引导（CoT）、拒答边界（“如果参考资料中没有依据，明确回答不知道，禁止编造”）。
- **Function Calling（Tool Use）的真实执行流**（高频面试必考！）：
  - **关键认知**：**LLM 不会自己执行工具代码！** LLM 只是根据你传入的 Tool Schema（函数名、描述、JSON Schema 参数定义），输出一个结构化的“我想调用某个工具 + 参数 JSON”的意图。
  - 完整闭环：
    1. 应用代码把 `messages + tools` 发给 LLM。
    2. LLM 返回 `tool_calls`（如 `{"name": "rag_search", "arguments": {"query": "EEG decoding"}}`）。
    3. **你的后端代码**解析参数、做安全/类型校验并真正执行本地函数或外部 API。
    4. 把工具执行结果包装成 `role: "tool"` 消息追加回 `messages`，再次发给 LLM。
    5. LLM 结合工具结果决定继续调工具，还是生成最终自然语言回答。

```python
# 概念示意：Agent ReAct / Tool-Use 主循环的核心骨架
def agent_loop_concept(messages: list[dict], max_steps: int = 6) -> str:
    for step in range(max_steps):
        response = call_llm_with_tools(messages)  # 返回文本或 tool_calls
        if not response.get("tool_calls"):
            return response["content"]
        for call in response["tool_calls"]:
            tool_result = execute_local_tool(call["name"], call["arguments"])
            messages.append({"role": "tool", "name": call["name"], "content": tool_result})
    return "达到最大步数限制，返回当前已收集信息的阶段性总结。"
```

### 3. RAG（检索增强生成）全链路与优化

一个工程级 RAG 系统包含 **离线索引（Indexing）** 与 **在线检索生成（Retrieval & Generation）** 两条链路：

1. **离线阶段**：文档解析（PDF/Markdown）→ 文本清洗 → 分块（Chunking，设置 `chunk_size` 与 `chunk_overlap` 并保留标题/页码/文件名元数据）→ Embedding 向量化 → 存入向量数据库（如 pgvector / Qdrant / Chroma）。
2. **在线阶段**：Query 改写/扩展 → 检索（**Hybrid Search 混合检索**：向量语义检索 + BM25 关键词检索，使用 RRF 融合）→ **Rerank 重排**（Cross-Encoder 精排 Top-K）→ 拼装带 `[source_id]` 的上下文 → LLM 生成带引用的回答。
3. **RAG 常见评估维度**：
   - **检索侧**：Recall@K（召回率）、MRR / NDCG（排序质量）。
   - **生成侧**：**Faithfulness（忠实度/是否幻觉）**、**Answer Relevance（回答相关性）**、**Context Precision（上下文精确度）**。

### 4. LangGraph 与状态化 Agent 工作流

面试官常问：“为什么不用简单 `while` 循环或传统 Chain，而要选 **LangGraph**？”

- **核心抽象**：用 **有向图（Graph）** 描述 Agent 执行流：
  - **State（状态）**：贯穿整个工作流的结构化共享数据（如 `TypedDict` / Pydantic 模型，记录用户问题、研究计划、已检索资料、报告草稿、迭代次数）。
  - **Node（节点）**：纯 Python / async 函数，读取当前 State，返回增量状态更新（如 `planner_node`、`researcher_node`、`synthesizer_node`）。
  - **Edge / Conditional Edge（边与条件路由）**：支持分支、循环反思（Reflection / Retry）和早停终止。
- **工程杀手锏**：
  - **Checkpointer（状态持久化，如 PostgresSaver）**：每个节点执行完自动存快照，支持**断点续传（Resume）**、失败重试和 **Human-in-the-loop（人工审批中断恢复）**。
  - **可控性与可观测性**：相比完全黑盒的自由 Agent，图结构能严格限制最大循环步数、强制关键校验节点执行，配合 Langfuse 追踪每步耗时与 Token 成本。

### 5. MCP（Model Context Protocol）与核心技术对比

- **MCP 是什么？** 由 Anthropic 提出的开放协议，常被类比为 **AI 领域的 USB-C 接口**。它采用 **Host — Client — Server** 架构，标准化了 Agent/LLM 应用如何发现和调用外部工具（Tools）、读取外部资源（Resources）和复用提示模板（Prompts）。
- **核心面试必考对比：Function Calling vs RAG vs MCP**

| 维度 | Function Calling | RAG | MCP |
|---|---|---|---|
| **核心解决的问题** | 模型如何以结构化方式触发外部动作/查询 | 如何把海量私有/最新知识注入模型上下文 | 如何用统一标准协议连接不同外部工具与数据源 |
| **层级定位** | 模型推理层能力（LLM API 特性） | 应用架构模式（检索 + 增强生成） | 工具/数据源接入协议层（通信标准） |
| **典型场景** | 查天气、查数据库、发邮件、调用检索函数 | 论文知识库问答、企业文档客服、带引用调研 | 一次开发 MCP Server，可同时被 Claude、Cursor、自研 Agent 复用 |
| **协作关系** | **三者互补**：Agent 可通过 **Function Calling** 触发检索动作，该工具既可以是本地 **RAG** 管道，也可以通过 **MCP** 协议远程调用外部工具服务 | | |

---

## 动手练习说明

打开同目录下的 [`agent_qa_drill.md`](./agent_qa_drill.md)，在 45 分钟内独立完成：
1. 补全 **核心技术横向对比表**（Prompt / Function Calling / RAG / LangGraph / MCP）。
2. 画出你自己的 **Research Agent 完整架构文字流程图**（标注输入、状态、节点、工具、存储和监控）。
3. 针对 **10 道 AI Agent 实习面试高频真题**，逐题写出结构化的口述提纲（结论先行 + 原理 + 项目例子）。

---

## 常见坑与排错指南

1. **把 Function Calling、RAG、MCP 混为一谈**
   - ❌ 说“用了 MCP 就不需要 Function Calling”或“MCP 替代了 RAG”。
   - ✅ 明确分层：MCP 是工具/数据连接协议，模型决定何时调用 MCP 暴露的 Tool 底层依然依赖 Function Calling；RAG 是知识检索架构，完全可以封装成一个 Tool 或 MCP Server。
2. **谈 RAG 只会背“切块 -> 向量化 -> 搜 Top-K”**
   - 面试官一定会追问：“检索不准怎么办？幻觉怎么压？怎么评估？”
   - ✅ 提前准备好组合拳：Chunk 策略优化（按标题/段落语义切分 + overlap）、混合检索（Vector + BM25）、Rerank 重排、强制引用来源 + 忠实度评估（Faithfulness）。
3. **谈 Agent 忽略“失控与成本控制”**
   - 生产环境最怕 Agent 死循环狂烧 Token 或工具报错崩掉整个任务。
   - ✅ 面试时主动强调：**最大步数限制（recursion_limit）、工具调用超时与重试、Token/费用统计（Langfuse）、状态持久化断点恢复**——这是区分“玩具 Demo”和“工程化实习生”的分水岭。
4. **过度吹嘘复杂 Multi-Agent 或底层预训练**
   - 实事求是，讲透单 Agent / 明确分工的 Planner-Executor 状态图工程落地，比泛泛而谈 10 个炫酷框架加分得多。

---

## 自测问答（不看资料能讲出来才算过）

1. Function Calling 的完整交互流程是什么？工具函数是由大模型执行的还是由你的后端代码执行的？
2. 为什么大模型的 Context Window 已经做到 128K 甚至 1M，实际工程中依然需要 RAG？
3. 分别说明 Function Calling、RAG 和 MCP 的定位与适用场景，它们如何配合工作？
4. 为什么选择用 LangGraph 编排 Research Agent，而不是写一个普通的 `while` 循环？
5. 如何排查和降低 RAG / Agent 系统的幻觉问题与延迟问题？

---

## 延伸阅读

- Anthropic: Building Effective Agents：<https://www.anthropic.com/research/building-effective-agents>
- LangGraph 官方概念文档：<https://langchain-ai.github.io/langgraph/concepts/low_level/>
- Model Context Protocol (MCP) 架构说明：<https://modelcontextprotocol.io/docs/concepts/architecture>
- OpenAI Function Calling 官方文档：<https://platform.openai.com/docs/guides/function-calling>
