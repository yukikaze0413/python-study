r"""Day 61（第 12 周）动手练习：Research Agent 任务持久化与断点恢复 Repository 脚手架。

学习目标 / 业务背景：
    多步 Research Agent 一次运行可能持续数十秒甚至数分钟，如果仅把状态存在内存中，
    进程重启、Worker SIGTERM 或上游超时就会让已花费大量 Token 跑完的步骤全部作废。
    本练习基于 Repository（仓储）设计模式，实现研究任务主表（`research_tasks`）、
    步骤执行明细表（`task_steps`）和最终报告表（`research_reports`）的数据持久层，
    完整覆盖状态机校验、步骤幂等 Upsert、事务原子落库、分页历史查询以及断点恢复。

前置依赖与运行方式：
    1. 依赖：仅使用 Python 3.10+ 标准库（`sqlite3`、`json`、`uuid`、`datetime`、`dataclasses`），
       零外部依赖；其表结构、事务边界与 Repository 接口可直接平移至生产环境的 PostgreSQL + SQLAlchemy。
    2. 在 Windows PowerShell 中运行验收自测：
       python .\week12-research-agent-capstone\day61-db-task-repository\task_repository.py
       # 或进入本文件所在目录后运行：
       python .\task_repository.py

任务清单（按顺序完成 10 个 Repository 方法）：
    1. init_schema        —— 创建 3 张核心表（含主外键与唯一约束）及 2 个高频查询索引
    2. create_task        —— 生成 UUID 主键、JSON 序列化计划并写入 `pending` 初始任务
    3. get_task           —— 按 `task_id` 查询并反序列化为 `TaskRecord`（不存在抛 `TaskNotFoundError`）
    4. transition_status  —— 依据 `ALLOWED_TRANSITIONS` 状态机校验并更新任务状态
    5. record_step_result —— 事务内幂等 Upsert 单步记录，并同步推进主表进度与累加延迟
    6. get_task_steps     —— 按 `step_index` 升序返回任务的全部步骤记录
    7. get_resume_context —— 校验可恢复状态并聚合已完成步骤索引、已收集证据与剩余待执行步骤
    8. save_final_report  —— 原子事务内保存最终报告并将主任务流转为 `completed`
    9. get_report         —— 按 `task_id` 读取最终报告（未生成返回 `None`）
    10. list_user_tasks   —— 参数化 SQL 按创建时间倒序分页查询用户历史任务（支持可选状态过滤）

核心工具与函数参数速查（API Reference）：
    1. sqlite3.connect(database: str) -> sqlite3.Connection
       - 参数说明: `database=":memory:"` 创建纯内存临时数据库（单测极快）；传入文件路径则持久化到磁盘。
       - 常用配置:
         * `conn.row_factory = sqlite3.Row`: 使查询结果既支持下标访问也支持按列名访问（如 `row["task_id"]`）。
         * `conn.execute("PRAGMA foreign_keys = ON;")`: SQLite 默认关闭外键校验，必须显式开启。

    2. Connection.executescript(sql_script: str) -> sqlite3.Cursor
       - 作用: 一次性执行包含多条以 `;` 分隔的 SQL 语句脚本（适合 `init_schema` 批量建表和建索引）。
       - 注意事项: 执行前会自动提交当前挂起的事务，且不支持参数占位符（仅用于 DDL）。

    3. Connection.execute(sql: str, parameters: Sequence[Any] | Mapping[str, Any] = ()) -> sqlite3.Cursor
       - 作用: 执行单条参数化 SQL（占位符为 `?` 或 `:name`）。
       - 安全规范: **所有用户输入（`user_id`, `topic`, `status`, `task_id` 等）必须通过 `parameters` 传参，
         严禁使用 f-string 或 `%` 拼接 SQL 字符串，杜绝 SQL 注入！**
       - 单元素元组坑: 仅传 1 个 `?` 参数时必须写成 `(task_id,)`（末尾逗号不可省！）。

    4. `with self.conn:`（SQLite 事务上下文管理器）
       - 作用: 自动管理事务边界——代码块正常退出时自动执行 `COMMIT`，抛出任何异常时自动执行 `ROLLBACK`。
       - 适用场景: `record_step_result`（写步骤表 + 更新主表）、`save_final_report`（写报告表 + 完结主表）
         等必须“要么全成功、要么全回滚”的原子操作。

    5. Cursor.fetchone() -> sqlite3.Row | None  /  Cursor.fetchall() -> list[sqlite3.Row]
       - 返回值: `fetchone()` 查无记录时返回 `None`；`fetchall()` 查无记录时返回空列表 `[]`。

    6. SQLite 关键 SQL 语法与陷阱:
       - Upsert 语法（SQLite >= 3.24 与 PostgreSQL 通用）:
         `INSERT INTO task_steps (...) VALUES (...)`
         `ON CONFLICT(task_id, step_index) DO UPDATE SET status = excluded.status, ...`
         （`excluded` 代表本次待插入的新行，可精准覆盖旧记录而不触发自增 ID 重建外键冲突）。
       - 进度推进: `current_step_index = MAX(current_step_index, ?)`（SQLite 标量 `MAX(a, b)` 返回较大值，
         确保重跑早期步骤不会把主表进度倒退）。
       - 布尔值存储陷阱: SQLite 没有原生 BOOLEAN，实际以整数 `0`/`1` 存储；写入时可用 `int(is_trustworthy)`，
         读取映射 `ReportRecord` 时务必转为 `bool(row["is_trustworthy"])`！

    7. json.dumps(obj, *, ensure_ascii: bool = True) -> str  /  json.loads(s: str) -> Any
       - 建议传入 `ensure_ascii=False` 保留中文研究主题与证据文本可读性；读取 TEXT 列时调用 `json.loads(...)` 还原列表。

    8. uuid.uuid4() -> UUID
       - 用法: `str(uuid.uuid4())` 生成全局唯一字符串主键（用于 `task_id` 与 `report_id`）。

    9. utc_now_iso() -> str
       - 本模块已提供：基于 `datetime.now(timezone.utc).isoformat()` 生成 UTC ISO-8601 时间戳，
         支持直接按字符串做 `ORDER BY created_at DESC` 排序。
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

        Args:
            无。

        Returns:
            None。

        Raises:
            sqlite3.DatabaseError: 当 DDL 语法错误时抛出。

        实现步骤与边界条件:
            使用 `self.conn.executescript(...)` 幂等创建（`IF NOT EXISTS`）以下对象：
            1. `research_tasks` 表：
               `task_id TEXT PRIMARY KEY`, `user_id TEXT NOT NULL`, `topic TEXT NOT NULL`,
               `status TEXT NOT NULL`, `plan_json TEXT NOT NULL`,
               `current_step_index INTEGER NOT NULL DEFAULT 0`,
               `total_tokens INTEGER NOT NULL DEFAULT 0`,
               `estimated_cost_usd REAL NOT NULL DEFAULT 0.0`,
               `total_latency_ms REAL NOT NULL DEFAULT 0.0`,
               `error_message TEXT`, `created_at TEXT NOT NULL`, `updated_at TEXT NOT NULL`。
            2. `task_steps` 表：
               `id INTEGER PRIMARY KEY AUTOINCREMENT`,
               `task_id TEXT NOT NULL REFERENCES research_tasks(task_id) ON DELETE CASCADE`,
               `step_index INTEGER NOT NULL`, `sub_question TEXT NOT NULL`,
               `tool_name TEXT NOT NULL`, `status TEXT NOT NULL`, `evidence_json TEXT NOT NULL`,
               `retries INTEGER NOT NULL DEFAULT 0`, `latency_ms REAL NOT NULL DEFAULT 0.0`,
               `error_message TEXT`, `executed_at TEXT NOT NULL`,
               `UNIQUE(task_id, step_index)`。
            3. `research_reports` 表：
               `report_id TEXT PRIMARY KEY`,
               `task_id TEXT NOT NULL UNIQUE REFERENCES research_tasks(task_id) ON DELETE CASCADE`,
               `report_markdown TEXT NOT NULL`, `citations_json TEXT NOT NULL`,
               `citation_coverage REAL NOT NULL`, `is_trustworthy INTEGER NOT NULL`,
               `created_at TEXT NOT NULL`。
            4. 创建 2 个索引：
               - `idx_research_tasks_user_created ON research_tasks(user_id, created_at DESC)`
               - `idx_research_tasks_status ON research_tasks(status)`
        """
        # TODO: 使用 self.conn.executescript(...) 创建三张表与索引
        raise NotImplementedError("请实现 ResearchTaskRepository.init_schema")

    def create_task(
        self,
        user_id: str,
        topic: str,
        plan_steps: list[dict[str, Any]],
    ) -> TaskRecord:
        """创建新研究任务（初始状态为 'pending'）并返回 TaskRecord。

        Args:
            user_id (str): 发起研究任务的用户标识，如 `"intern_001"`。
            topic (str): 研究主题文本。
            plan_steps (list[dict[str, Any]]): Planner 生成的结构化研究步骤列表
                （每项约定包含 `"step_index"`、`"sub_question"` 等键）。

        Returns:
            TaskRecord: 新写入数据库的任务记录对象（`status == "pending"`，`current_step_index == 0`，
                `total_tokens == 0`，`estimated_cost_usd == 0.0`，`total_latency_ms == 0.0`，`error_message is None`）。

        Raises:
            sqlite3.DatabaseError: 数据库写入失败时抛出。

        实现步骤与边界条件:
            1. 生成 `task_id = str(uuid.uuid4())` 和 `now = utc_now_iso()`。
            2. 使用 `json.dumps(plan_steps, ensure_ascii=False)` 将计划序列化为 JSON 文本。
            3. 在 `with self.conn:` 事务中执行参数化 `INSERT INTO research_tasks (...) VALUES (?, ...)`。
            4. 直接构造并返回对应的 `TaskRecord`（或调用 `self.get_task(task_id)` 返回）。
        """
        # TODO: 生成 uuid4 task_id，序列化 plan_steps 为 JSON 写入 research_tasks，然后返回 TaskRecord
        raise NotImplementedError("请实现 ResearchTaskRepository.create_task")

    def get_task(self, task_id: str) -> TaskRecord:
        """按 task_id 查询任务；若不存在则抛出 TaskNotFoundError。

        Args:
            task_id (str): 目标研究任务的唯一 ID。

        Returns:
            TaskRecord: 反序列化后的完整任务实体（`plan_steps` 已从 `plan_json` 还原为 `list[dict]`）。

        Raises:
            TaskNotFoundError: 当 `research_tasks` 中不存在对应 `task_id` 时抛出。

        实现步骤与边界条件:
            1. 执行 `SELECT ... FROM research_tasks WHERE task_id = ?`，传参 `(task_id,)` 并调用 `.fetchone()`。
            2. 若返回 `None`，抛出 `TaskNotFoundError(f"Task not found: {task_id}")`。
            3. 将 `row` 映射为 `TaskRecord`，注意使用 `json.loads(row["plan_json"])` 还原 `plan_steps`。
               （可抽取一个私有辅助方法 `_row_to_task(row: sqlite3.Row) -> TaskRecord` 供 `get_task` 和 `list_user_tasks` 复用。）
        """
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

        Args:
            task_id (str): 要更新状态的任务 ID。
            new_status (str): 目标状态（合法集合参见 `ALLOWED_TRANSITIONS`）。
            error_message (str | None, optional): 状态流转附带的错误信息（如中断/失败原因）；
                当切回 `"running"` 且未传错误时，可将数据库中的 `error_message` 设为 `None`（即清空旧错）。

        Returns:
            TaskRecord: 状态更新后的最新任务记录。

        Raises:
            TaskNotFoundError: 当 `task_id` 不存在时抛出。
            InvalidStateTransitionError: 当 `new_status` 不在 `ALLOWED_TRANSITIONS[current_status]` 中时抛出
                （例如从 `"completed"` 转移到任何状态，或 `"pending"` 直接跳到 `"completed"`）。

        实现步骤与边界条件:
            1. 先调用 `task = self.get_task(task_id)` 读取当前任务（不存在时自动抛出 `TaskNotFoundError`）。
            2. 查表 `allowed = ALLOWED_TRANSITIONS.get(task.status, set())`，若 `new_status not in allowed`，
               抛出 `InvalidStateTransitionError`，在消息中写明 `task.status -> new_status`。
            3. 在 `with self.conn:` 事务中执行 `UPDATE research_tasks SET status = ?, error_message = ?, updated_at = ? WHERE task_id = ?`。
            4. 返回更新后的 `self.get_task(task_id)`。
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

        Args:
            task_id (str): 所属主任务 ID（必须已在 `research_tasks` 中存在，否则外键报错）。
            step_index (int): 步骤序号（从 1 开始）。
            sub_question (str): 本步骤对应的子问题文本。
            tool_name (str): 实际使用的工具名（如 `"local_rag"` / `"arxiv_search"`）。
            status (str): 步骤执行状态（如 `"success"` / `"failed"`）。
            evidence (list[str]): 本步骤检索到的证据文本列表（失败时通常为 `[]`）。
            retries (int, optional): 本步发生的重试次数，默认 `0`。
            latency_ms (float, optional): 本步耗时毫秒数，默认 `0.0`。
            error_message (str | None, optional): 失败原因，成功时通常为 `None`。

        Returns:
            StepLogRecord: 写入后的单步执行记录对象。

        Raises:
            TaskNotFoundError: 当 `task_id` 对应的主任务不存在时抛出（建议先校验任务存在）。
            sqlite3.IntegrityError: 违反外键等约束时抛出。

        实现步骤与边界条件:
            1. 校验主任务存在（如调用 `self.get_task(task_id)`），生成时间戳 `now = utc_now_iso()`
               并序列化 `evidence_json = json.dumps(evidence, ensure_ascii=False)`。
            2. 在**单个 `with self.conn:` 事务**中连续执行两条 SQL：
               - Upsert `task_steps`：
                 `INSERT INTO task_steps (...) VALUES (?, ...)`
                 `ON CONFLICT(task_id, step_index) DO UPDATE SET sub_question=excluded.sub_question, tool_name=excluded.tool_name, status=excluded.status, evidence_json=excluded.evidence_json, retries=excluded.retries, latency_ms=excluded.latency_ms, error_message=excluded.error_message, executed_at=excluded.executed_at`
               - 同步更新主表 `research_tasks`：
                 `UPDATE research_tasks SET current_step_index = MAX(current_step_index, ?), total_latency_ms = total_latency_ms + ?, updated_at = ? WHERE task_id = ?`
            3. 边界条件：同一步骤先 `failed` 再重试 `success` 时，数据库 `task_steps` 中仅保留 1 行最新记录，
               不会产生重复行，且 `error_message` 会被新写入的 `None` 正确覆盖。
        """
        # TODO: 实现步骤幂等写入与主表进度同步更新
        raise NotImplementedError("请实现 ResearchTaskRepository.record_step_result")

    def get_task_steps(self, task_id: str) -> list[StepLogRecord]:
        """按 step_index 升序返回某任务的所有步骤执行记录。

        Args:
            task_id (str): 目标研究任务 ID。

        Returns:
            list[StepLogRecord]: 按 `step_index ASC` 排序的步骤记录列表（若暂无记录返回 `[]`），
                每条记录的 `evidence` 字段已从 `evidence_json` 反序列化为 `list[str]`。

        Raises:
            TaskNotFoundError: 可选校验（也可直接按 `task_id` 查询；若任务不存在可先 `self.get_task(task_id)` 或返回空列表，
                自测均传入已创建任务）。

        实现步骤与边界条件:
            1. 执行 `SELECT ... FROM task_steps WHERE task_id = ? ORDER BY step_index ASC`。
            2. 遍历 `cursor.fetchall()`，将每行映射为 `StepLogRecord`，并使用 `json.loads(row["evidence_json"])`
               恢复 `evidence` 列表。
        """
        # TODO: 查询 task_steps 并映射为 StepLogRecord 列表
        raise NotImplementedError("请实现 ResearchTaskRepository.get_task_steps")

    def get_resume_context(self, task_id: str) -> ResumeContext:
        """构建断点恢复上下文。

        Args:
            task_id (str): 需要断点恢复的中断或失败任务 ID。

        Returns:
            ResumeContext: 恢复上下文快照，包含：
                - `task` (TaskRecord): 主任务记录；
                - `completed_step_indices` (set[int]): 所有 `status == "success"` 的步骤序号集合；
                - `collected_evidence` (list[str]): 按 `step_index` 升序汇总的已成功步骤证据文本；
                - `remaining_steps` (list[dict[str, Any]]): 从 `task.plan_steps` 中过滤掉已完成步骤后剩余的步骤列表。

        Raises:
            TaskNotFoundError: 任务不存在时抛出。
            InvalidStateTransitionError: 当任务状态既不是 `"interrupted"` 也不是 `"failed"`
                （例如 `"completed"`、`"pending"`、`"running"`）时抛出。

        实现步骤与边界条件:
            1. 调用 `task = self.get_task(task_id)`；检查 `if task.status not in {"interrupted", "failed"}:`
               则抛出 `InvalidStateTransitionError`。
            2. 调用 `steps = self.get_task_steps(task_id)`（已按 `step_index` 升序排列）：
               - 仅筛选 `step.status == "success"` 的记录（历史 `failed` 步骤不算完成，需重新执行！）；
               - 收集 `completed_step_indices = {s.step_index for s in steps if s.status == "success"}`；
               - 按步骤顺序执行 `collected_evidence.extend(s.evidence)`。
            3. 遍历 `task.plan_steps`，保留 `step["step_index"] not in completed_step_indices` 的项组成 `remaining_steps`。
            4. 组装并返回 `ResumeContext(...)`。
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

        Args:
            task_id (str): 目标研究任务 ID（当前必须处于 `"running"` 状态）。
            report_markdown (str): 最终研究报告的 Markdown 正文。
            citations (list[dict[str, Any]]): 结构化引用来源列表（将被 JSON 序列化写入 `citations_json`）。
            citation_coverage (float): 引用覆盖率指标（`0.0` ~ `1.0`）。
            is_trustworthy (bool): 引用核验是否通过可信度校验。
            total_tokens (int): 本次研究任务累计消耗的 Token 总数。
            estimated_cost_usd (float): 本次研究任务估算费用（美元）。

        Returns:
            ReportRecord: 已落库的最终报告实体对象。

        Raises:
            TaskNotFoundError: 当 `task_id` 不存在时抛出。
            InvalidStateTransitionError: 当主任务当前状态不允许转移到 `"completed"`
                （即 `"completed" not in ALLOWED_TRANSITIONS[task.status]`，必须为 `"running"`）时抛出。

        实现步骤与边界条件:
            1. 读取 `task = self.get_task(task_id)`，校验 `"completed" in ALLOWED_TRANSITIONS.get(task.status, set())`，
               否则抛出 `InvalidStateTransitionError`。
            2. 生成 `report_id = str(uuid.uuid4())`、`now = utc_now_iso()` 与 `citations_json = json.dumps(citations, ensure_ascii=False)`。
            3. 在**单个 `with self.conn:` 原子事务**中执行：
               - Upsert 写入 `research_reports`（利用 `ON CONFLICT(task_id) DO UPDATE SET ...`，确保同一任务重跑不会因 `UNIQUE(task_id)` 冲突报错，注意 `int(is_trustworthy)`）；
               - 更新 `research_tasks`：`SET status = 'completed', total_tokens = ?, estimated_cost_usd = ?, error_message = NULL, updated_at = ? WHERE task_id = ?`。
            4. 返回对应的 `ReportRecord`（或重新查询 `get_report(task_id)` 确保字段与数据库一致）。
        """
        # TODO: 实现原子事务落库报告与完结主任务逻辑
        raise NotImplementedError("请实现 ResearchTaskRepository.save_final_report")

    def get_report(self, task_id: str) -> ReportRecord | None:
        """按 task_id 获取最终报告；尚未生成时返回 None。

        Args:
            task_id (str): 目标研究任务 ID。

        Returns:
            ReportRecord | None: 若 `research_reports` 存在该任务报告则返回映射后的 `ReportRecord`
                （注意 `citations` 从 JSON 反序列化、`is_trustworthy` 转为 Python `bool`）；
                若尚未生成报告则返回 `None`。

        Raises:
            无。

        实现步骤与边界条件:
            1. 执行 `SELECT ... FROM research_reports WHERE task_id = ?` 并调用 `.fetchone()`。
            2. 若为 `None` 直接返回 `None`。
            3. 映射为 `ReportRecord`，特别注意 `bool(row["is_trustworthy"])`（SQLite 返回的是 `0`/`1` 整数）。
        """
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
        """按创建时间倒序分页查询用户历史任务（支持可选 status 过滤）。

        Args:
            user_id (str): 用户标识，用于隔离不同用户的历史任务。
            status (str | None, optional): 可选状态过滤条件（如 `"completed"` / `"failed"`）；
                为 `None` 时返回该用户的全部状态任务。
            limit (int, optional): 单页最大返回条数，默认 `20`。
            offset (int, optional): 分页偏移量，默认 `0`。

        Returns:
            list[TaskRecord]: 按 `created_at DESC` 排序的任务记录列表（无匹配时返回 `[]`）。

        Raises:
            sqlite3.DatabaseError: SQL 执行异常时抛出。

        实现步骤与边界条件:
            1. 使用固定 SQL 模板 + 参数列表（严禁把 `user_id`/`status` 直接拼接进 SQL 字符串！）：
               - 当 `status is None`：
                 `SELECT ... FROM research_tasks WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?`
                 参数 `(user_id, limit, offset)`。
               - 当 `status is not None`：
                 `SELECT ... FROM research_tasks WHERE user_id = ? AND status = ? ORDER BY created_at DESC LIMIT ? OFFSET ?`
                 参数 `(user_id, status, limit, offset)`。
            2. 遍历 `cursor.fetchall()`，将每行转换为 `TaskRecord` 列表返回。
        """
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
