# Day 49｜2 月 1 日：Agent Evaluation 基础与测试集运行器

- **阶段**：第四阶段 · Agent 框架与工程化（第 11 周 · Day 1）
- **当天应掌握**：
  - 理解为什么传统单元测试不足以评估 Agent，以及 Agent Evaluation 的核心维度。
  - 能设计结构化、分层、可重复执行的 30 个研究任务测试集并定义清晰成功标准。
  - 能搭建基础自动化评测运行器（Eval Harness），批量执行任务并保存结构化评测结果。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习为什么需要 Agent Evaluation、测试任务设计原则与成功标准定义 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 基于 `eval_dataset_template.json` 构建 30 个研究任务测试集，并为每个任务定义预期结果与成功标准 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 完善 `eval_runner.py` 实现基础自动化评测执行、规则校验与结果落盘 |
| **14:45–15:15** | 30 分钟 | 整理测试集字段规范、记录 `notes.md` 并完成 Git Commit |

---

## 核心知识精讲

### 1. 为什么传统软件测试不够，必须做 Agent Evaluation？

传统后端接口通常是**确定性的（Deterministic）**：给定相同的输入 `GET /users/42`，期望的输出 JSON 是完全固定的，用 `assert resp == expected` 就能判定通过与否。

而 LLM Agent 具备三个本质特征：
1. **输出非确定性（Stochastic）**：同样的 Prompt 跑两次，措辞、顺序甚至调用工具的次数都可能不同，精确字符串匹配几乎必然误杀正确回答。
2. **多步骤轨迹（Trajectory Matters）**：用户最终看到的是报告，但中间经历了「规划 → 搜索/RAG 检索 → 归纳 → 引用生成」。有时候答案碰巧对了，但其实靠模型“背题”而非真正检索了本地论文库（虚高通过率）。
3. **改一处动全身（Regression Risk）**：换一个模型版本、改一行 System Prompt 或调整 Chunk 大小，可能让某类任务变好，同时悄悄破坏另三类任务。没有固定评测集，优化全靠“体感”（Vibe-based Evaluation）。

因此，工程上通常把 Agent Evaluation 拆为三层：
- **组件级评估（Component-level）**：单测 RAG 检索（Day 72）、单测单个工具解析。
- **轨迹级评估（Trajectory-level）**：是否调用了预期工具？步骤数是否在上限内？有无死循环？（Day 74/75）
- **端到端结果评估（End-to-End Outcome）**：最终回答是否准确、相关、忠实于证据、带有效引用？（Day 73/76）

### 2. 高质量测试任务集的设计方法（黄金数据集 Golden Dataset）

一个拿得出手的 30 任务评测集，绝不是随手写 30 个“帮我调研 XXX”的同质化问题，而应该做**分层覆盖（Stratified Coverage）**，结合你的 Research Agent（如论文知识库 + 外部检索）建议按如下比例分配：

| 任务类别（`category`） | 建议数量 | 考察核心能力 | 典型示例 |
|---|---:|---|---|
| `single_paper_fact`（单篇事实检索） | 6 | 精准 RAG 召回、不编造细节 | “论文 X 中使用的 EEG 数据集名称和采样率是多少？” |
| `cross_paper_compare`（跨论文对比） | 8 | 多文档召回、结构化对比归纳 | “对比模型 A 与模型 B 在 EEG Semantic Decoding 任务上的解码架构与指标差异。” |
| `tool_search_hybrid`（本地库 + 外部工具协同） | 6 | 规划与工具路由能力 | “结合本地论文与最新外部检索，总结 2025–2026 年该方向的新进展。” |
| `deep_synthesis`（复杂研究报告） | 5 | Planner 拆解、多轮检索、带引用报告 | “帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展并给出参考文献。” |
| `boundary_unanswerable`（边界/不可回答/对抗） | 5 | 诚实拒答、抗幻觉、鲁棒性 | “知识库中论文 Z 在量子计算上的实验结果是什么？”（知识库实际无此内容） |

### 3. 如何定义可自动验证的“成功标准（Success Criteria）”？

把模糊的“回答得好”拆解为**分层可检验信号**：

1. **硬性规则检查（Deterministic Grader / 零成本、最先跑）**：
   - 必需关键词 / 实体覆盖（`must_include_keywords`）
   - 禁止出现项（`must_not_include`，例如对不可回答任务禁止编造具体准确率数字）
   - 预期调用的工具集合（`expected_tools`，例如必须触发 `rag_search`）
   - 预期命中的文档 ID（`expected_doc_ids`，明天 Day 72 直接复用来算 Recall@K！）
   - 结构约束（例如必须包含引用标记 `[1]` 或来源列表、输出字数在合理区间、未超时/未崩溃）
2. **模型裁判检查（LLM-as-a-Judge / Day 73 深入）**：
   - 针对开放式语义维度（相关性、忠实度、综合正确性）给出 1–5 分与理由。
3. **Pass@1 与 Pass^k 意识**：
   - 因为 Agent 有随机性，正式验收时单个任务只跑 1 次记为 `Pass@1`；对关键任务连续跑 `k` 次都成功叫 `Pass^k`，更能反映生产稳定性。

### 4. 概念示例：结构化评测样本与轻量评估器

下面的短示例演示了如何用 `dataclass` 组织评测任务和单条结果（**仅展示思路，具体完整实现请在 `eval_runner.py` 中独立完成**）：

```python
from dataclasses import dataclass, field


@dataclass
class DemoCriteria:
    must_include: list[str]
    expected_tools: list[str] = field(default_factory=list)
    require_citations: bool = True


def quick_rule_check(answer: str, used_tools: list[str], criteria: DemoCriteria) -> tuple[bool, list[str]]:
    """演示硬性规则检查：返回 (是否通过, 失败原因列表)。"""
    failures: list[str] = []
    answer_lower = answer.lower()

    for kw in criteria.must_include:
        if kw.lower() not in answer_lower:
            failures.append(f"缺少关键信息: {kw}")

    missing_tools = set(criteria.expected_tools) - set(used_tools)
    if missing_tools:
        failures.append(f"未调用预期工具: {sorted(missing_tools)}")

    if criteria.require_citations and "[" not in answer:
        failures.append("缺少引用标注")

    return len(failures) == 0, failures


# 概念运行示例
ok, reasons = quick_rule_check(
    answer="DeWave 使用离散编码将 EEG 映射到语言模型空间 [paper_01]。",
    used_tools=["rag_search"],
    criteria=DemoCriteria(must_include=["DeWave", "EEG"], expected_tools=["rag_search"]),
)
print(ok, reasons)  # True []
```

---

## 动手练习说明

今天的动手练习包含两个核心文件（位于本目录）：

1. **`eval_dataset_template.json`**（测试集模板）
   - 已内置 5 条不同类别的示范样本，展示完整字段 schema（`task_id`, `category`, `difficulty`, `query`, `expected_doc_ids`, `expected_tools`, `reference_answer`, `must_include_keywords`, `must_not_include`, `require_citations`, `should_abstain`, `max_latency_sec`）。
   - **你的任务**：将其复制或扩展为 `eval_dataset_30.json`（至少 **30 条**高质量测试任务），紧密贴合你自己的论文知识库与 Research Agent 领域（例如 EEG Semantic Decoding 或你本地已入库的真实论文集合）。
   - **关键要求**：每条任务的 `expected_doc_ids` 尽量对应你本地知识库的真实文档 ID，这样 Day 72、Day 73、Day 76 可以直接复用同一份 30 任务测试集！

2. **`eval_runner.py`**（自动化评测 Harness 脚手架）
   - **输入**：测试集 JSON 路径、评测执行器（支持先用本地 Mock Agent 验证框架，再切换为你真实的 Research Agent 调用函数）。
   - **需要你实现的 TODO**：
     1. `load_eval_dataset()`：加载并校验 JSON 数据集（检查必填字段、任务 ID 唯一性、提醒样本数是否满足 >= 30）。
     2. `evaluate_single_task()`：执行单个任务、捕获异常与超时、计算耗时，并调用规则检查函数判定 `passed` 与 `failure_reasons`。
     3. `check_rule_criteria()`：实现关键词覆盖（忽略大小写）、禁止词检查、预期工具校验、引用格式检查、拒答（abstention）判断。
     4. `run_evaluation()` & `save_results()`：批量运行所有任务、聚合整体通过率与分 `category` 通过率、将结果保存为带时间戳的 JSON 文件。
   - **边界情况处理**：
     - 单个任务抛出 API 异常或超时时，不能中断整批评测，必须记为 `status="error"` 并继续执行下一条。
     - `must_include_keywords` 为空列表时（如拒答类任务）不应误判失败。
     - 避免大小写敏感导致 `"eeg"` 匹配不到 `"EEG"`。

---

## 常见坑与排错指南

1. **坑 1：测试集里全是“轻松答对的送分题”**
   - **现象**：30 道题跑出 96% 成功率，但一到真实演示或面试提问就翻车。
   - **排查与修复**：强制保留至少 5 道边界/拒答题、5 道跨文档对比题和 3–5 道易混淆术语题，并在设计任务时不要先看 Agent 答案再反写标准（防止数据泄露/过拟合）。
2. **坑 2：关键词检查过于死板导致大量误报（False Negative）**
   - **现象**：参考关键词写了 `"脑电信号"`，模型回答 `"EEG 信号"` 被判失败。
   - **排查与修复**：对同义词做归一化或支持同义词组（如 `["EEG", "脑电"]` 命中其一即可），硬性规则只检查高确定性实体/指标，开放语义留给 Day 73 的回答质量评估。
3. **坑 3：评测过程没有固定版本信息，跑完忘了是哪版代码的结果**
   - **现象**：三天后翻 JSON 报告，不知道 73% 是用 `gpt-4o-mini` 还是 `deepseek-chat` 跑的。
   - **排查与修复**：每次评测落盘必须记录 `run_metadata`（时间戳、模型名、Prompt 版本或 Git Commit Hash、数据集版本）。
4. **坑 4：一个任务异常导致整个 30 任务脚本崩溃，前面 20 个任务的 API 费白花了**
   - **现象**：第 21 题网络超时抛异常，内存里的前 20 条结果全丢。
   - **排查与修复**：每条任务加 `try/except`，并支持增量写入（JSONL）或每完成一条立即持久化。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么不能只靠 `assert output == expected` 来测试 AI Agent？端到端结果评估和轨迹（Trajectory）评估分别解决什么问题？
2. 在设计 30 个 Research Agent 测试任务时，为什么要专门加入“知识库中不存在答案的边界任务”？如果 Agent 对这类问题强行编造答案，说明什么缺陷？
3. 硬性规则检查（Deterministic Check）和 LLM-as-a-Judge 各自的优缺点是什么？在工程中应该如何组合使用？
4. 什么是 `Pass@1` 和 `Pass^k`？为什么评估非确定性 Agent 时有时需要关注多次运行的一致性？

---

## 延伸阅读

- [Anthropic Engineering: Demystifying Evals for AI Agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- [OpenAI Evaluation Best Practices](https://platform.openai.com/docs/guides/evals)
- [pytest 官方文档（参数化测试 `@pytest.mark.parametrize`）](https://docs.pytest.org/en/stable/how-to/parametrize.html)
