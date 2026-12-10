"""task_app 包初始化文件。

作用：
1. 标识 task_app 是一个 Python 包（Package）。
2. 统一对外暴露包内核心类与函数，方便外部直接 `from task_app import Task, TaskManager`。
"""

from .models import Task, TaskManager
from .storage import load_tasks_data, save_tasks_data

__all__ = [
    "Task",
    "TaskManager",
    "load_tasks_data",
    "save_tasks_data",
]
