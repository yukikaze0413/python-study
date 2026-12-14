"""自定义业务异常层级定义。

所有业务异常均继承自 `TaskAppError(Exception)`，方便上层入口按需精准捕获或统一兜底。
"""


class TaskAppError(Exception):
    """任务管理器所有自定义业务异常的基类。"""


class TaskNotFoundError(TaskAppError):
    """当按 ID 查询、完成或删除不存在的任务时抛出。"""

    def __init__(self, task_id):
        self.task_id = task_id
        super().__init__(f"找不到任务 ID: {task_id}")


class InvalidTaskError(TaskAppError):
    """当任务标题、优先级、截止时间或输入参数不合法时抛出。"""


class StorageError(TaskAppError):
    """当任务数据持久化读写失败或 JSON 文件损坏时抛出。"""
