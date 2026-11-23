"""Day 86 练习：Research Agent 工作流稳定性强化脚手架。

目标：
    围绕 Planner（任务拆分与兜底）、Executor（超时 + 指数退避重试 + 备选工具降级）
    和 Workflow Runner（多步状态流转 + 熔断守卫），构建可稳定运行的多步 Agent 调度核心。

运行方式：
    python workflow_refinement.py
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

    要求：
    1. 过滤掉 sub_question 为空（或仅空白字符）的条目。
    2. 按归一化后的 sub_question（去首尾空白 + 转小写）去重，保留首次出现顺序。
    3. 最多保留 max_steps 条，step_id 从 1 开始连续编号。
    4. 如果清洗后步骤数少于 2 条（或 raw_steps 为 None/空），则生成 3 步确定性兜底计划：
       - Step 1: 使用 "local_rag"（fallback="web_search"）检索 topic 的核心概念与本地论文综述
       - Step 2: 使用 "arxiv_search"（fallback="web_search"）检索 topic 的最新代表性论文与方法对比
       - Step 3: 使用 "web_search"（fallback="local_rag"）补充 topic 的评测基准、局限性与最新进展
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

        返回:
            (evidence_items, retry_count)

        异常:
            - 若 tool_name 不在 self.tools 中，抛出 KeyError（不可重试）。
            - 若抛出 ValueError 等非瞬时异常，立刻向上抛出（不重试）。
            - 若抛出 TransientToolError 或 asyncio.TimeoutError，最多重试 max_retries 次，
              每次重试前等待 base_backoff_seconds * (2 ** attempt) 秒；耗尽后抛出最后一次异常。
        """
        # TODO: 实现单工具调用 + asyncio.wait_for 超时 + 指数退避重试逻辑
        # 提示: 注意统计实际发生的重试次数 retry_count（首次即成功时为 0）
        raise NotImplementedError("请实现 ResilientToolExecutor._invoke_with_retry")

    async def execute_step(self, step: ResearchStep) -> StepExecutionResult:
        """执行单个研究步骤，主工具失败时尝试降级到 fallback_tool。

        要求：
        1. 记录整步耗时 latency_ms（使用 time.perf_counter()）。
        2. 优先调用 step.preferred_tool；成功则返回 status=StepStatus.SUCCESS。
        3. 若主工具失败且 step.fallback_tool 存在且不同于主工具，则尝试调用 fallback_tool：
           - 成功则返回 status=StepStatus.SUCCESS, used_fallback=True, tool_used=step.fallback_tool。
        4. 若最终仍失败，不要让异常崩溃主循环，而是返回 status=StepStatus.FAILED，
           并在 error_message 中给出简洁清晰的失败原因。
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

        要求：
        1. 依次执行 steps，统计 iterations 与 consecutive_failures。
        2. 当某一步成功时，将 consecutive_failures 归零，并将 evidence_items 追加到 all_evidence。
        3. 当某一步失败时，consecutive_failures += 1；若达到 max_consecutive_failures，
           立刻停止后续步骤，并设置 aborted_reason（例如 "达到最大连续失败次数熔断"）。
        4. 若已执行步数达到 max_iterations 且仍有未执行步骤，停止并设置 aborted_reason。
        5. 返回完整的 WorkflowRunSummary。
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
