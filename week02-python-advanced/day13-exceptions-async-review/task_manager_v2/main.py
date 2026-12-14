"""多文件任务管理器 V2 命令行入口。

仅负责终端菜单交互、输入解析与顶层自定义异常捕获，不包含业务逻辑或文件读写细节。
"""

import argparse
import asyncio
import logging
import os

from task_manager import (
    InvalidTaskError,
    OperationTimer,
    TaskAppError,
    TaskManager,
    iter_task_lines,
)


def parse_task_id(raw_text):
    """解析用户输入的任务 ID 字符串，非法时抛出 `InvalidTaskError`。"""
    cleaned = raw_text.strip()
    if not cleaned.isdigit() or int(cleaned) <= 0:
        raise InvalidTaskError(f"无效的任务 ID: {raw_text!r}，请输入正整数")
    return int(cleaned)


def print_tasks(tasks, empty_message="暂无任务"):
    """借助生成器 `iter_task_lines` 格式化输出任务列表。"""
    if not tasks:
        print(empty_message)
        return
    for line in iter_task_lines(tasks):
        print(line)


def run_cli(data_path=None):
    """启动交互式命令行任务管理器。"""
    if data_path is None:
        data_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks_v2.json")

    manager = TaskManager(filepath=data_path)
    print("\n=== 多文件任务管理器 V2 ===")
    print(f"数据文件: {manager.filepath}")
    if manager.last_load_error:
        print(f"[警告] 检测到历史数据文件异常，已降级为空列表启动: {manager.last_load_error}")

    while True:
        print(
            "\n1. 新增普通任务  2. 新增紧急任务  3. 查看全部（按优先级）  4. 仅看未完成\n"
            "5. 筛选任务      6. 完成任务      7. 删除任务              8. 异步批量提醒\n"
            "9. 任务统计      0. 退出"
        )
        try:
            choice = input("请输入选项: ").strip()
        except EOFError:
            print("\n检测到输入结束，退出程序。")
            break

        try:
            if choice == "1":
                title = input("任务标题: ")
                priority = input("优先级 (low/medium/high，默认 medium): ").strip() or "medium"
                assignee = input("负责人（可选，直接回车跳过）: ").strip() or None
                task = manager.add_task(title=title, priority=priority, assignee=assignee)
                print(f"[成功] 已添加: {task}")

            elif choice == "2":
                title = input("紧急任务标题: ")
                deadline = input("截止时间（例如 2026-12-15 18:00）: ")
                priority = input("优先级 (low/medium/high，默认 high): ").strip() or "high"
                assignee = input("负责人（可选，直接回车跳过）: ").strip() or None
                task = manager.add_urgent_task(
                    title=title,
                    deadline=deadline,
                    priority=priority,
                    assignee=assignee,
                )
                print(f"[成功] 已添加紧急任务: {task}")

            elif choice == "3":
                tasks = manager.list_tasks(sort_by_priority=True)
                print_tasks(tasks, empty_message="暂无任务")

            elif choice == "4":
                tasks = manager.list_tasks(only_pending=True, sort_by_priority=True)
                print_tasks(tasks, empty_message="没有未完成任务")

            elif choice == "5":
                keyword = input("关键词（留空不限）: ").strip() or None
                priority = input("优先级 low/medium/high（留空不限）: ").strip() or None
                tasks = manager.filter_tasks(keyword=keyword, priority=priority)
                print_tasks(tasks, empty_message="未找到匹配任务")

            elif choice == "6":
                task_id = parse_task_id(input("请输入要完成的任务 ID: "))
                task = manager.complete_task(task_id)
                print(f"[成功] 任务已完成: {task}")

            elif choice == "7":
                task_id = parse_task_id(input("请输入要删除的任务 ID: "))
                removed = manager.delete_task(task_id)
                print(f"[成功] 已删除任务: {removed}")

            elif choice == "8":
                with OperationTimer("异步批量提醒") as op_timer:
                    results = asyncio.run(manager.send_pending_reminders())
                if not results:
                    print("当前没有未完成任务需要提醒。")
                else:
                    for msg in results:
                        print(f"  - {msg}")
                    print(f"[成功] 并发发送 {len(results)} 条提醒，总耗时 {op_timer.elapsed:.3f}s")

            elif choice == "9":
                summary = manager.get_summary()
                print(
                    f"总任务: {summary['total']} | 已完成: {summary['done']} | "
                    f"未完成: {summary['pending']} | 紧急: {summary['urgent']}"
                )
                dist = " / ".join(f"{k}:{v}" for k, v in summary["by_priority"].items())
                print(f"优先级分布: {dist}")

            elif choice == "0":
                print("再见！")
                break

            else:
                print("[提示] 无效选项，请输入 0–9。")

        except TaskAppError as err:
            print(f"[业务提示] {err}")


def main():
    """解析命令行参数并启动应用。"""
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    parser = argparse.ArgumentParser(description="多文件命令行任务管理器 V2")
    parser.add_argument(
        "--data-file",
        default=None,
        help="自定义任务 JSON 数据文件路径（默认使用当前目录下的 tasks_v2.json）",
    )
    args = parser.parse_args()
    run_cli(data_path=args.data_file)


if __name__ == "__main__":
    main()
