"""数据持久化模块：只负责 JSON 文件的读取与保存。

设计原则（避免循环导入）：
- storage.py 只处理基础 Python 数据结构（list / dict）和文件 I/O。
- 它不导入 models.py，保持依赖方向严格单向：main.py -> models.py -> storage.py。
"""

import json
import os


def load_tasks_data(filepath):
    """从 JSON 文件读取任务字典列表。

    边界情况：
    - 如果文件不存在，返回空列表 []。
    - 如果文件为空或 JSON 格式损坏（json.JSONDecodeError），打印提示并返回空列表 []。
    - 如果读取到的顶层对象不是 list，也返回 []。
    """
    # TODO: 实现安全读取 JSON 文件的逻辑（记得 encoding="utf-8"）
    raise NotImplementedError("请实现 storage.load_tasks_data()")


def save_tasks_data(filepath, tasks_data):
    """将任务字典列表写入 JSON 文件。

    要求：
    - 如果 filepath 包含父目录且父目录不存在，使用 os.makedirs(..., exist_ok=True) 自动创建。
    - 使用 UTF-8 编码写入，json.dump(..., ensure_ascii=False, indent=2)。
    """
    # TODO: 实现保存 JSON 文件的逻辑
    raise NotImplementedError("请实现 storage.save_tasks_data()")
