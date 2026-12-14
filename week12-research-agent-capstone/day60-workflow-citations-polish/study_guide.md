# Day 60｜2 月 16 日：Agent 工作流优化与 RAG 引用溯源核验

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 86｜2 月 16 日：完善 Agent 工作流

> **日期**：2027.02.16  
> **所属阶段**：第 13 周 — Research Agent 项目完善  
> **当天应掌握**：优化 Planner 任务拆分与 Executor 工具调用、失败重试和降级处理，让 Agent 能稳定完成多步骤复杂研究，而不是只停留在单轮问答。

---

## 一、时间安排

| 时间段 | 核心任务 | 产出检查 |
|---|---|---|
| **09:00–10:00** | 审查现有 Planner 和 Executor 节点代码；找出多步执行中容易死循环、丢上下文、工具报错中断的薄弱点 | 整理工作流稳定性隐患列表 |
| **10:15–12:15** | 优化任务拆分（结构化计划 + 步数上限）、工具调用（超时控制 + 指数退避重试 + 备选工具降级）与失败隔离 | 完成 `workflow_refinement.py` 并在项目中接入改进后的工作流 |
| **14:00–14:45** | 用复杂研究问题测试多步工作流（重点测试 **EEG Semantic Decoding** 及至少 2 个跨子领域复杂主题） | 观察完整执行轨迹，确认能自动完成 3–5 步并输出报告 |
| **14:45–15:15** | 记录本次测试发现的失败案例与 Prompt / 路由改进点，提交 Git | 记录在 `notes.md` 并完成 `git commit` |

---

## 二、核心知识精讲

### 1. 为什么 Demo 级 Agent 在真实复杂任务中经常“崩掉”？

单轮问答（Prompt -> LLM -> Answer）很容易做，但多步骤 Research Agent 在处理 *“帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展”* 这类开放式任务时，常见 4 大稳定性杀手：

1. **计划空泛或过长**：Planner 拆出 15 个模糊子任务，导致 Token 爆炸且每个步骤都在搜重复内容；或者模型输出非标准 JSON 直接解析崩溃。
2. **工具偶发故障引发全盘失败**：ArXiv API 限流（HTTP 429）、网页搜索超时、MCP Server 临时断连，如果没有**重试（Retry）**与**降级（Fallback）**，整个研究任务就会在第 4 步直接 500 报错，前面 3 步白跑。
3. **状态机死循环（Infinite Loop）**：条件边反复把任务打回 Executor（例如每次都觉得“证据还不够”），如果没有 `max_steps` 与 `step_budget` 硬限制，Agent 会无限烧钱。
4. **单步失败污染上下文**：把长达 3000 字符的 Python Traceback 原样塞回给 LLM，挤占有效证据窗口并诱导模型胡言乱语。

### 2. 高可靠 Planner 设计原则

一个工程级的 Planner 应当输出**强类型、可校验、有明确工具意图**的研究计划（`ResearchPlan`）：
- **步数约束**：明确限制子任务数量（如 `min_length=2, max_length=6`），覆盖“概念与背景 -> 核心方法/代表论文 -> 实验对比与数据集 -> 局限性与趋势”。
- **工具绑定**：每个子任务指定 `preferred_tool`（如 `local_rag`、`arxiv_search`、`web_search`）和 `fallback_tool`（主工具失败时的备选通道）。
- **结构化输出兜底**：优先使用 LLM 的 Structured Output（`with_structured_output` / JSON Schema），如果解析失败，提供**确定性兜底计划（Fallback Plan）**保证主流程不中断。

### 3. Executor 的三层韧性机制（Timeout + Retry + Fallback）

生产级工具执行器不能只是裸调 `tool.invoke(args)`，必须包裹三层防护：

```python
import asyncio
from typing import Awaitable, Callable, TypeVar

T = TypeVar("T")


async def demo_call_with_timeout_and_retry(
    fn: Callable[[], Awaitable[T]],
    *,
    timeout_seconds: float = 5.0,
    max_retries: int = 2,
    base_delay: float = 0.2,
) -> T:
    """概念示例：对异步工具调用叠加单次超时与指数退避重试。"""
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return await asyncio.wait_for(fn(), timeout=timeout_seconds)
        except (asyncio.TimeoutError, ConnectionError, RuntimeError) as exc:
            last_exc = exc
            if attempt == max_retries:
                break
            # 指数退避：0.2s -> 0.4s -> ...
            await asyncio.sleep(base_delay * (2**attempt))
    assert last_exc is not None
    raise last_exc
```

更进一步，在 Research Agent 中还要区分**错误分类**与**降级策略**：
- **可重试错误（Transient Error）**：网络超时、HTTP 429 限流、502/503 网关错误 -> 指数退避重试。
- **不可重试错误（Permanent Error）**：参数校验错误（`ValueError`）、鉴权失败（401） -> 立刻失败，不要浪费重试次数。
- **降级（Fallback）**：例如主工具 `arxiv_search` 连续失败，自动切换到 `web_search` 或 `local_rag`；如果所有工具均失败，将该子任务标记为 `FAILED` 并记录简明错误摘要，**允许剩余子任务继续执行**（Partial Success），最终在报告中透明标注“哪一部分因工具不可用而信息不足”。

### 4. LangGraph 路由守卫（Guardrails）

在 LangGraph 的条件边函数（如 `should_continue(state)`）中，务必按优先级检查终止条件：
1. 若 `current_step_index >= len(plan.steps)` -> 跳转 `synthesizer`。
2. 若 `total_iterations >= max_iterations` -> **强制熔断**，跳转 `synthesizer`（基于已有证据汇总，并标注“已达最大步数限制”）。
3. 若连续失败次数 `consecutive_failures >= max_consecutive_failures` -> 熔断并记录告警。
4. 否则继续执行下一个子任务。

---

## 三、动手练习说明

请完成同目录下的 [workflow_refinement.py](./workflow_refinement.py)：

### 核心要求
1. **研究计划校验与规划（`build_research_plan`）**：
   - 将 Planner 返回的原始子任务列表清洗、去重并裁剪至 `[2, max_steps]` 步；
   - 若 LLM 规划调用异常或返回为空，生成包含 `local_rag` + `arxiv_search` + `web_search` 的确定性兜底计划，避免整个任务直接崩溃。
2. **带超时、指数退避与降级的工具执行器（`ResilientToolExecutor.execute_step`）**：
   - 先调用子任务的 `preferred_tool`，支持单次超时（`asyncio.wait_for`）和可重试异常（`TransientToolError`、`asyncio.TimeoutError`）的指数退避重试；
   - 遇到不可重试异常（`ValueError` 等）不重试；
   - 若主工具最终失败且配置了 `fallback_tool`，自动尝试 `fallback_tool`，并在执行结果中记录 `used_fallback=True`；
   - 若全部失败，不抛出未捕获异常，而是返回状态为 `FAILED`、包含简洁错误原因的 `StepExecutionResult`。
3. **多步循环调度器与熔断守卫（`ResearchWorkflowRunner.run`）**：
   - 依次执行计划中的每个子任务，维护 `ResearchWorkflowState`（收集证据、记录每步状态、累计耗时与重试次数）；
   - 严格执行 `max_iterations` 与 `max_consecutive_failures` 熔断策略，确保永不死循环；
   - 当至少有 1 步成功收集到证据时允许进入汇总阶段，输出结构化 `WorkflowRunSummary`。

### 边界情况检查
- 工具 1 前两次超时、第 3 次成功 -> 应重试成功，记录 `retries=2`。
- 工具 1 持续限流、配置了备选工具 2 -> 应自动降级到工具 2，`used_fallback=True`。
- 所有工具都故障 -> 不崩溃，触发 `consecutive_failures` 熔断，状态准确反映失败原因。

---

## 四、常见坑与排错指南

1. **坑 1：对 `ValueError` 或代码 Bug 也盲目重试 3 次**
   - **症状**：参数本身传错了（如缺少必填字段 `query`），重试 3 次白白拖慢响应 10 秒。
   - **解决**：显式定义 `TransientToolError`（网络/限流/超时），只针对可恢复错误做重试。
2. **坑 2：同步阻塞函数放进 `async def` 节点里导致超时失效**
   - **症状**：写了 `asyncio.wait_for(..., timeout=5)`，但工具里用了同步的 `requests.get()`，结果卡住 60 秒都没超时。
   - **解决**：优先使用异步客户端 `httpx.AsyncClient`；如果必须调用同步 SDK，用 `await asyncio.to_thread(sync_fn, ...)` 包装后再加 `wait_for`。
3. **坑 3：LangGraph State 中列表覆盖而不是追加**
   - **症状**：执行了 4 个子任务，最后 Synthesizer 只看到第 4 步的证据，前 3 步全丢了。
   - **解决**：在 LangGraph `TypedDict` 中使用 `Annotated[list[Evidence], operator.add]` reducer，或在自定义状态更新函数中明确拷贝并追加。
4. **坑 4：Planner 子问题之间完全不相关或高度重复**
   - **解决**：在 Planner Prompt 中要求输出 `rationale`（为什么需要这一步）并指定必须涵盖多个维度（背景定义、核心方法、代表数据集与评估指标、挑战与趋势），并在代码中做归一化标题去重。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 在多步 Research Agent 中，为什么需要区分“可重试异常”和“不可重试异常”？请各举两个真实场景的例子。
2. 如果 ArXiv 工具在第 2 步挂了，你的 Agent 应该直接报错终止，还是降级继续？两者在用户体验和工程实现上有什么区别？
3. 如何防止 LangGraph 循环图陷入死循环并耗尽 LLM Token 预算？你会设计哪几个硬性守卫参数？
4. 以 *“基于预训练语言模型的 EEG Semantic Decoding 研究进展”* 为例，一个高质量的 4 步研究计划应该拆成哪 4 个子任务？每步最适合调用哪个工具？

---

## 六、延伸阅读

- [LangGraph — Thinking in LangGraph & Control Flow](https://langchain-ai.github.io/langgraph/concepts/low_level/)
- [Tenacity — Python Retrying Library Documentation](https://tenacity.readthedocs.io/en/latest/)
- [Python `asyncio.wait_for` Official Docs](https://docs.python.org/3/library/asyncio-task.html#timeouts)
- [Anthropic — Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)

---

## 模块 2：Day 87｜2 月 17 日：完善 RAG 和引用

> **日期**：2027.02.17  
> **所属阶段**：第 13 周 — Research Agent 项目完善  
> **当天应掌握**：优化论文切分、检索相关性与引用来源展示，构建引用溯源校验机制，确保报告中的关键结论都能追溯到真实检索来源，并有效识别“幻觉引用”与无依据回答。

---

## 一、时间安排

| 时间段 | 核心任务 | 产出检查 |
|---|---|---|
| **09:00–10:00** | 审查本地论文知识库的文档解析、切分元数据与检索排序逻辑 | 找出切分断句、公式/表格乱码或缺少页码/论文 ID 的问题 |
| **10:15–12:15** | 优化论文切分（章节感知 + 元数据保留）、检索结果（去重 + 重排 + 阈值过滤）与引用来源规范化展示 | 完成 `citation_verifier.py` 并在项目 Synthesizer 后接入引用校验 |
| **14:00–14:45** | 专门构造“错误引用（编造编号/张冠李戴）”和“无依据回答”测试用例进行对抗测试 | 验证系统能自动标出可疑引用或拒答/降级提示 |
| **14:45–15:15** | 重新跑一遍 RAG 评估脚本，更新评估指标对比表（优化前 vs 优化后） | 将最新指标写入 `notes.md` 与评估报告 |

---

## 二、核心知识精讲

### 1. 学术论文 RAG 的 3 个常见“暗坑”

普通博客/FAQ 切分直接按 500 字符硬切就行，但 **Research Agent** 面对的是 PDF 学术论文（例如 EEG-to-Text、DeWave、BART-EEG 等论文），直接硬切会踩大坑：
1. **丢失元数据（Metadata Loss）**：切完后只剩一段孤零零的文字，不知道它来自哪篇论文、哪一页、哪个章节（Abstract / Method / Experiments），导致生成报告时根本无法给出规范引用。
2. **参考文献区污染检索**：论文末尾的 `References` 章节堆满大量关键词（如 "EEG", "Pretrained Language Model", "Decoding"），向量相似度常常很高，但其实只是标题列表，没有任何实验结论！**最佳实践**：解析 PDF 时主动过滤或降权 `References / Acknowledgments` 区块。
3. **跨段落硬切破坏数值结论**：比如 `"BLEU-1 reaches "` 在 chunk 12，`"40.1% on ZuCo dataset"` 在 chunk 13，导致模型只看到半截句子，进而开始瞎编数字。

### 2. 结构化引用协议（Structured Citation Protocol）

想让 LLM 输出**稳定可校验的引用**，不要只在 Prompt 里说一句“请附上引用”，而要给每条检索证据分配**唯一且短小的证据编号**，并把完整元数据留在程序侧：

```text
[S1] Source: Wang et al. (2022), "Open Vocabulary Electroencephalography-to-Text Decoding and Zero-Shot Sentiment Classification", AAAI 2022, p.4
Content: We propose a framework that feeds word-level EEG features into a pretrained BART model, achieving 40.1% BLEU-1 on the ZuCo dataset...

[S2] Source: Duan et al. (2023), "DeWave: Discrete EEG Waves Encoding for Brain Dynamics to Text Translation", NeurIPS 2023, p.6
Content: DeWave introduces discrete codex encoding to decode raw EEG waves without eye-tracking fixation markers...
```

在 Synthesizer Prompt 中明确规定：
- 每一个事实性声明、数字指标或模型对比句末尾，**必须**用方括号标注对应编号，如 `[S1]` 或 `[S1][S2]`；
- **严禁**引用上下文中不存在的编号（如 `[S9]`）；
- 如果检索上下文中没有足够证据支持某个子问题，必须明确写出“当前检索资料中未找到直接证据”，严禁凭记忆编造论文标题或指标。

### 3. 三级引用校验与“幻觉引用”检测

光靠 Prompt 约束是不够的，工程级 Research Agent 必须在生成报告后跑一层**确定性 + 轻量语义后置校验（Citation Verifier）**：

1. **格式与存在性校验（Hallucinated ID Check）**：
   - 用正则提取报告中所有 `[S\d+]` 引用标签，检查是否都在本次检索提供的 `valid_source_ids` 集合内。
   - 若报告出现了 `[S5]` 但本次只给了 `S1~S3`，立刻判定为 **幻觉引用（Hallucinated Citation）**。
2. **声明覆盖率校验（Citation Coverage Check）**：
   - 将报告正文按句子/要点拆分，过滤掉纯标题和过渡句后，计算包含有效 `[S\d+]` 的关键结论句占比（例如要求核心事实句覆盖率 >= 80%）。
   - 对于包含数字/百分比（如 `40.1%`、`2023`）却没有任何引用的句子，标记为 **高风险无依据声明（Unsupported Claim）**。
3. **证据关键词一致性校验（Grounding Overlap Check）**：
   - 检查某句声明引用的 `[S1]`，其核心实体/数值（如 `ZuCo`、`40.1%`、`DeWave`）是否真的出现在 `S1` 原文中，防止模型“张冠李戴”（把 `S2` 的数字挂到 `[S1]` 头上）。

下面是一段提取引用标签与数值标记的概念示例：

```python
import re

CITATION_PATTERN = re.compile(r"\[(S\d+)\]")
NUMBER_PATTERN = re.compile(r"\b\d+(?:\.\d+)?%?\b")

demo_sentence = "DeWave 在无眼动对齐条件下解码原始 EEG 信号，取得了显著提升 [S2]。"
found_ids = CITATION_PATTERN.findall(demo_sentence)
print("提取到的引用编号:", found_ids)  # ['S2']
```

### 4. 面向用户的引用溯源展示

最终返回给用户的报告（Markdown / JSON）中，应该同时包含：
- **正文内联引用**：`...在 ZuCo 数据集上达到了 40.1% BLEU-1 [S1]。`
- **文末规范参考文献表（References）**：按实际被引用的顺序列出 `[S1]` 的完整标题、作者/年份、页码或 URL，以及一小段可验证的原文摘录（Snippet），让用户 3 秒钟就能点开核实。

---

## 三、动手练习说明

请完成同目录下的 [citation_verifier.py](./citation_verifier.py)：

### 核心要求
1. **`extract_citation_ids(text)`**：使用正则提取文本中所有 `[S1]`、`[S12]` 格式的引用编号（去重或按出现顺序，按函数 docstring 要求实现）。
2. **`verify_report_citations(report_markdown, sources)`**：对生成的带引用研究报告执行全面校验，返回 `CitationVerificationReport`：
   - 找出所有 **幻觉引用编号**（出现在正文但不在 `sources` 中的 ID）；
   - 将正文拆分为结论句（忽略 Markdown 标题行 `# ...`、空行和文末 References 区块），找出所有 **无引用依据的数值/事实句**（包含数字/百分比或长度 >= 25 字的关键陈述句，却未附带任何 `[S\d+]`）；
   - 执行 **数值溯源检查（Numeric Grounding）**：若某句同时包含百分比/小数数值（如 `40.1%`）与引用标签（如 `[S1]`），校验该数值是否至少出现在所引用源的原文内容中，若完全不匹配则记录为 `mismatched_claims`（疑似张冠李戴）；
   - 计算 `citation_coverage`（有有效引用的陈述句 / 总陈述句数）和 `is_trustworthy` 布尔结论（无幻觉引用、无张冠李戴且覆盖率 >= 阈值）。
3. **`format_reference_section(used_ids, sources)`**：仅针对正文中**实际且合法引用过**的来源，按出现顺序生成规范的 Markdown `## 参考文献（References）` 区块（包含标题、作者/年份、位置/URL 与截断后的原文摘录）。

### 边界情况检查
- 报告完全没有任何引用 -> `citation_coverage == 0.0`，`is_trustworthy == False`。
- 报告引用了不存在的 `[S99]` -> `hallucinated_ids` 必须包含 `"S99"`，`is_trustworthy == False`。
- 报告把 `S2` 的数字 `85.3%` 错误标注为 `[S1]` -> `mismatched_claims` 必须捕获该句。
- 正常高质量报告（含多个 `[S1][S2]` 组合引用）-> `is_trustworthy == True`，参考文献区不重复输出同一来源。

---

## 四、常见坑与排错指南

1. **坑 1：同一篇论文的 5 个 Chunk 占满了 Top-5，导致检索缺乏多样性**
   - **症状**：问综述类问题时，Top-5 全来自同一篇论文的第 2–3 页，漏掉了其他重要方法。
   - **解决**：使用 **MMR（Maximal Marginal Relevance）** 或按 `doc_id` 限制每篇论文最多入选 2 个 chunk（Per-Document Cap），再做 Rerank。
2. **坑 2：LLM 把引用写成 `(S1)`、`[1]` 或 `[S1, S2]` 导致正则漏匹配**
   - **解决**：一方面在 Prompt 里给清晰 Few-shot 示例要求严格使用 `[S1][S2]`；另一方面在正则解析器里兼容 `[S1, S2]` 写法并统一归一化。
3. **坑 3：校验器把 Markdown 标题或“摘要总结”过渡句也误判成无依据声明**
   - **解决**：分句前先过滤 `#` 开头标题、列表分隔线、`## References` 之后的参考文献区以及过短的过渡句（如少于 12 个字符的句子）。
4. **坑 4：只看向量余弦相似度，漏掉专有名词精确匹配（如 `ZuCo`、`DeWave`、`EEG-to-Text`）**
   - **解决**：采用 **Hybrid Search（向量检索 + BM25 关键词检索 + RRF 融合）**，学术术语与缩写词的召回率会大幅提升。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 为什么学术论文 RAG 需要特别注意过滤 `References` 章节以及保留 `section / page` 元数据？
2. 什么是“幻觉引用”和“引用张冠李戴”？单靠 Prompt 能彻底解决吗？你在工程上如何做后置校验？
3. 在评估 RAG 系统时，**Retrieval Recall（检索召回率）**、**Faithfulness（忠实度）** 和 **Citation Precision（引用准确率）** 分别衡量什么？如果召回高但忠实度低，应该优先优化哪个环节？
4. 为什么论文检索往往推荐 Hybrid Search（向量 + BM25）而不是纯向量检索？

---

## 六、延伸阅读

- [Ragas — Faithfulness & Context Precision Metrics](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/)
- [Langfuse — RAG Evaluation Guide](https://langfuse.com/docs/scores/overview)
- [Anthropic — Citations & Grounding Best Practices](https://docs.anthropic.com/en/docs/build-with-claude/citations)
