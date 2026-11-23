"""Day 20 综合工程练习：Pydantic + 自定义异常 + logging + 持久化 + 服务层端到端整合。

运行方式：
    pip install pydantic
    python exercise.py

工程整合检查清单（完成本文件并对照检查你自己的 Task Manager 仓库）：
- [ ] 输入边界全部经由 Pydantic v2 强类型校验
- [ ] 底层异常统一转换为清晰的领域自定义异常（保留 raise ... from exc 异常链）
- [ ] 文件持久化采用原子替换写入，防止写一半损坏旧数据
- [ ] 关键业务动作与异常路径均记录合适级别的 logging（无调试用 print）
- [ ] 顶层入口集中捕获领域异常并返回友好消息，不向终端直接抛未处理堆栈
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

# =============================================================================
# 1. 自定义异常体系（领域异常分层）
# =============================================================================


class TaskManagerError(Exception):
    """Task Manager 所有业务异常的基类。"""


class TaskValidationError(TaskManagerError):
    """输入参数或数据模型校验失败。"""


class TaskNotFoundError(TaskManagerError):
    """指定 ID 的任务不存在。"""


class TaskLimitExceededError(TaskManagerError):
    """任务数量超过允许上限。"""


class TaskStorageError(TaskManagerError):
    """持久化文件读写或反序列化失败。"""


# =============================================================================
# 2. Pydantic v2 数据模型层
# =============================================================================

PriorityLevel = Literal["low", "medium", "high"]
TaskStatus = Literal["todo", "done"]


class TaskInput(BaseModel):
    """创建任务的输入模型。"""

    title: str = Field(..., min_length=1, max_length=100)
    priority: PriorityLevel = Field(default="medium")
    tags: list[str] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("任务标题不能为空白字符")
        return cleaned

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        result: list[str] = []
        for tag in value:
            norm = tag.strip().lower()
            if norm and norm not in result:
                result.append(norm)
        return result


class TaskItem(TaskInput):
    """持久化与流转使用的完整任务实体。"""

    model_config = ConfigDict(validate_assignment=True)

    id: int = Field(..., ge=1)
    status: TaskStatus = Field(default="todo")
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = Field(default=None)


class TaskSnapshot(BaseModel):
    """写入 JSON 文件的顶层快照结构。"""

    next_id: int = Field(default=1, ge=1)
    tasks: list[TaskItem] = Field(default_factory=list)


# =============================================================================
# 3. 持久化存储层（JSON 原子读写 + 异常转换）
# =============================================================================


class JsonTaskStorage:
    """负责 TaskSnapshot 的 JSON 文件保存与加载。"""

    def __init__(self, file_path: Path, logger: logging.Logger) -> None:
        self.file_path = file_path
        self.logger = logger

    def load(self) -> TaskSnapshot:
        """从 file_path 加载任务快照。

        规则要求：
        - 如果 file_path 不存在：记录 INFO 日志并返回空的 `TaskSnapshot()`。
        - 如果文件存在：读取 UTF-8 文本并用 `TaskSnapshot.model_validate_json(...)` 解析。
        - 如果遇到 `OSError` 或 `ValidationError`：记录 ERROR/exception 日志，
          并抛出 `TaskStorageError(...) from exc`。

        # TODO: 实现 load 方法。
        """
        raise NotImplementedError("请完成 JsonTaskStorage.load")

    def save(self, snapshot: TaskSnapshot) -> None:
        """以原子替换方式将 TaskSnapshot 序列化并写入 file_path。

        规则要求：
        - 确保父目录存在：`self.file_path.parent.mkdir(parents=True, exist_ok=True)`
        - 先写入临时文件 `self.file_path.with_suffix(self.file_path.suffix + ".tmp")`
        - 再调用 `tmp_path.replace(self.file_path)` 原子替换目标文件
        - 若发生 `OSError`：记录 exception 日志并抛出 `TaskStorageError(...) from exc`
        - 成功后记录 DEBUG 日志（包含保存条数与路径）

        # TODO: 实现 save 方法。
        """
        raise NotImplementedError("请完成 JsonTaskStorage.save")


# =============================================================================
# 4. 核心业务服务层（依赖注入 Storage + Logger）
# =============================================================================


class EngineeringTaskService:
    """整合校验、业务规则、持久化与日志的任务服务。"""

    def __init__(
        self,
        storage: JsonTaskStorage,
        logger: logging.Logger,
        max_tasks: int = 100,
    ) -> None:
        self.storage = storage
        self.logger = logger
        self.max_tasks = max_tasks
        snapshot = self.storage.load()
        self._next_id: int = snapshot.next_id
        self._tasks: dict[int, TaskItem] = {t.id: t for t in snapshot.tasks}

    def _persist(self) -> None:
        """内部辅助方法：将当前内存状态同步落盘。"""
        snapshot = TaskSnapshot(
            next_id=self._next_id,
            tasks=[self._tasks[tid] for tid in sorted(self._tasks)],
        )
        self.storage.save(snapshot)

    def create_task(
        self,
        title: str,
        priority: str = "medium",
        tags: Optional[list[str]] = None,
    ) -> TaskItem:
        """创建任务并持久化。

        要求：
        1. 检查当前任务总数是否已达到 `self.max_tasks`，若是则记录 WARNING 并抛出 `TaskLimitExceededError`。
        2. 使用 `TaskInput(title=title, priority=priority, tags=tags or [])` 校验输入；
           捕获 Pydantic 的 `ValidationError`，记录 WARNING 并抛出 `TaskValidationError(...) from exc`。
        3. 构造 `TaskItem`（赋予 `id=self._next_id`），存入 `self._tasks`，自增 `self._next_id`，调用 `self._persist()`。
        4. 记录 INFO 日志（含 id、title、priority），返回新任务。

        # TODO: 实现 create_task 方法。
        """
        raise NotImplementedError("请完成 EngineeringTaskService.create_task")

    def complete_task(self, task_id: int) -> TaskItem:
        """将指定任务标记为已完成并持久化。

        要求：
        - task_id 不存在时：记录 WARNING 并抛出 `TaskNotFoundError`。
        - 未完成任务：更新 `status = "done"` 和 `completed_at = datetime.now()`，落盘并记录 INFO。
        - 已完成任务：保持幂等，记录 DEBUG 并直接返回。

        # TODO: 实现 complete_task 方法。
        """
        raise NotImplementedError("请完成 EngineeringTaskService.complete_task")

    def delete_task(self, task_id: int) -> TaskItem:
        """删除指定任务并持久化；不存在时记录 WARNING 并抛出 TaskNotFoundError。

        # TODO: 实现 delete_task 方法。
        """
        raise NotImplementedError("请完成 EngineeringTaskService.delete_task")

    def list_tasks(self, status: Optional[TaskStatus] = None) -> list[TaskItem]:
        """按 ID 升序返回任务列表，支持按 status 可选过滤。

        # TODO: 实现 list_tasks 方法。
        """
        raise NotImplementedError("请完成 EngineeringTaskService.list_tasks")


# =============================================================================
# 5. 顶层入口层（模拟 CLI 命令分发与统一异常兜底）
# =============================================================================


def dispatch_command(
    service: EngineeringTaskService,
    action: str,
    **kwargs: object,
) -> tuple[bool, str]:
    """统一执行命令，返回 `(是否成功, 面向用户的友好消息)`。

    支持的 action：
    - "add": 参数 title, priority(可选), tags(可选) -> 返回 (True, f"已创建任务 #{task.id}: {task.title}")
    - "done": 参数 task_id -> 返回 (True, f"已完成任务 #{task.id}: {task.title}")
    - "delete": 参数 task_id -> 返回 (True, f"已删除任务 #{task.id}: {task.title}")
    - "list": 参数 status(可选) -> 返回 (True, f"共 {len(tasks)} 条任务")
    - 其他未知 action -> 返回 (False, f"未知命令: {action}")

    异常处理要求：
    - 捕获 `TaskManagerError as exc` -> 返回 `(False, f"操作失败: {exc}")`（不向用户吐堆栈）
    - 捕获其他未预期 `Exception` -> 使用 `service.logger.exception(...)` 记录完整堆栈，
      返回 `(False, "发生系统内部错误，请查看日志文件")`

    # TODO: 实现 dispatch_command。
    """
    raise NotImplementedError("请完成 dispatch_command")


# =============================================================================
# 自测入口：完成 TODO 后运行 `python exercise.py` 验证完整闭环
# =============================================================================


def _build_demo_logger() -> logging.Logger:
    logger = logging.getLogger("day20_integration_demo")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s", "%H:%M:%S")
        )
        logger.addHandler(handler)
    return logger


def _run_integration_checks() -> None:
    print("开始运行 Day 20 综合工程自测...")
    logger = _build_demo_logger()
    data_file = Path(__file__).resolve().parent / "_tmp_day20_tasks.json"
    if data_file.exists():
        data_file.unlink()

    try:
        storage = JsonTaskStorage(data_file, logger)
        service = EngineeringTaskService(storage, logger, max_tasks=2)

        # 1. 通过入口层正常创建 2 条任务
        ok, msg = dispatch_command(service, "add", title="  整理项目结构  ", priority="high", tags=["Eng", "eng"])
        assert ok and "#1" in msg, msg
        ok, msg = dispatch_command(service, "add", title="补齐 pytest 测试", priority="medium")
        assert ok and "#2" in msg, msg

        # 2. 超出上限应被优雅拦截（返回 False，不崩溃）
        ok, msg = dispatch_command(service, "add", title="第 3 条任务")
        assert not ok and "操作失败" in msg, msg

        # 3. 非法输入（空标题）应转为 TaskValidationError 并被优雅拦截
        service_unlimited = EngineeringTaskService(storage, logger, max_tasks=10)
        ok, msg = dispatch_command(service_unlimited, "add", title="   ")
        assert not ok and "操作失败" in msg, msg

        # 4. 完成与重启重新加载验证持久化闭环
        ok, msg = dispatch_command(service_unlimited, "done", task_id=1)
        assert ok and "#1" in msg, msg

        reloaded_service = EngineeringTaskService(storage, logger, max_tasks=10)
        done_tasks = reloaded_service.list_tasks(status="done")
        todo_tasks = reloaded_service.list_tasks(status="todo")
        assert len(done_tasks) == 1 and done_tasks[0].id == 1
        assert len(todo_tasks) == 1 and todo_tasks[0].id == 2

        # 5. 删除不存在任务应被优雅拦截
        ok, msg = dispatch_command(reloaded_service, "delete", task_id=999)
        assert not ok and "操作失败" in msg, msg

        # 6. 删除真实存在的任务
        ok, msg = dispatch_command(reloaded_service, "delete", task_id=2)
        assert ok and len(reloaded_service.list_tasks()) == 1

        # 7. 模拟 JSON 文件损坏时的异常处理
        data_file.write_text("{corrupted-json", encoding="utf-8")
        try:
            JsonTaskStorage(data_file, logger).load()
        except TaskStorageError:
            pass
        else:
            raise AssertionError("损坏的 JSON 文件应抛出 TaskStorageError")

        print("\n恭喜！Day 20 综合工程闭环自测全部通过！")
    finally:
        if data_file.exists():
            data_file.unlink()


if __name__ == "__main__":
    _run_integration_checks()
