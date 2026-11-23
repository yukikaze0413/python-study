# Day 77｜2 月 7 日：第十一周验收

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
   - **原因**：文件夹名带有连字符（如 `day72-rag-eval-metrics`），Python 不能直接 `import day72-rag-eval-metrics.retrieval_eval`。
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
