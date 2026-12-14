"""Day 18（第 3 周）被测模块与迷你 TDD 练习：任务管理核心服务（TaskService）。

学习目标 / 业务背景：
    本模块采用纯 Python 标准库实现了一套完整的业务逻辑层（`TaskService`），包含增删改查、
    幂等完成、统计与 JSON 文件持久化，用作 `test_task_service.py` 的单元测试被测对象；
    同时在底部预留了 `search_tasks` 作为**迷你 TDD（测试驱动开发）**练习：
    先在测试文件中写出失败的红灯测试，再回到本文件完成最小实现使其变绿！

前置依赖与运行方式（Windows PowerShell，在 day18-pytest-api-testing 目录执行）：
    1. 本模块仅使用 Python 标准库；运行测试需安装 `pytest`：
       pip install pytest
    2. 运行单元测试：
       python -m pytest -v test_task_service.py

任务清单：
    1. 通读本模块的业务规则与异常契约（`InvalidTaskError`、`TaskNotFoundError`），供编写测试参考。
    2. 先在 `test_task_service.py` 中写完 `test_search_tasks` 并运行 `pytest` 观察红灯失败。
    3. 回到本文件实现 `TaskService.search_tasks(self, keyword: str) -> list[Task]`，再次运行 `pytest` 变绿！

核心工具与函数参数速查（API Reference）：
    1. @dataclasses.dataclass & dataclasses.field(default_factory=...) & dataclasses.asdict(obj)
       - `field(default_factory=list)`：为每个实例独立生成新列表，避免可变默认参数共享陷阱。
       - `field(default_factory=lambda: ...)`：在每次实例化时动态计算默认时间戳。
       - `asdict(task) -> dict[str, Any]`：递归将 dataclass 实例转换为普通字典，便于 `json.dumps` 序列化。

    2. datetime.now().isoformat(sep='T', timespec='auto') -> str
       - 参数：`timespec="seconds"` 精确到秒（去掉微秒，例如 `"2026-12-15T14:30:00"`）。

    3. pathlib.Path 文件与目录 I/O
       - `file_path.exists() -> bool`：判断文件是否存在。
       - `file_path.parent.mkdir(parents=True, exist_ok=True)`：递归创建父目录。
       - `file_path.write_text(data: str, encoding="utf-8") -> int`：以 UTF-8 覆写文本。
       - `file_path.read_text(encoding="utf-8") -> str`：以 UTF-8 读取文本。

    4. json.dumps(obj, *, ensure_ascii=False, indent=2) -> str / json.loads(s: str) -> Any
       - 异常：`json.loads` 遇到语法非法字符串时抛出 `json.JSONDecodeError`。

    5. 异常链：raise InvalidTaskError(...) from exc
       - 作用：将底层的 `json.JSONDecodeError` 或 `TypeError` 包装为业务层统一的 `InvalidTaskError`，
         同时保留原始异常上下文（`__cause__`）方便排错。

    6. 实现 `search_tasks` 常用内置函数
       - `keyword.strip().lower() -> str`：清洗并统一转小写以实现大小写不敏感搜索。
       - `sorted(self._tasks) -> list[int]`：按任务 ID 升序遍历（或直接遍历 `self.list_tasks()`）。
       - `any(keyword in tag.lower() for tag in task.tags) -> bool`：判断是否存在任一标签包含关键词（短路求值，简洁高效）。
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

PriorityLevel = Literal["low", "medium", "high"]
TaskStatus = Literal["todo", "done"]

VALID_PRIORITIES: set[str] = {"low", "medium", "high"}
VALID_STATUSES: set[str] = {"todo", "done"}


class TaskError(Exception):
    """任务服务自定义异常基类。"""


class InvalidTaskError(TaskError):
    """当任务输入参数不合法或持久化数据格式损坏时抛出。"""


class TaskNotFoundError(TaskError):
    """当按 ID 查询、更新或删除不存在的任务时抛出。"""


@dataclass
class Task:
    """单条任务数据对象。"""

    id: int
    title: str
    priority: PriorityLevel = "medium"
    status: TaskStatus = "todo"
    tags: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    completed_at: Optional[str] = None


class TaskService:
    """负责任务增删改查与 JSON 持久化的业务逻辑类。"""

    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id: int = 1

    def add_task(
        self,
        title: str,
        priority: PriorityLevel = "medium",
        tags: Optional[list[str]] = None,
    ) -> Task:
        """创建并保存一条新任务。

        校验规则：
        - title 去除首尾空白后不能为空，且长度不超过 100。
        - priority 必须在 {"low", "medium", "high"} 中。
        - tags 自动去空白、转小写并保序去重。
        """
        if not isinstance(title, str):
            raise InvalidTaskError("任务标题必须是字符串")

        cleaned_title = title.strip()
        if not cleaned_title:
            raise InvalidTaskError("任务标题不能为空")
        if len(cleaned_title) > 100:
            raise InvalidTaskError("任务标题长度不能超过 100 个字符")
        if priority not in VALID_PRIORITIES:
            raise InvalidTaskError(f"不支持的优先级: {priority}")

        cleaned_tags: list[str] = []
        for raw_tag in tags or []:
            tag = raw_tag.strip().lower()
            if tag and tag not in cleaned_tags:
                cleaned_tags.append(tag)

        task = Task(
            id=self._next_id,
            title=cleaned_title,
            priority=priority,
            tags=cleaned_tags,
        )
        self._tasks[task.id] = task
        self._next_id += 1
        return task

    def get_task(self, task_id: int) -> Task:
        """按 ID 获取任务；不存在时抛出 TaskNotFoundError。"""
        task = self._tasks.get(task_id)
        if task is None:
            raise TaskNotFoundError(f"找不到 ID={task_id} 的任务")
        return task

    def list_tasks(
        self,
        status: Optional[TaskStatus] = None,
        priority: Optional[PriorityLevel] = None,
    ) -> list[Task]:
        """按可选的 status 和 priority 过滤并返回按 ID 升序排列的任务列表。"""
        if status is not None and status not in VALID_STATUSES:
            raise InvalidTaskError(f"不支持的状态筛选: {status}")
        if priority is not None and priority not in VALID_PRIORITIES:
            raise InvalidTaskError(f"不支持的优先级筛选: {priority}")

        results: list[Task] = []
        for task_id in sorted(self._tasks):
            task = self._tasks[task_id]
            if status is not None and task.status != status:
                continue
            if priority is not None and task.priority != priority:
                continue
            results.append(task)
        return results

    def complete_task(self, task_id: int) -> Task:
        """将指定任务标记为已完成，并记录完成时间（重复完成保持幂等，不覆盖原完成时间）。"""
        task = self.get_task(task_id)
        if task.status != "done":
            task.status = "done"
            task.completed_at = datetime.now().isoformat(timespec="seconds")
        return task

    def delete_task(self, task_id: int) -> Task:
        """删除并返回指定任务；不存在时抛出 TaskNotFoundError。"""
        task = self.get_task(task_id)
        del self._tasks[task_id]
        return task

    def get_stats(self) -> dict[str, int]:
        """返回任务统计信息：total / todo / done。"""
        total = len(self._tasks)
        done = sum(1 for t in self._tasks.values() if t.status == "done")
        return {"total": total, "todo": total - done, "done": done}

    def save_to_json(self, file_path: Path) -> None:
        """将当前所有任务保存到指定 JSON 文件。"""
        payload = {
            "next_id": self._next_id,
            "tasks": [asdict(task) for task in self.list_tasks()],
        }
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def load_from_json(self, file_path: Path) -> int:
        """从 JSON 文件加载任务（覆盖当前内存数据），返回加载的任务条数。

        文件不存在或 JSON 结构损坏时抛出 InvalidTaskError。
        """
        if not file_path.exists():
            raise InvalidTaskError(f"数据文件不存在: {file_path}")

        try:
            raw = json.loads(file_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise InvalidTaskError(f"JSON 文件解析失败: {exc}") from exc

        if not isinstance(raw, dict) or not isinstance(raw.get("tasks"), list):
            raise InvalidTaskError("JSON 顶层结构缺少 tasks 列表")

        loaded: dict[int, Task] = {}
        max_id = 0
        for item in raw["tasks"]:
            try:
                task = Task(**item)
            except TypeError as exc:
                raise InvalidTaskError(f"任务字段格式不合法: {exc}") from exc
            loaded[task.id] = task
            max_id = max(max_id, task.id)

        self._tasks = loaded
        self._next_id = max(int(raw.get("next_id", max_id + 1)), max_id + 1)
        return len(self._tasks)

    def search_tasks(self, keyword: str) -> list[Task]:
        """按关键词不区分大小写搜索任务标题或标签，按 ID 升序返回匹配列表（迷你 TDD 练习）。

        Args:
            keyword (str): 搜索关键词字符串（可能包含前后空白或混合大小写）。

        Returns:
            list[Task]: 所有匹配的任务对象列表，按 `task.id` 升序排列；
                若 `keyword` 去空白后为空字符串或无任何匹配项，返回空列表 `[]`。

        Raises:
            无（非法空关键词直接返回 `[]`，不抛异常）。

        实现步骤与边界条件:
            1. 清洗关键词：`cleaned = keyword.strip().lower()`；若 `not cleaned`，立即返回 `[]`。
            2. 按 ID 升序遍历所有任务（可直接遍历 `self.list_tasks()` 或 `for task_id in sorted(self._tasks):`）。
            3. 匹配条件（满足其一即可）：
               - `cleaned in task.title.lower()`（标题忽略大小写包含关键词）；
               - `any(cleaned in tag.lower() for tag in task.tags)`（任一标签忽略大小写包含关键词）。
            4. 收集匹配任务并返回列表（每条任务即使标题和标签同时命中，也只应出现一次）。
        """
        # TODO: 先去 test_task_service.py 写完 test_search_tasks 测试，再回来这里实现！
        raise NotImplementedError("请完成 TaskService.search_tasks 的实现")
