# Day 94 练习：LLM 与 Agent 面试核心对比与问答演练

> **练习要求**：先不翻看笔记，用自己的语言填完下方表格、架构图和 10 道高频题的“口述提纲”。每道题控制在 3–5 个核心要点，争取口述时间在 1.5–2 分钟内讲清楚。

---

## 第一部分：核心概念横向对比（TODO）

请补全下表，明确 5 项核心技术的定位、典型痛点与适用边界：

| 技术 / 概念 | 一句话定义 | 解决什么问题 | 局限性 / 注意事项 | 在 Research Agent 中的应用 |
|---|---|---|---|---|
| Prompt Engineering | TODO | TODO | TODO | TODO |
| Function Calling | TODO | TODO | TODO | TODO |
| RAG | TODO | TODO | TODO | TODO |
| LangGraph | TODO | TODO | TODO | TODO |
| MCP | TODO | TODO | TODO | TODO |

---

## 第二部分：画出一个基础 Agent 的完整架构（TODO）

请在下方用 ASCII / Mermaid 画出（或按分层列出）一个生产可用的 Research Agent 架构，至少覆盖：**入口层（FastAPI）、编排层（LangGraph State + Nodes）、模型层（LLM + Structured Output）、能力层（Tools / RAG / MCP）、存储层（PostgreSQL + Redis + Vector DB）、可观测层（Logs + Langfuse）**。

```text
TODO: 在此写出你的端到端 Agent 架构图与数据流向
```

---

## 第三部分：10 道 LLM & Agent 面试高频问答演练（TODO）

### 1. 请通俗解释 Token、Embedding 和 Context Window，以及它们如何影响系统成本和效果？
- **TODO**：

### 2. Function Calling 底层是如何工作的？如果模型生成的参数 JSON 格式非法或缺少必填字段，后端怎么兜底？
- **TODO**：

### 3. 既然大模型上下文窗口越来越长，为什么还要做 RAG？
- **TODO**：

### 4. RAG 系统检索召回率低、或者答非所问，你会从哪些环节逐一排查和优化？
- **TODO**：

### 5. 如何保证 RAG/Agent 生成的研究报告不瞎编（降低幻觉），并让结论可追溯？
- **TODO**：

### 6. 你怎么评估一个 RAG 或 Agent 系统的好坏？离线评估指标和线上监控指标分别看什么？
- **TODO**：

### 7. LangGraph 中的 State、Node、Conditional Edge、Checkpointer 分别起什么作用？断点恢复是如何实现的？
- **TODO**：

### 8. Function Calling、RAG、MCP 三者有什么区别和联系？什么时候值得引入 MCP？
- **TODO**：

### 9. 如果一个 Agent 在线上执行时陷入工具调用死循环，或者某外部 API 突然超时，你的系统如何防止雪崩和 Token 失控？
- **TODO**：

### 10. 如何降低一个多步骤 Agent 系统的端到端延迟（Latency）和调用成本（Cost）？
- **TODO**：

---

## 演练自检
- [ ] 能不看资料完整对比 Function Calling、RAG、MCP 的区别与协作方式
- [ ] 能流畅讲清一个基础 Agent 的完整架构和异常处理机制
- [ ] 能结合具体指标（如 Recall、Faithfulness、延迟、Token 成本）回答评估问题
