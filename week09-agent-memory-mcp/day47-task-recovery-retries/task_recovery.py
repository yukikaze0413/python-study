r"""Day 47（第 9 周）动手练习：持久化任务状态机、错误分类与断点恢复。

================================================================================
一、学习目标与业务背景
================================================================================
长周期 AI Agent 任务（规划 -> 外网检索 -> RAG 召回 -> 汇总报告）往往会调用多个不稳定的外部
API。一旦第 3 步因 429 限流、503 抖动或进程崩溃失败，最糟糕的做法是“从第 1 步全部重跑”（浪费
Token 费用与时间）或“对 401 鉴权失败无脑重试”。

本练习仅依赖 Python 标准库（`sqlite3`），从底层实现生产级任务引擎的四大工程支柱：
  1. 两级持久化状态机（`tasks` 任务表 + `task_steps` 步骤表）；
  2. 异常分层治理：`TransientTaskError`（瞬时可重试）vs `PermanentTaskError`（永久错误立即 Fail Fast）；
  3. 指数退避 + 随机抖动（Exponential Backoff with Jitter），避免并发重试雪崩；
  4. 步骤级断点续跑 & 幂等恢复：进程重启后跳过所有 `COMPLETED` 步骤、复原其历史输出，绝不重跑！

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖要求：仅需 Python 3.10+ 标准库（`sqlite3`、`json`、`random`、`time`、`enum`、`dataclasses`）。

2. 终端运行（Windows PowerShell）：
   cd "d:\python study\week09-agent-memory-mcp\day47-task-recovery-retries"
   python task_recovery.py

3. 预期现象：
   完成所有 `# TODO:` 后，自检将依次验证：
   - 场景 1：瞬时 429 错误在 2 次退避重试内自愈；
   - 场景 2：重试耗尽失败后关闭并重新打开 SQLite 文件模拟重启，从失败步骤断点续跑且前序步骤执行次数保持为 1；
   - 场景 3：对已完成任务再次恢复满足幂等性（不再执行任何步骤）；
   - 场景 4：永久 401 错误立即 Fail Fast，`retries == 0`。

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `compute_backoff_delay(attempt, *, base_delay, max_delay, jitter_ratio)`。
- [ ] 任务 2：实现 `SQLiteTaskStore._init_schema()` —— 建表 `tasks` 与 `task_steps`。
- [ ] 任务 3：实现 `SQLiteTaskStore.create_task()`、`update_task_status()`、`update_step()`、`get_task()`。
- [ ] 任务 4：实现 `RecoverableTaskRunner.run_or_resume()` —— 状态检查、断点跳过、分类重试与持久化。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. sqlite3（Python 标准库嵌入式关系数据库）
   - `sqlite3.connect(database: str) -> sqlite3.Connection`：打开或创建 SQLite 数据库文件。
   - `conn.row_factory = sqlite3.Row`（已在 `__init__` 设置）：
     让 `fetchone()` / `fetchall()` 返回类字典对象，支持 `row["task_id"]`、`row["output_json"]` 按列名取值。
   - `with self.conn:`（事务上下文管理器）：
     块内正常结束自动执行 `COMMIT`，抛出异常自动 `ROLLBACK`，保证多表写入原子性（如 `create_task` 同时插主表与步骤表）。
   - `conn.execute(sql: str, parameters: Sequence[Any] = ()) -> sqlite3.Cursor`：
     **务必使用 `?` 参数化占位符传参**，防止 SQL 注入与引号转义问题；单参数元组别忘加逗号 `(task_id,)`！
   - `cursor.fetchone() -> sqlite3.Row | None` / `cursor.fetchall() -> list[sqlite3.Row]`。
   - 常见异常：`sqlite3.IntegrityError`（主键重复，如重复 `create_task` 同一 `task_id`）、`sqlite3.OperationalError`（SQL 语法或表不存在）。

2. enum.Enum（`class TaskStatus(str, Enum)` & `StepStatus(str, Enum)`）
   - 说明：同时继承 `str` 与 `Enum`，使枚举值可直接作为字符串入库（如 `status.value`），
     从 SQLite 读回字符串时可通过 `TaskStatus(row["status"])` / `StepStatus(row["status"])` 还原为强类型枚举。

3. random.uniform & time.sleep（指数退避 + 随机抖动）
   - `random.uniform(a: float, b: float) -> float`：在闭区间 `[a, b]` 生成均匀分布随机浮点数。
     * 用法示例：`factor = random.uniform(1.0 - jitter_ratio, 1.0 + jitter_ratio)`，然后 `max(0.0, raw * factor)`。
   - `time.sleep(secs: float) -> None`：当前线程休眠指定秒数（若 `secs <= 0` 不等待）。

4. json.dumps & json.loads（步骤输出序列化）
   - `json.dumps(output, ensure_ascii=False) -> str`：将任意 JSON 兼容的步骤输出（`dict`/`list`/`str`/`int`）存入 `output_json TEXT` 列。
   - `json.loads(row["output_json"])`：仅在 `row["output_json"] is not None` 时反序列化，否则还原为 `None`。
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
    """计算指数退避 + 随机抖动（Exponential Backoff with Jitter）等待时长（秒）。

    Args:
        attempt (int): 第几次重试等待（从 1 开始递增：``1, 2, 3...``；若传入 ``< 1`` 应按 ``1`` 处理）。
        base_delay (float, optional): 基础退避时长（秒），默认 ``0.2``。
        max_delay (float, optional): 退避上限封顶（秒），默认 ``5.0``。
        jitter_ratio (float, optional): 随机抖动比例（默认 ``0.2`` 表示在 ``±20%`` 范围内随机微调）。

    Returns:
        float: 最终等待秒数，保证返回值 ``>= 0.0``。

    Raises:
        无。

    实现步骤与边界条件:
        1. 规范化 ``n = max(1, attempt)``，计算基础指数退避：
           ``raw = min(max_delay, base_delay * (2 ** (n - 1)))``。
        2. 若 ``jitter_ratio > 0``，使用 ``random.uniform(1.0 - jitter_ratio, 1.0 + jitter_ratio)``
           乘以 ``raw`` 引入随机抖动（缓解多任务同时重试的惊群效应）。
        3. 返回 ``max(0.0, delay)`` 确保绝不返回负数导致 ``time.sleep`` 抛 ``ValueError``。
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
        """初始化 SQLite 数据库中的 ``tasks`` 与 ``task_steps`` 两张持久化表。

        Args:
            无参数（使用 ``self.conn``）。

        Returns:
            None

        Raises:
            sqlite3.DatabaseError: DDL 执行失败时抛出。

        实现步骤与边界条件:
            1. 在 ``with self.conn:`` 事务块中执行两条 ``CREATE TABLE IF NOT EXISTS`` 语句，保证重复初始化幂等：
               - ``tasks`` 表字段：``task_id TEXT PRIMARY KEY``、``topic TEXT NOT NULL``、
                 ``status TEXT NOT NULL``、``error TEXT``、``created_at TEXT NOT NULL``、``updated_at TEXT NOT NULL``。
               - ``task_steps`` 表字段：``task_id TEXT NOT NULL``、``step_index INTEGER NOT NULL``、
                 ``name TEXT NOT NULL``、``status TEXT NOT NULL``、``retries INTEGER NOT NULL DEFAULT 0``、
                 ``output_json TEXT``、``error TEXT``、``updated_at TEXT NOT NULL``、
                 ``PRIMARY KEY (task_id, step_index)``。
        """
        # TODO: 创建 tasks 和 task_steps 表
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore._init_schema")

    def create_task(self, task_id: str, topic: str, step_names: list[str]) -> TaskRecord:
        """创建一个新任务及其全部初始 ``PENDING`` 步骤并在单个事务中落盘。

        Args:
            task_id (str): 全局唯一任务 ID（如 ``"task-resume"``）。
            topic (str): 任务/研究主题描述。
            step_names (list[str]): 按执行顺序排列的步骤名称列表（如 ``["plan", "search", "rag", "report"]``）。

        Returns:
            TaskRecord: 刚创建的完整任务记录（含全部 ``StepStatus.PENDING`` 步骤）。

        Raises:
            sqlite3.IntegrityError: 若 ``task_id`` 已存在，主键约束会拒绝重复插入。

        实现步骤与边界条件:
            1. 获取当前时间戳 ``now = _utc_now()``。
            2. 在 ``with self.conn:`` 单一事务内：
               - 向 ``tasks`` 插入 1 行，初始状态为 ``TaskStatus.PENDING.value``，``error=None``；
               - 用 ``enumerate(step_names)`` 向 ``task_steps`` 依次插入每个步骤，
                 ``step_index=idx``、``status=StepStatus.PENDING.value``、``retries=0``、``output_json=None``、``error=None``。
            3. 查询并返回 ``self.get_task(task_id)``（断言其不为 ``None``）。
        """
        # TODO: 在单个事务中插入 tasks 行与对应的所有 task_steps 行，然后返回 self.get_task(task_id)
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore.create_task")

    def update_task_status(
        self,
        task_id: str,
        status: TaskStatus,
        *,
        error: str | None = None,
    ) -> None:
        """更新任务级状态、错误信息和 ``updated_at`` 时间戳。

        Args:
            task_id (str): 目标任务 ID。
            status (TaskStatus): 新的任务生命周期状态（如 ``TaskStatus.RUNNING`` / ``FAILED`` / ``COMPLETED``）。
            error (str | None, optional): 失败原因说明；任务恢复运行或完成时传 ``None`` 清空旧错误。

        Returns:
            None

        Raises:
            sqlite3.DatabaseError: SQL 执行异常时抛出。

        实现步骤与边界条件:
            1. 在 ``with self.conn:`` 事务中执行参数化 ``UPDATE tasks SET status = ?, error = ?, updated_at = ? WHERE task_id = ?``。
            2. 注意存库时使用 ``status.value`` 与 ``_utc_now()``。
        """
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
        """更新单个步骤的状态、重试次数、JSON 序列化输出与错误信息。

        Args:
            task_id (str): 所属任务 ID。
            step_index (int): 步骤下标（从 0 开始）。
            status (StepStatus): 新的步骤状态（``RUNNING`` / ``COMPLETED`` / ``FAILED``）。
            retries (int | None, optional): 新的累计重试次数；若为 ``None``，**必须保留数据库中原有的 ``retries`` 值**！
            output (Any, optional): 步骤成功后的结构化输出（非 ``None`` 时 JSON 序列化写入 ``output_json``）。
            error (str | None, optional): 步骤错误信息（成功或开始运行时传 ``None``）。

        Returns:
            None

        Raises:
            TypeError: 若 ``output`` 包含不可 JSON 序列化的对象。

        实现步骤与边界条件:
            1. 序列化输出：``output_json = json.dumps(output, ensure_ascii=False) if output is not None else None``。
            2. 在 ``with self.conn:`` 事务中更新 ``task_steps``：
               - 若 ``retries is None``：SQL 中不覆盖 ``retries`` 列（或使用 ``COALESCE(?, retries)``）；
               - 若 ``retries is not None``：同时更新 ``retries = ?``；
               - 同时更新 ``status``、``output_json``（注意：若本步处于 ``RUNNING`` / ``FAILED``，按需保留或置空 ``output_json``）、``error`` 与 ``updated_at``。
        """
        # TODO: 更新 task_steps 指定记录并提交事务
        raise NotImplementedError("TODO: 实现 SQLiteTaskStore.update_step")

    def get_task(self, task_id: str) -> TaskRecord | None:
        """读取完整任务记录及其按 ``step_index`` 升序排列的全部步骤列表。

        Args:
            task_id (str): 要查询的任务 ID。

        Returns:
            TaskRecord | None: 找到时返回完整 ``TaskRecord``（枚举与 ``output`` 均已反序列化还原）；
            任务不存在时返回 ``None``。

        Raises:
            json.JSONDecodeError: 若数据库中 ``output_json`` 数据损坏。

        实现步骤与边界条件:
            1. 查询 ``tasks`` 表：``row = self.conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()``；
               若 ``row is None`` 直接返回 ``None``。
            2. 查询 ``task_steps`` 表，务必带 ``ORDER BY step_index ASC`` 保证步骤严格有序。
            3. 将每条步骤行转换为 ``StepRecord``：``status=StepStatus(srow["status"])``，
               ``output=json.loads(srow["output_json"]) if srow["output_json"] is not None else None``。
            4. 组装并返回 ``TaskRecord(task_id=..., topic=..., status=TaskStatus(row["status"]), steps=steps, ...)``。
        """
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
        """运行新任务，或从上次失败/中断的步骤断点续跑任务。

        Args:
            task_id (str): 待运行或待恢复的任务 ID。
            step_handlers (dict[str, StepHandler]): 步骤名到执行函数的映射，每个函数接收共享上下文
                ``ctx = {"topic": task.topic, "outputs": {step_name: output, ...}}`` 并返回本步输出。
            max_retries (int, optional): 单步骤遇到 ``TransientTaskError`` 时允许的最大重试次数（不含首次执行），
                默认为 ``2``（即最多尝试 ``1 + max_retries`` 次）。

        Returns:
            TaskRecord: 执行结束（``COMPLETED`` 或 ``FAILED``）后从 SQLite 读回的最新持久化 ``TaskRecord``。

        Raises:
            KeyError: 当 ``task_id`` 在数据库中不存在，或步骤名在 ``step_handlers`` 中缺失时抛出。
            RuntimeError: 当任务当前状态为 ``TaskStatus.CANCELLED``（已取消任务禁止恢复）时抛出。

        实现步骤与边界条件:
            1. 加载任务：``task = self.store.get_task(task_id)``；若为 ``None`` 抛出 ``KeyError(f"任务不存在: {task_id}")``。
            2. 生命周期护栏：
               - 若 ``task.status == TaskStatus.COMPLETED``：满足**幂等性**，直接返回 ``task``，绝不重跑任何步骤！
               - 若 ``task.status == TaskStatus.CANCELLED``：抛出 ``RuntimeError`` 禁止恢复已取消任务。
            3. 将任务状态置为 ``TaskStatus.RUNNING``（清空旧 ``error=None``），初始化上下文
               ``context: dict[str, Any] = {"topic": task.topic, "outputs": {}}``。
            4. 按序遍历 ``task.steps``：
               - **断点跳过**：若 ``step.status == StepStatus.COMPLETED``，直接写入
                 ``context["outputs"][step.name] = step.output`` 并 ``continue``；
               - 取出 ``handler = step_handlers[step.name]``，初始化本轮重试计数 ``attempt_retries = 0``
                 （注意：记录到 DB 的 ``retries`` 既可从 0 开始计本轮，也可在恢复时结合需求更新；确保场景 1 中
                 第 1 次尝试失败 -> 第 1 次重试失败 -> 第 2 次重试成功时最终 ``step.retries == 2``！）：
                 * 更新步骤状态为 ``StepStatus.RUNNING``；
                 * 调用 ``result = handler(context)``：
                   - 成功：``update_step(..., StepStatus.COMPLETED, retries=attempt_retries, output=result, error=None)``，
                     将结果写入 ``context["outputs"][step.name] = result`` 并跳出当前步骤循环；
                   - 捕获 ``TransientTaskError as exc``：
                     · 若 ``attempt_retries < max_retries``：``attempt_retries += 1``，持久化重试计数与错误，
                       调用 ``time.sleep(compute_backoff_delay(attempt_retries, base_delay=self.base_delay, max_delay=self.max_delay))`` 后继续重试；
                     · 若已达上限：标记步骤 ``StepStatus.FAILED`` 与任务 ``TaskStatus.FAILED``（记录 ``str(exc)``），
                       立即返回最新的 ``self.store.get_task(task_id)``；
                   - 捕获 ``PermanentTaskError`` 或其他非预期 ``Exception as exc``：
                     · **立刻 Fail Fast（不重试）**，标记步骤与任务为 ``FAILED``（保持 ``retries=attempt_retries``，
                       确保首次即遇永久错误时 ``retries == 0``），立即返回最新 ``TaskRecord``。
            5. 全部步骤完成后，更新任务状态为 ``TaskStatus.COMPLETED``（``error=None``）并返回最新 ``TaskRecord``。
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

        print("🎉 Day 47 任务持久化、错误分类与断点恢复 4 大场景全部通过！")
    finally:
        store.close()


if __name__ == "__main__":
    try:
        _run_self_check()
    except NotImplementedError as exc:
        print(f"尚未完成全部练习：{exc}")
        print("请打开 task_recovery.py，完成所有 `# TODO:` 后再次运行。")
