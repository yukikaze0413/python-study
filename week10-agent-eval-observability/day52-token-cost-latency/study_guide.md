# Day 52｜2 月 4 日：Token 用量、API 成本与延迟统计分析

- **阶段**：第四阶段 · Agent 框架与工程化（第 11 周 · Day 5）
- **当天应掌握**：
  - 理解 LLM API 计费核心机制（Prompt / Input Tokens、Completion / Output Tokens、Cached Input Tokens）与成本计算公式。
  - 理解延迟拆解指标：**端到端延迟（End-to-End Latency）**、**TTFT（首字延迟）**、**步骤耗时占比**，以及 **平均值 vs P50 / P95 延迟**。
  - 能编写可复用的统计与剖析器，精确计算单次及批量 Agent 任务的成本、工具调用次数并定位最耗时步骤。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Token Usage、API Cost 计算方法、Latency 分位数（P50/P95）与成本延迟优化策略 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 完成 `cost_latency_tracker.py`，实现模型 Token 统计、工具调用计数、单步耗时剖析与费用估算 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 对不同复杂度任务（单篇查询 / 跨论文对比 / 深度报告）进行成本与延迟对比分析 |
| **14:45–15:15** | 30 分钟 | 整理统计结果表与优化建议，记录 `notes.md` 并完成 Git Commit |

---

## 核心知识精讲

### 1. Token Usage 与 API 成本是怎么算出来的？

绝大多数主流 LLM API（OpenAI、Anthropic、DeepSeek、Qwen 等）都按 **每 1,000,000（1M）Tokens** 分别对输入和输出阶梯计费，且**输出 Token 通常比输入贵 3–5 倍**！

单次 LLM 调用的精确费用公式为：
$$\text{Cost}_{\text{USD}} = \frac{\text{uncached\_input\_tokens}}{10^6} \times P_{\text{in}} + \frac{\text{cached\_input\_tokens}}{10^6} \times P_{\text{cache}} + \frac{\text{output\_tokens}}{10^6} \times P_{\text{out}}$$

**为什么多轮 Agent 的 Token 消耗容易呈“二次方爆炸”？**
假设第 1 轮消息累计 2,000 tokens，调用 RAG 返回了 4,000 tokens 原文塞进历史消息；如果 Agent 又执行了 4 轮 ReAct 循环，每一轮都要把前面所有历史和冗长的检索原文**重复再发一遍**给 LLM：
- 第 1 轮输入：2,000
- 第 2 轮输入：6,000
- 第 3 轮输入：10,000
- 第 4 轮输入：14,000
- 总输入 Token 高达 **32,000 tokens**，而单轮输出也许只有 500 tokens！这就是为什么监控**每步 Token 分布**和**工具调用次数**极其关键。

### 2. 延迟（Latency）为什么不能只看“平均值”？

假设 10 个任务里，9 个花了 3 秒，1 个因为外部搜索重试或 Agent 陷入多轮循环花了 43 秒：
- 平均延迟（Mean）：$(9 \times 3 + 43) / 10 = 7.0\text{s}$，看起来“还行”；
- **P50（中位数）**：$3.0\text{s}$ —— 代表大多数用户的典型体验；
- **P95 / P99（长尾延迟）**：$43.0\text{s}$ —— 暴露了极端卡顿和超时风险！

在工程优化中，还要拆分两类延迟：
- **TTFT（Time To First Token）**：用户点击发送到看到第一个字的时间（流式输出 UX 的生命线）。
- **步骤耗时占比（Step Breakdown）**：把端到端耗时拆成 `Planner LLM`、`RAG Embedding + Vector DB`、`Web Search Tool`、`Synthesizer LLM` 各自占比，**永远优先优化占比最大的瓶颈（Amdahl 定律）**。

### 3. 面试高频：如何系统性降低 Agent 成本与延迟？

在简历和面试中聊到“成本与延迟优化”，可以给出清晰的四板斧：
1. **模型路由（Model Routing）**：简单节点（意图分类、Planner、查询改写、引用格式化）用便宜快速的小模型（如 `gpt-4o-mini` / `deepseek-chat`），仅在复杂综合推理节点用强模型。
2. **上下文裁剪与摘要（Context Compression）**：限制 RAG Top-K 与单 Chunk 长度，超过 3 轮的旧工具原始输出压缩成关键摘要再保留在 State 中。
3. **并行工具调用（Parallel Tool Execution）**：`rag_search` 和 `web_search` 彼此无依赖时用 `asyncio.gather()` 并行跑，总延迟从 `T1 + T2` 降为 `max(T1, T2)`。
4. **语义/结果缓存与 Prompt Caching**：相同或高频查询走 Redis 缓存；固定不变的长 System Prompt 放在消息最前面以触发厂商的 Prefix Caching 折扣。

### 4. 概念示例：上下文管理器耗时统计与分位数计算

```python
import time
from contextlib import contextmanager


@contextmanager
def simple_timer(step_name: str, bucket: dict[str, float]):
    t0 = time.perf_counter()
    try:
        yield
    finally:
        bucket[step_name] = bucket.get(step_name, 0.0) + (time.perf_counter() - t0)


timings: dict[str, float] = {}
with simple_timer("rag_search", timings):
    time.sleep(0.04)
with simple_timer("synthesizer_llm", timings):
    time.sleep(0.08)

print({k: round(v, 3) for k, v in timings.items()})
```

---

## 动手练习说明

打开本目录下的 **`cost_latency_tracker.py`**，实现一套面向 Research Agent 的成本与性能分析工具：

1. **单次 LLM 调用成本计算 `estimate_llm_cost_usd(...)`**：
   - 基于 `MODEL_PRICING_PER_1M` 价格表计算单次调用费用，支持 `cached_input_tokens` 折扣价。
   - **边界处理**：当 `cached_input_tokens > input_tokens` 或 Token 为负数时应抛出 `ValueError`；当遇到未知模型名时抛出 `KeyError` 或支持显式 fallback 配置并打印告警。
2. **单任务追踪器 `TaskMetricsTracker`**：
   - `record_llm_call(step_name, model, input_tokens, output_tokens, latency_sec, cached_input_tokens=0)`：累计单次 LLM 调用记录与费用。
   - `record_tool_call(tool_name, latency_sec, success=True)`：记录工具调用次数、成功率与耗时。
   - `profile_step(step_name)`（上下文管理器）：自动计时并将耗时累计到步骤剖析字典中。
   - `build_summary()`：生成 `TaskMetricsSummary`，自动算出：
     - `total_input_tokens`、`total_output_tokens`、`total_tokens`
     - `total_cost_usd`、`total_cost_cny`（按可配置汇率换算，例如 `7.25`）
     - `llm_call_count`、`tool_call_count`、`tool_call_breakdown`（每个工具调了几次）
     - `total_latency_sec`、`step_latency_breakdown` 及占比最高的瓶颈步骤 `bottleneck_step`！
3. **跨任务聚合与分位数分析 `compute_percentile(values, p)` & `analyze_benchmark_costs(task_summaries)`**：
   - 手写线性插值或最近秩分位数计算（支持 `P50`、`P95`），不强依赖 `numpy`。
   - 按 `category`（单篇查询 / 跨论文对比 / 深度研究报告）分组对比平均 Token、平均成本、平均延迟、P95 延迟与平均工具调用次数，输出易读的 Markdown 统计表。

---

## 常见坑与排错指南

1. **坑 1：把流式输出（Streaming）打开后发现 `response.usage` 是 `None`**
   - **原因**：OpenAI 兼容接口在 `stream=True` 时，默认不在最后一个 chunk 返回 Token 用量！
   - **解决**：调用时显式传入 `stream_options={"include_usage": True}`，并在最后一个 chunk 提取 `usage`；若个别兼容厂商仍不返回，再退而求其次用 `tiktoken` 估算。
2. **坑 2：只算了最终生成那一次 LLM 的 Token，漏算了 Planner、Query Rewrite、Rerank 和 Judge**
   - **现象**：算出来单任务成本只要 $0.0005，月底一看 API 账单翻了 6 倍。
   - **解决**：统一通过 Wrapper/Callback 拦截**每一次**模型调用，并在费用表里把“Agent 自身成本”与“LLM-as-a-Judge 评测成本”分开统计。
3. **坑 3：用 `time.time()` 测延迟，受系统校时影响甚至出现负数**
   - **解决**：测量代码耗时永远使用单调递增的高精度时钟 `time.perf_counter()`，绝不用墙上时钟 `time.time()`。
4. **坑 4：直接对浮点美元费用做高精度等值比较 `assert cost == 0.0003`**
   - **解决**：浮点数存在二进制表示误差，测试断言使用 `pytest.approx(0.0003, rel=1e-6)` 或 `math.isclose(...)`。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么同样是 10,000 个 Token，输出 Token 通常比输入 Token 贵得多？（从 Transformer 推理的 Prefill 与 Decode 阶段计算特点简述即可）
2. 为什么多轮 ReAct Agent 的输入 Token 经常快速增长？你会用哪两种工程手段压低多轮任务的 Token 成本？
3. 在汇报 Agent 延迟时，为什么要同时给出 `Mean`、`P50` 和 `P95`？如果 `P50 = 4s` 而 `P95 = 38s`，说明系统可能存在什么问题？
4. 如果你的 Research Agent 一份报告耗时 22 秒，拆解发现 `web_search` 占 5s、`rag_search` 占 4s、`synthesizer_llm` 占 11s、`planner_llm` 占 2s，你先优化哪一步，能最快把总耗时降到 15 秒以内？

---

## 延伸阅读

- [Langfuse Model Usage & Cost Tracking 文档](https://langfuse.com/docs/model-usage-and-cost)
- [OpenAI API Pricing 官方价格参考](https://openai.com/api/pricing/)
- [Python `time.perf_counter` 官方文档](https://docs.python.org/3/library/time.html#time.perf_counter)
