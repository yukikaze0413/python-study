r"""Day 62（第 12 周）动手练习：Research Agent 自动化测试套件脚手架（API + 工作流 + 失败模式）。

学习目标 / 业务背景：
    没有自动化测试的 AI Agent 在修改 Prompt、重构路由或调整工具降级逻辑时极易引入隐蔽回归 Bug。
    更重要的是，自动化单测/集成测试必须做到“零外部网络依赖、零真实 LLM Token 费用、毫秒级确定性复现”。
    本练习基于 `pytest` + FastAPI `TestClient` + `app.dependency_overrides`，带你系统编写三大类核心测试：
    1. API 契约测试（健康检查、创建与查询、Pydantic 422 参数校验、404 资源不存在）；
    2. 工作流与断点恢复测试（跳过已完成步骤防重复执行、已完成任务禁止 409 恢复）；
    3. 失败模式与故障注入测试（主工具超时降级 vs 无备选优雅失败、幻觉引用 [S99] 自动拦截）。

前置依赖与运行方式：
    1. 安装依赖（如尚未安装）：
       pip install pytest fastapi httpx
    2. 在 Windows PowerShell 中运行测试套件：
       pytest -v .\week12-research-agent-capstone\day62-testing-code-quality\test_capstone_suite.py
       # 或进入本文件所在目录后运行：
       pytest -v .\test_capstone_suite.py

任务清单（补全 1 个核心 Fixture + 8 个自动化测试用例）：
    0. client (Fixture)                                          —— 注入隔离 Service 并自动清理 dependency_overrides
    1. test_health_endpoint                                      —— 验证 GET /health 返回 200 与 {"status": "ok"}
    2. test_create_and_fetch_research_task                       —— 验证 POST 创建 (201) + GET 详情查询一致
    3. test_create_task_validation_error                         —— 参数化验证非法请求体返回 422
    4. test_get_nonexistent_task_returns_404                     —— 验证不存在任务返回 404
    5. test_resume_interrupted_task_skips_completed_steps        —— 验证断点恢复只跑未完成步骤 [3]
    6. test_resume_completed_task_returns_409                    —— 验证已完成任务禁止恢复返回 409
    7. test_primary_tool_failure_fallback_and_graceful_degradation —— 参数化验证主工具失败时的降级与优雅失败
    8. test_hallucinated_citation_flagged_untrustworthy          —— 故障注入验证幻觉引用 [S99] 标记为不可信

核心工具与函数参数速查（API Reference）：
    1. @pytest.fixture(scope: str = "function", autouse: bool = False)
       - 作用: 定义可复用的测试前置/后置夹具；当 Fixture 内部使用 `yield value` 时：
         * `yield` 之前的代码在每个测试函数运行前执行（Setup）；
         * `yield` 之后（建议包裹在 `try ... finally:` 中）的代码在测试结束后必执行（Teardown），
           确保即使断言失败也能清理全局状态。

    2. @pytest.mark.parametrize(argnames: str | Sequence[str], argvalues: Iterable[Any])
       - 参数说明:
         * argnames: 参数名字符串（单个如 `"bad_payload"`）或元组（多个如 `("has_fallback", "expected_status", "expected_used_fallback")`）。
         * argvalues: 参数值列表，每项会自动生成一个独立子测试用例分别报告 PASS/FAIL。

    3. fastapi.testclient.TestClient(app: ASGIApp)
       - 作用: 基于 `httpx` 的同步 HTTP 测试客户端，无需启动真实 Uvicorn 进程即可完整跑通 FastAPI 路由、
         依赖注入、Pydantic 校验与异常处理链。
       - 常用方法与返回值（`httpx.Response`）:
         * `client.get(url: str, *, params=None, headers=None) -> Response`
         * `client.post(url: str, *, json=None, headers=None) -> Response`
         * `resp.status_code -> int`: HTTP 状态码（200 / 201 / 404 / 409 / 422 / 500）。
         * `resp.json() -> Any`: 解析后的 JSON 响应体字典/列表。
       - 提示: `with TestClient(app) as c:` 或直接 `TestClient(app)` 均可在本练习中使用。

    4. app.dependency_overrides: dict[Callable[..., Any], Callable[..., Any]]
       - 作用: FastAPI 官方推荐的测试依赖替换机制！
       - 用法: `app.dependency_overrides[get_research_service] = lambda: custom_service`
         将路由里的 `Depends(get_research_service)` 透明替换为测试专用实例，无需 monkeypatch 全局变量。
       - **铁律（防测试污染）**: 必须在 `finally:` 中执行 `app.dependency_overrides.clear()`，
         否则某条测试注入的故障 Service 会泄漏影响到后续所有测试用例！

    5. 本文件 SUT（System Under Test）的关键可注入点（MiniResearchService）:
       - `MiniResearchService(primary_tool=..., fallback_tool=..., synthesizer=...)`:
         * `primary_tool: Callable[[str, int], str]` —— 接收 `(topic, step)` 返回证据 ID（如 `"S1"`），可抛异常模拟故障。
         * `fallback_tool: Callable[[str, int], str] | None` —— 主工具失败时的降级函数。
         * `synthesizer: Callable[[str, list[str]], str]` —— 接收 `(topic, evidence_ids)` 返回报告 Markdown，可伪造 `[S99]` 幻觉。
       - `service.tasks: dict[str, FakeTaskState]` —— 内存任务字典，可直接预埋 `FakeTaskState(..., status="interrupted")` 模拟中断现场。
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
    """通过 FastAPI dependency_overrides 注入隔离的测试服务，并在结束后自动清理。

    Args:
        service (MiniResearchService): 由上方 `service` Fixture 提供的全新隔离服务实例。

    Yields:
        TestClient: 已绑定隔离 `service` 的 FastAPI 测试客户端实例。

    Raises:
        无。

    实现步骤与边界条件:
        1. 设置 `app.dependency_overrides[get_research_service] = lambda: service`。
        2. 在 `try:` 块内 `yield TestClient(app)`（或 `with TestClient(app) as c: yield c`）。
        3. 在 `finally:` 块中调用 `app.dependency_overrides.clear()`，保证即使测试断言失败也不会污染后续测试。
    """
    # TODO: 将 app.dependency_overrides[get_research_service] 设置为返回 service，
    # yield TestClient(app)，并在 finally 块中调用 app.dependency_overrides.clear()
    raise NotImplementedError("请实现 client fixture")


# --- Group 1: API 契约测试 ---


def test_health_endpoint(client: TestClient) -> None:
    """验证 /health 健康检查接口返回 200 和 {'status': 'ok'}。

    Args:
        client (TestClient): 注入的隔离测试客户端。

    Returns:
        None。

    实现步骤与边界条件:
        1. 发送 `resp = client.get("/health")`。
        2. 断言 `resp.status_code == 200`。
        3. 断言 `resp.json() == {"status": "ok"}`。
    """
    # TODO: 发送 GET /health 并断言响应码与 JSON 内容
    raise NotImplementedError("请实现 test_health_endpoint")


def test_create_and_fetch_research_task(client: TestClient) -> None:
    """验证通过 API 创建 EEG Semantic Decoding 任务并可通过 task_id 再次查询。

    Args:
        client (TestClient): 注入的隔离测试客户端。

    Returns:
        None。

    实现步骤与边界条件:
        1. 调用 `client.post("/api/v1/research", json={"user_id": "u1", "topic": "EEG Semantic Decoding with Pretrained LLMs"})`。
        2. 断言创建响应状态码为 `201`，解析 `created = resp.json()`，断言：
           - `created["status"] == "completed"`
           - `created["steps_completed"] == [1, 2, 3]`
           - `created["is_trustworthy"] is True`
           - `created["hallucinated_ids"] == []`
           - `created["task_id"]` 非空
        3. 使用 `created["task_id"]` 调用 `client.get(f"/api/v1/research/{task_id}")`，
           断言状态码为 `200`，且返回 JSON 的 `task_id`、`topic` 和 `report_markdown` 与创建时完全一致。
    """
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
    """验证非法请求体被 Pydantic 拦截并返回 422 Unprocessable Entity。

    Args:
        client (TestClient): 注入的隔离测试客户端。
        bad_payload (dict[str, str]): 由 `@pytest.mark.parametrize` 逐组传入的非法 JSON 请求体。

    Returns:
        None。

    实现步骤与边界条件:
        1. 调用 `resp = client.post("/api/v1/research", json=bad_payload)`。
        2. 断言 `resp.status_code == 422`。
        3. 可进一步断言 `"detail"` 字段存在于 `resp.json()` 中（FastAPI/Pydantic 标准校验错误格式）。
    """
    # TODO: POST /api/v1/research 发送 bad_payload 并断言状态码为 422
    raise NotImplementedError("请实现 test_create_task_validation_error")


def test_get_nonexistent_task_returns_404(client: TestClient) -> None:
    """验证查询不存在的 task_id 返回 404。

    Args:
        client (TestClient): 注入的隔离测试客户端。

    Returns:
        None。

    实现步骤与边界条件:
        1. 调用 `resp = client.get("/api/v1/research/non-existent-id")`。
        2. 断言 `resp.status_code == 404`（且响应体包含 `"detail"`）。
    """
    # TODO: GET /api/v1/research/non-existent-id 断言状态码为 404
    raise NotImplementedError("请实现 test_get_nonexistent_task_returns_404")


# --- Group 2: Agent 工作流与断点恢复测试 ---


def test_resume_interrupted_task_skips_completed_steps(
    service: MiniResearchService, client: TestClient
) -> None:
    """验证中断任务恢复时仅执行未完成步骤（不会重复执行已成功的步骤 1、2）。

    Args:
        service (MiniResearchService): 与 `client` 共享的隔离测试 Service 实例（pytest 同测试内 Fixture 实例复用）。
        client (TestClient): 注入的隔离测试客户端。

    Returns:
        None。

    实现步骤与边界条件:
        1. 定义追踪列表 `called_steps: list[int] = []` 和自定义 `spy_primary(topic: str, step: int) -> str`
           （记录 `called_steps.append(step)` 并返回 `f"S{step}"`），赋值给 `service.primary_tool = spy_primary`。
        2. 直接构造一个已跑完前两步后中断的 `FakeTaskState`：
           `task_id="task-interrupted-1"`, `status="interrupted"`, `planned_steps=[1, 2, 3]`,
           `steps_completed=[1, 2]`, `evidence_ids=["S1", "S2"]`，写入 `service.tasks[task_id]`。
        3. 发送 `resp = client.post(f"/api/v1/research/{task_id}/resume")`。
        4. 断言 `resp.status_code == 200`，`called_steps == [3]`（核心防重复执行断言！），
           `data["status"] == "completed"`，`data["steps_completed"] == [1, 2, 3]`，且 `data["is_trustworthy"] is True`。
    """
    # 提示: 可记录 primary_tool 被调用的 step 编号列表 called_steps，
    # 预先往 service.tasks 写入一个 status="interrupted", steps_completed=[1, 2], evidence_ids=["S1", "S2"] 的任务，
    # 然后调用 POST /api/v1/research/{task_id}/resume，断言 called_steps == [3] 且最终 status == "completed"
    # TODO: 实现断点恢复防重复执行测试
    raise NotImplementedError("请实现 test_resume_interrupted_task_skips_completed_steps")


def test_resume_completed_task_returns_409(client: TestClient) -> None:
    """验证对已完成的任务再次调用 /resume 返回 409 Conflict。

    Args:
        client (TestClient): 注入的隔离测试客户端。

    Returns:
        None。

    实现步骤与边界条件:
        1. 先调用 `POST /api/v1/research` 创建一个合法任务，确认状态码 `201` 且 `status == "completed"`。
        2. 取出 `task_id`，再次发起 `POST /api/v1/research/{task_id}/resume`。
        3. 断言返回状态码为 `409`（HTTP 409 Conflict，表示当前状态机不允许该操作）。
    """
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
    """验证主工具超时/报错时：有备选工具则降级完成，无备选工具则安全标记 failed（非 500 崩溃）。

    Args:
        has_fallback (bool): 参数化开关，控制是否向 `MiniResearchService` 注入 `fallback_tool`。
        expected_status (str): 期望的任务最终状态（`"completed"` 或 `"failed"`）。
        expected_used_fallback (bool): 期望的响应字段 `used_fallback` 值。

    Returns:
        None。

    实现步骤与边界条件:
        1. 定义必然抛异常的主工具 `broken_primary(topic, step)`（如 `raise TimeoutError("ArXiv timeout")`）。
        2. 当 `has_fallback` 为 `True` 时构造 `healthy_fallback = lambda topic, step: f"S{step}"`，否则为 `None`。
        3. 实例化自定义 `custom_service = MiniResearchService(primary_tool=broken_primary, fallback_tool=...)`。
        4. 设置 `app.dependency_overrides[get_research_service] = lambda: custom_service`，
           在 `try ... finally:` 中用 `TestClient(app)` 发起 `POST /api/v1/research`，`finally:` 里清空 overrides。
        5. 断言 HTTP 状态码为 `201`（注意：即使工具失败也没有抛 500 崩溃！），
           且 `data["status"] == expected_status`、`data["used_fallback"] is expected_used_fallback`；
           当 `has_fallback is False` 时，额外断言 `data["error_message"]` 非空且包含超时/失败说明。
    """
    # 提示:
    # 1. 构造一个总会抛出 TimeoutError("ArXiv timeout") 的 broken_primary
    # 2. 按 has_fallback 决定是否提供 healthy_fallback
    # 3. 构造自定义 MiniResearchService，覆盖 app.dependency_overrides 后用 TestClient 调用 POST /api/v1/research
    # 4. 记得在 finally 中 clear overrides，并断言 status / used_fallback / error_message
    # TODO: 实现工具失败降级与优雅失败测试
    raise NotImplementedError("请实现 test_primary_tool_failure_fallback_and_graceful_degradation")


def test_hallucinated_citation_flagged_untrustworthy() -> None:
    """验证当 Synthesizer 编造了不存在的引用 [S99] 时，系统能准确检测并标记 is_trustworthy=False。

    Args:
        无（本测试自行构造注入了故障 `synthesizer` 的 `MiniResearchService`）。

    Returns:
        None。

    实现步骤与边界条件:
        1. 构造恶意/幻觉 Synthesizer：`fake_synth = lambda topic, sids: "结论来自神秘论文 [S1][S99]。"`。
        2. 构造 `custom_service = MiniResearchService(synthesizer=fake_synth)`，
           通过 `app.dependency_overrides[get_research_service] = lambda: custom_service` 注入。
        3. 在 `try ... finally:` 中使用 `TestClient(app)` 调用 `POST /api/v1/research`，
           并在 `finally:` 中调用 `app.dependency_overrides.clear()`。
        4. 断言响应码 `201`、`data["is_trustworthy"] is False`、`"S99" in data["hallucinated_ids"]`，
           且合法存在的 `"S1"` 不在 `data["hallucinated_ids"]` 中。
    """
    # 提示: 注入一个返回 "结论来自神秘论文 [S1][S99]。" 的 fake synthesizer，
    # 发起请求后断言 is_trustworthy is False 且 "S99" in hallucinated_ids
    # TODO: 实现幻觉引用告警测试
    raise NotImplementedError("请实现 test_hallucinated_citation_flagged_untrustworthy")
