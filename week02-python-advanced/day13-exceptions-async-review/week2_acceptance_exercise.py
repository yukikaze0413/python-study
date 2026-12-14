"""Day 13（第 2 周）综合验收脚手架：多文件任务管理器端到端验收 + 异步能力复核。

学习目标 / 业务背景：
    作为第 2 周（Python 进阶与工程化基础）的结项验收脚本，本文件验证你是否具备独立组织小型工程的能力：
    1. 将单脚本重构为多文件 Python 包，覆盖完整 CRUD、重启持久化、自定义异常与损坏 JSON 容错；
    2. 熟练编写 `async def` / `await` 与 `asyncio.gather()` 并发批量任务，验证并发耗时远优于串行。

前置依赖与运行方式（Windows PowerShell，在 day13-exceptions-async-review 目录执行）：
    1. 先按 `study_guide.md` 与 `refactor_checklist.md` 完成你的多文件任务管理器项目
       （例如在本目录新建 `task_manager_v2/`，或复用并升级 `../day12-venv-modules-logging/task_app/`）。
    2. 在本文件中补全所有 TODO（接入你的模块断言 + 实现异步提醒函数）。
    3. 运行验收：
       python week2_acceptance_exercise.py

任务清单：
    1. 补全 `verify_multifile_task_manager()`：接入你的多文件任务管理器，编写 4 组自动化冒烟断言。
    2. 实现 `send_task_reminder(task_title, delay=0.1)`：异步模拟发送单条任务提醒。
    3. 实现 `send_all_reminders(task_titles)`：使用 `asyncio.gather()` 并发发送多条提醒。

核心工具与函数参数速查（API Reference）：
    1. os.path.dirname(p) / os.path.join(path, *paths) / os.path.exists(path) / os.remove(path)
       - 用途：在脚本同级目录构造临时测试文件 `_tmp_day13_acceptance.json`，并在 `try ... finally` 中可靠清理，
         保证验收脚本可反复运行且不留脏文件。

    2. open(file, mode="w", encoding="utf-8")
       - 用途：在第 4 组“损坏文件容错检查”中向 `test_file` 写入 `"{invalid json"` 模拟文件损坏场景。
       - 注意：务必显式传 `encoding="utf-8"` 并配合 `with` 上下文管理器自动关闭句柄，否则 Windows 下后续 `os.remove()` 可能报 `PermissionError`。

    3. assert condition, message
       - 语法：当 `condition` 为假时抛出 `AssertionError(message)`。
       - 验证异常抛出的标准写法：
         ```python
         try:
             manager.add_task("   ")
         except InvalidTaskError:
             pass
         else:
             raise AssertionError("空标题应抛出 InvalidTaskError")
         ```

    4. asyncio.sleep(delay: float, result: Any = None) -> Awaitable[Any]
       - 参数：`delay` 为异步非阻塞等待秒数（默认 `0.1` 秒）。
       - 注意：必须在 `async def` 内部用 `await asyncio.sleep(delay)` 调用。

    5. asyncio.gather(*aws, return_exceptions: bool = False) -> Future[list[Any]]
       - 参数：`*aws` 为解包后的协程序列（如 `*(send_task_reminder(t) for t in task_titles)`）。
       - 返回：按输入顺序排列的结果列表；4 个 0.1s 任务并发总耗时应约 0.1s（远低于 0.3s 断言阈值）。

    6. asyncio.run(main: Coroutine) -> Any / time.perf_counter() -> float / all(iterable) -> bool
       - `asyncio.run(...)`：在同步入口中启动事件循环并运行顶层协程。
       - `time.perf_counter()`：高精度计时器，验证并发加速效果。
       - `all(iterable)`：当可迭代对象中所有元素均为真值时返回 `True`（空可迭代对象也返回 `True`）。
"""

import asyncio
import os
import time


# ============================================================
# 第一部分：接入你的多文件任务管理器并验证 CRUD / 异常 / 持久化
# ============================================================


def verify_multifile_task_manager():
    """对重构后的多文件任务管理器执行 4 组自动化冒烟验收。

    Returns:
        None: 全部 4 组断言通过后正常返回（可自行打印通过提示）。

    Raises:
        NotImplementedError: 在尚未接入你的多文件模块并移除占位异常前抛出。
        AssertionError: 任一验收断言失败时抛出。

    实现步骤与边界条件:
        TODO: 请按你的实际目录名导入你重构后的模块，例如：
            from task_manager_v2.task_manager import TaskManager, TaskNotFoundError, InvalidTaskError
        （若复用 `../day12-venv-modules-logging/task_app`，可先用 `sys.path` 加入其路径后再导入。）

        并在此函数中编写以下 4 组断言检查：
        1. CRUD 检查：新增 2 条任务 -> 查询全部（长度 2）-> 完成第 1 条 -> 仅查未完成剩余 1 条 -> 删除第 2 条。
        2. 持久化重启检查：用同一份 `test_file` 路径新建第二个 `TaskManager`，确认历史数据保留且新任务 ID 不与旧 ID 冲突。
        3. 异常边界检查：空标题、非法优先级、操作不存在的任务 ID 都能抛出你设计的自定义异常（使用 `try ... except ... else: raise AssertionError(...)`）。
        4. 损坏文件容错检查：向 `test_file` 写入 `"{invalid json"`，新建 `TaskManager(test_file)` 确认程序能优雅处理而不崩溃。
    """
    test_file = os.path.join(os.path.dirname(__file__), "_tmp_day13_acceptance.json")
    if os.path.exists(test_file):
        os.remove(test_file)

    try:
        from task_manager_v2.task_manager import (
            InvalidTaskError,
            OperationTimer,
            StorageError,
            Task,
            TaskAppError,
            TaskManager,
            TaskNotFoundError,
            UrgentTask,
            User,
            iter_task_lines,
            load_tasks_data,
        )

        # 1. CRUD 与高级特性检查（新增 -> 查看/筛选/排序 -> 完成 -> 未完成筛选 -> 删除）
        with OperationTimer("CRUD 验收") as crud_timer:
            manager = TaskManager(test_file)
            assert len(manager) == 0

            alice = manager.register_user("Alice", role="lead")
            assert isinstance(alice, User)

            t1 = manager.add_task("完成第 2 周异常与异步练习", priority="medium", assignee=alice)
            t2 = manager.add_urgent_task(
                "重构多文件任务管理器",
                deadline="2026-12-11 18:00",
                priority="high",
            )
            assert isinstance(t1, Task) and isinstance(t2, UrgentTask)
            assert t1.task_id == 1 and t2.task_id == 2
            assert len(manager.list_tasks()) == 2

            # 验证优先级排序（high 在 medium 之前）与关键词筛选
            sorted_tasks = manager.list_tasks(sort_by_priority=True)
            assert [t.task_id for t in sorted_tasks] == [2, 1]
            filtered = manager.filter_tasks(keyword="多文件", priority="high")
            assert len(filtered) == 1 and filtered[0].task_id == 2

            # 完成第 1 条 -> 仅查未完成剩余 1 条 -> 删除第 2 条
            manager.complete_task(1)
            pending = manager.list_tasks(only_pending=True)
            assert len(pending) == 1 and pending[0].task_id == 2
            assert len(list(iter_task_lines(pending))) == 1
            assert TaskManager.save.last_elapsed >= 0.0

            removed = manager.delete_task(2)
            assert removed.task_id == 2 and len(manager) == 1

        assert crud_timer.elapsed >= 0.0
        print("[验收 1/4 通过] CRUD、筛选排序、装饰器/生成器/上下文管理器工作正常")

        # 2. 持久化重启检查（普通/紧急任务与负责人完整保留，且新 ID 不与旧 ID 冲突）
        t3 = manager.add_urgent_task(
            "编写项目 README 与周复盘",
            deadline="2026-12-11 20:00",
            priority="high",
            assignee=alice,
        )
        assert t3.task_id == 3

        reloaded = TaskManager(test_file)
        assert len(reloaded) == 2
        restored_t1 = reloaded.get_task(1)
        restored_t3 = reloaded.get_task(3)
        assert restored_t1.done is True
        assert isinstance(restored_t3, UrgentTask)
        assert restored_t3.deadline == "2026-12-11 20:00"
        assert restored_t3.assignee == alice

        t4 = reloaded.add_task("预习第 3 周 HTTP 与 FastAPI", priority="low")
        assert t4.task_id == 4
        assert len(reloaded) == 3
        print("[验收 2/4 通过] JSON 持久化重启恢复与 ID 单调递增验证通过")

        # 3. 异常边界检查（空标题、非法优先级、空截止时间、不存在的任务 ID）
        assert issubclass(TaskNotFoundError, TaskAppError)
        assert issubclass(InvalidTaskError, TaskAppError)
        assert issubclass(StorageError, TaskAppError)

        try:
            reloaded.add_task("   ")
        except InvalidTaskError:
            pass
        else:
            raise AssertionError("空标题应抛出 InvalidTaskError")

        try:
            reloaded.add_task("合法标题", priority="super_high")
        except InvalidTaskError:
            pass
        else:
            raise AssertionError("非法优先级应抛出 InvalidTaskError")

        try:
            reloaded.add_urgent_task("缺少截止时间", deadline="   ")
        except InvalidTaskError:
            pass
        else:
            raise AssertionError("空截止时间应抛出 InvalidTaskError")

        for action_name, action in (
            ("get_task", reloaded.get_task),
            ("complete_task", reloaded.complete_task),
            ("delete_task", reloaded.delete_task),
        ):
            try:
                action(999)
            except TaskNotFoundError as err:
                assert err.task_id == 999
            else:
                raise AssertionError(f"{action_name}(999) 应抛出 TaskNotFoundError")
        print("[验收 3/4 通过] 自定义异常层级与全部异常边界检查通过")

        # 4. 损坏文件容错检查（底层抛出带异常链的 StorageError，管理器优雅降级不崩溃）
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("{invalid json")

        try:
            load_tasks_data(test_file)
        except StorageError as err:
            assert err.__cause__ is not None
        else:
            raise AssertionError("损坏 JSON 直接调用 load_tasks_data 应抛出 StorageError")

        recovered = TaskManager(test_file)
        assert len(recovered) == 0
        assert recovered.last_load_error is not None
        new_task = recovered.add_task("损坏文件恢复后新建任务")
        assert new_task.task_id == 1
        assert len(TaskManager(test_file)) == 1
        print("[验收 4/4 通过] 损坏 JSON 文件容错与优雅降级恢复通过")
    finally:
        if os.path.exists(test_file):
            os.remove(test_file)


# ============================================================
# 第二部分：基础异步能力复核（确保能读懂并编写基础 asyncio 代码）
# ============================================================


async def send_task_reminder(task_title, delay=0.1):
    """模拟异步发送一条任务到期提醒（例如发邮件或调用 Webhook）。

    Args:
        task_title (str): 待提醒的任务标题。
        delay (float, optional): 模拟网络请求耗时（秒），默认 `0.1`。

    Returns:
        str: 提醒结果字符串，格式为 `f"已提醒: {task_title}"`。

    实现步骤与边界条件:
        1. 使用 `await asyncio.sleep(delay)` 模拟非阻塞网络 I/O（切勿使用 `time.sleep`）。
        2. 返回 `f"已提醒: {task_title}"`（`verify_async_basics` 会校验 `"已提醒:" in msg`）。
    """
    await asyncio.sleep(delay)
    return f"已提醒: {task_title}"


async def send_all_reminders(task_titles):
    """并发向多个任务发送提醒并返回所有提醒结果列表。

    Args:
        task_titles (list[str]): 任务标题字符串列表。

    Returns:
        list[str]: 与 `task_titles` 顺序一一对应的提醒结果列表。

    实现步骤与边界条件:
        1. 为每个标题构造协程 `send_task_reminder(title)`，使用 `await asyncio.gather(*coroutines)` 并发执行。
        2. 将结果转为 `list` 返回（`asyncio.gather` 默认返回 `list`）。
        3. 边界：若 `task_titles` 为空列表，应直接返回 `[]`。
    """
    if not task_titles:
        return []
    coroutines = [send_task_reminder(title) for title in task_titles]
    results = await asyncio.gather(*coroutines)
    return list(results)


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
    print("=== 第 2 周（Day 13）综合验收检查开始 ===")
    verify_async_basics()
    verify_multifile_task_manager()
    print("=== 恭喜！第 2 周所有代码验收项已通过！别忘了填写 ../week_review.md ===")
