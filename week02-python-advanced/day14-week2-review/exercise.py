"""Day 14 验收脚手架：多文件任务管理器端到端验收 + 异步能力复核。

使用方式：
1. 先按 study_guide.md 和 refactor_checklist.md 在本目录下独立完成你的多文件项目
   （例如 task_manager_v2/，或者直接复用并升级你 Day 12 的 task_app/）。
2. 在本文件中补全 TODO，导入你的多文件任务管理器模块并完成自动验收检查。
3. 运行：
       python exercise.py
"""

import asyncio
import os
import time


# ============================================================
# 第一部分：接入你的多文件任务管理器并验证 CRUD / 异常 / 持久化
# ============================================================


def verify_multifile_task_manager():
    """对重构后的多文件任务管理器执行自动化冒烟验收。

    TODO: 请按你的实际目录名导入你重构后的模块，例如：
        from task_manager_v2.task_manager import TaskManager, TaskNotFoundError, InvalidTaskError

    并在此函数中编写以下 4 组断言检查：
    1. CRUD 检查：新增 2 条任务 -> 查询全部 -> 完成第 1 条 -> 仅查未完成剩余 1 条 -> 删除第 2 条。
    2. 持久化重启检查：用同一份临时 JSON 路径新建第二个 TaskManager，确认历史数据保留且新任务 ID 不冲突。
    3. 异常边界检查：空标题、非法优先级、操作不存在的任务 ID 都能抛出你设计的自定义异常。
    4. 损坏文件容错检查：向临时文件写入 "{invalid json"，确认重新加载时程序能优雅处理。
    """
    test_file = os.path.join(os.path.dirname(__file__), "_tmp_day14_acceptance.json")
    if os.path.exists(test_file):
        os.remove(test_file)

    try:
        # TODO: 在这里编写导入和上述 4 组验收断言，完成后删除下面这行 raise
        raise NotImplementedError(
            "请先完成你的多文件任务管理器重构，然后在 verify_multifile_task_manager() 中接入并编写验收断言！"
        )
    finally:
        if os.path.exists(test_file):
            os.remove(test_file)


# ============================================================
# 第二部分：基础异步能力复核（确保能读懂并编写基础 asyncio 代码）
# ============================================================


async def send_task_reminder(task_title, delay=0.1):
    """模拟异步发送一条任务到期提醒（例如发邮件或 webhook）。"""
    # TODO: 使用 await asyncio.sleep(delay) 模拟网络请求，返回 f"已提醒: {task_title}"
    raise NotImplementedError("请实现 send_task_reminder()")


async def send_all_reminders(task_titles):
    """并发向多个任务发送提醒并返回所有提醒结果列表。"""
    # TODO: 使用 asyncio.gather() 并发执行 send_task_reminder，返回结果列表
    raise NotImplementedError("请实现 send_all_reminders()")


def verify_async_basics():
    """验证异步批量提醒功能与并发耗时表现。"""
    titles = ["完成第 2 周复盘", "整理 README", "提交本周代码", "预习 Git 分支"]
    start = time.perf_counter()
    results = asyncio.run(send_all_reminders(titles))
    elapsed = time.perf_counter() - start

    assert len(results) == len(titles)
    assert all("已提醒:" in msg for msg in results)
    assert elapsed < 0.3, f"4 个 0.1s 并发任务耗时不应超过 0.3s，实际 {elapsed:.2f}s"
    print(f"[异步能力复核通过] 并发发送 {len(results)} 条提醒，总耗时 {elapsed:.3f}s")


if __name__ == "__main__":
    print("=== 第 2 周周日验收检查开始 ===")
    verify_async_basics()
    verify_multifile_task_manager()
    print("=== 恭喜！第 2 周所有代码验收项已通过！别忘了填写 ../week_review.md ===")
