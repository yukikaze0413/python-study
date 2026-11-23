# Day 56｜1 月 17 日：第八周验收（论文知识库 + 问答接口 + 评估报告）

> **日期**：2027 年 1 月 17 日（周日）  
> **主题**：论文知识库全面体检、封装 RAG 问答 API 接口、20 题端到端验收与引用核查、整理 README 与正式评估报告  
> **本周验收标准（来自总学习计划）**：
> - [ ] 能导入论文或其他文档。
> - [ ] 能进行文本切分和 Embedding。
> - [ ] 能完成向量检索。
> - [ ] 能生成带来源引用的回答。
> - [ ] 有至少 20 个测试问题。
> - [ ] 有基础检索评估结果。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 按 [acceptance_checklist.md](./acceptance_checklist.md) 逐项检查本周论文知识库代码（导入、切分、向量持久化、混合检索与重排）。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 结合第 4 周学的 FastAPI，为你的论文知识库补齐最小可用的 **RAG 问答 HTTP 接口**（如 `POST /api/rag/query`、`POST /api/rag/ingest`、`GET /api/rag/stats`），通过 Swagger UI / curl 实测通过。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 用 20 道测试题批量测试 RAG 问答接口，人工逐题抽查引用来源（`[1]`、`[2]` 是否与原文严格对应、陷阱题是否诚实拒答）。 |
| **14:45–15:15** | 30 分钟 | 基于 [eval_report_template.md](./eval_report_template.md) 完成正式评估报告，整理项目 README 与周复盘 [week_review.md](../week_review.md)，完成本周最终 Git Commit。 |

---

## 核心知识精讲：如何把实验脚本收口成“面试可展示的工程项目”？

很多初学者学完 RAG 后，仓库里只剩一堆零散的 `test1.py`、`demo.py`，面试官一问就答不上来。第 8 周验收的核心，是把这一周每天写的模块**收口为一个结构清晰、接口明确、有量化数据背书的论文知识库子系统**——它下周（Week 9）就会直接成为你 **Research Agent** 的核心检索工具！

### 1. 论文知识库推荐 API 契约（衔接第 4 周 FastAPI 与第 9 周 LangGraph）

在动手封装接口时，使用 Pydantic 明确定义请求与响应模型（概念示例）：

```python
from pydantic import BaseModel, Field

class RAGQueryRequest(BaseModel):
    question: str = Field(..., min_length=2, description="用户关于论文的自然语言问题")
    top_k: int = Field(default=4, ge=1, le=20, description="召回切片数量")
    section_filter: str | None = Field(default=None, description="可选章节过滤")
    use_hybrid: bool = Field(default=True, description="是否启用 BM25 + 向量混合检索")

class CitationItem(BaseModel):
    ref_id: int
    chunk_id: str
    source: str
    section: str
    score: float
    excerpt: str

class RAGQueryResponse(BaseModel):
    question: str
    answer: str
    is_grounded: bool
    used_ref_ids: list[int]
    citations: list[CitationItem]
    latency_ms: float
```

思考一下：有了这样干净的 JSON 契约，你会获得三大好处：
1. 可以直接用 FastAPI `/docs` 截图放到 GitHub README 里，展示工程规范度。
2. 编写 20 题端到端验收脚本时，可以直接循环请求 `/api/rag/query`，同时顺手统计平均延迟 `latency_ms`！
3. 第 9 周开发 LangGraph Research Agent 时，可以直接复用底层的 `RAGPipeline` 或 HTTP 接口作为 `search_paper_kb` 工具。

### 2. 引用来源核查的四个检查点（Citation Audit）

在 14:00–14:45 测试 20 题时，不要只看“大概说对了”，请用下面四把尺子严格检查每一条回答：
1. **存在性**：回答里是否真的出现了 `[1]`、`[2]` 等引用标记？（可回答题无引用视为不合格）
2. **合法性**：是否出现了越界引用编号（如只传了 4 条上下文却引用了 `[6]`）？
3. **一致性（Faithfulness）**：打开 `[1]` 对应的原文 `excerpt`，回答里提到的数字（如 `43.6%`、`91.4%`、`18.4M`）是否与原文分毫不差？
4. **拒答准确性**：针对 3 道 `unanswerable` 陷阱题，模型有没有诚实说出“无法回答 / 未提及”，而不是硬凑一个似是而非的答案？

### 3. 一份高分评估报告长什么样？

在简历和面试中，说出 **“我做了一个论文 RAG 知识库”** 很平庸；但如果能说出：

> “我构建了面向 EEG 学术论文的 RAG 知识库，并设计了涵盖 5 类题型的 20 题评测集。通过对比纯向量检索与 BM25+向量 RRF 混合检索，Recall@5 从 X% 提升至 Y%，MRR 从 A 提升至 B；配合带行内引用约束的 Prompt 与拒答防线，库外陷阱题拒答率达到 100%。”

你的工程说服力立刻甩开绝大多数只会调 LangChain 教程代码的候选人！这正是今天填写 `eval_report_template.md` 的意义。

---

## 动手验收任务说明

请按顺序完成本目录下的两份验收文档：

1. **逐项勾选验收清单**：打开 [acceptance_checklist.md](./acceptance_checklist.md)，按模块核对本周所有交付物（含 FastAPI RAG 问答接口与 20 题联调）。
2. **输出正式评估报告**：将 [eval_report_template.md](./eval_report_template.md) 复制为 `eval_report.md`（或放到你的独立项目仓库根目录的 `docs/eval_report.md`），填入真实的实验参数、Recall@K / MRR 对比表、回答有据率以及 2–3 个典型 Bad Case 深度复盘。
3. **填写周复盘**：回到 Week 8 根目录填写 [week_review.md](../week_review.md)。
4. **第 8 周求职雷达启动（20 分钟）**：在 BOSS 直聘 / 实习僧 / 牛客搜索 `LLM 应用开发实习生`、`RAG 开发实习生`、`AI Agent 实习生`，收藏 5 个岗位并记录 JD 中反复出现的 5 个高频技能词到你的周复盘中。

---

## 常见坑与排错指南

1. **FastAPI 接口每次请求都重新加载 Embedding 模型或重建 BM25 索引**
   - **现象**：每次调 `/api/rag/query` 都要等好几秒甚至重复花 Embedding 费用。
   - **解决**：使用 FastAPI 的 `lifespan`（或应用启动单例）在启动时初始化一次 `PaperVectorStore`、`Embedder` 和 `BM25Retriever`，请求时直接复用。

2. **把 `.env` API Key 或巨大的 `chroma_db/` 二进制目录提交到了 GitHub**
   - **现象**：`git push` 触发 GitHub Secret Scanning 告警，或者仓库体积暴涨。
   - **解决**：提交前务必运行 `git status` 检查，确认 `.env`、`chroma_db/`、`output/`、`__pycache__/` 均已被 `.gitignore` 忽略；只提交代码、示例小文本、评测集 JSON 和评估报告 Markdown。

3. **验收报告里只有结论没有实验条件**
   - **现象**：只写了 `Recall@5 = 0.85`，但没写用了哪个 Embedding 模型、Chunk Size 是多少、测试集有几道题。
   - **解决**：严格按 `eval_report_template.md` 写明实验环境配置（Embedding 模型、LLM 模型、Chunk 参数、语料统计），确保实验可复现。

---

## 自测问答（模拟实习一面 RAG 高频题）

尝试不看任何笔记，口头回答下面 5 个真实面试高频问题（每个控制在 1–2 分钟）：

1. 请完整介绍你做的论文 RAG 知识库的离线入库和在线问答架构。
2. 你是如何做文本切分（Chunking）的？Chunk Size 和 Overlap 怎么定的？有没有做过对比实验？
3. 为什么你的项目引入了 Hybrid Search（BM25 + 向量检索）和 Reranker？RRF 公式是怎么融合分数的？
4. 如何降低 RAG 系统的幻觉问题，并保证输出的来源引用准确可核对？
5. 你是怎么评估自己 RAG 系统效果好不好的？Recall@K 和 MRR 分别说明什么？发现检索漏召回时你是如何定位并改进的？

---

## 延伸阅读

- FastAPI 官方文档 — Lifespan Events（管理数据库连接与检索器单例）：<https://fastapi.tiangolo.com/advanced/events/>
- GitHub 优秀项目 README 写法参考（如何清晰展示架构图与评测指标）：<https://www.makeareadme.com/>
- 下一周预告（Week 9）：LangGraph 官方文档 — <https://docs.langchain.com/oss/python/langgraph/overview>
