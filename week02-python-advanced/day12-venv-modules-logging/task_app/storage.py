r"""Day 12（第 2 周）动手练习：数据持久化模块（JSON 读写与异常容错）。

学习目标 / 业务背景：
    将底层文件 I/O 与上层业务模型彻底解耦，避免循环导入：
    - `storage.py` 只处理基础 Python 数据结构（`list` / `dict`）与本地 JSON 文件读写；
    - 严禁导入 `models.py`，保证依赖方向严格单向：`main.py -> models.py -> storage.py`。

前置依赖与运行方式（Windows PowerShell）：
    1. 仅使用 Python 标准库（`json`、`os`），无需安装第三方包。
    2. 完成本文件与 `task_app/models.py` 后，在 `day12-venv-modules-logging` 目录下运行：
       python main.py

任务清单：
    1. 实现 `load_tasks_data(filepath)`：安全读取 JSON 列表，处理文件不存在、内容为空、JSON 损坏与非列表顶层结构。
    2. 实现 `save_tasks_data(filepath, tasks_data)`：自动创建缺失父目录，并以 UTF-8 美化格式写入 JSON。

核心工具与函数参数速查（API Reference）：
    1. os.path.exists(path: str | os.PathLike) -> bool
       - 参数：`path` 为文件或目录路径。
       - 返回：路径存在返回 `True`，否则返回 `False`。

    2. os.path.dirname(p: str | os.PathLike) -> str
       - 参数：`p` 为文件路径（如 `"tmp_data/test.json"` 或 `"tasks.json"`）。
       - 返回：父目录路径；注意当传入纯文件名 `"tasks.json"` 时返回空字符串 `""`！
       - 坑点：切勿直接对空字符串调用 `os.makedirs("", exist_ok=True)`（会抛出 `FileNotFoundError`），
         必须先判断 `if parent_dir:` 再创建目录。

    3. os.makedirs(name: str | os.PathLike, mode: int = 0o777, exist_ok: bool = False) -> None
       - 参数：`name` 为目标目录路径（支持多级嵌套）；`exist_ok=True` 表示目录已存在时不报错。
       - 异常：当 `exist_ok=False` 且目录已存在时抛 `FileExistsError`；权限不足或路径为空抛 `OSError`。

    4. open(file, mode: str = 'r', encoding: str | None = None, ...) -> TextIOWrapper
       - 参数：`mode="r"` 为只读文本，`mode="w"` 为覆盖写文本；`encoding="utf-8"` 显式指定 UTF-8 编码。
       - 返回：文件上下文管理器（务必配合 `with open(...) as f:` 使用以自动关闭句柄）。
       - 坑点：Windows 中文系统默认编码常为 GBK/CP936，不写 `encoding="utf-8"` 读写中文或 `✓` 时极易触发 `UnicodeDecodeError`/`UnicodeEncodeError`！

    5. json.load(fp, ...) -> Any
       - 参数：`fp` 为支持 `.read()` 的已打开文件对象。
       - 返回：反序列化后的 Python 对象（`list` / `dict` / `str` / `int` / `bool` / `None`）。
       - 异常：当文件为空或语法非法时抛出 `json.JSONDecodeError`（`ValueError` 的子类）。

    6. json.dump(obj, fp, *, ensure_ascii: bool = True, indent: int | str | None = None, ...) -> None
       - 参数：
         - `obj`：待序列化的基础 Python 对象（此处为 `list[dict]`）；
         - `fp`：可写文本文件对象；
         - `ensure_ascii=False`：保留中文原样输出，不转义为 `\uXXXX`；
         - `indent=2`：以 2 空格缩进美化输出，方便人工排查与 Git diff。
       - 异常：对象包含不可序列化类型（如直接传 `Task` 对象而非字典）时抛 `TypeError`。

    7. isinstance(data, list) -> bool
       - 用途：防御性校验 JSON 顶层结构（如文件里是 `{}` 或 `"hello"` 时不报错而是回退为空列表 `[]`）。
"""

import json
import os


def load_tasks_data(filepath):
    """从 JSON 文件安全读取任务字典列表。

    Args:
        filepath (str): JSON 数据文件路径（相对路径或绝对路径均可）。

    Returns:
        list[dict]: 读取到的任务字典列表；在文件缺失、为空、格式损坏或顶层非列表时返回 `[]`。

    Raises:
        不向上抛出 `FileNotFoundError` 或 `json.JSONDecodeError`（均在内部容错处理）。

    实现步骤与边界条件:
        1. 若 `not os.path.exists(filepath)`，直接返回 `[]`。
        2. 使用 `with open(filepath, "r", encoding="utf-8") as f:` 打开文件并调用 `json.load(f)`。
        3. 捕获 `json.JSONDecodeError`（覆盖空文件与损坏 JSON）及 `OSError`：打印简明警告提示并返回 `[]`。
        4. 检查 `isinstance(data, list)`：若不是列表（例如 JSON 文件内容是 `{}`），也返回 `[]`。
    """
    # TODO: 实现安全读取 JSON 文件的逻辑（记得 encoding="utf-8"）
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath,"r",encoding="utf-8") as f:
            data = json.load(f)
            if not isinstance(data,list):
                return []
            return data
    except (json.JSONDecodeError,OSError) as e:
            print(f"发生错误：{e}")
            return []



def save_tasks_data(filepath, tasks_data):
    """将任务字典列表以 UTF-8 格式写入 JSON 文件。

    Args:
        filepath (str): 目标 JSON 文件路径（例如 `"tmp_data/test_tasks_day12.json"` 或 `"tasks_day12.json"`）。
        tasks_data (list[dict]): 由 `Task.to_dict()` 生成的字典列表。

    Returns:
        None

    Raises:
        TypeError: 若 `tasks_data` 中包含无法被 `json.dump` 序列化的对象。
        OSError: 当目标路径无写权限或磁盘异常时抛出。

    实现步骤与边界条件:
        1. 提取父目录 `parent_dir = os.path.dirname(filepath)`。
        2. 若 `parent_dir` 非空字符串，调用 `os.makedirs(parent_dir, exist_ok=True)` 自动创建多级父目录。
        3. 使用 `with open(filepath, "w", encoding="utf-8") as f:` 写入，
           调用 `json.dump(tasks_data, f, ensure_ascii=False, indent=2)`。
    """
    # TODO: 实现保存 JSON 文件的逻辑
    parent_dir = os.path.dirname(filepath)
    if parent_dir:
        os.makedirs(parent_dir,exist_ok=True)
    try:
        with open(filepath,"w",encoding="utf-8") as f:
            json.dump(tasks_data,f,ensure_ascii=False,indent=2)
    except (TypeError,OSError) as e:
        print (f"发生错误{e}")
        raise
