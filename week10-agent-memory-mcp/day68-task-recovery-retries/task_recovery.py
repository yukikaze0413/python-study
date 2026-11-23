"""Day 68 练习脚手架：持久化任务状态机、错误分类与断点恢复

运行方式：
    python task_recovery.py

说明：
    本练习仅依赖 Python 标准库（sqlite3），用于掌握后端任务持久化、
    瞬时/永久错误分类、指数退避重试与步骤级断点恢复的核心机制。
"""

from __future__ import annotations

import json
import random
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable


class TaskStatus(str, Enum):
    """任务级生命周期状态。"""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class StepStatus(str, Enum):
    """步骤级执行状态。"""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TransientTaskError(Exception):
    """瞬时可重试错误（如网络超时、429 限流、503 下游抖动）。"""


class PermanentTaskError(Exception):
    """永久不可重试错误（如参数非法、鉴权失败、400 校验错误）。"""


@dataclass
class StepRecord:
    """单步骤持久化记录。"""

    step_index: int
    name: str
    status: StepStatus
    retries: int = 0
    output: Any = None
    error: str | None = None
    updated_at: str = ""


@dataclass
class TaskRecord:
    """完整任务持久化记录（包含所有步骤）。"""

    task_id: str
    topic: str
    status: TaskStatus
    steps: list[StepRecord]
    error: str | None = None
    created_at: str = ""
    updated_at: str = ""


StepHandler = Callable[[dict[str, Any]], Any]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def compute_backoff_delay(
    attempt: int,
    *,
    base_delay: float = 0.2,
    max_delay: float = 5.0,
    jitter_ratio: float = 0.2,
) -> float:
    """计算指数退避 + 随机抖动等待时长（秒）。

    参数：
    - attempt: 第几次重试等待（从 1 开始：1, 2, 3...）。
    - base_delay: 基础退避时长。
    - max_delay: 最大退避封顶。
    - jitter_ratio: 抖动比例（如 0.2 表示在 ±20% 范围内随机微调）。

    要求：
    - 返回值必须 >= 0.0。
    - 基础指数公式：`raw = min(max_delay, base_delay * (2 ** (attempt - 1)))`。
    """
    # TODO: 实现带随机抖动的指数退避计算
    raise NotImplementedError("TODO: 实现 compute_backoff_delay")


class SQLiteTaskStore:
    """基于 SQLite 的任务与步骤持久化存储。"""

    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        self.conn.close()

    def _init_schema(self) -> None:
        """初始化 `tasks` 与 `task_steps` 两张表。

        提示：
        - `tasks` 表字段：`task_id TEXT PRIMARY KEY`, `topic TEXT`, `status TEXT`,
          `error TEXT`, `created_at TEXT`, `updated_at TEXT`。
        - `task_steps` 表字段：`task_id TEXT`, `step_index INTEGER`, `name TEXT`,
          `status TEXT`, `retries INTEGER`, `output_json TEXT`, `error TEXT`,
          `updated_at TEXT`, `PRIMARY KEY (task_id, step_index)`。
        - 使用 `with self.conn:` 确保建表 DDL 提交。
        """
        # TODO: 创建 tasks 和 task_steps 表
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore._init_schema")

    def create_task(self, task_id: str, topic: str, step_names: list[str]) -> TaskRecord:
        """创建一个新任务及其全部初始 PENDING 步骤并落盘。"""
        # TODO: 在单个事务中插入 tasks 行与对应的所有 task_steps 行，然后返回 self.get_task(task_id)
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore.create_task")

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        *,
        error: str | None = None,
    ) -> None:
        """更新任务级状态、错误信息和 updated_at。"""
        # TODO: 执行 UPDATE tasks 并提交事务
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore.update_task_status")

    def update_step(
        self,
        task_id: str,
        step_index: int,
        status: StepStatus,
        *,
        retries: int | None = None,
        output: Any = None,
        error: str | None = None,
    ) -> None:
        """更新单个步骤的状态、重试次数、序列化输出与错误信息。

        提示：
        - `output` 若不为 None，使用 `json.dumps(output, ensure_ascii=False)` 存入 `output_json`。
        - 若 `retries` 为 None，保留原 `retries` 值（或先查后更 / 分支 SQL）。
        """
        # TODO: 更新 task_steps 指定记录并提交事务
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore.update_step")

    def get_task(self, task_id: str) -> TaskRecord | None:
        """读取完整任务记录及其按 step_index 升序排列的步骤列表。"""
        # TODO: 查询 tasks 与 task_steps，将 output_json 反序列化后组装 TaskRecord 返回；找不到返回 None
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore.get_task")


class RecoverableTaskRunner:
    """支持错误分类、指数退避重试与断点续跑的任务执行引擎。"""

    def __init__(
        self,
        store: SQLiteTaskStore,
        *,
        base_delay: float = 0.02,
        max_delay: float = 0.2,
    ) -> None:
        self.store = store
        self.base_delay = base_delay
        self.max_delay = max_delay

    def run_or_resume(
        self,
        task_id: str,
        step_handlers: dict[str, StepHandler],
        *,
        max_retries: int = 2,
    ) -> TaskRecord:
        """运行或从上次失败/中断的步骤恢复任务。

        核心要求：
        1. 从 `self.store.get_task(task_id)` 加载任务；不存在则抛 `KeyError`。
        2. 幂等性：如果任务状态已经是 `TaskStatus.COMPLETED`，直接返回当前 `TaskRecord`，不重复执行任何步骤。
        3. 若任务状态为 `TaskStatus.CANCELLED`，抛出 `RuntimeError` 禁止恢复已取消任务。
        4. 将任务状态置为 `TaskStatus.RUNNING`，初始化共享上下文 `context = {"topic": task.topic, "outputs": {}}`。
        5. 按顺序遍历 `task.steps`：
           - 若步骤状态已是 `StepStatus.COMPLETED`：跳过执行，把 `step.output` 放入 `context["outputs"][step.name]`。
           - 否则，找到 `handler = step_handlers[step.name]`，在重试循环中执行：
             * 更新步骤为 `StepStatus.RUNNING`。
             * 执行成功：将输出持久化为 `StepStatus.COMPLETED`，写入 `context["outputs"][step.name]`，跳出重试循环。
             * 捕获 `TransientTaskError`：
               - 若当前已重试次数 < `max_retries`：重试次数 +1，记录步骤重试计数，调用 `time.sleep(compute_backoff_delay(...))` 后重试。
               - 若已达上限：将步骤与任务均标记为 `FAILED`（写入错误原因）并返回最新 `TaskRecord`。
             * 捕获 `PermanentTaskError`（或其他未预期异常）：
               - **不重试（Fail Fast）**，立即将步骤与任务标记为 `FAILED` 并返回最新 `TaskRecord`。
        6. 所有步骤成功完成后，将任务状态更新为 `TaskStatus.COMPLETED` 并返回最新 `TaskRecord`。
        """
        # TODO: 实现步骤级断点续跑、瞬时错误退避重试与永久错误快速失败
        raise NotImplementedError("TODO: 实现 RecoverableTaskRunner.run_or_resume")


def _run_self_check() -> None:
    """运行 4 组故障与恢复自检测试。"""
    db_file = Path(__file__).parent / ".tmp_task_recovery.db"
    if db_file.exists():
        db_file.unlink()

    store = SQLiteTaskStore(db_file)
    runner = RecoverableTaskRunner(store, base_delay=0.01, max_delay=0.05)

    try:
        # 场景 1：瞬时错误在重试预算内自动自愈
        flaky_attempts = {"search": 0}

        def plan_step(ctx: dict[str, Any]) -> dict[str, Any]:
            return {"queries": [f"{ctx['topic']} survey", f"{ctx['topic']} benchmark"]}

        def flaky_search_step(ctx: dict[str, Any]) -> dict[str, Any]:
            flaky_attempts["search"] += 1
            if flaky_attempts["search"] < 3:
                raise TransientTaskError("429 Too Many Requests: 搜索 API 限流")
            return {"docs": ["paper_2024", "paper_2025"]}

        def report_step(ctx: dict[str, Any]) -> dict[str, Any]:
            docs = ctx["outputs"]["search"]["docs"]
            return {"summary": f"基于 {len(docs)} 篇文献完成调研"}

        store.create_task("task-retry-ok", "EEG Decoding", ["plan", "search", "report"])
        res1 = runner.run_or_resume(
            "task-retry-ok",
            {"plan": plan_step, "search": flaky_search_step, "report": report_step},
            max_retries=2,
        )
        assert res1.status == TaskStatus.COMPLETED, f"期望 COMPLETED，实际 {res1.status}"
        assert res1.steps[1].retries == 2, "search 步骤应恰好重试 2 次后成功"

        # 场景 2：重试耗尽失败后，模拟进程重启并从失败步骤断点恢复（前序步骤绝不重跑）
        run_counts = {"plan": 0, "search": 0, "rag": 0, "report": 0}
        rag_should_fail = {"flag": True}

        def counted_plan(ctx: dict[str, Any]) -> dict[str, Any]:
            run_counts["plan"] += 1
            return {"plan": ["stepA", "stepB"]}

        def counted_search(ctx: dict[str, Any]) -> dict[str, Any]:
            run_counts["search"] += 1
            return {"hits": 2}

        def counted_rag(ctx: dict[str, Any]) -> dict[str, Any]:
            run_counts["rag"] += 1
            if rag_should_fail["flag"]:
                raise TransientTaskError("503 向量库暂时不可用")
            assert ctx["outputs"]["search"]["hits"] == 2, "恢复时应能读到前序已完成步骤的输出"
            return {"chunks": ["chunk_1", "chunk_2"]}

        def counted_report(ctx: dict[str, Any]) -> dict[str, Any]:
            run_counts["report"] += 1
            return {"final": f"chunks={len(ctx['outputs']['rag']['chunks'])}"}

        handlers = {
            "plan": counted_plan,
            "search": counted_search,
            "rag": counted_rag,
            "report": counted_report,
        }
        store.create_task("task-resume", "MCP Architecture", ["plan", "search", "rag", "report"])
        failed_record = runner.run_or_resume("task-resume", handlers, max_retries=1)
        assert failed_record.status == TaskStatus.FAILED
        assert failed_record.steps[0].status == StepStatus.COMPLETED
        assert failed_record.steps[1].status == StepStatus.COMPLETED
        assert failed_record.steps[2].status == StepStatus.FAILED
        assert failed_record.steps[3].status == StepStatus.PENDING
        store.close()

        # 模拟全新进程重启重新打开同一个 SQLite 文件
        rag_should_fail["flag"] = False
        store = SQLiteTaskStore(db_file)
        runner = RecoverableTaskRunner(store, base_delay=0.01, max_delay=0.05)
        resumed = runner.run_or_resume("task-resume", handlers, max_retries=1)
        assert resumed.status == TaskStatus.COMPLETED
        assert run_counts["plan"] == 1, "断点恢复时已完成步骤 plan 不应重跑！"
        assert run_counts["search"] == 1, "断点恢复时已完成步骤 search 不应重跑！"
        assert run_counts["report"] == 1

        # 场景 3：对已完成任务再次恢复，满足幂等性（不再执行任何步骤）
        runner.run_or_resume("task-resume", handlers, max_retries=1)
        assert run_counts["report"] == 1, "对已完成任务再次恢复不应重复执行！"

        # 场景 4：永久错误立即 Fail Fast，不进行任何重试
        perm_attempts = {"count": 0}

        def bad_key_step(ctx: dict[str, Any]) -> dict[str, Any]:
            perm_attempts["count"] += 1
            raise PermanentTaskError("401 Unauthorized: API Key 无效")

        store.create_task("task-perm-fail", "Invalid Auth", ["auth_step"])
        perm_res = runner.run_or_resume("task-perm-fail", {"auth_step": bad_key_step}, max_retries=3)
        assert perm_res.status == TaskStatus.FAILED
        assert perm_attempts["count"] == 1, "永久错误必须立刻失败，不能重试！"
        assert perm_res.steps[0].retries == 0

        print("🎉 Day 68 任务持久化、错误分类与断点恢复 4 大场景全部通过！")
    finally:
        store.close()


if __name__ == "__main__":
    try:
        _run_self_check()
    except NotImplementedError as exc:
        print(f"尚未完成全部练习：{exc}")
        print("请打开 task_recovery.py，完成所有 `# TODO:` 后再次运行。")
