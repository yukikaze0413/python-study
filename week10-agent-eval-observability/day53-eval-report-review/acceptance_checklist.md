# 第 11 周验收检查清单（Day 77）

> 严格对齐学习主计划第 11 周验收标准。请逐项运行对应验证命令并勾选；若存在未达标项，先补齐再进入第 12 周。

---

## 一、六大核心验收标准逐项核对

### 1. 至少 30 个 Agent 测试任务
- [ ] `day49-agent-eval-basics/eval_dataset_30.json` 已创建，且任务总数 **≥ 30**。
- [ ] 所有 `task_id` 唯一，且覆盖单篇事实、跨论文对比、混合工具、深度综合与边界拒答等至少 4–5 类任务。
- [ ] 每条任务均定义了清晰的预期结果（`expected_doc_ids` / `expected_tools` / `reference_answer` / 关键词或拒答要求）。
- [ ] `python day49-agent-eval-basics/eval_runner.py` 可重复运行并输出汇总 JSON。

### 2. 有 RAG 检索指标
- [ ] `day50-rag-and-answer-eval/retrieval_eval.py` 正确实现文档级去重、Recall@K、MRR、Precision@K 与 Hit Rate@K。
- [ ] 已对本地论文知识库完成多组 K 值（如 K=1, 3, 5）评测，输出了检索评估表 `retrieval_eval_table.md`。
- [ ] 已记录检索失败案例 `retrieval_failures.json`，并至少完成 2 条失败根因分析。

### 3. 有回答质量评估
- [ ] `day50-rag-and-answer-eval/answer_eval.py` 完整实现 Answer Relevance、Faithfulness、Correctness 评分标准（Rubric）与结构化解析。
- [ ] 具备自动化引用准确性检查（拦截伪造引用与缺失引用）。
- [ ] 已对 30 个测试任务的回答执行质量评估，并整理了典型错误案例。

### 4. 能查看模型与工具调用 Trace
- [ ] `day51-langfuse-tracing/tracing_lab.py` 已实现 Trace / Span / Generation 嵌套追踪与异常标记（`level="ERROR"`）。
- [ ] 已成功接入 Langfuse（Cloud 或本地自托管）并在控制台查看到模型调用与工具调用完整链路（**已确认 `.env` 未提交至 Git**）。
- [ ] 能根据 Trace 快速定位某个失败或慢查询具体卡在哪一步。

### 5. 能统计 Token、成本和延迟
- [ ] `day52-token-cost-latency/cost_latency_tracker.py` 能准确统计每次模型调用的 Input/Output Token、估算美元/人民币 API 成本，并统计工具调用次数。
- [ ] 能输出不同任务类别的成本与延迟对比（含 Mean、P50、P95）并定位最耗时步骤（Bottleneck Step）。

### 6. 有一份可展示的评估报告
- [ ] `day53-eval-report-review/generate_report.py` 可从 30 任务结果自动生成结构化报告。
- [ ] 已产出最终版 `EVALUATION_REPORT.md`，包含实验配置、总体与分类成功率、RAG 指标、回答质量、失败类型统计、典型失败案例解剖、成本延迟与下阶段优化路线。

---

## 二、验收验证命令汇总

在 `d:\python study\week10-agent-eval-observability` 目录下执行：

```powershell
# 1. 运行 Day 77 pytest 自动化验收测试套件
pytest -v day53-eval-report-review/test_eval_pipeline.py

# 2. 检查本周所有 Python 文件语法无误
python -m compileall -q .

# 3. 检查 Git 状态（务必确认 .env 没有出现在待提交列表中！）
git status
```

---

## 三、最终交付物确认

- [ ] 本周所有代码与笔记已提交至 Git 仓库（`git log` 至少体现每日推进记录）。
- [ ] 已填写 [`../week_review.md`](../week_review.md) 中的进度表、指标快照与深度复盘问题。
- [ ] 能不看文档，在 3 分钟内向面试官讲清 Research Agent 的评估方案、实测指标、典型失败原因与优化思路。
