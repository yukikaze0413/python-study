"""Day 89 练习：Research Agent 自动化测试套件脚手架（API + 工作流 + 失败模式）。

依赖安装（如尚未安装）：
    pip install pytest fastapi httpx

运行方式：
    pytest -v test_capstone_suite.py
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Callable
import uuid

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
import pytest


# =============================================================================
# 以下为供测试练习使用的精简版 Research Agent 服务契约（System Under Test）
# 实际项目中，这里应替换为你自己项目的 `from app.main import app` 与真实依赖。
# =============================================================================


class CreateResearchRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=64)
    topic: str = Field(..., min_length=5, max_length=300)


class ResearchTaskResponse(BaseModel):
    task_id: str
    topic: str
    status: str
    steps_completed: list[int]
    used_fallback: bool = False
    report_markdown: str | None = None
    is_trustworthy: bool | None = None
    hallucinated_ids: list[str] = Field(default_factory=list)
    error_message: str | None = None


@dataclass
class FakeTaskState:
    task_id: str
    user_id: str
    topic: str
    status: str = "pending"
    planned_steps: list[int] = field(default_factory=lambda: [1, 2, 3])
    steps_completed: list[int] = field(default_factory=list)
    evidence_ids: list[str] = field(default_factory=list)
    used_fallback: bool = False
    report_markdown: str | None = None
    is_trustworthy: bool | None = None
    hallucinated_ids: list[str] = field(default_factory=list)
    error_message: str | None = None


class MiniResearchService:
    """精简版可注入依赖的研究服务，模拟多步执行、降级、引用校验与断点恢复。"""

    def __init__(
        self,
        *,
        primary_tool: Callable[[str, int], str] | None = None,
        fallback_tool: Callable[[str, int], str] | None = None,
        synthesizer: Callable[[str, list[str]], str] | None = None,
    ) -> None:
        self.tasks: dict[str, FakeTaskState] = {}
        self.primary_tool = primary_tool or (lambda topic, step: f"S{step}")
        self.fallback_tool = fallback_tool
        self.synthesizer = synthesizer or (
            lambda topic, sids: f"# {topic}\n\n关键研究结论已基于证据验证 "
            + "".join(f"[{sid}]" for sid in sids)
            + "。"
        )

    def _verify_citations(self, report: str, valid_ids: list[str]) -> tuple[bool, list[str]]:
        cited = list(dict.fromkeys(re.findall(r"\[(S\d+)\]", report)))
        hallucinated = [cid for cid in cited if cid not in set(valid_ids)]
        return (len(cited) > 0 and len(hallucinated) == 0), hallucinated

    def _run_remaining_steps(self, task: FakeTaskState) -> None:
        task.status = "running"
        for step in task.planned_steps:
            if step in task.steps_completed:
                continue
            try:
                sid = self.primary_tool(task.topic, step)
            except Exception as primary_exc:  # noqa: BLE001
                if self.fallback_tool is not None:
                    try:
                        sid = self.fallback_tool(task.topic, step)
                        task.used_fallback = True
                    except Exception as fb_exc:  # noqa: BLE001
                        task.status = "failed"
                        task.error_message = f"step {step} failed after fallback: {fb_exc}"
                        return
                else:
                    task.status = "failed"
                    task.error_message = f"step {step} failed: {primary_exc}"
                    return
            task.steps_completed.append(step)
            task.evidence_ids.append(sid)

        report = self.synthesizer(task.topic, task.evidence_ids)
        is_ok, hallucinated = self._verify_citations(report, task.evidence_ids)
        task.report_markdown = report
        task.is_trustworthy = is_ok
        task.hallucinated_ids = hallucinated
        task.status = "completed"

    def create_and_run(self, user_id: str, topic: str) -> FakeTaskState:
        task = FakeTaskState(task_id=str(uuid.uuid4()), user_id=user_id, topic=topic)
        self.tasks[task.task_id] = task
        self._run_remaining_steps(task)
        return task

    def get(self, task_id: str) -> FakeTaskState | None:
        return self.tasks.get(task_id)

    def resume(self, task_id: str) -> FakeTaskState:
        task = self.tasks.get(task_id)
        if task is None:
            raise KeyError(task_id)
        if task.status not in {"interrupted", "failed"}:
            raise ValueError(f"任务当前状态为 {task.status}，不允许恢复")
        self._run_remaining_steps(task)
        return task


app = FastAPI(title="Research Agent Test App")
_default_service = MiniResearchService()


def get_research_service() -> MiniResearchService:
    return _default_service


def _to_response(task: FakeTaskState) -> ResearchTaskResponse:
    return ResearchTaskResponse(
        task_id=task.task_id,
        topic=task.topic,
        status=task.status,
        steps_completed=list(task.steps_completed),
        used_fallback=task.used_fallback,
        report_markdown=task.report_markdown,
        is_trustworthy=task.is_trustworthy,
        hallucinated_ids=list(task.hallucinated_ids),
        error_message=task.error_message,
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/api/v1/research",
    response_model=ResearchTaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_research(
    payload: CreateResearchRequest,
    svc: MiniResearchService = Depends(get_research_service),
) -> ResearchTaskResponse:
    task = svc.create_and_run(payload.user_id, payload.topic)
    return _to_response(task)


@app.get("/api/v1/research/{task_id}", response_model=ResearchTaskResponse)
def get_research(
    task_id: str,
    svc: MiniResearchService = Depends(get_research_service),
) -> ResearchTaskResponse:
    task = svc.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return _to_response(task)


@app.post("/api/v1/research/{task_id}/resume", response_model=ResearchTaskResponse)
def resume_research(
    task_id: str,
    svc: MiniResearchService = Depends(get_research_service),
) -> ResearchTaskResponse:
    try:
        task = svc.resume(task_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Task not found") from exc
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return _to_response(task)


# =============================================================================
# 练习区域：请补全以下 Fixtures 与 3 大类自动化测试用例
# =============================================================================


@pytest.fixture
def service() -> MiniResearchService:
    """每个测试用例获得一个完全隔离的新 Service 实例。"""
    return MiniResearchService()


@pytest.fixture
def client(service: MiniResearchService):
    """通过 FastAPI dependency_overrides 注入隔离的测试服务，并在结束后自动清理。"""
    # TODO: 将 app.dependency_overrides[get_research_service] 设置为返回 service，
    # yield TestClient(app)，并在 finally 块中调用 app.dependency_overrides.clear()
    raise NotImplementedError("请实现 client fixture")


# --- Group 1: API 契约测试 ---


def test_health_endpoint(client: TestClient) -> None:
    """验证 /health 健康检查接口返回 200 和 {'status': 'ok'}。"""
    # TODO: 发送 GET /health 并断言响应码与 JSON 内容
    raise NotImplementedError("请实现 test_health_endpoint")


def test_create_and_fetch_research_task(client: TestClient) -> None:
    """验证通过 API 创建 EEG Semantic Decoding 任务并可通过 task_id 再次查询。"""
    # TODO:
    # 1. POST /api/v1/research 提交合法请求体（topic 包含 EEG Semantic Decoding）
    # 2. 断言状态码为 201，status == "completed"，steps_completed == [1, 2, 3]，is_trustworthy is True
    # 3. GET /api/v1/research/{task_id} 断言返回同一任务和一致的 report_markdown
    raise NotImplementedError("请实现 test_create_and_fetch_research_task")


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"user_id": "u1", "topic": ""},
        {"user_id": "u1", "topic": "EEG"},  # 少于 min_length=5
        {"user_id": "", "topic": "Valid EEG Semantic Decoding Topic"},
    ],
)
def test_create_task_validation_error(
    client: TestClient, bad_payload: dict[str, str]
) -> None:
    """验证非法请求体被 Pydantic 拦截并返回 422 Unprocessable Entity。"""
    # TODO: POST /api/v1/research 发送 bad_payload 并断言状态码为 422
    raise NotImplementedError("请实现 test_create_task_validation_error")


def test_get_nonexistent_task_returns_404(client: TestClient) -> None:
    """验证查询不存在的 task_id 返回 404。"""
    # TODO: GET /api/v1/research/non-existent-id 断言状态码为 404
    raise NotImplementedError("请实现 test_get_nonexistent_task_returns_404")


# --- Group 2: Agent 工作流与断点恢复测试 ---


def test_resume_interrupted_task_skips_completed_steps(
    service: MiniResearchService, client: TestClient
) -> None:
    """验证中断任务恢复时仅执行未完成步骤（不会重复执行已成功的步骤 1、2）。"""
    # 提示: 可记录 primary_tool 被调用的 step 编号列表 called_steps，
    # 预先往 service.tasks 写入一个 status="interrupted", steps_completed=[1, 2], evidence_ids=["S1", "S2"] 的任务，
    # 然后调用 POST /api/v1/research/{task_id}/resume，断言 called_steps == [3] 且最终 status == "completed"
    # TODO: 实现断点恢复防重复执行测试
    raise NotImplementedError("请实现 test_resume_interrupted_task_skips_completed_steps")


def test_resume_completed_task_returns_409(client: TestClient) -> None:
    """验证对已完成的任务再次调用 /resume 返回 409 Conflict。"""
    # TODO: 先创建一个成功完成的任务，再对其调用 POST /api/v1/research/{task_id}/resume 并断言 409
    raise NotImplementedError("请实现 test_resume_completed_task_returns_409")


# --- Group 3: 异常与失败模式测试 ---


@pytest.mark.parametrize(
    ("has_fallback", "expected_status", "expected_used_fallback"),
    [
        (True, "completed", True),
        (False, "failed", False),
    ],
)
def test_primary_tool_failure_fallback_and_graceful_degradation(
    has_fallback: bool,
    expected_status: str,
    expected_used_fallback: bool,
) -> None:
    """验证主工具超时/报错时：有备选工具则降级完成，无备选工具则安全标记 failed（非 500 崩溃）。"""
    # 提示:
    # 1. 构造一个总会抛出 TimeoutError("ArXiv timeout") 的 broken_primary
    # 2. 按 has_fallback 决定是否提供 healthy_fallback
    # 3. 构造自定义 MiniResearchService，覆盖 app.dependency_overrides 后用 TestClient 调用 POST /api/v1/research
    # 4. 记得在 finally 中 clear overrides，并断言 status / used_fallback / error_message
    # TODO: 实现工具失败降级与优雅失败测试
    raise NotImplementedError("请实现 test_primary_tool_failure_fallback_and_graceful_degradation")


def test_hallucinated_citation_flagged_untrustworthy() -> None:
    """验证当 Synthesizer 编造了不存在的引用 [S99] 时，系统能准确检测并标记 is_trustworthy=False。"""
    # 提示: 注入一个返回 "结论来自神秘论文 [S1][S99]。" 的 fake synthesizer，
    # 发起请求后断言 is_trustworthy is False 且 "S99" in hallucinated_ids
    # TODO: 实现幻觉引用告警测试
    raise NotImplementedError("请实现 test_hallucinated_citation_flagged_untrustworthy")
