r"""Day 12（第 2 周）动手练习：多模块包导入、虚拟环境验证与命令行任务管理器入口。

学习目标 / 业务背景：
    当单个 Python 脚本超过几百行后，模型、文件读写、终端交互会耦合在一起难以维护。
    本练习模拟真实工程中的“多模块分层拆包”流程：
    - `task_app/storage.py`：仅负责 JSON 文件 I/O 与容错，不反向导入业务模型；
    - `task_app/models.py`：定义 `Task` 与 `TaskManager`，通过相对导入复用 `storage`；
    - `task_app/__init__.py`：对外暴露包的公共 API；
    - `main.py`（本文件）：程序入口，验证虚拟环境第三方包安装情况，并驱动端到端自测与 CLI 交互。

前置依赖与运行方式（Windows PowerShell，务必在 day12-venv-modules-logging 目录下执行）：
    1. 创建并激活独立虚拟环境：
       python -m venv .venv
       .\.venv\Scripts\Activate.ps1
    2. 安装第三方依赖（含 colorama）：
       pip install -r requirements.txt
    3. 完成 `task_app/storage.py` 与 `task_app/models.py` 的全部 TODO 后运行自测：
       python main.py

任务清单：
    1. 完成 `task_app/storage.py` 中的 `load_tasks_data` 和 `save_tasks_data`。
    2. 完成 `task_app/models.py` 中的 `Task` 与 `TaskManager` 所有方法。
    3. 在激活 `.venv` 后运行 `python main.py`，观察全部断言通过且 `colorama` 状态为“已安装”。
    4. 自测通过后，取消本文件底部 `# run_cli()` 注释，体验交互式命令行任务管理器。

核心工具与函数参数速查（API Reference）：
    1. os.path.dirname(p: str | os.PathLike) -> str
       - 参数：`p` 为文件路径（本文件传入特殊变量 `__file__`，表示当前脚本绝对路径）。
       - 返回：去掉末尾文件名后的父目录路径字符串。
       - 注意：结合 `os.path.join` 使用，可确保无论在哪个工作目录运行脚本都能定位到脚本旁的数据文件。

    2. os.path.join(path: str, *paths: str) -> str
       - 参数：一个或多个路径片段。
       - 返回：按当前操作系统分隔符（Windows 为 `\`，Linux/macOS 为 `/`）安全拼接后的路径。
       - 注意：若后续片段以盘符或根路径开头，会丢弃前面的片段。

    3. os.path.exists(path) -> bool / os.path.isdir(path) -> bool
       - 参数：`path` 为目标文件或目录路径。
       - 返回：路径存在（或为已存在目录）返回 `True`，否则返回 `False`。

    4. os.remove(path) -> None / os.listdir(path='.') -> list[str] / os.rmdir(path) -> None
       - 参数：`path` 为文件或目录路径。
       - 返回：`listdir` 返回目录下条目名称列表（不含 `.` 和 `..`）；`remove`/`rmdir` 无返回值。
       - 异常：文件不存在抛 `FileNotFoundError`；`rmdir` 仅能删除空目录，非空时抛 `OSError`；
         Windows 下若文件仍被打开未关闭会抛 `PermissionError`。

    5. sys.executable: str
       - 含义：当前正在运行的 Python 解释器可执行文件绝对路径。
       - 用途：验收虚拟环境是否真正激活（激活后应指向本目录 `.venv\Scripts\python.exe`）。

    6. colorama.init(autoreset: bool = False, convert: bool | None = None, strip: bool | None = None) -> None
       - 参数：`autoreset=True` 表示每次 `print()` 结束自动重置终端颜色，避免后续输出串色。
       - 常用常量：`Fore.GREEN`（前景色绿色）、`Style.RESET_ALL`（重置全部 ANSI 样式）。
       - 异常：未安装 `colorama` 时导入会触发 `ImportError`，本文件通过 `try ... except ImportError` 优雅降级。

    7. input(prompt: str = "") -> str / str.strip(chars: str | None = None) -> str / str.isdigit() -> bool
       - 参数：`prompt` 为打印到终端的提示文本；`chars` 为需去除的首尾字符集（默认空白符）。
       - 返回：`input` 总是返回 `str`（不含末尾换行）；`isdigit()` 仅在字符串非空且全为数字字符时返回 `True`。
       - 注意：`"-1".isdigit()` 为 `False`；将输入转为整数前应先校验或用 `try ... except ValueError` 捕获。

    8. from task_app import Task, TaskManager
       - 机制：依赖同级目录 `task_app/__init__.py` 中对子模块符号的再导出（`__all__`）。
       - 注意：运行目录必须使 `day12-venv-modules-logging` 位于 `sys.path` 中，否则会抛 `ModuleNotFoundError`。
"""

import os
import sys

from task_app import Task, TaskManager

# 可选：测试虚拟环境中是否正确安装了 requirements.txt 中的第三方包
try:
    from colorama import Fore, Style, init as colorama_init

    colorama_init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False


def print_highlight(text):
    """高亮打印提示信息：若已安装 colorama 则输出绿色文本，否则普通打印。

    Args:
        text (str): 要输出到终端的提示字符串。

    Returns:
        None: 仅执行终端打印副作用。
    """
    if HAS_COLORAMA:
        print(f"{Fore.GREEN}{text}{Style.RESET_ALL}")
    else:
        print(text)


def run_self_tests():
    """验证多模块拆分后的 Task 与 TaskManager 端到端功能。

    测试覆盖：
        1. 空文件初始化后任务数为 0；
        2. 新增任务、ID 自增、类型检查与 `len(manager)`；
        3. 完成任务与 `only_pending=True` 筛选；
        4. 使用同一 JSON 路径重新实例化 `TaskManager`，验证持久化恢复及 `_next_id` 不冲突；
        5. 删除任务并在 `finally` 中清理临时测试文件与空目录。

    Returns:
        None: 全部断言通过时输出成功提示与当前解释器/依赖状态。

    Raises:
        AssertionError: 任一业务行为不符合预期时抛出。
        NotImplementedError: 当 `task_app` 中仍有未实现的 TODO 方法时抛出。
    """
    test_file = os.path.join(os.path.dirname(__file__), "tmp_data", "test_tasks_day12.json")
    if os.path.exists(test_file):
        os.remove(test_file)

    try:
        manager = TaskManager(filepath=test_file)
        assert len(manager) == 0

        t1 = manager.add_task("拆分 task_app 包", priority="high")
        t2 = manager.add_task("配置 venv 虚拟环境")
        assert isinstance(t1, Task)
        assert t1.task_id == 1 and t2.task_id == 2
        assert len(manager) == 2

        assert manager.complete_task(1) is True
        assert len(manager.list_tasks(only_pending=True)) == 1

        # 验证跨实例持久化加载
        reloaded = TaskManager(filepath=test_file)
        assert len(reloaded) == 2
        t3 = reloaded.add_task("导出 requirements.txt", priority="low")
        assert t3.task_id == 3

        assert reloaded.delete_task(2) is True
        assert len(reloaded) == 2

        print_highlight("多模块任务管理器自测全部通过！")
        print(f"当前 Python 解释器路径: {sys.executable}")
        print(f"colorama 第三方包状态: {'已安装' if HAS_COLORAMA else '未安装（请激活 .venv 后执行 pip install -r requirements.txt）'}")
    finally:
        if os.path.exists(test_file):
            os.remove(test_file)
        tmp_dir = os.path.dirname(test_file)
        if os.path.isdir(tmp_dir) and not os.listdir(tmp_dir):
            os.rmdir(tmp_dir)


def run_cli():
    """多模块版命令行任务管理器（自测通过后可取消 `__main__` 中注释运行）。

    数据默认持久化到本脚本同级目录下的 `tasks_day12.json`。

    Returns:
        None: 用户输入 `"0"` 后退出交互循环。
    """
    data_path = os.path.join(os.path.dirname(__file__), "tasks_day12.json")
    manager = TaskManager(filepath=data_path)

    while True:
        print("\n=== 多模块任务管理器 ===")
        print("1. 新增任务  2. 查看全部  3. 仅看未完成  4. 完成任务  5. 删除任务  0. 退出")
        choice = input("请输入选项: ").strip()

        if choice == "1":
            title = input("任务标题: ")
            priority = input("优先级 (low/medium/high，默认 medium): ").strip() or "medium"
            try:
                task = manager.add_task(title, priority)
                print_highlight(f"已添加: {task}")
            except ValueError as err:
                print(f"参数错误: {err}")
        elif choice == "2":
            tasks = manager.list_tasks()
            print("\n".join(str(t) for t in tasks) if tasks else "暂无任务")
        elif choice == "3":
            tasks = manager.list_tasks(only_pending=True)
            print("\n".join(str(t) for t in tasks) if tasks else "没有未完成任务")
        elif choice == "4":
            raw_id = input("请输入任务 ID: ").strip()
            if raw_id.isdigit() and manager.complete_task(int(raw_id)):
                print_highlight("任务已完成！")
            else:
                print("任务不存在或 ID 无效。")
        elif choice == "5":
            raw_id = input("请输入任务 ID: ").strip()
            if raw_id.isdigit() and manager.delete_task(int(raw_id)):
                print_highlight("任务已删除！")
            else:
                print("任务不存在或 ID 无效。")
        elif choice == "0":
            print("退出程序。")
            break
        else:
            print("无效选项。")


if __name__ == "__main__":
    run_self_tests()
    # 自测通过后，取消下面注释体验交互式命令行：
    # run_cli()
