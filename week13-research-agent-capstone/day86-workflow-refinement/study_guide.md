# Day 86｜2 月 16 日：完善 Agent 工作流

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
