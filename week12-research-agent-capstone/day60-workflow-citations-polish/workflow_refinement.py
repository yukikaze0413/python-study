r"""Day 60（第 12 周）动手练习：Research Agent 工作流稳定性强化脚手架。

学习目标 / 业务背景：
    在真实线上环境中，多步 Research Agent 经常面临三类故障：
    1. Planner 幻觉或输出残缺（重复子问题、空问题、步骤过多或输出为空）；
    2. 外部工具瞬时抖动（向量库偶发超时、ArXiv HTTP 429 限流、MCP 服务挂起）；
    3. 连锁雪崩（工具持续不可用导致死循环或浪费大量延迟/Token）。
    本练习通过构建 Planner 计划清洗与确定性兜底、ResilientToolExecutor（单次超时 +
    指数退避重试 + 备选工具降级）以及 ResearchWorkflowRunner（最大步数 + 连续失败熔断），
    让多步 Agent 工作流具备工业级容错能力。

前置依赖与运行方式：
    1. 依赖：仅使用 Python 3.10+ 标准库，无需额外安装第三方包。
    2. 在 Windows PowerShell 中运行内置异步自测：
       python .\week12-research-agent-capstone\day60-workflow-citations-polish\workflow_refinement.py
       # 或进入本文件所在目录后运行：
       python .\workflow_refinement.py

任务清单（按顺序完成 4 处 TODO）：
    1. build_research_plan                      —— 清洗/去重/裁剪 Planner 计划，并在无效时生成 3 步确定性兜底计划
    2. ResilientToolExecutor._invoke_with_retry —— 单工具超时控制 + 仅对瞬时错误做指数退避重试
    3. ResilientToolExecutor.execute_step       —— 主工具执行 -> 失败降级备选工具 -> 统一封装结果不崩主循环
    4. ResearchWorkflowRunner.run               —— 多步顺序调度、证据汇总、最大步数与连续失败熔断守卫

核心工具与函数参数速查（API Reference）：
    1. asyncio.wait_for(aw: Awaitable[T], timeout: float | None) -> T
       - 参数说明:
         * aw: 待执行的协程或 Future（例如 `tool_fn(query)`）。
         * timeout: 超时秒数（`float`，如 `self.timeout_seconds`）；为 `None` 时无限等待。
       - 返回值: 协程正常完成时的返回值 `T`。
       - 异常: 超时后自动取消底层任务并抛出 `asyncio.TimeoutError`（Python 3.11+ 中为内置 `TimeoutError` 的别名）。

    2. asyncio.sleep(delay: float, result: Any = None) -> Any
       - 参数说明:
         * delay: 非阻塞休眠秒数（`>= 0`），用于指数退避等待 `base_backoff_seconds * (2 ** attempt)`。
       - 返回值: `result`（默认 `None`）。
       - 注意事项: 在 `async def` 协程中**严禁使用 `time.sleep()`**，否则会阻塞整个事件循环！

    3. asyncio.run(main: Coroutine[Any, Any, T], *, debug: bool | None = None) -> T
       - 作用: 创建新的事件循环并运行顶层异步入口，结束后自动关闭循环。

    4. time.perf_counter() -> float
       - 作用: 返回高精度单调时钟秒数（不受系统时间校准影响），专门用于测量代码段耗时。
       - 常用写法: `latency_ms = (time.perf_counter() - start) * 1000.0`。

    5. dataclasses.dataclass & dataclasses.field(*, default=MISSING, default_factory=MISSING)
       - 作用: 定义结构化数据类；列表等可变字段必须使用 `field(default_factory=list)`，避免多个实例共享同一列表。

    6. enum.Enum（`class StepStatus(str, Enum)`）
       - 作用: 同时继承 `str` 与 `Enum`，使枚举值（如 `StepStatus.SUCCESS`）既具类型安全，又可直接当字符串序列化或比较。

    7. typing.Callable[[str], Awaitable[list[str]]]
       - 作用: 本文件定义 `AsyncToolFn` 类型别名，表示接收查询字符串并返回可等待证据列表的异步工具函数。

    8. 异常分类处理原则（重试策略核心）:
       - `KeyError`: 工具名未注册，属于配置/调用 bug，**不可重试**，直接抛出。
       - `ValueError`: 入参非法，重试结果必然相同，**不可重试**，直接抛出。
       - `TransientToolError` / `asyncio.TimeoutError`: 瞬时网络抖动、限流或超时，**允许指数退避重试**。
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from enum import Enum
import time
from typing import Awaitable, Callable


class TransientToolError(RuntimeError):
    """可重试的工具瞬时错误（如网络抖动、HTTP 429 限流、上游 503）。"""


class StepStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class ResearchStep:
    """Planner 生成的单个研究子任务。"""

    step_id: int
    sub_question: str
    preferred_tool: str
    fallback_tool: str | None = None
    rationale: str = ""


@dataclass
class StepExecutionResult:
    """单个子任务的执行结果记录。"""

    step_id: int
    sub_question: str
    status: StepStatus
    tool_used: str
    evidence_items: list[str] = field(default_factory=list)
    retries: int = 0
    used_fallback: bool = False
    latency_ms: float = 0.0
    error_message: str | None = None


@dataclass
class WorkflowRunSummary:
    """整个多步研究工作流的执行汇总。"""

    topic: str
    steps_planned: int
    steps_succeeded: int
    steps_failed: int
    aborted_reason: str | None
    results: list[StepExecutionResult]
    all_evidence: list[str]
    total_latency_ms: float


# 异步工具签名：输入子问题字符串，返回若干证据文本片段
AsyncToolFn = Callable[[str], Awaitable[list[str]]]


def build_research_plan(
    topic: str,
    raw_steps: list[dict[str, str]] | None,
    *,
    max_steps: int = 5,
) -> list[ResearchStep]:
    """清洗并校验 Planner 输出；若输出无效则回退到确定性兜底计划。

    Args:
        topic (str): 用户提交的研究主题，例如 `"基于预训练语言模型的 EEG Semantic Decoding 研究进展"`。
        raw_steps (list[dict[str, str]] | None): Planner（如 LLM）输出的原始步骤字典列表；
            每个字典可能包含键 `"sub_question"`、`"preferred_tool"`、`"fallback_tool"`、`"rationale"`；
            也可能为 `None`、空列表或包含缺失键/重复项的脏数据。
        max_steps (int, optional): 允许保留的最大研究步数，默认 `5`。

    Returns:
        list[ResearchStep]: 清洗、去重、裁剪并重新连续编号（`step_id` 从 1 开始）后的标准研究步骤列表；
            若清洗后有效步骤数 `< 2`，返回包含 3 步的确定性兜底计划。

    Raises:
        ValueError: 若 `max_steps <= 0` 时可选择抛出（自测均传正数）。

    实现步骤与边界条件:
        1. 若 `raw_steps` 非空，遍历每个条目：
           - 读取并清洗 `sub_q = str(item.get("sub_question", "")).strip()`，为空则跳过。
           - 计算归一化键 `norm = sub_q.lower()`，若已在 `seen: set[str]` 中则跳过（保留首次出现顺序）。
           - 读取 `preferred_tool`（缺省或为空白时默认 `"local_rag"`）、`fallback_tool`（空字符串转为 `None`）
             与 `rationale`（默认 `""`）。
           - 收集达到 `max_steps` 条后停止。
        2. 若清洗后步骤数 `< 2`（含 `raw_steps is None` 或 `[]` 的场景），构造 3 步确定性兜底计划：
           - Step 1: `preferred_tool="local_rag"`, `fallback_tool="web_search"`，围绕 `topic` 检索核心概念与本地论文综述。
           - Step 2: `preferred_tool="arxiv_search"`, `fallback_tool="web_search"`，围绕 `topic` 检索最新代表性论文与方法对比。
           - Step 3: `preferred_tool="web_search"`, `fallback_tool="local_rag"`，围绕 `topic` 补充评测基准、局限性与最新进展。
        3. 确保最终返回列表的 `step_id` 严格为 `1, 2, ..., N` 连续整数（必要时按 `max_steps` 裁剪）。
    """
    # TODO: 实现计划清洗、去重、裁剪以及兜底计划生成逻辑
    # 提示: raw_steps 的每个元素可能包含 "sub_question", "preferred_tool", "fallback_tool", "rationale"
    raise NotImplementedError("请实现 build_research_plan")


class ResilientToolExecutor:
    """具备单次超时、指数退避重试与备选工具降级能力的执行器。"""

    def __init__(
        self,
        tools: dict[str, AsyncToolFn],
        *,
        timeout_seconds: float = 1.0,
        max_retries: int = 2,
        base_backoff_seconds: float = 0.05,
    ) -> None:
        self.tools = tools
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.base_backoff_seconds = base_backoff_seconds

    async def _invoke_with_retry(
        self, tool_name: str, query: str
    ) -> tuple[list[str], int]:
        """调用指定工具并在可重试异常下进行指数退避重试。

        Args:
            tool_name (str): 要调用的工具名称（必须在 `self.tools` 字典中已注册）。
            query (str): 传给异步工具函数的子问题查询文本。

        Returns:
            tuple[list[str], int]: 二元组 `(evidence_items, retry_count)`：
                - `evidence_items`: 工具返回的证据文本片段列表；
                - `retry_count`: 实际发生的重试次数（首次即成功返回 `0`，重试 2 次后第 3 次成功返回 `2`）。

        Raises:
            KeyError: 当 `tool_name` 不在 `self.tools` 中时立刻抛出（不可重试）。
            ValueError: 或其他非瞬时异常时立刻向上抛出（不重试）。
            TransientToolError: 耗尽全部 `self.max_retries` 次重试后仍失败，抛出最后一次异常。
            asyncio.TimeoutError: 每次调用均超过 `self.timeout_seconds` 且耗尽重试后抛出。

        实现步骤与边界条件:
            1. 先通过 `tool_fn = self.tools[tool_name]` 获取工具函数（若不存在自然抛出 `KeyError`）。
            2. 循环 `for attempt in range(self.max_retries + 1):`（总尝试次数 = `1 + self.max_retries`）：
               - 使用 `await asyncio.wait_for(tool_fn(query), timeout=self.timeout_seconds)` 执行调用。
               - 若成功，直接 `return evidence, attempt`（`attempt` 恰好等于已发生的重试次数）。
               - 仅捕获 `(TransientToolError, asyncio.TimeoutError)`：
                 * 若 `attempt < self.max_retries`：计算退避时长 `self.base_backoff_seconds * (2 ** attempt)`，
                   执行 `await asyncio.sleep(backoff)` 后进入下一轮重试。
                 * 若 `attempt == self.max_retries`：已耗尽配额，直接 `raise` 向上抛出最后一次异常。
            3. 边界条件：`max_retries == 0` 时只调用 1 次且不休眠；非瞬时异常不要被 `except` 吞掉。
        """
        # TODO: 实现单工具调用 + asyncio.wait_for 超时 + 指数退避重试逻辑
        # 提示: 注意统计实际发生的重试次数 retry_count（首次即成功时为 0）
        raise NotImplementedError("请实现 ResilientToolExecutor._invoke_with_retry")

    async def execute_step(self, step: ResearchStep) -> StepExecutionResult:
        """执行单个研究步骤，主工具失败时尝试降级到 fallback_tool。

        Args:
            step (ResearchStep): 待执行的单个研究子任务（含 `step_id`、`sub_question`、
                `preferred_tool`、`fallback_tool` 等字段）。

        Returns:
            StepExecutionResult: 完整的单步执行记录，包含状态（`SUCCESS`/`FAILED`）、
                实际使用的工具名、检索到的证据列表、重试次数、是否触发降级、耗时毫秒及错误信息。

        Raises:
            无（所有工具调用错误必须被安全捕获并收敛为 `status=StepStatus.FAILED` 的结果对象，
            防止单个工具异常导致整个研究工作流崩溃）。

        实现步骤与边界条件:
            1. 在函数开头记录 `start = time.perf_counter()`，确保无论成功、降级还是失败分支都能
               准确计算 `latency_ms = (time.perf_counter() - start) * 1000.0`。
            2. 优先调用 `await self._invoke_with_retry(step.preferred_tool, step.sub_question)`：
               - 成功则返回 `StepExecutionResult(..., status=StepStatus.SUCCESS, tool_used=step.preferred_tool,
                 evidence_items=evidence, retries=retries, used_fallback=False, latency_ms=...)`。
            3. 若主工具抛出异常（记录为 `primary_exc`）：
               - 检查 `step.fallback_tool` 是否非空且 `step.fallback_tool != step.preferred_tool`：
                 * 若满足降级条件，则调用 `await self._invoke_with_retry(step.fallback_tool, step.sub_question)`：
                   - 降级成功返回 `status=StepStatus.SUCCESS`, `tool_used=step.fallback_tool`,
                     `used_fallback=True`, `retries=fb_retries`（或累计总重试次数均可，主流程自测检查 `used_fallback` 与 `tool_used`）。
                   - 降级也失败则封装 `status=StepStatus.FAILED`，并在 `error_message` 中同时说明主备失败原因。
                 * 若无可用 `fallback_tool`，直接返回 `status=StepStatus.FAILED` 与简洁清晰的 `error_message`。
        """
        # TODO: 实现主工具执行 -> 备选工具降级 -> 失败结果封装逻辑
        raise NotImplementedError("请实现 ResilientToolExecutor.execute_step")


class ResearchWorkflowRunner:
    """多步 Research Agent 调度器（带最大步数与连续失败熔断守卫）。"""

    def __init__(
        self,
        executor: ResilientToolExecutor,
        *,
        max_iterations: int = 6,
        max_consecutive_failures: int = 2,
    ) -> None:
        self.executor = executor
        self.max_iterations = max_iterations
        self.max_consecutive_failures = max_consecutive_failures

    async def run(
        self, topic: str, steps: list[ResearchStep]
    ) -> WorkflowRunSummary:
        """顺序执行计划步骤，汇总证据并在触发守卫条件时安全熔断。

        Args:
            topic (str): 本次研究任务的主题。
            steps (list[ResearchStep]): 待顺序执行的研究步骤列表。

        Returns:
            WorkflowRunSummary: 包含总计划步数（`steps_planned=len(steps)`）、成功数、失败数、
                熔断原因（正常完成时为 `None`）、已执行步骤结果列表、汇总证据列表与总耗时毫秒。

        Raises:
            无（单步故障由 `self.executor.execute_step` 封装为 `StepStatus.FAILED` 并由本方法计数熔断）。

        实现步骤与边界条件:
            1. 初始化计时 `start = time.perf_counter()`，以及计数器
               `results`, `all_evidence`, `steps_succeeded=0`, `steps_failed=0`,
               `consecutive_failures=0`, `aborted_reason=None`。
            2. 按顺序遍历 `for idx, step in enumerate(steps):`：
               - 先检查最大步数守卫：若 `idx >= self.max_iterations`，说明仍有未执行步骤但已触达上限，
                 设置 `aborted_reason`（如 `"达到最大迭代步数上限"`）并 `break`。
               - 调用 `res = await self.executor.execute_step(step)` 并追加到 `results`。
               - 若 `res.status == StepStatus.SUCCESS`：
                 `steps_succeeded += 1`，**重置 `consecutive_failures = 0`**，并将 `res.evidence_items`
                 通过 `all_evidence.extend(...)` 追加到总证据列表。
               - 若 `res.status == StepStatus.FAILED`：
                 `steps_failed += 1`，`consecutive_failures += 1`；若 `consecutive_failures >= self.max_consecutive_failures`，
                 立刻设置 `aborted_reason`（例如 `"达到最大连续失败次数熔断"`）并 `break`，不再执行后续步骤。
            3. 边界条件：`steps` 为空列表时正常返回 `aborted_reason=None` 且所有计数为 `0`；
               若恰好执行完所有步骤且 `len(steps) == self.max_iterations`，不应误判为最大步数熔断。
            4. 计算 `total_latency_ms = (time.perf_counter() - start) * 1000.0` 并返回 `WorkflowRunSummary`。
        """
        # TODO: 实现多步调度循环与熔断守卫
        raise NotImplementedError("请实现 ResearchWorkflowRunner.run")


async def _run_self_tests() -> None:
    """内置自测：验证正常多步、瞬时重试成功、工具降级与连续失败熔断。"""
    topic = "基于预训练语言模型的 EEG Semantic Decoding 研究进展"

    # 测试 1：兜底计划与去重裁剪
    fallback_plan = build_research_plan(topic, raw_steps=None)
    assert len(fallback_plan) == 3, f"兜底计划应为 3 步，实际 {len(fallback_plan)}"
    assert fallback_plan[0].preferred_tool == "local_rag"

    dedup_plan = build_research_plan(
        topic,
        raw_steps=[
            {"sub_question": "EEG-to-Text 核心模型架构", "preferred_tool": "local_rag"},
            {"sub_question": "  eeg-to-text 核心模型架构 ", "preferred_tool": "web_search"},
            {"sub_question": "ZuCo 数据集与评测指标", "preferred_tool": "arxiv_search", "fallback_tool": "web_search"},
        ],
    )
    assert len(dedup_plan) == 2, f"去重后应为 2 步，实际 {len(dedup_plan)}"

    # 模拟工具行为
    flaky_attempts = {"count": 0}

    async def flaky_rag(query: str) -> list[str]:
        flaky_attempts["count"] += 1
        if flaky_attempts["count"] < 3:
            raise TransientToolError("向量库临时超时")
        return [f"[local_rag] 命中论文证据: {query}"]

    async def broken_arxiv(query: str) -> list[str]:
        raise TransientToolError("ArXiv HTTP 429 Too Many Requests")

    async def healthy_web(query: str) -> list[str]:
        return [f"[web_search] 降级网页证据: {query}"]

    async def slow_tool(query: str) -> list[str]:
        await asyncio.sleep(2.0)
        return ["不会返回"]

    executor = ResilientToolExecutor(
        tools={
            "local_rag": flaky_rag,
            "arxiv_search": broken_arxiv,
            "web_search": healthy_web,
            "slow_mcp": slow_tool,
        },
        timeout_seconds=0.1,
        max_retries=2,
        base_backoff_seconds=0.01,
    )

    runner = ResearchWorkflowRunner(
        executor, max_iterations=5, max_consecutive_failures=2
    )

    # 测试 2：重试成功 + 自动降级
    steps = [
        ResearchStep(1, "EEG-to-Text 预训练语言模型方法", "local_rag", "web_search"),
        ResearchStep(2, "2024-2026 最新 EEG Semantic Decoding 论文", "arxiv_search", "web_search"),
    ]
    summary = await runner.run(topic, steps)
    assert summary.steps_succeeded == 2
    assert summary.steps_failed == 0
    assert summary.results[0].retries == 2
    assert summary.results[1].used_fallback is True
    assert summary.results[1].tool_used == "web_search"
    print("[PASS] 瞬时重试 + 备选工具降级测试通过")

    # 测试 3：超时 + 连续失败熔断
    failing_steps = [
        ResearchStep(1, "任务A", "slow_mcp"),
        ResearchStep(2, "任务B", "arxiv_search"),
        ResearchStep(3, "任务C（应被熔断跳过）", "web_search"),
    ]
    abort_summary = await runner.run(topic, failing_steps)
    assert abort_summary.steps_failed == 2
    assert len(abort_summary.results) == 2
    assert abort_summary.aborted_reason is not None
    print("[PASS] 超时 + 连续失败熔断测试通过:", abort_summary.aborted_reason)


if __name__ == "__main__":
    asyncio.run(_run_self_tests())
