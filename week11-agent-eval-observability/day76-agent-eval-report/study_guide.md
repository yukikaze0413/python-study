# Day 76｜2 月 6 日：Agent 评估报告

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
