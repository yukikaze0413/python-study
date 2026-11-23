# Day 73｜2 月 3 日：回答质量评估

- **阶段**：第四阶段 · Agent 框架与工程化（第 11 周 · Day 3）
- **当天应掌握**：
  - 清晰区分 **Answer Relevance（回答相关性）**、**Faithfulness（忠实度 / 抗幻觉）** 与 **Correctness（正确性）** 的定义与评估依赖。
  - 能设计结构化的回答质量评分标准（Rubric）及 LLM-as-a-Judge 裁判 Prompt，输出可解释的分数与理由。
  - 能实现自动化**引用准确性检查（Citation Verification）**，核实回答中的引用编号是否真实存在于检索证据中且不张冠李戴。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Answer Relevance、Faithfulness、Correctness（RAG Triad 思想）与 LLM-as-a-Judge 最佳实践 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 设计回答质量评价 Rubric，完成 `answer_eval.py` 中的引用核查器与评分引擎 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 对 30 个测试任务的回答执行批量质量评估与引用准确性核查 |
| **14:45–15:15** | 30 分钟 | 整理典型错误案例（幻觉、答非所问、虚假引用），记录 `notes.md` 并完成 Git Commit |

---

## 核心知识精讲

### 1. RAG 与 Agent 回答质量的三大核心维度

不要把这三个指标混为一谈，它们各自依赖不同的输入三元组：

| 指标 | 英文 | 依赖输入 | 核心拷问 | 典型反例 |
|---|---|---|---|---|
| **回答相关性** | Answer Relevance | `(Query, Answer)` | 回答是否直接、完整地回应了用户的提问，没有跑题或废话？ | 问“DeWave 用什么数据集？”，模型洋洋洒洒介绍了 500 字 EEG 历史，却没提 ZuCo。 |
| **忠实度** | Faithfulness (Groundedness) | `(Contexts, Answer)` | 回答中的每一条事实断言，是否都能在**检索到的上下文**里找到依据？有没有凭空编造？ | 上下文只提到 BLEU-1，模型却自信地补充了“BLEU-4 达到 42.8%”（典型幻觉！）。 |
| **正确性** | Correctness | `(Query, Reference Answer, Answer)` | 对比标准参考答案，回答在事实准确性与核心要点覆盖度上对不对？ | 检索上下文给错了旧论文，模型忠实复述了错误上下文——此时 **Faithfulness 高，但 Correctness 低**！ |

> **面试高频辨析**：
> - **Faithfulness 高 ≠ Correctness 高**：若检索阶段找错了文档，模型严格按错误文档作答，忠实度满分但正确性很低。
> - **Correctness 高 ≠ Faithfulness 高**：模型根本没看检索内容，纯靠预训练记忆背出了正确答案——这在私有知识库场景下非常危险，一旦业务数据更新就会立刻说谎。

### 2. LLM-as-a-Judge 工程设计原则

用大模型评估大模型输出时，如果不加约束，评分会飘忽不定。工程上有四条铁律：

1. **离散整数刻度 + 明确锚点（Rubric）**：优先用 **1–5 分**（或二元 Pass/Fail），每一档都写清楚判定标准，而不是笼统的“请打 0–100 分”。
2. **先写理由，再给分数（Chain-of-Thought before Score）**：强制 JSON 输出结构把 `reasoning` 放在 `score` 之前，能显著提升评分一致性。
3. **声明拆解（Claim Decomposition）测 Faithfulness**：把 Agent 回答拆成若干原子事实声明（Atomic Claims），逐条核对上下文是否支持：
   $$\text{Faithfulness} = \frac{\text{被检索上下文支持的声明数}}{\text{总事实声明数}}$$
4. **低温度（`temperature=0`）+ 强模型做裁判**：如果被测 Agent 用的是性价比模型（如 `gpt-4o-mini` / `deepseek-chat`），裁判模型尽量用同级或更强模型，并设置 `temperature=0` 降低评测方差。

### 3. 引用准确性检查（Citation Verification）的两层校验

Research Agent 的核心卖点是**带来源引用的研究报告**。引用造假（Hallucinated Citations）是学术/科研类 Agent 最致命的缺陷之一。工程上分两层核查：

1. **存在性与格式层（Deterministic，确定性规则校验）**：
   - 正则提取回答中的所有引用标签（如 `[paper_dewave_2023]` 或 `[1]`）。
   - **无效/伪造引用（Invalid Citation）**：引用了根本不在本次检索上下文 `context_map` 里的文档 ID！
   - **无引用支撑率**：当回答包含具体数据或结论时，是否至少附带有效引用。
2. **语义支撑层（Semantic Support，LLM 核查）**：
   - 取出带引用标签的句子（如“DeWave 无需眼动对齐 `[paper_dewave_2023]`”），核对 `context_map["paper_dewave_2023"]` 的原文是否真的支撑这句话，防止**张冠李戴**（引用了真实存在的论文 ID，但该论文里根本没写这句话）。

### 4. 概念示例：结构化裁判 Prompt 与正则提取引用

```python
import re

# 概念演示：提取回答中的方括号引用并核对是否属于合法检索文档集合
answer_text = (
    "DeWave 引入了离散编码模块 [paper_dewave_2023]，"
    "并在火星数据集上刷新纪录 [paper_fake_2099]。"
)
retrieved_ids = {"paper_dewave_2023", "paper_eeg_to_text_2022"}

found_citations = re.findall(r"\[([a-zA-Z0-9_\-]+)\]", answer_text)
valid = [cid for cid in found_citations if cid in retrieved_ids]
invalid = [cid for cid in found_citations if cid not in retrieved_ids]

print("有效引用:", valid)    # ['paper_dewave_2023']
print("伪造引用:", invalid)  # ['paper_fake_2099']
```

---

## 动手练习说明

打开本目录下的 **`answer_eval.py`**，实现一套可离线调试、也可无缝切换真实 LLM Judge 的回答质量评估模块：

1. **引用提取与确定性核查 `verify_citations(answer, retrieved_contexts)`**：
   - 使用正则提取回答中所有 `[doc_id]` 形式的引用（支持去重统计与总出现次数统计）。
   - 对比 `retrieved_contexts`（字典：`doc_id -> 文本内容`），计算：
     - `valid_citations`：存在于检索上下文中的引用 ID 列表
     - `invalid_citations`：不存在于检索上下文中的伪造/越界引用 ID 列表
     - `citation_precision`：`len(valid_occurrences) / len(all_occurrences)`（若无任何引用，按情况处理并在 `has_citations` 标明 False）
     - `uncited_sentence_count`：统计包含陈述内容却未带任何引用的句子数量（粗粒度覆盖度指标）
2. **LLM-as-a-Judge 裁判 Prompt 构造 `build_judge_prompt(metric, sample)`**：
   - 分别为 `"relevance"`、`"faithfulness"`、`"correctness"` 构造带 1–5 分清晰 Rubric、要求严格输出 JSON（`{"reasoning": "...", "score": 1-5}`）的 Prompt。
3. **响应解析与健壮容错 `parse_judge_json(raw_text)`**：
   - 能容忍模型偶尔输出 Markdown 代码块（```` ```json ... ``` ````），解析并校验 `score` 在 `1..5` 范围内。
4. **评估器核心 `evaluate_answer_sample(...)` 与错误案例分类 `categorize_error(...)`**：
   - 将每个样本映射到清晰错误类型：`hallucination`（Faithfulness ≤ 2）、`invalid_citation`（存在伪造引用）、`irrelevant`（Relevance ≤ 2）、`incorrect`（Correctness ≤ 2）、`pass`（全部达标）。
   - 默认支持 `mock_judge_llm` 离线跑通，留出 `openai_compatible_judge_llm` 接入真实 API。

---

## 常见坑与排错指南

1. **坑 1：LLM-as-a-Judge 出现“长度偏见（Verbosity Bias）”**
   - **现象**：Agent 回答啰嗦堆砌了 800 字废话，裁判反而比简洁准确的 150 字给了更高分。
   - **解决**：在 Rubric 中显式声明“不要因为篇幅更长而给高分；冗余或未请求的信息应扣分”。
2. **坑 2：裁判模型输出非标准 JSON 导致脚本解析崩溃**
   - **现象**：模型返回 `Here is my evaluation:\n```json\n{...}\n````，`json.loads()` 直接报 `JSONDecodeError`。
   - **解决**：开启 OpenAI 兼容接口的 `response_format={"type": "json_object"}` 或结构化输出，同时在 `parse_judge_json()` 中加正则抽取 `{...}` 兜底与重试。
3. **坑 3：只用同一个模型自评自测（Self-Preference Bias）**
   - **现象**：A 模型天生偏爱 A 模型自己的行文风格，分数系统性虚高 0.5–1 分。
   - **解决**：尽量用更强模型或跨厂商模型做 Judge，并对 5–10 条抽样结果进行**人工校准（Human Alignment）**，核对裁判打分和你的直觉是否一致。
4. **坑 4：引用正则把 Markdown 链接 `[论文标题](https://...)` 或数学索引 `x[0]` 误判为伪造引用**
   - **解决**：统一在 Research Agent Prompt 中规范引用格式（例如 `[doc:paper_dewave_2023]` 或 `[paper_...]`），并在正则中排除紧跟 `(` 的 Markdown 链接。

---

## 自测问答（不看资料能讲出来才算过）

1. 请举例说明一种“Faithfulness 很高，但 Correctness 很低”的场景，以及一种“Correctness 很高，但 Faithfulness 很低”的场景。
2. 什么是 LLM-as-a-Judge 的位置偏见（Position Bias）和长度偏见（Verbosity Bias）？工程中如何缓解？
3. 如果回答里引用的 `[paper_dewave_2023]` 确实存在于检索结果里，是否就说明这条引用 100% 准确？还缺哪一步检查？
4. 为什么在做 Faithfulness 评估时，业内（如 Ragas）推荐先把长回答拆分成原子声明（Atomic Claims）再逐条验证？

---

## 延伸阅读

- [Ragas 官方文档：Faithfulness & Response Relevancy](https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/)
- [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena (arXiv:2306.05685)](https://arxiv.org/abs/2306.05685)
- [Langfuse LLM-as-a-Judge 文档](https://langfuse.com/docs/scores/model-based-evals)
