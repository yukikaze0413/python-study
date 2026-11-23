"""Day 88 练习：Research Agent 任务持久化与断点恢复 Repository 脚手架。

目标：
    实现研究任务主表（research_tasks）、步骤执行表（task_steps）与最终报告表
    （research_reports）的数据持久层，支持状态机约束、幂等步骤记录、事务落库报告、
    历史任务查询以及中断任务断点恢复。

说明：
    本脚手架默认使用标准库 sqlite3（零外部依赖，方便本地直接运行与单测验证），
    其表结构、事务边界与 Repository 接口可直接平移到项目中的 PostgreSQL + SQLAlchemy。

运行方式：
    python task_repository.py
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import sqlite3
from typing import Any
import uuid


class TaskNotFoundError(LookupError):
    """查询的任务不存在。"""


class InvalidStateTransitionError(ValueError):
    """非法任务状态流转（如对已完成任务发起恢复）。"""


ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"running", "failed"},
    "running": {"interrupted", "completed", "failed"},
    "interrupted": {"running", "failed"},
    "failed": {"running"},
    "completed": set(),
}


def utc_now_iso() -> str:
    """返回 ISO-8601 格式的 UTC 时间戳字符串。"""
    return datetime.now(timezone.utc).isoformat()


@dataclass
class TaskRecord:
    task_id: str
    user_id: str
    topic: str
    status: str
    plan_steps: list[dict[str, Any]]
    current_step_index: int
    total_tokens: int
    estimated_cost_usd: float
    total_latency_ms: float
    error_message: str | None
    created_at: str
    updated_at: str


@dataclass
class StepLogRecord:
    task_id: str
    step_index: int
    sub_question: str
    tool_name: str
    status: str
    evidence: list[str]
    retries: int
    latency_ms: float
    error_message: str | None
    executed_at: str


@dataclass
class ReportRecord:
    report_id: str
    task_id: str
    report_markdown: str
    citations: list[dict[str, Any]]
    citation_coverage: float
    is_trustworthy: bool
    created_at: str


@dataclass
class ResumeContext:
    """恢复中断任务所需的完整上下文快照。"""

    task: TaskRecord
    completed_step_indices: set[int]
    collected_evidence: list[str]
    remaining_steps: list[dict[str, Any]]


class ResearchTaskRepository:
    """研究任务数据仓储层。"""

    def __init__(self, db_path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        # 开启外键约束（SQLite 默认关闭）
        self.conn.execute("PRAGMA foreign_keys = ON;")

    def close(self) -> None:
        self.conn.close()

    def init_schema(self) -> None:
        """初始化 3 张核心表及常用查询索引。

        要求建表：
        1. research_tasks(task_id PK, user_id, topic, status, plan_json, current_step_index,
           total_tokens, estimated_cost_usd, total_latency_ms, error_message, created_at, updated_at)
        2. task_steps(id PK AUTOINCREMENT, task_id FK, step_index, sub_question, tool_name, status,
           evidence_json, retries, latency_ms, error_message, executed_at, UNIQUE(task_id, step_index))
        3. research_reports(report_id PK, task_id UNIQUE FK, report_markdown, citations_json,
           citation_coverage, is_trustworthy, created_at)
        4. 为 research_tasks(user_id, created_at) 和 research_tasks(status) 创建索引。
        """
        # TODO: 使用 self.conn.executescript(...) 创建三张表与索引
        raise NotImplementedError("请实现 ResearchTaskRepository.init_schema")

    def create_task(
        self,
        user_id: str,
        topic: str,
        plan_steps: list[dict[str, Any]],
    ) -> TaskRecord:
        """创建新研究任务（初始状态为 'pending'）并返回 TaskRecord。"""
        # TODO: 生成 uuid4 task_id，序列化 plan_steps 为 JSON 写入 research_tasks，然后返回 TaskRecord
        raise NotImplementedError("请实现 ResearchTaskRepository.create_task")

    def get_task(self, task_id: str) -> TaskRecord:
        """按 task_id 查询任务；若不存在则抛出 TaskNotFoundError。"""
        # TODO: 查询 research_tasks 并映射为 TaskRecord
        raise NotImplementedError("请实现 ResearchTaskRepository.get_task")

    def transition_status(
        self,
        task_id: str,
        new_status: str,
        *,
        error_message: str | None = None,
    ) -> TaskRecord:
        """按 ALLOWED_TRANSITIONS 校验并更新任务状态。

        异常：
            - 任务不存在 -> TaskNotFoundError
            - 非法状态转移 -> InvalidStateTransitionError
        """
        # TODO: 读取当前任务状态，校验 new_status 是否在 ALLOWED_TRANSITIONS[current] 中并更新
        raise NotImplementedError("请实现 ResearchTaskRepository.transition_status")

    def record_step_result(
        self,
        *,
        task_id: str,
        step_index: int,
        sub_question: str,
        tool_name: str,
        status: str,
        evidence: list[str],
        retries: int = 0,
        latency_ms: float = 0.0,
        error_message: str | None = None,
    ) -> StepLogRecord:
        """幂等记录单步执行结果（同一 task_id + step_index 重复写入时覆盖更新）。

        要求在单个事务中：
        1. 对 task_steps 执行 INSERT ... ON CONFLICT(task_id, step_index) DO UPDATE。
        2. 更新 research_tasks.current_step_index（至少推进到 step_index）、
           累加 total_latency_ms 并刷新 updated_at。
        """
        # TODO: 实现步骤幂等写入与主表进度同步更新
        raise NotImplementedError("请实现 ResearchTaskRepository.record_step_result")

    def get_task_steps(self, task_id: str) -> list[StepLogRecord]:
        """按 step_index 升序返回某任务的所有步骤执行记录。"""
        # TODO: 查询 task_steps 并映射为 StepLogRecord 列表
        raise NotImplementedError("请实现 ResearchTaskRepository.get_task_steps")

    def get_resume_context(self, task_id: str) -> ResumeContext:
        """构建断点恢复上下文。

        规则：
        1. 读取任务，若状态不是 'interrupted' 或 'failed'，抛出 InvalidStateTransitionError。
        2. 读取该任务所有步骤记录，筛选出 status == 'success' 的步骤：
           - 收集它们的 step_index 到 completed_step_indices；
           - 按步骤顺序汇总它们的 evidence 到 collected_evidence。
        3. 从 task.plan_steps 中过滤掉 step_index 已在 completed_step_indices 中的步骤，
           形成 remaining_steps。
        """
        # TODO: 实现断点恢复上下文构建逻辑
        # 提示: plan_steps 中每个 dict 约定包含 "step_index" 字段（从 1 开始）
        raise NotImplementedError("请实现 ResearchTaskRepository.get_resume_context")

    def save_final_report(
        self,
        *,
        task_id: str,
        report_markdown: str,
        citations: list[dict[str, Any]],
        citation_coverage: float,
        is_trustworthy: bool,
        total_tokens: int,
        estimated_cost_usd: float,
    ) -> ReportRecord:
        """在单个原子事务中保存最终研究报告，并将主任务状态流转为 'completed'。

        注意：
        - 需先校验主任务当前状态允许转移到 'completed'（即必须处于 'running'），否则抛出 InvalidStateTransitionError。
        - 写入 research_reports（若同一 task_id 已存在报告则替换），并同步更新主表 status='completed'、
          total_tokens、estimated_cost_usd、error_message=NULL 和 updated_at。
        """
        # TODO: 实现原子事务落库报告与完结主任务逻辑
        raise NotImplementedError("请实现 ResearchTaskRepository.save_final_report")

    def get_report(self, task_id: str) -> ReportRecord | None:
        """按 task_id 获取最终报告；尚未生成时返回 None。"""
        # TODO: 查询 research_reports 并映射为 ReportRecord
        raise NotImplementedError("请实现 ResearchTaskRepository.get_report")

    def list_user_tasks(
        self,
        user_id: str,
        *,
        status: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[TaskRecord]:
        """按创建时间倒序分页查询用户历史任务（支持可选 status 过滤）。"""
        # TODO: 编写参数化 SQL（严禁字符串拼接以防 SQL 注入），返回 TaskRecord 列表
        raise NotImplementedError("请实现 ResearchTaskRepository.list_user_tasks")


if __name__ == "__main__":
    repo = ResearchTaskRepository(":memory:")
    repo.init_schema()

    sample_plan = [
        {"step_index": 1, "sub_question": "EEG-to-Text 预训练语言模型背景与综述", "tool": "local_rag"},
        {"step_index": 2, "sub_question": "DeWave 与 BART-EEG 核心方法对比", "tool": "arxiv_search"},
        {"step_index": 3, "sub_question": "ZuCo 数据集指标与跨被试泛化瓶颈", "tool": "web_search"},
    ]

    # 1. 创建任务并进入 running
    task = repo.create_task(
        user_id="intern_001",
        topic="基于预训练语言模型的 EEG Semantic Decoding 研究进展",
        plan_steps=sample_plan,
    )
    assert task.status == "pending"
    task = repo.transition_status(task.task_id, "running")
    assert task.status == "running"

    # 2. 执行前两步，第 2 步先失败后重试成功（验证 Upsert 幂等）
    repo.record_step_result(
        task_id=task.task_id,
        step_index=1,
        sub_question=sample_plan[0]["sub_question"],
        tool_name="local_rag",
        status="success",
        evidence=["[S1] BART-EEG reaches 40.1% BLEU-1 on ZuCo."],
        latency_ms=320.5,
    )
    repo.record_step_result(
        task_id=task.task_id,
        step_index=2,
        sub_question=sample_plan[1]["sub_question"],
        tool_name="arxiv_search",
        status="failed",
        evidence=[],
        retries=1,
        latency_ms=500.0,
        error_message="HTTP 429",
    )
    repo.record_step_result(
        task_id=task.task_id,
        step_index=2,
        sub_question=sample_plan[1]["sub_question"],
        tool_name="arxiv_search",
        status="success",
        evidence=["[S2] DeWave achieves 41.35% BLEU-1 without eye-tracking."],
        retries=2,
        latency_ms=410.0,
    )
    assert len(repo.get_task_steps(task.task_id)) == 2, "同一步骤应幂等覆盖，不应产生重复行"

    # 3. 模拟第 3 步前进程中断，测试断点恢复
    repo.transition_status(task.task_id, "interrupted", error_message="Worker SIGTERM")
    resume_ctx = repo.get_resume_context(task.task_id)
    assert resume_ctx.completed_step_indices == {1, 2}
    assert len(resume_ctx.collected_evidence) == 2
    assert len(resume_ctx.remaining_steps) == 1
    assert resume_ctx.remaining_steps[0]["step_index"] == 3
    print("[PASS] 断点恢复上下文测试通过，仅剩步骤:", resume_ctx.remaining_steps)

    # 4. 恢复执行第 3 步并事务保存最终报告
    repo.transition_status(task.task_id, "running")
    repo.record_step_result(
        task_id=task.task_id,
        step_index=3,
        sub_question=sample_plan[2]["sub_question"],
        tool_name="web_search",
        status="success",
        evidence=["[S3] Cross-subject generalization remains an open challenge."],
        latency_ms=280.0,
    )
    report = repo.save_final_report(
        task_id=task.task_id,
        report_markdown="# 研究报告\n- 结论 [S1][S2][S3]。",
        citations=[{"id": "S1", "title": "EEG-to-Text"}],
        citation_coverage=1.0,
        is_trustworthy=True,
        total_tokens=4200,
        estimated_cost_usd=0.012,
    )
    assert report.task_id == task.task_id
    finished = repo.get_task(task.task_id)
    assert finished.status == "completed"
    assert finished.total_tokens == 4200

    # 5. 验证已完成任务不允许再次恢复
    try:
        repo.get_resume_context(task.task_id)
        raise AssertionError("已完成任务不应允许恢复！")
    except InvalidStateTransitionError:
        print("[PASS] 已完成任务禁止非法恢复校验通过")

    # 6. 验证历史任务列表查询
    history = repo.list_user_tasks("intern_001", status="completed")
    assert len(history) == 1 and history[0].task_id == task.task_id
    print("[PASS] 全部数据库持久化与断点恢复验收测试通过")
    repo.close()
