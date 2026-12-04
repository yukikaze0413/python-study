# Day 8｜11 月 30 日：面向对象编程基础

## 当天应掌握

- 能创建类和实例。
- 能通过对象组织相关数据与方法。
- 理解 `class`、`__init__`、`self` 以及类属性与实例属性的区别。
- 理解“封装”的基本思想，并能将第 1 周的过程式任务管理器改写为面向对象版本。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习类与对象、`class`、`__init__`、实例属性和实例方法 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习封装、类属性与实例属性、`self` 的作用，动手写概念验证代码 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 在 `exercise.py` 中将任务管理器改写为面向对象版本并测试运行 |
| 14:45–15:15 | 30 分钟 | 总结类和对象的区别，填写 `notes.md`，完成今日 Git Commit |

---

## 核心知识精讲

### 1. 为什么需要面向对象编程（OOP）？

第 1 周写任务管理器时，你大概率是用一个 `tasks = []` 列表存很多字典（`{"id": 1, "title": "...", "done": False}`），再写一堆函数 `add_task(tasks, title)`、`complete_task(tasks, task_id)`。

当程序变大时，这种写法会出现两个明显痛点：
1. **数据散落、容易改错**：任何地方都可以直接 `task["stauts"] = True`（拼错键名程序也不会立刻报错）。
2. **数据和操作数据的函数是分离的**：每个函数都要把 `tasks` 列表传来传去，调用方需要记住一堆字典结构。

面向对象编程（Object-Oriented Programming，OOP）的核心思想很朴素：**把相关的数据（属性）和操作这些数据的行为（方法）打包在一起，形成“对象”。**

---

### 2. 类（Class）与对象（Object / Instance）

- **类（Class）**：相当于“设计图纸”或“模具”，定义了某类事物应该有哪些数据、能做什么操作。命名习惯采用 **大驼峰命名法（PascalCase）**，例如 `BankAccount`、`TaskManager`。
- **对象 / 实例（Instance）**：按照图纸真实造出来的个体。一个类可以创建出无数个彼此独立的对象。

```python
class CoffeeCup:
    """咖啡杯类（设计图纸）。"""

    def __init__(self, flavor, volume_ml=250):
        # __init__ 是初始化方法，在创建对象时自动执行
        self.flavor = flavor          # 实例属性
        self.volume_ml = volume_ml    # 实例属性
        self.remaining = volume_ml

    def drink(self, amount):
        """实例方法：操作当前对象自己的状态。"""
        if amount <= 0:
            print("喝的量必须大于 0")
            return
        if amount > self.remaining:
            amount = self.remaining
        self.remaining -= amount
        print(f"喝了 {amount}ml {self.flavor}，还剩 {self.remaining}ml")


# 根据类创建两个互不干扰的实例（对象）
cup1 = CoffeeCup("美式", 300)
cup2 = CoffeeCup("拿铁")

cup1.drink(100)  # 只减少 cup1 的 remaining，不影响 cup2
print("cup1 剩余：", cup1.remaining)  # 200
print("cup2 剩余：", cup2.remaining)  # 250
```

---

### 3. `self` 到底是什么？

很多初学者第一次看到每个方法第一个参数都要写 `self` 会觉得奇怪。其实机制非常简单：

当你调用 `cup1.drink(100)` 时，Python 在底层会把它自动翻译成：

```python
CoffeeCup.drink(cup1, 100)
```

- **`self` 就是“当前正在调用这个方法的那个实例对象本身”**。
- 在 `cup1.drink(100)` 中，`self` 指向 `cup1`；在 `cup2.drink(50)` 中，`self` 指向 `cup2`。
- 通过 `self.remaining`，方法才能准确读写属于当前对象的属性，而不会串到别的对象上。
- `self` 并不是 Python 关键字，而是全行业统一约定，**永远不要改成别的名字**。

---

### 4. 类属性 vs 实例属性

- **实例属性**：定义在 `__init__`（或其他实例方法）中，绑定在 `self` 上（如 `self.name`）。每个实例各自有一份独立数据。
- **类属性**：直接定义在 `class` 块内部、方法之外，归**整个类共享**。常用于保存默认值、常量、计数器等。

```python
class Student:
    school_name = "Python 训练营"  # 类属性：所有实例共享
    total_count = 0               # 类属性：统计创建了多少个学生

    def __init__(self, name):
        self.name = name          # 实例属性：每个学生独有
        Student.total_count += 1  # 修改类属性时建议用 类名.属性名


s1 = Student("Alice")
s2 = Student("Bob")

print(s1.school_name, s2.school_name)  # Python 训练营 Python 训练营
print("总人数：", Student.total_count)  # 2
```

> **关键区别（高频坑）**：
> 读取属性时，Python 会先找实例自身，找不到再去类里找；
> 但如果你写了 `s1.school_name = "新学校"`，Python **不会修改类属性**，而是在 `s1` 身上新建了一个同名实例属性遮蔽掉类属性！因此修改类属性请始终写 `Student.school_name = ...`。

---

### 5. 封装（Encapsulation）

封装有两层含义：
1. **数据与行为聚合**：把任务列表和增删改查方法都放进 `TaskManager`，外部不需要关心内部是用列表还是字典存的。
2. **隐藏内部细节、保护数据合法性**：通过方法提供受控的访问入口，防止外部随意乱改状态。

Python 没有强制的 `private` 关键字，而是采用命名约定：
- `_internal_attr`（单下划线前缀）：约定为“内部属性/方法”，提醒调用者**不要直接从外部修改**，应通过公开方法操作。
- `__secret_attr`（双下划线前缀）：触发名称改写（name mangling，变成 `_类名__secret_attr`），一般只在防止子类命名冲突时使用，日常开发中**单下划线 `_` 最常用**。

```python
class Wallet:
    def __init__(self, balance=0):
        self._balance = balance  # 单下划线表示内部状态

    def deposit(self, amount):
        if amount <= 0:
            raise ValueError("存款金额必须大于 0")
        self._balance += amount

    def get_balance(self):
        return self._balance
```

---

### 6. 类方法（`@classmethod`）与对象的“打包 / 拆包”（`to_dict` / `from_dict`）

在把对象保存到 JSON 文件、或从 JSON 文件读回内存时，你会遇到一个很常见的问题：**`json` 模块不认识自定义类**。

可以这样类比：
- **对象** = 一把已经组装好的椅子（能坐，也就是有各种方法可以调用）。
- **字典（`dict`）** = 拆开后的零件清单（`json` 模块认识它，能存进文件）。
- **`to_dict(self)`（打包）**：把对象变成字典，方便用 `json.dump()` 存进文件。
- **`from_dict(cls, data)`（拆包还原）**：把从 JSON 读出来的字典，重新组装成一个真正的对象。

#### 为什么 `from_dict` 不能写普通方法，而要加 `@classmethod`？

对比一下调用时机就明白了：
- 调用 `cup1.to_dict()` 时，**`cup1` 这个对象已经存在了**，所以它用普通实例方法，第一个参数是 `self`（代表 `cup1` 自己）。
- 调用 `from_dict` 时，**我们手里只有一个字典，对象还没造出来呢！** 既然还没有对象，就无法写 `某个对象.from_dict(data)`，而必须直接找**类（工厂/图纸）**来造：`CoffeeCup.from_dict(data)`。

这就是 **`@classmethod`（类方法）** 的作用：

| 对比项 | 实例方法（普通方法） | 类方法（`@classmethod`） |
|---|---|---|
| 装饰器 | 不需要 | 方法上一行写 `@classmethod` |
| 第一个参数 | `self`（当前**实例对象**） | `cls`（当前**类本身**，class 的缩写） |
| 调用方式 | `实例.方法名(...)`，如 `cup1.to_dict()` | `类名.方法名(...)`，如 `CoffeeCup.from_dict(data)` |
| 常见用途 | 操作某个具体对象的数据 | 提供“另一种创建对象的方式”（如从字典、字符串创建） |

#### 完整示例：给 `CoffeeCup` 加上 `to_dict` 和 `from_dict`

```python
import json


class CoffeeCup:
    def __init__(self, flavor, volume_ml=250, remaining=None):
        self.flavor = flavor
        self.volume_ml = volume_ml
        self.remaining = volume_ml if remaining is None else remaining

    def drink(self, amount):
        self.remaining = max(0, self.remaining - amount)

    def to_dict(self):
        """实例方法：把当前这杯咖啡（self）打包成字典。"""
        return {
            "flavor": self.flavor,
            "volume_ml": self.volume_ml,
            "remaining": self.remaining,
        }

    @classmethod
    def from_dict(cls, data):
        """类方法：根据字典 data，用 cls(...) 造出一个新的 CoffeeCup 对象。"""
        # 这里的 cls 就是 CoffeeCup 类本身
        # 调用 cls(...) 等价于调用 CoffeeCup(...)
        return cls(
            flavor=data["flavor"],
            volume_ml=data["volume_ml"],
            remaining=data.get("remaining"),
        )


# 1. 创建对象并喝掉 100ml
cup1 = CoffeeCup("美式", 300)
cup1.drink(100)

# 2. 存盘前：对象 -> 字典 -> JSON 字符串
cup_dict = cup1.to_dict()
json_text = json.dumps(cup_dict, ensure_ascii=False)
print("存进 JSON 的内容：", json_text)
# {"flavor": "美式", "volume_ml": 300, "remaining": 200}

# 3. 读盘后：JSON 字符串 -> 字典 -> 用 from_dict 还原成对象
loaded_dict = json.loads(json_text)
cup2 = CoffeeCup.from_dict(loaded_dict)

# 4. 还原出来的 cup2 是真正的 CoffeeCup 对象，可以继续调用方法！
print(type(cup2))        # <class '__main__.CoffeeCup'>
cup2.drink(50)
print(cup2.remaining)    # 150
```

> **一句话记住 `from_dict`**：
> 它就是给类开了一个**“凭字典造对象”的入口**。因为造对象之前还没有 `self`，所以用 `@classmethod` 接收类本身 `cls`，然后在里面 `return cls(...)` 把新对象造出来返回。

---

## 动手练习说明

请打开同目录下的 [exercise.py](exercise.py)，将第 1 周的任务管理器改写为面向对象版本。

### 需求规格

1. **`Task` 类**：表示单个任务。
   - 实例属性：`task_id`（整数）、`title`（字符串）、`done`（布尔值，默认 `False`）、`priority`（字符串，默认 `"medium"`，可选 `"low"` / `"medium"` / `"high"`）。
   - 方法：
     - `mark_done()`：将任务标记为已完成。
     - `to_dict()`：把当前任务转成字典，方便写入 JSON 文件。
     - `from_dict(data)`（可用 `@classmethod` 或普通辅助函数，脚手架中已给出签名提示）：从字典还原一个 `Task` 对象。
     - `summary()`：返回一行易读的任务摘要，如 `[✓] #1 (high) 复习 OOP`。
2. **`TaskManager` 类**：管理多个 `Task` 并负责 JSON 文件持久化。
   - 类属性：`VALID_PRIORITIES = ("low", "medium", "high")`。
   - 实例属性：`filepath`（JSON 文件路径）、`_tasks`（存放 `Task` 对象的列表）、`_next_id`（自增 ID）。
   - 方法：
     - `add_task(title, priority="medium")`：校验标题非空、优先级合法，创建 `Task`、加入列表、自动保存并返回新任务。
     - `list_tasks(show_all=True)`：返回全部任务或仅未完成任务。
     - `find_task(task_id)`：按 ID 查找任务，找不到返回 `None`。
     - `complete_task(task_id)`：标记指定任务完成并保存；找不到返回 `False`。
     - `delete_task(task_id)`：删除指定任务并保存；找不到返回 `False`。
     - `save()` / `load()`：将任务列表保存到 JSON 文件 / 从 JSON 文件恢复（文件不存在或内容损坏时妥善处理，不崩溃）。

### 边界情况提醒

- 空标题或纯空格标题（如 `"   "`）应该拒绝添加（抛出 `ValueError`）。
- 首次运行 JSON 文件不存在时，`load()` 不应报错，应初始化为空列表。
- 重新创建 `TaskManager` 加载已有文件后，`_next_id` 必须大于当前已有任务的最大 ID，避免 ID 冲突！

### 运行验证

```powershell
python exercise.py
```

---

## 常见坑与排错指南

1. **忘记在方法定义中写 `self`**
   - 报错：`TypeError: Task.mark_done() takes 0 positional arguments but 1 was given`
   - 原因：调用 `task.mark_done()` 时 Python 自动把 `task` 作为第一个参数传了进去，但方法签名忘了接 `self`。
   - 解决：所有实例方法的第一个参数都必须写 `self`。

2. **把可变对象（如 `[]` 或 `{}`）写成类属性并直接 `.append()`**
   - 症状：创建了两个 `TaskManager`，往第一个里加任务，第二个里居然也出现了！
   - 原因：类属性列表在所有实例间共享。
   - 解决：每个实例独立的数据（如 `self._tasks = []`）**必须放在 `__init__` 里初始化**。

3. **混淆 `self.title = title` 和局部变量 `title`**
   - 症状：`__init__` 里写了 `title = title.strip()` 却没赋值给 `self.title`，后续访问报错 `AttributeError: 'Task' object has no attribute 'title'`。
   - 解决：凡是对象需要长期记住的状态，都必须挂在 `self.xxx` 上。

4. **把 `Task` 对象直接传给 `json.dump()`**
   - 报错：`TypeError: Object of type Task is not JSON serializable`
   - 原因：标准库 `json` 只认识字典、列表、字符串、数字、布尔和 `None`，不认识自定义类。
   - 解决：先通过 `task.to_dict()` 把对象转换成字典列表再保存，加载时再用字典还原为 `Task` 对象。

---

## 自测问答（不看资料能讲出来才算过）

1. 类（Class）和对象（Object / Instance）有什么区别？请举一个生活中的类比和一个代码中的例子。
2. `__init__` 方法在什么时候被调用？它能不能有返回值（非 `None`）？
3. 为什么每个实例方法都要写 `self`？`obj.method(x)` 在 Python 内部等价于什么调用？
4. 类属性和实例属性的区别是什么？为什么不能把 `tasks = []` 定义为类属性？
5. 在任务管理器里，为什么推荐提供 `complete_task()` 方法而不是让外部代码直接修改 `manager._tasks`？
6. `@classmethod` 和普通实例方法有什么区别？为什么 `Task.from_dict(data)` 要写成类方法，其中的 `cls` 代表什么？

---

## 延伸阅读

- Python 官方教程 - 第 9 章 类：https://docs.python.org/3/tutorial/classes.html
- Python 官方文档 - `json` 模块：https://docs.python.org/3/library/json.html
