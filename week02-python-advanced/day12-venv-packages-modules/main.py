r"""Day 12 程序入口：演示多模块包导入、集成自测与命令行交互。

运行方式（务必在 day12-venv-packages-modules 目录下运行）：
    1. 创建并激活虚拟环境：
       python -m venv .venv
       .\.venv\Scripts\Activate.ps1
    2. 安装依赖：
       pip install -r requirements.txt
    3. 运行程序：
       python main.py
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
    """如果已安装 colorama 则输出绿色提示，否则普通打印。"""
    if HAS_COLORAMA:
        print(f"{Fore.GREEN}{text}{Style.RESET_ALL}")
    else:
        print(text)


def run_self_tests():
    """验证多模块拆分后的 TaskManager 端到端功能。"""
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
    """多模块版命令行任务管理器（自测通过后可取消 __main__ 中注释运行）。"""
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
