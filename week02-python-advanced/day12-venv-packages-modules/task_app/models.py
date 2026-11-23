"""核心业务模型模块：定义 Task 和 TaskManager。

注意：
- 本模块通过相对导入复用同包下的 storage 模块进行数据持久化，
  不在本模块直接编写 json.load / json.dump 细节。
"""

from .storage import load_tasks_data, save_tasks_data


class Task:
    """表示一条任务记录。"""

    def __init__(self, task_id, title, done=False, priority="medium"):
        # TODO: 校验 title 去除空白后非空，并初始化实例属性
        pass

    def mark_done(self):
        """将任务标记为已完成。"""
        # TODO: 更新 self.done = True
        pass

    def to_dict(self):
        """转换为可 JSON 序列化的字典。"""
        # TODO: 返回包含 task_id, title, done, priority 的字典
        raise NotImplementedError("请实现 Task.to_dict()")

    @classmethod
    def from_dict(cls, data):
        """从字典反序列化构造 Task 对象。"""
        # TODO: 使用 cls(...) 还原 Task
        raise NotImplementedError("请实现 Task.from_dict()")

    def __str__(self):
        """例如：'[ ] #1 (high) 拆分为多模块' 或 '[✓] #1 (high) 拆分为多模块'。"""
        # TODO: 返回面向用户的展示字符串
        raise NotImplementedError("请实现 Task.__str__()")

    def __repr__(self):
        """例如：Task(task_id=1, title='拆分为多模块', done=False, priority='high')"""
        # TODO: 返回面向调试的字符串
        raise NotImplementedError("请实现 Task.__repr__()")


class TaskManager:
    """任务管理器：组合管理 Task 对象，并委托 storage 模块负责读写文件。"""

    VALID_PRIORITIES = ("low", "medium", "high")

    def __init__(self, filepath="tasks_day12.json"):
        # TODO: 初始化 self.filepath, self._tasks = [], self._next_id = 1
        # TODO: 调用 self.load() 加载数据
        pass

    def load(self):
        """调用 storage.load_tasks_data() 恢复任务列表并计算 _next_id。"""
        # TODO: 使用 load_tasks_data(self.filepath) 和 Task.from_dict() 还原 self._tasks
        # TODO: 更新 self._next_id（若列表非空则为 max(t.task_id ...) + 1，否则为 1）
        pass

    def save(self):
        """调用 storage.save_tasks_data() 将当前任务持久化。"""
        # TODO: 将 self._tasks 转为字典列表，调用 save_tasks_data(self.filepath, data)
        raise NotImplementedError("请实现 TaskManager.save()")

    def add_task(self, title, priority="medium"):
        """校验参数、创建 Task、自动保存并返回。"""
        # TODO: 校验 title 与 priority -> 创建 Task -> 更新 _next_id -> save() -> 返回
        raise NotImplementedError("请实现 TaskManager.add_task()")

    def list_tasks(self, only_pending=False):
        """返回任务列表；only_pending=True 时仅返回未完成任务。"""
        # TODO: 返回符合条件的新列表
        raise NotImplementedError("请实现 TaskManager.list_tasks()")

    def complete_task(self, task_id):
        """完成指定 ID 的任务并保存，成功返回 True，找不到返回 False。"""
        # TODO: 查找任务 -> mark_done() -> save()
        raise NotImplementedError("请实现 TaskManager.complete_task()")

    def delete_task(self, task_id):
        """删除指定 ID 的任务并保存，成功返回 True，找不到返回 False。"""
        # TODO: 查找并删除 -> save()
        raise NotImplementedError("请实现 TaskManager.delete_task()")

    def __len__(self):
        """返回当前任务总数。"""
        # TODO: 返回 len(self._tasks)
        raise NotImplementedError("请实现 TaskManager.__len__()")
