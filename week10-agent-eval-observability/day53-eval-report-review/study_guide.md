# Day 53｜2 月 5 日：Agent 评估报告生成与全链路测试验收

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 76｜2 月 6 日：Agent 评估报告

- **阶段**：第四阶段 · Agent 框架与工程化（第 11 周 · Day 6）
- **当天应掌握**：
  - 将前 5 天构建的评测组件（30 任务测试集、RAG 检索指标、回答质量与引用核查、Trace 链路、成本与延迟统计）融合成一次完整的基准实验（Benchmark Run）。
  - 能对失败任务做清晰的**错误分类学（Error Taxonomy）**统计，定位系统的真实短板。
  - 能撰写一份数据详实、逻辑严谨、可直接放在 GitHub 仓库或面试展示的 **Agent Evaluation Report**，用实验数据说话而不是只展示“精挑细选的成功截图”。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 复习本周全部测试指标（Pass Rate / Recall@K / MRR / Faithfulness / Citation / Cost / P95）与错误分类方法 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 对 Research Agent 执行全部 30 个测试任务，收集结构化结果并统计成功率、失败类型、平均/P95 耗时与成本 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 完成 `generate_report.py`，自动从评测原始 JSON 聚合数据并生成 Markdown 报告 |
| **14:45–15:15** | 30 分钟 | 基于 `evaluation_report_template.md` 补充典型失败案例分析、Trace 截图说明与迭代计划，记录 `notes.md` 并 Git Commit |

---

## 核心知识精讲

### 1. 一份能让面试官眼前一亮的 Evaluation Report 长什么样？

很多同学写评估报告只会写：“测试了几个问题，效果不错，准确率大约 90%。”——这在工程评审中毫无说服力。
一份专业、可复现的 Agent Evaluation Report 至少应包含 **7 个标准模块**：

1. **实验配置元数据（Experiment Setup）**：评测日期、Git Commit、模型名称、温度参数、Embedding 模型、Chunk 大小/Top-K、知识库论文篇数、测试集版本（30 题分层分布）。
2. **核心指标总览（Executive Summary）**：一眼看清整体成功率、RAG Recall@5 / MRR、回答质量三维均分、引用准确率、单任务平均成本与 P50/P95 延迟。
3. **分任务类别表现拆解（Performance by Category）**：把 30 题按 5 类拆开看——往往能发现“单篇事实查询 100%，但跨论文对比只有 62.5%”，这比单一总分有价值十倍！
4. **RAG 检索质量表**：K=1/3/5 的 Recall@K、Precision@K、MRR 与检索漏召回说明。
5. **失败类型分类统计（Error Taxonomy）**：把所有失败任务归入互斥或可计数的根因桶，例如：
   - `retrieval_miss`（检索未召回目标论文）
   - `tool_error_or_timeout`（外部工具异常或超时）
   - `hallucination`（生成内容超出上下文证据）
   - `invalid_or_missing_citation`（引用伪造或缺失）
   - `incomplete_synthesis`（跨论文对比遗漏关键维度）
   - `failed_abstention`（边界不可回答题强行编造）
6. **代表性失败案例深度解剖（Case Study）**：挑选 2–3 个最典型的失败任务，展示：`Query → 实际 Trace 哪步出问题 → 实际错误输出 → 根因 → 具体改进方案`。
7. **成本/延迟瓶颈与下一版迭代路线（Roadmap）**：说明做完哪些改动后，预计哪项指标会提升多少（并在改完后跑 V2 对照表！）。

### 2. 为什么要主动暴露失败案例？（工程诚信与判断力）

- **真实世界没有 100% 完美的 Agent**：如果简历里写“30 题准确率 100%”，资深面试官的第一反应往往是“你的测试集太水，或者你在过拟合”。
- **76% 基线 + 清晰错误归因 + 优化到 87% 的对比曲线**，远比“莫名其妙的 100%”更能证明你具备真实的 AI 工程迭代能力！

### 3. 概念示例：把原始评测日志聚合成错误分布表

```python
from collections import Counter

# 概念演示：统计各失败标签的出现次数与占比（完整脚本请在 generate_report.py 中独立实现）
sample_records = [
    {"task_id": "T001", "passed": True, "failure_type": None},
    {"task_id": "T002", "passed": False, "failure_type": "retrieval_miss"},
    {"task_id": "T003", "passed": False, "failure_type": "invalid_citation"},
    {"task_id": "T004", "passed": False, "failure_type": "retrieval_miss"},
]

failed = [r for r in sample_records if not r["passed"]]
counts = Counter(r["failure_type"] or "unknown" for r in failed)
for ftype, cnt in counts.most_common():
    ratio = cnt / len(failed) * 100 if failed else 0.0
    print(f"- {ftype}: {cnt} 次 ({ratio:.1f}%)")
```

---

## 动手练习说明

本目录包含两个核心文件：

1. **`generate_report.py`**（评估报告自动生成脚手架）
   - **输入**：一次完整 30 任务评测产出的综合 JSON 文件（脚手架内置了 `build_demo_30_task_run()`，可先用 30 条模拟评测数据把聚合与渲染跑通，再替换为你真实 Research Agent 的 30 任务结果 JSON）。
   - **需要你实现的 TODO**：
     1. `load_benchmark_run(json_path)`：读取并校验实验元数据与 `tasks` 列表。
     2. `aggregate_benchmark_metrics(run_data)`：一次性汇总：
        - 总体 `total_tasks`、`passed_tasks`、`pass_rate`
        - 分 `category` 通过率、平均耗时、平均成本
        - RAG 平均 `recall_at_5`、`mrr`、`precision_at_5`（自动忽略无标准文档的拒答题）
        - 回答质量均分（`relevance`、`faithfulness`、`correctness`）与平均 `citation_precision`
        - 失败类型计数与占比（`failure_breakdown`，按频次降序排列）
        - 成本与延迟统计（总成本、单任务均价、Mean / P50 / P95 延迟）
     3. `select_top_failure_cases(tasks, limit=3)`：挑选最具代表性的失败案例（优先覆盖不同 `failure_type`）供报告展示。
     4. `render_evaluation_markdown(run_data, stats)`：将统计结果渲染为完整、排版清晰的 Markdown 报告并写入 `EVALUATION_REPORT.md`。

2. **`evaluation_report_template.md`**（可展示的正式评估报告模板）
   - 你可以直接用 `generate_report.py` 生成核心数据表格，再结合本模板补全人工分析段落（Langfuse Trace 截图路径、V1 vs V2 改进对比与总结），最终将其放入你的 Research Agent 主仓库作为 `docs/EVALUATION_REPORT.md`！

---

## 常见坑与排错指南

1. **坑 1：只汇报总分，不报样本数和置信视角**
   - **现象**：写“跨论文对比成功率 75%”，但其实测试集里只有 4 题（3/4），波动极大。
   - **解决**：每个分项指标旁边必须同时列出 `通过数 / 总数`（如 `6/8 (75.0%)`）。
2. **坑 2：自动生成报告脚本里硬编码了路径或假设所有字段必然非空**
   - **现象**：某条任务因为超时崩溃，导致 `faithfulness` 或 `recall_at_5` 为 `None`，求平均值直接报 `TypeError: unsupported operand type(s) for +: 'int' and 'NoneType'`。
   - **解决**：计算均值前显式过滤掉 `None` 值，并单独标注有效计算样本数。
3. **坑 3：失败归因颗粒度太粗，全写成 `"wrong_answer"`**
   - **解决**：坚持区分“检索层失败”、“工具层失败”、“生成忠实度失败”、“引用格式/造假失败”、“边界拒答失败”，这样每条失败归因都能直接对应一个明确的工程优化项。
4. **坑 4：修改代码优化后覆盖了 V1 原始结果文件**
   - **解决**：每次评测结果按版本号或时间戳归档（如 `eval_run_v1_20270206.json`、`eval_run_v2_20270207.json`），保留基线证据链。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么在 Evaluation Report 中必须记录模型版本、Prompt 版本、Chunk 参数和数据集版本？
2. 如果你的 30 题报告显示总体通过率是 76.7%（23/30），面试官问“剩下 7 道题为什么失败？你打算怎么修？”，你会按照什么结构回答？
3. 在统计回答质量均值和 RAG Recall 均值时，应该如何正确处理“运行超时报错（error）”与“边界拒答（boundary_unanswerable）”这两类特殊样本？
4. 如何用一份评估报告证明你的某次优化（例如加入 Reranker 或更换 Prompt）真的产生了正向收益，而不是随机波动？

---

## 延伸阅读

- [Evidently AI: How to Evaluate LLM & RAG Systems](https://www.evidentlyai.com/llm-guide/llm-evaluation)
- [Langfuse Experiments & Datasets 文档](https://langfuse.com/docs/datasets/overview)
- [Ragas Evaluation Guide](https://docs.ragas.io/en/stable/getstarted/evals/)

---

## 模块 2：Day 77｜2 月 7 日：第十一周验收

- **阶段**：第四阶段 · Agent 框架与工程化（第 11 周 · Day 7 周日复盘验收）
- **当天应掌握**：
  - 独立检查并验证本周全部 6 项验收标准，确保没有跳过任何核心能力环节。
  - 能用 `pytest` 对自己的 Agent 评估流水线（数据集完整性、RAG 指标正确性、回答质量与引用检查、Trace 埋点、成本与延迟统计、报告生成）执行自动化回归测试。
  - 完整沉淀一份可放进 GitHub 仓库与面试作品集的 Evaluation Report，并完成第 11 周周复盘。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 检查 30 任务测试集质量、字段规范与预期结果覆盖度 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 完成 `test_eval_pipeline.py` 并运行 `pytest -v`，同时执行全部 30 个测试任务验证端到端流水线 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 核查 Langfuse Trace 链路、异常节点记录与 Token/成本/延迟统计准确性 |
| **14:45–15:15** | 30 分钟 | 最终定稿 `EVALUATION_REPORT.md`、逐项勾选 `acceptance_checklist.md`、填写 `../week_review.md` 并完成 Git Commit |

---

## 核心知识精讲

### 1. 为什么评估代码本身也要写 `pytest` 测试？（Meta-Testing）

“用有 Bug 的尺子量衣服，越改越歪。”
在 Agent 工程中，最隐蔽的灾难之一就是**评测脚本自己算错了指标**：
- Recall@K 忘了去重算出了 `1.5`；
- 成本公式多除了一个 `1000`，让你误以为单次任务便宜了 1000 倍；
- 引用正则写错，把真实引用 `[paper_01]` 漏掉了，导致引用准确率莫名暴跌。

因此，在周验收日，我们要用 `pytest` 给整条评估流水线加上一层“防呆保险丝”，确保：
1. **数据契约不破坏**：测试集始终 ≥ 30 条、无重复 ID、类别分布完整。
2. **数学指标零偏差**：对已知手工验算样本，Recall@K、Precision@K、MRR、费用、P95 延迟与预期值精确吻合。
3. **边界输入不崩溃**：空检索、拒答任务、异常超时都能优雅处理。
4. **Trace 与报告端到端连通**：跑完后能生成非空 Trace 树和完整 Markdown 报告。

### 2. 面试表达复盘：3 分钟讲清楚你的“Agent 评估与可观测体系”

今天验收完成后，试着合上笔记，用 **STAR + 数据化** 结构口述下面这段面试回答（你可以套入自己的真实实测数字）：

> “为了避免 Research Agent 停留在 Demo 阶段，我专门搭建了一套包含 30 个分层测试任务的自动化评估与可观测流水线：
> 1. **测试集**：覆盖单篇事实、跨论文对比、混合工具搜索、深度报告和 5 道知识库外拒答题；
> 2. **拆层评估**：检索层用文档级 Recall@5、MRR、Precision@5 定位漏召回；生成层用 LLM-as-a-Judge 测 Relevance / Faithfulness / Correctness，并额外写了确定性引用核查拦截伪造引用；
> 3. **可观测与成本监控**：接入 Langfuse 追踪每次 LLM Generation 和工具 Span，并统计单任务 Token、预估成本和 P95 延迟；
> 4. **数据驱动迭代**：V1 基线跑出 XX% 通过率，通过错误分类发现最主要瓶颈是……，针对性优化后……”

### 3. 概念示例：用 `pytest` 验证浮点指标与边界异常

```python
import pytest


def demo_recall(retrieved: list[str], relevant: set[str], k: int) -> float:
    if k <= 0 or not relevant:
        raise ValueError("k 必须为正整数且 relevant 不能为空")
    top_k = list(dict.fromkeys(retrieved))[:k]
    return sum(1 for doc in top_k if doc in relevant) / len(relevant)


def test_demo_recall_handles_duplicates_and_bounds():
    # 同文档重复 Chunk 不应让 Recall 超过 1.0
    score = demo_recall(["d1", "d1", "d2"], {"d1", "d3"}, k=2)
    assert score == pytest.approx(0.5, rel=1e-6)

    with pytest.raises(ValueError):
        demo_recall(["d1"], {"d1"}, k=0)
```

---

## 动手练习说明

本目录包含两个验收文件：

1. **`acceptance_checklist.md`**（第 11 周逐项验收清单）
   - 严格对应 `readme.md` 中第 11 周的 6 条硬性验收标准，附带每项具体的自检命令与交付物核对点。
   - **重要原则**：如果某一项未达标，不要急着跳过进入第 12 周，请花时间补齐再勾选！
2. **`test_eval_pipeline.py`**（`pytest` 评估流水线端到端校验脚手架）
   - 通过 `sys.path` 或模块导入串起 Day 71–76 的核心模块，包含 6 组待你补全的自动化验收测试：
     1. `test_dataset_has_at_least_30_valid_tasks()`：验证你的 30 任务测试集文件存在、任务数 ≥ 30、ID 唯一、覆盖多类别。
     2. `test_rag_metrics_accuracy_and_dedup()`：验证 Recall@K、MRR、Precision@K 在含重复文档时的计算精度（使用 `pytest.approx`）。
     3. `test_answer_citation_verification_catches_fake_refs()`：验证引用核查器能放行合法引用、精准抓出伪造引用并忽略 Markdown 链接。
     4. `test_trace_collector_records_nested_spans_and_errors()`：验证 `TraceCollector` 正确建立父子嵌套、记录 `Generation` Token，并在工具报错时将节点标为 `ERROR`。
     5. `test_cost_and_latency_tracker_math()`：验证带缓存折扣的成本公式、耗时瓶颈识别及 P50/P95 分位数计算。
     6. `test_report_generator_outputs_complete_markdown()`：验证报告生成器能对 30 任务数据产出包含核心标题与指标表的非空 Markdown 报告。
   - 运行命令：`pytest -v test_eval_pipeline.py`

---

## 常见坑与排错指南

1. **坑 1：`pytest` 提示 `ModuleNotFoundError` 找不到前几天的模块**
   - **原因**：文件夹名带有连字符（如 `day50-rag-and-answer-eval`），Python 不能直接 `import day50-rag-and-answer-eval.retrieval_eval`。
   - **解决**：`test_eval_pipeline.py` 已内置 `importlib.util.spec_from_file_location` 辅助加载器 `_load_module()`，按文件路径动态导入，不依赖非法包名！
2. **坑 2：直接把真实 LLM API 调用写进了单元测试，每次 `pytest` 都花钱且很慢**
   - **解决**：单元测试默认使用 Mock / Stub（零成本、秒级执行）；将需要消耗真实 API 的 30 任务全量评测标记为 `@pytest.mark.slow` 或由独立脚本触发。
3. **坑 3：验收时只跑通了 Demo 假数据，没在自己的 Research Agent 与本地论文库上真实跑一遍**
   - **解决**：脚手架的 Mock 数据只用于验证评测代码本身没写错；真正能写进简历的数字，必须来自你真实论文库和真实 Agent 的运行记录。

---

## 自测问答（第 11 周总验收口试）

1. 完整回顾本周 6 个模块（测试集 → RAG 评估 → 回答质量与引用 → Langfuse Trace → 成本/延迟 → Evaluation Report），它们之间的数据是如何上下游串起来的？
2. 如果你的 Research Agent 在上线前要做 CI 回归测试，你会把哪些检查放进每次提交必跑的快速门禁（Fast Gate），哪些放进发布前跑的慢速全量评测（Slow Eval）？
3. 面对老板或面试官提出的“把 Agent 效果提上去，同时把成本和延迟降下来”，你会先拿本周的哪几张数据表作为决策依据？

---

## 延伸阅读

- [pytest 官方文档：Getting Started & Fixtures](https://docs.pytest.org/en/stable/getting-started.html)
- [Langfuse CI/CD 集成评估思路](https://langfuse.com/docs/datasets/overview)
- [返回本周总览与复盘模板](../week_review.md)
