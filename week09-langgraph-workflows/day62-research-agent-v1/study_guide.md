# Day 62｜1 月 23 日：Research Agent V1

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 能够独立设计端到端 **Research Agent V1** 的 StateGraph 架构与清晰的数据契约。
> - 将本周所学的 **Planner、Executor、Search 工具、本地论文 RAG、条件循环与（可选）HITL 人工确认** 整合为完整主工作流。
> - 实现**带来源依据（Citation-grounded）**的研究报告生成，确保论点可追溯到具体搜索结果或论文片段。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 设计 Research Agent V1 整体架构、State Schema 与节点边界（参考主计划最终项目需求） | 确定节点职责、来源引用格式 `[WEB-xx]` / `[PAPER-xx]` |
| **10:15–12:15** | 串接：用户输入主题 → Planner 拆解 → Executor 分发（Search + Paper RAG）→ Synthesizer 生成带引用总结 | 明确每条证据的统一数据结构 `EvidenceItem` |
| **14:00–14:45** | 完成 [research_agent_v1.py](research_agent_v1.py) 主工作流代码 | 跑通端到端研究任务并支持开关式人工审核 |
| **14:45–15:15** | 用“基于预训练语言模型的 EEG Semantic Decoding 研究进展”等主题完整测试，记录 [notes.md](notes.md) | 核对引用编号与参考来源列表一一对应 |

---

## 核心知识精讲

### 1. Research Agent V1 架构蓝图

对照主计划“三、Research Agent 最终项目要求”，V1 版本聚焦于**把核心 Agent 工作流彻底跑通、跑稳**（第 10 周再给它套上 FastAPI、PostgreSQL、Redis 和 MCP）：

```
START
  │
  ▼
planner ──(生成结构化研究计划 steps)──▶ [可选: human_review]
                                                │
                                        (批准/跳过审核)
                                                ▼
                                        step_dispatcher (Executor)
                                           ╱         ╲
                                  (search步骤)     (rag步骤)
                                        ╱               ╲
                                  web_search         paper_rag
                                        ╲               ╱
                                         ▼             ▼
                                         advance_step (索引+1)
                                           ╱         ╲
                                  (还有剩余步骤)     (全部完成)
                                        ╱               ╲
                              回到 step_dispatcher    synthesizer ──▶ END
```

> **设计亮点**：你既可以把 `web_search` 与 `paper_rag` 做成独立图节点（通过条件边路由，图结构最直观），也可以在 `executor_node` 内部根据 `step["tool_hint"]` 分发工具。今天脚手架采用**清晰的多节点条件分发架构**，这样 `draw_mermaid()` 生成的架构图一眼就能看出 Search、RAG、Executor 循环和 Synthesizer 的分工！

### 2. 统一的证据模型（让引用不乱套的核心秘诀）

很多初学者做出来的 Research Agent 最大问题是**引用乱编（Citation Hallucination）**：正文里写了 `[3]`，参考文献里根本没有 `[3]`，或者张冠李戴。

工程上最有效的解法是定义**统一的证据结构 `EvidenceItem`**，给每条检索结果分配确定性的 `source_id`：

```python
from typing import Literal, TypedDict


class EvidenceItem(TypedDict):
    source_id: str                       # 例如 "WEB-01" 或 "PAPER-02"
    source_type: Literal["web", "paper"] # 区分外部搜索 vs 本地论文 RAG
    title: str                           # 网页标题或论文标题
    locator: str                         # URL 或 论文文件名/章节/chunk_id
    snippet: str                         # 精炼摘录内容
    step_id: int                         # 由哪一步计划触发收集
```

有了 `EvidenceItem` 后：
1. `search_node` 和 `rag_node` 产出的数据格式完全统一，直接用 `Annotated[list[EvidenceItem], operator.add]` 追加进 `State["evidences"]`；
2. `synthesizer_node` 把去重后的 `evidences` 编号列表作为上下文发给 LLM，并要求：**“只能引用上下文中存在的 `[source_id]`，文末自动列出全部被引用来源”**；
3. 还可以写一个 10 行的**引用校验函数**，用正则检查最终报告中出现的所有 `[WEB-\d+]` / `[PAPER-\d+]` 是否真的存在于 `evidences` 中！

### 3. 本地论文 RAG 与外部搜索的分工

- **外部搜索（Search Tool）**：覆盖最新进展、综述博客、开源仓库、行业动态（时效性强，广度大）。
- **本地论文知识库（Paper RAG）**：覆盖你本地切块索引的经典/专业 PDF 论文（深度高、细节准确、包含实验指标与数据集数字，例如 ZuCo、EEG-To-Text、DeWave 等）。
- 两者结合后，Synthesizer 能够同时给出“宏观趋势（Web）+ 论文方法与数据细节（Paper RAG）”的立体调研报告。

> 提示：今天脚手架内置了一套带真实研究背景的 **EEG Semantic Decoding + Agent/RAG 本地论文切片语料** 和轻量词袋/TF 相似度检索器，保证你无需额外启动向量库也能先跑通端到端流程；如果你在第 7–8 周已经搭建了 Chroma / FAISS / pgvector 本地论文 RAG，**强烈鼓励把 `paper_rag_retrieve()` 替换成你自己的向量检索函数！**

---

## 动手练习说明

打开并完成 [research_agent_v1.py](research_agent_v1.py)，组装完整的 **Research Agent V1** 主工作流：

1. **检查并理解共享状态 `ResearchAgentState`**：
   - `topic: str`：用户研究主题
   - `require_approval: bool`：是否开启人工计划审核（默认 `False` 方便一键批测，设为 `True` 可触发 Day 61 的 `interrupt()`）
   - `plan: list[dict[str, Any]]`：Planner 生成的结构化步骤（含 `step_id`, `title`, `query`, `tool_type`）
   - `current_step_index: int`
   - `evidences: Annotated[list[EvidenceItem], operator.add]`：跨步骤累加的证据池
   - `step_notes: Annotated[list[str], operator.add]`：每步执行简要日志
   - `final_report: str`：带 `[WEB-xx]` / `[PAPER-xx]` 行内引用与参考文献列表的 Markdown 报告
2. **完成核心组件与节点**：
   - `web_search_retrieve(query, step_id)` 与 `paper_rag_retrieve(query, step_id)`：
     - 基于脚手架内置语料（或你自己的真实搜索/向量库）计算相关性得分，返回 Top-K `EvidenceItem`（带确定性 `source_id`、`title`、`locator`、`snippet`）。
   - `planner_node(state)`：
     - 将研究主题拆解为 3–4 步，确保**既包含 `web_search` 步骤也包含 `paper_rag` 步骤**，并把 `current_step_index` 置为 0。
   - `route_step_tool(state)`：
     - 检查是否还有未执行步骤；若全部完成跳转 `"synthesizer"`；否则根据当前步骤的 `tool_type` 路由到 `"web_search"` 或 `"paper_rag"`。
   - `web_search_node(state)` & `paper_rag_node(state)`：
     - 执行对应检索，将结果追加到 `evidences`，记录 `step_notes`，并将 `current_step_index` 加 1。
   - `synthesizer_node(state)`：
     - 对 `evidences` 按 `source_id` 去重；
     - 若配置了 `OPENAI_API_KEY`，调用 LLM 基于 `evidences` 撰写结构化调研报告（强约束行内引用 `[source_id]`）；未配置时使用结构化报告生成器拼接带行内引用和“参考来源”章节的 Markdown 报告；
     - 调用 `validate_citations(report, evidences)` 验证报告中的引用编号全部真实存在！
3. **测试主计划标杆题目**：
   - 运行题目：`帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展。`
   - 核查：Planner 生成了多步计划、同时调用了 Search 和 Paper RAG、收集到了多条带 `source_id` 的证据、最终报告包含行内引用与参考来源清单且通过引用一致性校验。

---

## 常见坑与排错指南

1. **同一份论文片段在不同步骤被反复检索，导致参考来源出现重复条目**
   - **现象**：参考文献列表里 `[PAPER-01]` 出现 3 次。
   - **排错**：在 `synthesizer_node` 中按 `source_id`（或 `locator`）去重，只把去重后的证据池送给模型。

2. **检索结果为空时，模型开始自由发挥编造论文和引用**
   - **现象**：输入一个本地语料里没有的冷门主题，报告里却凭空冒出 `[PAPER-99]`。
   - **排错**：在 Synthesizer Prompt 中明确要求“如果某子问题没有检索到证据，必须如实写明‘未检索到足够资料’，严禁编造来源”；并用 `validate_citations()` 做后置程序校验。

3. **步骤路由条件写反，跳过最后一步或陷入死循环**
   - **现象**：3 步计划只执行了 2 步，或者第 3 步完事后索引越界报错。
   - **排错**：画清楚索引边界——3 步计划的合法索引是 `0, 1, 2`；判断条件为 `if current_step_index >= len(plan): return "synthesizer"`，在每个工具节点结束时递增 `current_step_index + 1`。

4. **把长文本直接打印到控制台或塞进 LLM 上下文导致超长**
   - **现象**：接入真实网页/PDF 后单次请求超过模型上下文窗口或响应极慢。
   - **排错**：在工具层就做好 `snippet` 长度截断（例如单条最多 400–600 字符）并限制 Top-K（如 `top_k=3`）。

---

## 自测问答（不看资料能讲出来才算过）

1. 在 Research Agent V1 中，为什么要给 Search 和 Paper RAG 设计统一的 `EvidenceItem` 数据结构？
2. 如何在工程上尽可能减少综述报告里的“虚假引用（Citation Hallucination）”？请说出至少 2 条措施（Prompt 层 + 代码层）。
3. 如果某一步 `paper_rag` 检索返回 0 条结果，理想情况下工作流应该如何优雅降级（例如自动回退到 `web_search` 或在报告中声明证据不足）？
4. 目前的 V1 是同步单步串行执行的，如果未来想让互不依赖的“搜索步骤”和“论文 RAG 步骤”并行执行以降低延迟，LangGraph 中可以用什么机制实现？

---

## 延伸阅读

- [LangGraph Workflows & Agents 最佳实践](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangGraph Map-Reduce / Send 并行分支（进阶预览）](https://docs.langchain.com/oss/python/langgraph/graph-api#send)
