# Day 36｜1 月 13 日：端到端 RAG 检索生成与来源引用

> **日期**：2027 年 1 月 14 日（周四）  
> **主题**：Query Embedding、Top-K Retrieval、Context Assembly、带依据与来源引用的回答生成  
> **当天应掌握**：
> 1. 能把前三天完成的文档切片、Embedding 和向量库串联成一个**端到端可运行的 RAG 问答系统**。
> 2. 能设计带来源引用约束（Grounded Citation）的 Prompt，输出包含引用编号、来源出处以及“知识库无依据时诚实拒答”的可靠回答。

---

## 今日时间表（4 小时 15 分钟）

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习端到端 RAG 在线链路：Query Embedding → Top-K Retrieval → Context Assembly → Grounded Generation 与幻觉防线设计。 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 完成 `rag_pipeline.py`：实现上下文组装（带编号与出处）、约束引用 Prompt、LLM 调用以及结构化回答对象（含引用列表与拒答判断）。 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 用 6–8 个测试问题（包括事实题、跨段综合题和 **2 个知识库里根本没有答案的陷阱题**）实测端到端 RAG 问答质量。 |
| **14:45–15:15** | 30 分钟 | 记录检索命中的原文与最终回答的对应关系，分析存在的瑕疵（留给明天 Day 54 优化），写 `notes.md` 并 Git Commit。 |

---

## 核心知识精讲

### 1. 端到端 RAG 在线链路拆解

当用户发出提问 `question` 时，在线链路依次执行以下 4 步：

1. **Query Embedding**：用与离线入库**完全相同**的 Embedding 模型把问题转为向量。
2. **Top-K Retrieval（+ 阈值过滤）**：从向量库召回最相似的 $K$ 条切片（如 `top_k = 4`）。若所有结果相似度都低于安全阈值（或集合为空），应标记为“无相关证据”，避免把风马牛不相及的文档硬塞给 LLM 诱发胡编。
3. **Context Assembly（上下文组装）**：把检索到的多条切片格式化为结构清晰、带**显式引用编号**（如 `[1]`, `[2]`）和来源元数据（文档名、章节、Chunk ID）的参考资料块，并注意总字符/Token 预算控制（Context Budget）。
4. **Grounded Generation（有据生成）**：通过严格的系统提示词（System Prompt）约束 LLM：**只能基于提供的参考片段作答，每条关键结论必须在句末标注 `[1]` 等引用编号，找不到依据时必须明确说明“当前知识库未包含该信息”**。

### 2. 如何做好 Context Assembly（上下文组装）？

不要把检索到的几段裸文本直接 `"\n".join(texts)` 扔给大模型！没有边界和编号的文本会让模型搞混出处，甚至把 A 论文的数字安到 B 论文头上。

**推荐的上下文组装格式（概念示范）**：

```text
[1] Source: eeg_decoding_overview.txt | Section: 4.2 Discrete Codified EEG Tokenizer | Chunk: eeg_decoding_overview::chunk_0007
<chunk 正文...>

---

[2] Source: eeg_decoding_overview.txt | Section: 5.2 Quantitative Comparison on ZuCo 2.0 | Chunk: eeg_decoding_overview::chunk_0012
<chunk 正文...>
```

这样设计的好处：
- 模型能清晰区分不同来源和不同章节（尤其当你导入 5 篇不同论文时）。
- 回答中生成的 `[1]`、`[2]` 可以用正则 `r"\[(\d+)\]"` 自动解析校验，直接映射回程序里的 `citations` 列表，方便前端高亮显示原文或审计“是否引用了不存在的编号”。

### 3. 防幻觉与引用约束 Prompt 设计要点

写 RAG System Prompt 时，必须同时覆盖四个规则：
1. **严格限定知识边界**：“仅根据下方 `<context>` 中提供的论文片段回答问题，不要使用你的外部记忆补充未经证实的数字或事实。”
2. **强制行内引用**：“在陈述关键事实、数值或方法名称后，使用 `[编号]` 标注来源，例如 `NeuroBridge-LM 在 ZuCo 2.0 上取得了 43.6% 的 BLEU-1 [1]`。”
3. **显式拒答机制（Abstention）**：“如果参考资料不足以回答问题，或完全未提及相关内容，请直接回答‘根据当前知识库检索到的资料，无法回答该问题’，并简要说明缺少哪方面信息。”
4. **温度控制（Temperature）**：知识库问答追求严谨准确而非创意发散，建议将 `temperature` 设置为 `0.0` 到 `0.2`。

```python
# 概念示例：利用低温度 + 结构化上下文降低幻觉
# response = client.chat.completions.create(
#     model=llm_model,
#     temperature=0.1,
#     messages=[
#         {"role": "system", "content": SYSTEM_PROMPT},
#         {"role": "user", "content": f"<context>\n{context_block}\n</context>\n\nQuestion: {question}"},
#     ],
# )
```

### 4. 返回结构化 `RAGResponse`，而不是裸字符串

工程中，RAG 接口（尤其是后天 Day 56 要封装成 FastAPI、下周要封装成 Agent Tool）绝不能只返回一段纯文本，而应返回包含**回答正文 + 实际引用的来源列表 + 原始召回片段 + 耗时/状态**的结构化对象：

```python
@dataclass
class Citation:
    ref_id: int        # 对应回答中的 [1], [2]
    chunk_id: str
    source: str
    section: str
    score: float
    excerpt: str       # 原文摘要，便于用户核对

@dataclass
class RAGResponse:
    question: str
    answer: str
    citations: list[Citation]
    retrieved_chunks: list[RetrievedChunk]
    is_grounded: bool  # 是否基于有效检索结果作答
```

---

## 动手练习说明

请打开本目录下的脚手架文件：[rag_pipeline.py](./rag_pipeline.py)。

### 环境准备

在 `.env` 中补充 Chat LLM 配置（支持 OpenAI / DeepSeek / 通义千问 / 智谱等兼容 OpenAI SDK 的接口）：

```env
LLM_API_KEY=你的_chat_api_key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

### 你需要完成的功能（对应 `rag_pipeline.py` 中的 `# TODO`）

1. **`assemble_context(retrieved_chunks: list[RetrievedChunk], max_context_chars: int = 4000) -> tuple[str, list[Citation]]`**
   - 按检索排名从 `1` 开始分配 `ref_id`。
   - 拼接包含 `[ref_id]`、`source`、`section`、`chunk_id` 和切片正文的上下文字符串。
   - 实现长度预算控制：如果加入下一条切片后会超过 `max_context_chars`，则停止拼接（但至少保留 Top-1）。
   - 同时构建对应的 `list[Citation]` 返回。
2. **`build_rag_messages(question: str, context_text: str) -> list[dict[str, str]]`**
   - 构造包含 `system` 和 `user` 两条消息的列表，落实前面讲的四条防幻觉与引用规则。
3. **`extract_cited_ref_ids(answer: str, max_ref_id: int) -> list[int]`**
   - 用正则从 LLM 回答中提取所有合法的引用编号（如 `[1]`、`[2]`），去重并过滤掉越界编号（例如只给了 3 条证据却幻觉引用了 `[5]`），用于事后核查引用合法性！
4. **`RAGPipeline.answer(self, question: str, top_k: int = 4, min_score: float | None = None, where: dict | None = None) -> RAGResponse`**
   - 执行完整链路：`Query Embedding` → `VectorStore.query` → （可选）按 `min_score` 过滤低相关切片 → 若无有效切片则直接安全拒答（不浪费 LLM 调用或由模型拒答） → `assemble_context` → 调用 Chat LLM → 提取实际引用编号并返回 `RAGResponse`。
5. **实测 3 类典型问题**
   - **单段事实题**：`NeuroBridge-LM 在 ZuCo 2.0 上关闭 teacher forcing 后的 BLEU-1 和 ROUGE-1 分别是多少？`
   - **方法原理解释题**：`NeuroBridge-LM 如何解决 DeWave 中的 codebook collapse 问题？`
   - **知识库外陷阱题（测试拒答）**：`NeuroBridge-LM 在 2026 年的 Clinical-EEG-Stroke 数据集上的准确率是多少？`（论文里根本没有这个数据集，系统必须诚实拒答！）

### 运行验证

```bash
python week07-rag-knowledge-base/day36-rag-retrieval-pipeline/rag_pipeline.py
```

---

## 常见坑与排错指南

1. **LLM 无视上下文，偷偷用预训练知识回答知识库里没有的问题**
   - **现象**：问一个通用问题或论文外的问题，模型没拒答反而洋洋洒洒写了一大段，还没带引用。
   - **解决**：检查 System Prompt 是否足够强硬且明确给出拒答句式；把 `temperature` 降到 `0.0–0.1`；并在代码层增加检索相似度下限检查。

2. **模型编造了不存在的引用编号（例如只传了 `[1]–[3]` 却输出 `[4]`）或张冠李戴**
   - **现象**：回答末尾写着 `[2]`，但翻开 `[2]` 原文根本没提这个数据。
   - **解决**：用 `extract_cited_ref_ids` 做后处理校验；在上下文格式中给每条切片用明显分隔线隔开；人工抽检几条回答，把容易张冠李戴的案例记入 Day 55 评测集。

3. **Prompt 超过模型上下文窗口或 Token 费用飙升**
   - **现象**：`top_k=20` 且单个 Chunk 很长，把几万字全塞进 Prompt。
   - **解决**：始终在 `assemble_context` 中强制设置 `max_context_chars`（或用 `tiktoken` 估算 Token 预算）。

4. **中文提问检索英文论文时，模型用英文回答或引用格式混乱**
   - **解决**：在 System Prompt 中明确规定语言策略，例如：“请使用与用户问题相同的语言作答，专有名词（如模型名、指标名）可保留英文。”

---

## 自测问答（不看资料能讲出来才算过）

1. 在线 RAG 流水线包含哪 4 个核心步骤？其中哪一步耗时通常最高，哪一步最决定召回上限？
2. 为什么在组装上下文时要给每个 Chunk 加上 `[1]`、`[2]` 编号和元数据头，而不能直接拼纯文本？
3. 当用户提问超出知识库范围时，可以通过哪两道防线来防止大模型产生幻觉？
4. 为什么 RAG 场景一般把 LLM 的 `temperature` 调低（如 0.0–0.2）？

---

## 延伸阅读

- LlamaIndex 文档 — Querying & Response Synthesis：<https://docs.llamaindex.ai/en/stable/module_guides/querying/>
- Anthropic 提示工程指南 — Reduce Hallucinations & Citations：<https://docs.anthropic.com/en/docs/test-and-evaluate/strengthen-guardrails/reduce-hallucinations>
- OpenAI Chat Completions API 参考：<https://platform.openai.com/docs/api-reference/chat>
