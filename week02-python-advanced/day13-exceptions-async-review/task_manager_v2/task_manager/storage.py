"""数据持久化模块：负责纯数据结构（list/dict）与本地 JSON 文件的安全读写。

本模块仅依赖 `exceptions`，不导入 `models` 或 `manager`，确保依赖单向无循环导入。
"""

import json
import os

from .exceptions import StorageError


def load_tasks_data(filepath):
    """从 JSON 文件读取任务字典列表。

    - 文件不存在时返回空列表 `[]`（支持首次启动自动初始化）。
    - 文件内容损坏、无法读取或顶层结构不是列表时，保留原始根因并抛出 `StorageError`。
    """
    if not os.path.exists(filepath):
        return []

    try:
        with open(filepath, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError) as err:
        raise StorageError(f"读取任务数据失败（文件损坏或无法访问）: {filepath}") from err

    if not isinstance(data, list):
        raise StorageError(f"任务数据格式无效（顶层应为列表）: {filepath}")

    return data


def save_tasks_data(filepath, tasks_data):
    """将任务字典列表以 UTF-8 美化格式写入 JSON 文件，必要时自动创建父目录。"""
    parent_dir = os.path.dirname(filepath)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    try:
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(tasks_data, file, ensure_ascii=False, indent=2)
    except (TypeError, OSError) as err:
        raise StorageError(f"保存任务数据失败: {filepath}") from err
