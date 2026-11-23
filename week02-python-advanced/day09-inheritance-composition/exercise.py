"""Day 9 练习：继承、组合与特殊方法（User、Task、UrgentTask、TaskManager）。

运行方式：
    python exercise.py

设计目标：
- 组合关系：TaskManager 组合管理 User 和 Task；Task 可关联一个负责人 User。
- 继承关系：UrgentTask 继承自 Task，使用 super() 复用初始化并重写展示方法。
- 特殊方法：实现 __str__、__repr__（以及 TaskManager.__len__）。
- 多态调用：TaskManager.render_all_tasks() 无需区分具体任务子类即可统一格式化输出。
"""


class User:
    """系统用户类。"""

    def __init__(self, username, role="member"):
        # TODO: 校验 username 去除首尾空白后不能为空（否则 raise ValueError）
        # TODO: 设置 self.username 和 self.role
        pass

    def __str__(self):
        """面向用户的展示，例如：'Alice (member)'。"""
        # TODO: 返回易读字符串
        raise NotImplementedError("请实现 User.__str__()")

    def __repr__(self):
        """面向开发者的调试展示，例如：User(username='Alice', role='member')。"""
        # TODO: 返回可清晰表达对象构造信息的字符串
        raise NotImplementedError("请实现 User.__repr__()")


class Task:
    """普通任务类。"""

    def __init__(self, task_id, title, assignee=None, done=False):
        # TODO: 校验 title 去除空白后非空
        # TODO: 如果 assignee 不为 None，校验 isinstance(assignee, User)，否则 raise TypeError
        # TODO: 初始化 self.task_id, self.title, self.assignee, self.done
        pass

    def assign_to(self, user):
        """将任务指派给指定用户。"""
        # TODO: 校验 user 是 User 实例，然后更新 self.assignee
        raise NotImplementedError("请实现 Task.assign_to()")

    def mark_done(self):
        """标记任务完成。"""
        # TODO: 更新 self.done = True
        pass

    def format_display(self):
        """返回任务展示文本，例如：
        '[ ] #1 编写文档 | 负责人: Alice' 或 '[✓] #1 编写文档 | 负责人: 未指派'
        """
        # TODO: 拼接状态符号、ID、标题和负责人名称
        raise NotImplementedError("请实现 Task.format_display()")

    def __str__(self):
        """默认直接复用 format_display() 的输出。"""
        # TODO: 返回 self.format_display()
        raise NotImplementedError("请实现 Task.__str__()")

    def __repr__(self):
        """例如：Task(task_id=1, title='编写文档', done=False)"""
        # TODO: 返回清晰的调试字符串
        raise NotImplementedError("请实现 Task.__repr__()")


class UrgentTask(Task):
    """紧急任务类（继承自 Task，新增 deadline 截止时间属性）。"""

    def __init__(self, task_id, title, deadline, assignee=None, done=False):
        # TODO: 使用 super().__init__(...) 初始化父类属性
        # TODO: 校验 deadline 去除空白后非空，并保存 self.deadline
        pass

    def format_display(self):
        """重写父类展示方法：在父类输出基础上增加紧急标签与截止时间。

        例如：'[URGENT | 截止: 2026-12-01 18:00] ' + super().format_display()
        """
        # TODO: 使用 super().format_display() 组合出紧急任务的展示文本
        raise NotImplementedError("请实现 UrgentTask.format_display()")

    def __repr__(self):
        """包含 deadline 的调试字符串。"""
        # TODO: 返回包含 task_id, title, deadline, done 的调试字符串
        raise NotImplementedError("请实现 UrgentTask.__repr__()")


class TaskManager:
    """任务管理器：通过组合关系管理 User 和 Task。"""

    def __init__(self):
        # TODO: 初始化：
        #   - self._users = {}   # key: username, value: User
        #   - self._tasks = []   # list[Task]
        #   - self._next_id = 1
        pass

    def register_user(self, username, role="member"):
        """注册新用户并返回 User 对象；若用户名已存在则抛出 ValueError。"""
        # TODO: 检查重名 -> 创建 User -> 存入 self._users -> 返回该用户
        raise NotImplementedError("请实现 TaskManager.register_user()")

    def get_user(self, username):
        """根据用户名查找用户，找不到返回 None。"""
        # TODO: 从 self._users 获取用户
        raise NotImplementedError("请实现 TaskManager.get_user()")

    def create_task(self, title, username=None, deadline=None):
        """创建任务并加入管理器。

        规则：
        - 如果传了 username，先通过 get_user 查找；找不到则 raise ValueError(f"用户不存在: {username}")
        - 如果传了 deadline，创建 UrgentTask；否则创建普通 Task
        - 自增 self._next_id，加入 self._tasks 并返回新建的任务对象
        """
        # TODO: 实现任务创建逻辑
        raise NotImplementedError("请实现 TaskManager.create_task()")

    def get_tasks_by_user(self, username):
        """返回指派给指定用户名的所有任务列表。"""
        # TODO: 筛选出 assignee 不为 None 且 assignee.username == username 的任务
        raise NotImplementedError("请实现 TaskManager.get_tasks_by_user()")

    def render_all_tasks(self):
        """利用多态，统一调用每个任务的 format_display() 并返回字符串列表。"""
        # TODO: 不要使用 isinstance 判断子类，直接统一调用 format_display()
        raise NotImplementedError("请实现 TaskManager.render_all_tasks()")

    def __len__(self):
        """支持 len(manager) 返回当前任务总数。"""
        # TODO: 返回 self._tasks 的长度
        raise NotImplementedError("请实现 TaskManager.__len__()")


def run_self_tests():
    """运行自测，验证继承、组合、特殊方法和多态。"""
    manager = TaskManager()

    # 1. 注册用户与 __str__ / __repr__
    alice = manager.register_user("Alice", role="lead")
    bob = manager.register_user("Bob")
    assert str(alice) == "Alice (lead)", f"User.__str__ 不符合预期: {str(alice)}"
    assert "Alice" in repr(alice) and "User(" in repr(alice)

    try:
        manager.register_user("Alice")
        raise AssertionError("重复用户名应抛出 ValueError")
    except ValueError:
        pass

    # 2. 组合与继承创建任务
    t1 = manager.create_task("设计数据模型", username="Alice")
    t2 = manager.create_task("修复线上登录 Bug", username="Bob", deadline="2026-12-01 18:00")
    t3 = manager.create_task("整理周报")

    assert isinstance(t1, Task) and not isinstance(t1, UrgentTask)
    assert isinstance(t2, UrgentTask) and isinstance(t2, Task)
    assert len(manager) == 3

    # 3. 任务状态与按用户过滤
    t1.mark_done()
    t3.assign_to(alice)
    alice_tasks = manager.get_tasks_by_user("Alice")
    assert len(alice_tasks) == 2

    # 4. 多态输出检查
    lines = manager.render_all_tasks()
    assert len(lines) == 3
    assert "URGENT" in lines[1] and "2026-12-01 18:00" in lines[1]
    assert "Alice" in lines[0]

    # 5. 错误参数校验
    try:
        manager.create_task("无效负责人", username="Nobody")
        raise AssertionError("不存在的用户名应抛出 ValueError")
    except ValueError:
        pass

    print("=== 所有任务展示（多态效果） ===")
    for line in lines:
        print(" ", line)
    print("\n=== 列表调试输出（__repr__ 效果） ===")
    print(" ", [alice, bob])
    print(" ", [t1, t2])
    print("\n全部自测通过！你已经掌握了继承、组合与特殊方法。")


if __name__ == "__main__":
    run_self_tests()
