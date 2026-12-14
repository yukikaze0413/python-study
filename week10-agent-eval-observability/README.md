# 第 10 周：Agent 评估与可观测性

- **学习周期**：2027.02.01—2027.02.05（Day 49 — Day 53，每周 5 天制）
- **所属阶段**：第四阶段 · Agent 框架与工程化（第 9–12 周）
- **本周核心目标**：从“Agent 能运行”提升到“Agent 的质量可以衡量”。建立一套覆盖 **数据集设计 → RAG 检索评估 → 回答质量与引用核查 → Langfuse 全链路 Trace → Token/成本/延迟监控 → 30 任务实验评估报告** 的完整工程闭环。

> **为什么这一周在面试中极具区分度？**
> 绝大多数实习生简历里的 Agent 项目只停留在“能跑通 Demo、附两张成功截图”。当你能够拿出 30 个结构化测试任务、Recall@K / MRR 检索指标、Faithfulness 与引用核查逻辑、Langfuse 链路追踪截图、单次任务成本/延迟拆解表以及客观分析失败案例的 Evaluation Report 时，你的项目就真正具备了生产级工程思维。

---

## 推荐学习资料

- **Langfuse 官方文档（Tracing / Observability / Scores）**：https://langfuse.com/docs
- **Ragas 官方文档（RAG 与 LLM 评估指标体系）**：https://docs.ragas.io/
- **pytest 官方文档（自动化测试框架）**：https://docs.pytest.org/
- **OpenAI Evals & Prompt/Eval Engineering 指南**：https://platform.openai.com/docs/guides/evals
- **Anthropic: Demystifying Evals for AI Agents**：https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents

---

## 本周 7 天学习地图

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日笔记 |
|---|---|---|---|---|---|
| Day 49 | 2 月 1 日 | Agent Evaluation 基础与测试集运行器 | [study_guide.md](./day49-agent-eval-basics/study_guide.md) | [eval_dataset_template.json](./day49-agent-eval-basics/eval_dataset_template.json) / [eval_runner.py](./day49-agent-eval-basics/eval_runner.py) | [notes.md](./day49-agent-eval-basics/notes.md) |
| Day 50 | 2 月 2 日 | RAG 检索指标与回答质量综合评估 | [study_guide.md](./day50-rag-and-answer-eval/study_guide.md) | [answer_eval.py](./day50-rag-and-answer-eval/answer_eval.py) / [retrieval_eval.py](./day50-rag-and-answer-eval/retrieval_eval.py) | [notes.md](./day50-rag-and-answer-eval/notes.md) |
| Day 51 | 2 月 3 日 | Langfuse Trace 链路追踪接入 | [study_guide.md](./day51-langfuse-tracing/study_guide.md) | [.env.example](./day51-langfuse-tracing/.env.example) / [tracing_lab.py](./day51-langfuse-tracing/tracing_lab.py) | [notes.md](./day51-langfuse-tracing/notes.md) |
| Day 52 | 2 月 4 日 | Token 用量、API 成本与延迟统计分析 | [study_guide.md](./day52-token-cost-latency/study_guide.md) | [cost_latency_tracker.py](./day52-token-cost-latency/cost_latency_tracker.py) | [notes.md](./day52-token-cost-latency/notes.md) |
| Day 53 | 2 月 5 日 | Agent 评估报告生成与全链路测试验收 | [study_guide.md](./day53-eval-report-review/study_guide.md) | [acceptance_checklist.md](./day53-eval-report-review/acceptance_checklist.md) / [evaluation_report_template.md](./day53-eval-report-review/evaluation_report_template.md) / [generate_report.py](./day53-eval-report-review/generate_report.py) / [test_eval_pipeline.py](./day53-eval-report-review/test_eval_pipeline.py) | [notes.md](./day53-eval-report-review/notes.md) |

---

## 本周验收标准（周日必须逐项核对）

- [ ] **至少 30 个 Agent 测试任务**：覆盖事实查询、跨论文对比、工具检索、边界/拒答与多步综合研究任务，具备清晰预期标准。
- [ ] **有 RAG 检索指标**：能对论文知识库计算 Recall@K、MRR、Precision@K，并记录与分析检索失败案例。
- [ ] **有回答质量评估**：具备 Answer Relevance、Faithfulness、Correctness 评价标准及引用准确性检查逻辑。
- [ ] **能查看模型与工具调用 Trace**：已接入 Langfuse（或完整 Trace 链路），可清晰追溯每次 LLM 调用、RAG 检索与工具执行。
- [ ] **能统计 Token、成本和延迟**：能计算单次与批量 Agent 任务的输入/输出 Token、预估美元/人民币成本，并定位最耗时步骤。
- [ ] **有一份可展示的评估报告**：基于 30 个任务的真实实验数据生成 `Evaluation Report`，包含成功率、失败分类、成本延迟与改进方向，而非只挑成功案例展示。

---

## 每日执行提醒

1. **先独立写代码，再借助 AI 审查**：所有练习脚手架仅提供结构、类型标注与 `# TODO` 提示，核心指标公式与评估逻辑请亲手实现。
2. **联动 Research Agent 主项目**：本周建议直接对接你在第 8–10 周搭建的论文知识库与 LangGraph Research Agent；若当天离线调试，可使用脚手架内置的 Mock 数据先跑通评估管道，再接入真实 Agent。
3. **周日完成复盘**：填写本目录下的 [`week_review.md`](./week_review.md)，并保证本周所有代码已提交到 GitHub。
