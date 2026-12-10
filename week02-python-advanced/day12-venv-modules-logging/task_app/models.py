r"""Day 12（第 2 周）动手练习：核心业务模型模块（Task 与 TaskManager）。

学习目标 / 业务背景：
    实践“单一职责原则”与包内相对导入：
    - `Task` 专注封装单条任务的状态校验、字典序列化/反序列化以及可读字符串展示；
    - `TaskManager` 负责管理内存中的任务集合、分配自增 ID，并将底层 JSON 文件读写委托给同包的 `storage` 模块，
      不在本模块直接编写 `json.load` / `json.dump` 细节，从而保持清晰的层次边界。

前置依赖与运行方式（Windows PowerShell）：
    1. 仅使用 Python 标准库及同包模块 `.storage`（需先完成 `task_app/storage.py`）。
    2. 在 `day12-venv-modules-logging` 目录下运行集成自测：
       python main.py

任务清单：
    1. `Task` 类：实现 `__init__`、`mark_done`、`to_dict`、`from_dict`、`__str__`、`__repr__`。
    2. `TaskManager` 类：实现 `__init__`、`load`、`save`、`add_task`、`list_tasks`、
       `complete_task`、`delete_task`、`__len__`。

核心工具与函数参数速查（API Reference）：
    1. 相对导入：from .storage import load_tasks_data, save_tasks_data
       - 语法：`.` 表示当前包（`task_app`），避免硬编码顶层包名并保证依赖单向（`models -> storage`）。
       - 注意：含相对导入的模块不能直接 `python task_app/models.py` 运行，必须通过包入口（如 `python main.py`）导入。

    2. str.strip(chars: str | None = None) -> str
       - 参数：`chars` 默认为 `None`，去除字符串首尾所有空白字符（空格、`\t`、`\n`、`\r`）。
       - 返回：清洗后的新字符串（原字符串不可变）。

    3. isinstance(obj: object, class_or_tuple: type | tuple[type, ...]) -> bool
       - 参数：`obj` 为待检测对象；`class_or_tuple` 为类型或类型元组（如 `str`）。
       - 返回：对象是否为目标类或其子类实例。
       - 注意：校验 `title` 时先判断 `isinstance(title, str)` 可防止传入 `None` 或数字调用 `.strip()` 触发 `AttributeError`。

    4. dict.get(key: Hashable, default: Any = None) -> Any
       - 参数：`key` 为键名；`default` 为键不存在时的默认值。
       - 返回：对应值或 `default`（不会抛 `KeyError`）。
       - 用途：在 `Task.from_dict()` 中兼容缺省字段（如 `done` 默认 `False`、`priority` 默认 `"medium"`）。

    5. @classmethod 装饰器
       - 签名：在方法上方标注 `@classmethod`，首个参数约定命名为 `cls`（代表当前类或子类）。
       - 用途：实现工厂方法（如 `Task.from_dict(data)`），内部调用 `cls(...)` 返回新实例。

    6. max(iterable, *, default=...) -> Any
       - 参数：`iterable` 为可迭代对象（如生成器 `(t.task_id for t in self._tasks)`）；`default` 为空序列时的回退值。
       - 返回：最大值；若未传 `default` 且序列为空会抛出 `ValueError`。
       - 用途：计算 `self._next_id = max((t.task_id for t in self._tasks), default=0) + 1`。

    7. 魔术方法 `__str__`、`__repr__`、`__len__`
       - `__str__(self) -> str`：`print(obj)` 与 `str(obj)` 调用，面向终端用户，注重可读性。
       - `__repr__(self) -> str`：调试器、列表打印及 `repr(obj)` 调用，建议用 `{self.title!r}` 保留引号。
       - `__len__(self) -> int`：`len(manager)` 调用，必须返回非负整数 `int`。

    8. 异常抛出：raise ValueError(message)
       - 场景：当 `title` 非法（非字符串或去空白后为空）或 `priority` 不在 `VALID_PRIORITIES` 中时抛出。
       - 注意：`main.py` 的 CLI 会捕获 `ValueError` 并提示用户重新输入。
"""

from .storage import load_tasks_data, save_tasks_data


class Task:
    """表示一条任务记录，封装字段校验、状态流转与字典序列化逻辑。"""

    def __init__(self, task_id, title, done=False, priority="medium"):
        """初始化一条 Task 实例。

        Args:
            task_id (int): 任务唯一正整数标识（例如 1、2、3）。
            title (str): 任务标题，去除首尾空白后不能为空。
            done (bool, optional): 任务是否已完成，默认 False。
            priority (str, optional): 任务优先级（"low" / "medium" / "high"），默认 "medium"。

        Raises:
            ValueError: 当 `title` 不是字符串，或 `title.strip()` 为空字符串时抛出。

        实现步骤与边界条件:
            1. 校验 `isinstance(title, str)` 且 `title.strip()` 非空，否则抛出 `ValueError`。
            2. 保存清洗后的实例属性：`self.task_id = int(task_id)`、`self.title = title.strip()`、
               `self.done = bool(done)`、`self.priority = priority`。
        """
        # TODO: 校验 title 去除空白后非空，并初始化实例属性
        self.task_id = int(task_id)
        if not isinstance(title,str) or  not title.strip():
            raise ValueError
        self.title = title.strip()
        self.done = bool(done)
        self.priority = priority
    def mark_done(self):
        """将当前任务标记为已完成。

        Returns:
            None: 原地更新 `self.done = True`。

        实现步骤与边界条件:
            1. 将 `self.done` 赋值为 `True`（重复调用应保持幂等，不抛异常）。
        """
        # TODO: 更新 self.done = True
        self.done = True

    def to_dict(self):
        """将当前 Task 实例转换为可 JSON 序列化的基础字典。

        Returns:
            dict[str, object]: 包含 4 个固定键的字典，示例：
                {"task_id": 1, "title": "拆分为多模块", "done": False, "priority": "high"}

        实现步骤与边界条件:
            1. 返回新字典，键名必须严格与 `from_dict` 读取的键名一致：`task_id`、`title`、`done`、`priority`。
        """
        # TODO: 返回包含 task_id, title, done, priority 的字典
        d = {
            "task_id": self.task_id, 
            "title": self.title, 
            "done": self.done, 
            "priority": self.priority
        }
        return d

    @classmethod
    def from_dict(cls, data):
        """从字典反序列化构造 Task 对象。

        Args:
            data (dict): 包含任务字段的字典，至少包含 `"task_id"` 和 `"title"`，
                可选 `"done"`（默认 `False`）与 `"priority"`（默认 `"medium"`）。

        Returns:
            Task: 通过 `cls(...)` 构造的新任务实例。

        Raises:
            KeyError: 当缺少必需键 `"task_id"` 或 `"title"` 时可能抛出。
            ValueError: 当 `title` 校验不合法时由 `cls.__init__` 抛出。

        实现步骤与边界条件:
            1. 使用 `cls(task_id=data["task_id"], title=data["title"], done=data.get("done", False), priority=data.get("priority", "medium"))` 构造并返回。
            2. 使用 `cls(...)` 而非硬编码 `Task(...)`，确保未来子类继承时也能正确返回子类实例。
        """
        # TODO: 使用 cls(...) 还原 Task
        return cls(task_id=data["task_id"], title=data["title"], done=data.get("done", False), priority=data.get("priority", "medium"))
        

    def __str__(self):
        """返回面向用户的单行任务展示字符串。

        Returns:
            str: 格式为 `"[ ] #1 (high) 拆分为多模块"`（未完成）或
                `"[✓] #1 (high) 拆分为多模块"`（已完成）。

        实现步骤与边界条件:
            1. 根据 `self.done` 选择状态符号 `"✓"` 或 `" "`。
            2. 使用 f-string 拼接 `[状态] #{self.task_id} ({self.priority}) {self.title}`。
        """
        # TODO: 返回面向用户的展示字符串
        if self.done:
            return f"[✓] #{self.task_id} ({self.priority}) {self.title}"
        else:
            return f"[ ] #{self.task_id} ({self.priority}) {self.title}"


    def __repr__(self):
        """返回面向调试的官方字符串表示。

        Returns:
            str: 格式示例：
                `Task(task_id=1, title='拆分为多模块', done=False, priority='high')`

        实现步骤与边界条件:
            1. 对字符串字段使用 `!r` 转换符（如 `{self.title!r}`、`{self.priority!r}`）保留引号。
        """
        # TODO: 返回面向调试的字符串
        return f"Task(task_id={self.task_id}, title={self.title!r}, done={self.done}, priority={self.priority!r})"


class TaskManager:
    """任务管理器：组合管理 Task 对象，并委托 storage 模块负责读写文件。"""

    VALID_PRIORITIES = ("low", "medium", "high")

    def __init__(self, filepath="tasks_day12.json"):
        """初始化任务管理器并自动从 JSON 文件恢复历史任务。

        Args:
            filepath (str, optional): 任务持久化 JSON 文件路径，默认 `"tasks_day12.json"`。

        实现步骤与边界条件:
            1. 初始化实例属性：`self.filepath = filepath`、`self._tasks = []`、`self._next_id = 1`。
            2. 调用 `self.load()` 加载已有数据并同步 `self._next_id`。
        """
        # TODO: 初始化 self.filepath, self._tasks = [], self._next_id = 1
        # TODO: 调用 self.load() 加载数据
        self.filepath = filepath
        self._tasks = []
        self._next_id = 1
        self.load()

    def load(self):
        """调用 `storage.load_tasks_data()` 恢复任务列表并计算 `_next_id`。

        Returns:
            None: 原地更新 `self._tasks` 与 `self._next_id`。

        实现步骤与边界条件:
            1. 调用 `raw_list = load_tasks_data(self.filepath)` 读取字典列表。
            2. 将每条合法字典通过 `Task.from_dict(item)` 还原为 `Task` 对象并存入 `self._tasks`
               （可防御性跳过非字典或损坏条目，避免单条坏数据导致整体崩溃）。
            3. 更新 `self._next_id`：若 `self._tasks` 非空则为 `max(t.task_id for t in self._tasks) + 1`，否则为 `1`。
               这样可以保证重启后新增任务的 ID 不会与已有（或曾删除前最大）ID 冲突。
        """
        # TODO: 使用 load_tasks_data(self.filepath) 和 Task.from_dict() 还原 self._tasks
        # TODO: 更新 self._next_id（若列表非空则为 max(t.task_id ...) + 1，否则为 1）
        raw_list = load_tasks_data(self.filepath)
        for d in raw_list:
            self._tasks.append(Task.from_dict(d))
        if self._tasks :
            self._next_id = max(t.task_id for t in self._tasks)+1
        else:
            self._next_id = 1

    def save(self):
        """调用 `storage.save_tasks_data()` 将当前任务列表持久化到文件。

        Returns:
            None

        实现步骤与边界条件:
            1. 使用列表推导式 `[task.to_dict() for task in self._tasks]` 转为字典列表。
            2. 调用 `save_tasks_data(self.filepath, data)` 写入文件。
        """
        # TODO: 将 self._tasks 转为字典列表，调用 save_tasks_data(self.filepath, data)
        data = [task.to_dict() for task in self._tasks]
        save_tasks_data(self.filepath,data)

    def add_task(self, title, priority="medium"):
        """校验参数、创建新 Task、自动持久化并返回新任务。

        Args:
            title (str): 任务标题，去空白后不能为空。
            priority (str, optional): 优先级，必须在 `self.VALID_PRIORITIES` 中，默认 `"medium"`。

        Returns:
            Task: 新创建并已分配 `task_id` 的任务实例。

        Raises:
            ValueError: 当 `title` 非法或 `priority` 不在 `("low", "medium", "high")` 中时抛出。

        实现步骤与边界条件:
            1. 校验 `priority in self.VALID_PRIORITIES`，否则 `raise ValueError(...)`。
            2. 创建 `task = Task(task_id=self._next_id, title=title, priority=priority)`（由 `Task` 校验 `title`）。
            3. 将 `task` 追加到 `self._tasks`，自增 `self._next_id += 1`。
            4. 调用 `self.save()` 落盘后返回 `task`。
        """
        # TODO: 校验 title 与 priority -> 创建 Task -> 更新 _next_id -> save() -> 返回
        if not priority in self.VALID_PRIORITIES :
            raise ValueError
        task = Task(task_id=self._next_id,title=title,priority = priority)
        self._tasks.append(task)
        self._next_id +=1
        self.save()
        return task

    def list_tasks(self, only_pending=False):
        """返回任务列表；支持仅筛选未完成任务。

        Args:
            only_pending (bool, optional): 为 `True` 时仅返回 `done is False` 的任务；
                为 `False` 时返回全部任务。默认 `False`。

        Returns:
            list[Task]: 符合条件的任务新列表（返回浅拷贝列表，避免调用方误修改内部 `self._tasks`）。

        实现步骤与边界条件:
            1. 若 `only_pending` 为 `True`，返回 `[t for t in self._tasks if not t.done]`。
            2. 否则返回 `list(self._tasks)`。
        """
        # TODO: 返回符合条件的新列表
        if only_pending:
            return [t for t in self._tasks if not t.done]
        else:
            return list(self._tasks)

    def complete_task(self, task_id):
        """完成指定 ID 的任务并保存。

        Args:
            task_id (int): 要标记完成的目标任务 ID。

        Returns:
            bool: 找到并完成任务返回 `True`；找不到对应 ID 返回 `False`。

        实现步骤与边界条件:
            1. 遍历 `self._tasks` 查找 `task.task_id == task_id` 的任务。
            2. 找到后调用 `task.mark_done()` 和 `self.save()`，立即返回 `True`。
            3. 遍历结束仍未找到时返回 `False`（不抛异常，也不必重复写文件）。
        """
        # TODO: 查找任务 -> mark_done() -> save()
        for d in self._tasks:
            if d.task_id == task_id:
                d.mark_done()
                self.save()
                return True
        return False

    def delete_task(self, task_id):
        """删除指定 ID 的任务并保存。

        Args:
            task_id (int): 要删除的目标任务 ID。

        Returns:
            bool: 找到并删除成功返回 `True`；找不到对应 ID 返回 `False`。

        实现步骤与边界条件:
            1. 使用 `enumerate(self._tasks)` 查找 `task.task_id == task_id` 的下标。
            2. 找到后调用 `self._tasks.pop(idx)` 删除元素，调用 `self.save()`，返回 `True`。
            3. 注意不要删除后把 `_next_id` 调小，以免后续新增任务复用已删除的 ID。
            4. 找不到时返回 `False`。
        """
        # TODO: 查找并删除 -> save()
        for i,t in enumerate(self._tasks):
            if t.task_id == task_id:
                self._tasks.pop(i)
                self.save()
                return True
        return False

    def __len__(self):
        """返回当前管理器中的任务总数，支持 `len(manager)` 语法。

        Returns:
            int: 当前 `self._tasks` 中的任务条数。

        实现步骤与边界条件:
            1. 直接返回 `len(self._tasks)`。
        """
        # TODO: 返回 len(self._tasks)
        return len(self._tasks)
