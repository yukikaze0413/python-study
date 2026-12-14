"""领域模型模块：定义 User、Task 与 UrgentTask（支持继承、组合、多态与 JSON 序列化）。"""

from .exceptions import InvalidTaskError

VALID_PRIORITIES = ("low", "medium", "high")
PRIORITY_WEIGHT = {"high": 3, "medium": 2, "low": 1}


class User:
    """表示任务负责人。"""

    def __init__(self, username, role="member"):
        if not isinstance(username, str) or not username.strip():
            raise InvalidTaskError("用户名必须是非空字符串")
        if not isinstance(role, str) or not role.strip():
            raise InvalidTaskError("用户角色必须是非空字符串")

        self.username = username.strip()
        self.role = role.strip()

    def to_dict(self):
        return {"username": self.username, "role": self.role}

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict) or "username" not in data:
            raise InvalidTaskError("用户数据缺少必要字段 'username'")
        return cls(username=data["username"], role=data.get("role", "member"))

    def __str__(self):
        return f"{self.username} ({self.role})"

    def __repr__(self):
        return f"User(username={self.username!r}, role={self.role!r})"

    def __eq__(self, other):
        if not isinstance(other, User):
            return NotImplemented
        return self.username == other.username and self.role == other.role


class Task:
    """普通任务模型，封装基础字段校验、状态切换与字典序列化逻辑。"""

    VALID_PRIORITIES = VALID_PRIORITIES

    def __init__(self, task_id, title, done=False, priority="medium", assignee=None):
        if isinstance(task_id, bool) or not isinstance(task_id, int) or task_id <= 0:
            raise InvalidTaskError("任务 ID 必须是正整数")
        if not isinstance(title, str) or not title.strip():
            raise InvalidTaskError("任务标题不能为空")
        if priority not in self.VALID_PRIORITIES:
            allowed = ", ".join(self.VALID_PRIORITIES)
            raise InvalidTaskError(f"非法优先级 {priority!r}，可选值：{allowed}")
        if assignee is not None and not isinstance(assignee, User):
            raise InvalidTaskError("任务负责人必须是 User 实例或 None")

        self.task_id = task_id
        self.title = title.strip()
        self.done = bool(done)
        self.priority = priority
        self.assignee = assignee

    def mark_done(self):
        """将任务标记为已完成（幂等）。"""
        self.done = True

    def format_display(self):
        """统一多态展示入口。"""
        return str(self)

    def to_dict(self):
        """转换为可 JSON 序列化的字典，附带 `type` 字段以区分普通/紧急任务。"""
        return {
            "type": "normal",
            "task_id": self.task_id,
            "title": self.title,
            "done": self.done,
            "priority": self.priority,
            "assignee": self.assignee.to_dict() if self.assignee else None,
        }

    @classmethod
    def from_dict(cls, data):
        """从字典还原任务对象；当检测到紧急任务标识时自动还原为 `UrgentTask`。"""
        if not isinstance(data, dict):
            raise InvalidTaskError("任务数据必须是字典")
        if "task_id" not in data or "title" not in data:
            raise InvalidTaskError("任务数据缺少必要字段 'task_id' 或 'title'")

        if cls is Task and (data.get("type") == "urgent" or "deadline" in data):
            return UrgentTask.from_dict(data)

        raw_assignee = data.get("assignee")
        assignee = User.from_dict(raw_assignee) if raw_assignee else None
        return cls(
            task_id=data["task_id"],
            title=data["title"],
            done=data.get("done", False),
            priority=data.get("priority", "medium"),
            assignee=assignee,
        )

    def __str__(self):
        status = "✓" if self.done else " "
        assignee_text = f" @{self.assignee.username}" if self.assignee else ""
        return f"[{status}] #{self.task_id} ({self.priority}) {self.title}{assignee_text}"

    def __repr__(self):
        return (
            f"Task(task_id={self.task_id}, title={self.title!r}, done={self.done}, "
            f"priority={self.priority!r}, assignee={self.assignee!r})"
        )


class UrgentTask(Task):
    """紧急任务子类：在 `Task` 基础上扩展 `deadline` 截止时间与专属展示格式。"""

    def __init__(self, task_id, title, deadline, done=False, priority="high", assignee=None):
        if not isinstance(deadline, str) or not deadline.strip():
            raise InvalidTaskError("紧急任务的截止时间不能为空")
        super().__init__(
            task_id=task_id,
            title=title,
            done=done,
            priority=priority,
            assignee=assignee,
        )
        self.deadline = deadline.strip()

    def to_dict(self):
        data = super().to_dict()
        data["type"] = "urgent"
        data["deadline"] = self.deadline
        return data

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise InvalidTaskError("紧急任务数据必须是字典")
        if "task_id" not in data or "title" not in data or "deadline" not in data:
            raise InvalidTaskError("紧急任务数据缺少必要字段 'task_id'、'title' 或 'deadline'")

        raw_assignee = data.get("assignee")
        assignee = User.from_dict(raw_assignee) if raw_assignee else None
        return cls(
            task_id=data["task_id"],
            title=data["title"],
            deadline=data["deadline"],
            done=data.get("done", False),
            priority=data.get("priority", "high"),
            assignee=assignee,
        )

    def __str__(self):
        return f"[紧急] {super().__str__()} | 截止: {self.deadline}"

    def __repr__(self):
        return (
            f"UrgentTask(task_id={self.task_id}, title={self.title!r}, "
            f"deadline={self.deadline!r}, done={self.done}, "
            f"priority={self.priority!r}, assignee={self.assignee!r})"
        )
