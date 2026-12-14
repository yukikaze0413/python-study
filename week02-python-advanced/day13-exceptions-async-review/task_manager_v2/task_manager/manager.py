"""任务管理器业务服务模块：组合管理 User/Task 对象并委托 storage 模块完成持久化。

本模块不包含任何 `input()` 或终端菜单逻辑，所有业务错误均通过自定义异常向上传播。
"""

import logging

from .exceptions import InvalidTaskError, StorageError, TaskNotFoundError
from .models import PRIORITY_WEIGHT, VALID_PRIORITIES, Task, UrgentTask, User
from .storage import load_tasks_data, save_tasks_data
from .utils import send_all_reminders, timer

logger = logging.getLogger(__name__)


class TaskManager:
    """多文件任务管理器核心服务类。"""

    VALID_PRIORITIES = VALID_PRIORITIES

    def __init__(self, filepath="tasks_v2.json"):
        self.filepath = filepath
        self._tasks = []
        self._users = {}
        self._next_id = 1
        self.last_load_error = None
        self.load()

    def register_user(self, username, role="member"):
        """注册或获取用户实例（组合关系）。"""
        user = User(username=username, role=role)
        self._users[user.username] = user
        return user

    def get_user(self, username):
        """按用户名查找已注册用户；未注册时抛出 `InvalidTaskError`。"""
        if username not in self._users:
            raise InvalidTaskError(f"用户不存在: {username}")
        return self._users[username]

    @timer
    def load(self):
        """从持久化文件恢复任务列表；遇到损坏 JSON 时记录错误并优雅降级为空列表。"""
        self._tasks = []
        self.last_load_error = None

        try:
            raw_list = load_tasks_data(self.filepath)
        except StorageError as err:
            logger.warning("读取任务文件失败，已优雅降级为空列表: %s", err)
            self.last_load_error = str(err)
            self._next_id = 1
            return False

        for item in raw_list:
            try:
                task = Task.from_dict(item)
            except InvalidTaskError as err:
                logger.warning("跳过损坏的任务条目 %r: %s", item, err)
                continue
            self._tasks.append(task)
            if task.assignee is not None:
                self._users[task.assignee.username] = task.assignee

        self._next_id = max((t.task_id for t in self._tasks), default=0) + 1
        return True

    @timer
    def save(self):
        """将当前所有任务序列化后写入 JSON 文件。"""
        data = [task.to_dict() for task in self._tasks]
        save_tasks_data(self.filepath, data)

    def _resolve_assignee(self, assignee):
        """将可选的 `User` 或用户名字符串解析为 `User` 对象。"""
        if assignee is None:
            return None
        if isinstance(assignee, User):
            self._users[assignee.username] = assignee
            return assignee
        if isinstance(assignee, str):
            cleaned = assignee.strip()
            if not cleaned:
                return None
            return self._users.get(cleaned) or self.register_user(cleaned)
        raise InvalidTaskError("任务负责人必须是 User 实例、用户名字符串或 None")

    def add_task(self, title, priority="medium", assignee=None, deadline=None):
        """新增普通任务或紧急任务（传入 `deadline` 时创建 `UrgentTask`）并持久化。"""
        user_obj = self._resolve_assignee(assignee)
        if deadline is not None:
            task = UrgentTask(
                task_id=self._next_id,
                title=title,
                deadline=deadline,
                priority=priority,
                assignee=user_obj,
            )
        else:
            task = Task(
                task_id=self._next_id,
                title=title,
                priority=priority,
                assignee=user_obj,
            )

        self._tasks.append(task)
        self._next_id += 1
        self.save()
        logger.info("新增任务 #%d: %s", task.task_id, task.title)
        return task

    def add_urgent_task(self, title, deadline, priority="high", assignee=None):
        """新增带截止时间的紧急任务。"""
        return self.add_task(
            title=title,
            priority=priority,
            assignee=assignee,
            deadline=deadline,
        )

    def get_task(self, task_id):
        """按 ID 查询单条任务，不存在时抛出 `TaskNotFoundError`。"""
        for task in self._tasks:
            if task.task_id == task_id:
                return task
        raise TaskNotFoundError(task_id)

    def list_tasks(self, only_pending=False, sort_by_priority=False):
        """返回任务副本列表；支持仅看未完成及按优先级降序（高->中->低）排序。"""
        tasks = [t for t in self._tasks if not t.done] if only_pending else list(self._tasks)
        if sort_by_priority:
            tasks = sorted(
                tasks,
                key=lambda t: (-PRIORITY_WEIGHT.get(t.priority, 0), t.task_id),
            )
        return tasks

    def filter_tasks(self, keyword=None, priority=None, only_pending=False):
        """按关键词、优先级与完成状态组合筛选任务。"""
        if priority is not None and priority not in self.VALID_PRIORITIES:
            allowed = ", ".join(self.VALID_PRIORITIES)
            raise InvalidTaskError(f"非法优先级 {priority!r}，可选值：{allowed}")

        kw = keyword.strip().lower() if isinstance(keyword, str) and keyword.strip() else None
        return [
            t
            for t in self._tasks
            if (not only_pending or not t.done)
            and (priority is None or t.priority == priority)
            and (kw is None or kw in t.title.lower())
        ]

    def complete_task(self, task_id):
        """将指定 ID 的任务标记为已完成并保存；不存在时抛出 `TaskNotFoundError`。"""
        task = self.get_task(task_id)
        task.mark_done()
        self.save()
        logger.info("完成任务 #%d", task_id)
        return task

    def delete_task(self, task_id):
        """删除指定 ID 的任务并保存；不存在时抛出 `TaskNotFoundError`。"""
        for idx, task in enumerate(self._tasks):
            if task.task_id == task_id:
                removed = self._tasks.pop(idx)
                self.save()
                logger.info("删除任务 #%d", task_id)
                return removed
        raise TaskNotFoundError(task_id)

    def iter_pending_tasks(self):
        """惰性产出所有未完成任务（生成器）。"""
        for task in self._tasks:
            if not task.done:
                yield task

    def get_summary(self):
        """统计当前任务数量与各优先级分布。"""
        total = len(self._tasks)
        done_count = sum(1 for t in self._tasks if t.done)
        urgent_count = sum(1 for t in self._tasks if isinstance(t, UrgentTask))
        by_priority = {
            level: sum(1 for t in self._tasks if t.priority == level)
            for level in self.VALID_PRIORITIES
        }
        return {
            "total": total,
            "done": done_count,
            "pending": total - done_count,
            "urgent": urgent_count,
            "by_priority": by_priority,
        }

    async def send_pending_reminders(self, delay=0.1):
        """并发为所有未完成任务发送异步提醒并返回结果列表。"""
        pending_titles = [task.title for task in self.iter_pending_tasks()]
        return await send_all_reminders(pending_titles, delay=delay)

    def __len__(self):
        return len(self._tasks)
