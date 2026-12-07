# Day 9 学习笔记｜12 月 1 日：继承、组合与特殊方法

## 1. 今日学会的核心知识点

- **继承与 `super()` 的作用**：子类（如 `UrgentTask(Task)`）可以复用父类的属性和方法，并在其基础上扩展新属性（`deadline`）或重写方法（`format_display()`）。在子类中调用 `super().__init__(...)` 或 `super().format_display()` 可以复用父类逻辑，避免重复写代码；注意 `super()` 会自动绑定 `self`，调用时**不要**再手动传 `self`。
- **什么时候用继承，什么时候用组合**：
  - **继承（is-a）**：表示“是一种”的关系，例如 `UrgentTask` **是一种** `Task`，适合扩展或定制父类行为。
  - **组合（has-a）**：表示“有一个/包含”的关系，例如 `TaskManager` **管理** `User` 和 `Task`、`Task` **关联**一个负责人 `User`。大多数情况下优先用组合，耦合度更低、更灵活。
- **`__str__` 与 `__repr__` 的区别**：
  - `__str__` 面向**用户**，`print(obj)` 或 `str(obj)` 时触发，强调易读性（如 `'Alice (lead)'`、任务展示文本）。
  - `__repr__` 面向**开发者调试**，在列表打印 `[alice, bob]` 或 `repr(obj)` 时触发，应清晰表达对象的构造信息（如 `User(username='Alice', role='lead')`）。
  - 类似地，实现 `__len__` 可以让自定义容器对象支持 `len(manager)`。
- **什么是多态**：不同子类的对象实现了同名方法（如 `Task.format_display()` 和 `UrgentTask.format_display()`），调用方（如 `TaskManager.render_all_tasks()`）不需要用 `isinstance` 区分具体类型，直接统一调用 `t.format_display()` 就能得到各自对应的展示效果。

## 2. 仍然模糊 / 卡壳的地方

- 创建对象时容易误写成 `ClassName.__init__(...)`，牢记：**实例化对象直接调用类名 `User(...)` / `Task(...)`**，`__init__` 由 Python 自动调用且返回 `None`；同样，`super().__init__(...)` 也不用手动传 `self`。
- 组合关系里对象和字符串的边界容易混：在 `create_task` 里要传 `User` 实例而不是 `username` 字符串；在 `get_tasks_by_user` 遍历任务时，要检查每个任务自身的属性 `t.assignee`，而不是循环外部的变量。
- 细节校验（如允许 `assignee=None`、字符串空格格式、方法名拼写与 `return` 返回值）还需要多加留意。

## 3. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| `AttributeError: 'str' object has no attribute 'username'` | `TaskManager.register_user()` 创建用户时 | 写成了 `User.__init__(username, role)`，导致字符串 `username` 被错位传给了 `self` | 改为直接调用类名实例化：`User(username, role)`，并改用字典赋值 `self._users[username] = new_user` |
| `AssertionError: User.__str__ 不符合预期: Alice(lead)` | 自测校验 `str(alice)` 时 | 返回字符串 `f"{self.username}({self.role})"` 漏掉了括号前的空格 | 改为 `f"{self.username} ({self.role})"` |
| `TypeError` | `create_task()` 创建任务时 | 一是把字符串 `username` 直接传给了 `Task` 的 `assignee`；二是 `Task.__init__` 对 `assignee=None` 也会触发 `raise TypeError` | 先用 `self.get_user(username)` 取出 `User` 对象再传入；`Task.__init__` 仅在 `assignee is not None and not isinstance(assignee, User)` 时抛出 `TypeError` |
| `TypeError: Task.__init__() takes from 3 to 5 positional arguments but 6 were given` | `UrgentTask.__init__()` 调用父类初始化时 | 写成了 `super().__init__(self, task_id, ...)`，`super()` 已自动绑定 `self`，手动再传导致参数多了一个 | 去掉多余的 `self`，改为 `super().__init__(task_id, title, assignee, done)` |
| `AssertionError`（`assert len(alice_tasks) == 2`） | `TaskManager.get_tasks_by_user()` 筛选任务时 | 循环中判断的是外部查出来的 `assignee` 而不是当前任务的 `t.assignee`，导致所有任务都被加入结果 | 改为判断 `if t.assignee is not None and t.assignee.username == username:` |

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day09): 完成继承、组合与特殊方法练习与学习笔记`）

## 5. 明日待办（Day 10：Python 常用高级特性）

- [ ] 复习列表/字典操作，准备学习推导式、lambda 和生成器
- [ ] 思考：如果要读取一个 10GB 的日志文件，`readlines()` 会发生什么？
