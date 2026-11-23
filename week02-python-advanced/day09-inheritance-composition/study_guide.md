# Day 9｜12 月 1 日：继承、组合与特殊方法

## 当天应掌握

- 能设计简单的多类协作程序（`User`、`Task`、`TaskManager`）。
- 掌握继承、方法重写（override）和 `super()` 的正确用法。
- 理解组合（Composition）关系，知道**什么时候应该使用组合而不是继承**。
- 掌握常用特殊方法 `__str__`、`__repr__`（以及简单理解多态）。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习继承、方法重写、`super()` |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习组合关系、`__str__`、`__repr__`，理解多态 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 在 `exercise.py` 中设计并实现 `User`、`Task`（含子类 `UrgentTask`）、`TaskManager` |
| 14:45–15:15 | 30 分钟 | 总结继承与组合的区别，填写 `notes.md`，完成今日 Git Commit |

---

## 核心知识精讲

### 1. 继承（Inheritance）、方法重写与 `super()`

当两个类之间存在明确的 **“是一种（is-a）”** 关系时，可以使用继承复用父类的属性和方法：
- 例如：`Dog` 是一种 `Animal`，`UrgentTask`（紧急任务）是一种 `Task`。

```python
class Notification:
    """父类（基类）：通用通知。"""

    def __init__(self, message):
        self.message = message

    def send(self):
        return f"[通知] {self.message}"


class EmailNotification(Notification):
    """子类：邮件通知（is-a Notification）。"""

    def __init__(self, message, recipient):
        super().__init__(message)  # 调用父类 __init__，避免重复初始化
        self.recipient = recipient

    def send(self):
        """方法重写（Override）：定制子类自己的发送行为。"""
        base_text = super().send()
        return f"{base_text} -> 发送至邮箱 {self.recipient}"


n1 = Notification("系统维护")
n2 = EmailNotification("账单已生成", "alice@example.com")
print(n1.send())  # [通知] 系统维护
print(n2.send())  # [通知] 账单已生成 -> 发送至邮箱 alice@example.com
```

要点：
- **方法重写（Override）**：子类定义与父类同名的方法，覆盖父类的默认实现。
- **`super()`**：在子类中调用父类的方法（最常用于 `__init__`），比硬编码 `Parent.__init__(self, ...)` 更安全、更符合 Python 规范。

---

### 2. 组合关系（Composition）：优先于继承的工程原则

当两个类之间是 **“有一个 / 包含（has-a）”** 关系时，**必须用组合，而不要用继承**！

思考一下：
- 汽车“有一个”发动机（`Car` has-a `Engine`）→ **组合**。如果让 `Car` 继承 `Engine` 就非常荒谬。
- 任务管理器“包含”多个用户和多个任务（`TaskManager` has-a list of `Task` & `User`）→ **组合**。
- 一条任务“关联”一个负责人（`Task` has-a `assignee: User`）→ **组合**。

```python
class Engine:
    def __init__(self, horsepower):
        self.horsepower = horsepower

    def start(self):
        return f"{self.horsepower} 马力发动机启动！"


class Car:
    def __init__(self, brand, engine):
        self.brand = brand
        self.engine = engine  # 组合：把另一个对象作为自己的属性

    def drive(self):
        return f"{self.brand}: {self.engine.start()}"


my_car = Car("小米 SU7", Engine(299))
print(my_car.drive())
```

> **工程黄金法则（面试高频）**：**“组合优于继承（Composition over Inheritance）”**。
> 继承会让父类和子类高度耦合（父类一改，所有子类都可能受影响）；而组合把职责拆成松耦合的积木块，替换和扩展都更灵活。只有真正满足 “is-a” 语义且行为可以安全替换时才使用继承。

---

### 3. 特殊方法（魔术方法 / Dunder Methods）：`__str__` 与 `__repr__`

Python 中双下划线包裹的方法（如 `__init__`、`__str__`、`__repr__`、`__len__`）被称为**特殊方法**，它们决定了你的对象如何与 Python 内置语法交互。

- **`__str__(self)`**：面向**最终用户**，追求清晰易读。在 `print(obj)` 或 `str(obj)` 时调用。
- **`__repr__(self)`**：面向**开发者调试**，追求准确无歧义（理想情况下能看出来怎么重新构造这个对象）。在交互式终端直接输入变量名、或打印包含该对象的列表 `[obj1, obj2]` 时调用。

```python
class Book:
    def __init__(self, title, author):
        self.title = title
        self.author = author

    def __str__(self):
        return f"《{self.title}》 - {self.author}"

    def __repr__(self):
        return f"Book(title={self.title!r}, author={self.author!r})"


b = Book("流畅的 Python", "Luciano Ramalho")
print(b)       # 调用 __str__  -> 《流畅的 Python》 - Luciano Ramalho
print([b])     # 列表内调用 __repr__ -> [Book(title='流畅的 Python', author='Luciano Ramalho')]
```

> 小技巧：`!r` 在 f-string 中表示对值调用 `repr()`，会自动给字符串加上引号，写 `__repr__` 时非常顺手。
> 如果只定义了 `__repr__` 没定义 `__str__`，`print(obj)` 会自动回退到 `__repr__`；但反过来不会。

---

### 4. 简单理解多态（Polymorphism）

多态的意思是：**不同类的对象只要提供相同名字的方法，调用方就可以用同一套代码统一处理它们，而无需关心具体是哪个子类**。

在 Python 中这被称为**鸭子类型（Duck Typing）**：“如果它走起来像鸭子、叫起来像鸭子，那它就可以当鸭子用。”

```python
def notify_all(notifications):
    """不关心里面是 Notification、EmailNotification 还是 SmsNotification，只要有 send() 就能调。"""
    for item in notifications:
        print(item.send())
```

在今天的练习中，`Task` 和 `UrgentTask(Task)` 都实现了 `format_display()`（和 `__str__`），`TaskManager` 在展示任务列表时不需要用 `if isinstance(...)` 写一堆分支，直接调用统一接口即可——这就是多态的优雅之处。

---

## 动手练习说明

请打开同目录下的 [exercise.py](exercise.py)，完成 `User`、`Task`、`UrgentTask` 和 `TaskManager` 四个类的多类协作设计：

### 类关系设计

```text
TaskManager
 ├── _users: dict[str, User]      (组合：管理多个用户)
 └── _tasks: list[Task]           (组合：管理多个任务，含普通 Task 和 UrgentTask)

Task
 └── assignee: User | None        (组合：任务可指派给某个用户)

UrgentTask(Task)                  (继承：紧急任务是一种特殊任务，新增 deadline 属性)
```

### 具体要求

1. **`User` 类**：
   - 属性：`username`、`role`（默认 `"member"`）。
   - 实现 `__str__`（如 `"Alice (member)"`）和 `__repr__`（如 `"User(username='Alice', role='member')"`）。
2. **`Task` 类**：
   - 属性：`task_id`、`title`、`assignee`（`User` 对象或 `None`）、`done`（默认 `False`）。
   - 方法：`assign_to(user)`（校验 `user` 必须是 `User` 实例）、`mark_done()`、`format_display()`、`__str__`、`__repr__`。
3. **`UrgentTask(Task)` 子类**：
   - 使用 `super().__init__(...)` 复用父类初始化，并新增 `deadline` 属性（例如 `"2026-12-01 18:00"`）。
   - 重写 `format_display()`：在普通任务展示基础上高亮 `[URGENT | 截止: ...]`。
   - 重写 `__repr__` 包含 `deadline`。
4. **`TaskManager` 类**：
   - 通过组合管理用户字典与任务列表：
     - `register_user(username, role="member")`：创建并保存 `User`（用户名重复时抛出 `ValueError`）。
     - `get_user(username)`：查找用户，不存在返回 `None`。
     - `create_task(title, username=None, deadline=None)`：如果传了 `username` 则绑定对应 `User`（用户不存在则抛 `ValueError`）；如果传了 `deadline` 则创建 `UrgentTask`，否则创建普通 `Task`。
     - `get_tasks_by_user(username)`：返回指派给该用户的所有任务。
     - `render_all_tasks()`：利用多态统一调用每个任务的 `format_display()`，返回字符串列表。
     - 实现 `__len__()` 返回当前任务总数（让 `len(manager)` 生效！）。

### 运行验证

```powershell
python exercise.py
```

---

## 常见坑与排错指南

1. **子类写了 `__init__` 却忘了调用 `super().__init__(...)`**
   - 报错：`AttributeError: 'UrgentTask' object has no attribute 'title'`
   - 原因：子类重写 `__init__` 会完全覆盖父类 `__init__`，不会自动执行父类代码。
   - 解决：在子类 `__init__` 第一行调用 `super().__init__(task_id, title, assignee=assignee, done=done)`。

2. **在 `__str__` 或 `__repr__` 中使用 `print()` 而不是 `return`**
   - 报错：`TypeError: __str__ returned non-string (type NoneType)`
   - 原因：`__str__` 和 `__repr__` **必须返回字符串**，不是用来直接打印的。

3. **在 `TaskManager` 里滥用继承，写成 `class TaskManager(Task):`**
   - 症状：概念彻底混乱——任务管理器既不是一条任务，也不该有 `title` 或 `done` 属性。
   - 解决：用组合，在 `TaskManager.__init__` 中持有 `self._tasks = []`。

4. **`isinstance(urgent_task, Task)` 返回 `True` 的理解偏差**
   - 说明：因为 `UrgentTask` 继承自 `Task`，所以 `isinstance(u, Task)` 为 `True`，`type(u) is Task` 为 `False`。做类型检查时通常优先用 `isinstance()` 以支持子类多态。

---

## 自测问答（不看资料能讲出来才算过）

1. 继承（is-a）和组合（has-a）的核心区别是什么？为什么工程上常说“组合优于继承”？
2. `super()` 的作用是什么？如果子类不重写 `__init__`，父类 `__init__` 会被调用吗？
3. `__str__` 和 `__repr__` 分别在什么场景下被 Python 调用？为什么打印一个包含对象的列表时看到的是 `__repr__`？
4. 什么是多态？在今天的 `Task` 和 `UrgentTask` 中，多态具体体现在哪一行代码？
5. 在 `TaskManager` 中，如果让你再加一种新任务类型 `RecurringTask`（周期任务），采用多态设计需要修改 `render_all_tasks()` 吗？

---

## 延伸阅读

- Python 官方文档 - 数据模型（特殊方法大全）：https://docs.python.org/3/reference/datamodel.html#special-method-names
- Python 官方教程 - 继承（9.5 节）：https://docs.python.org/3/tutorial/classes.html#inheritance
