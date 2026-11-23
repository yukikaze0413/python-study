"""Day 13 练习：自定义异常层级设计 + 同步 vs 异步 I/O 耗时对比实验。

运行方式：
    python exercise.py

练习内容：
- Part 1: 定义 TaskAppError / TaskNotFoundError / InvalidTaskError，体验分层异常传播与捕获。
- Part 2: 编写同步与异步版本的模拟 I/O 批量请求，亲眼验证 asyncio.gather() 的并发加速效果。
"""

import asyncio
import time


# ============================================================
# Part 1: 自定义异常与异常传播
# ============================================================


class TaskAppError(Exception):
    """任务应用所有自定义业务异常的基类。"""


class TaskNotFoundError(TaskAppError):
    """当查询的任务 ID 不存在时抛出。"""

    def __init__(self, task_id):
        # TODO: 保存 self.task_id，并调用 super().__init__(f"找不到任务 ID: {task_id}")
        pass


class InvalidTaskError(TaskAppError):
    """当任务标题或参数不合法时抛出。"""


class MiniTaskService:
    """演示分层抛出自定义异常的迷你任务服务层（底层不直接 print 错误）。"""

    def __init__(self):
        self._tasks = {}
        self._next_id = 1

    def create_task(self, title):
        """创建任务：若 title 不是字符串或去空白后为空，抛出 InvalidTaskError。"""
        # TODO: 参数校验 -> 存入 self._tasks[task_id] = {"id": ..., "title": ...} -> 返回任务字典
        raise NotImplementedError("请实现 MiniTaskService.create_task()")

    def get_task(self, task_id):
        """按 ID 获取任务；如果不存在，抛出 TaskNotFoundError(task_id)。"""
        # TODO: 查找任务，找不到时 raise TaskNotFoundError(task_id)
        raise NotImplementedError("请实现 MiniTaskService.get_task()")


def handle_get_task_request(service, task_id):
    """模拟上层接口/CLI 统一捕获业务异常并转为友好结构化返回。

    返回约定：
    - 成功：{"ok": True, "data": task_dict}
    - 找不到任务（捕获 TaskNotFoundError）：{"ok": False, "error": str(err), "code": 404}
    """
    # TODO: 使用 try ... except TaskNotFoundError 捕获异常并按上述格式返回
    raise NotImplementedError("请实现 handle_get_task_request()")


# ============================================================
# Part 2: 同步 vs 异步并发对比实验
# ============================================================


def simulate_request_sync(name, delay):
    """同步模拟一次耗时 delay 秒的网络 I/O 请求（使用 time.sleep）。

    返回值格式：f"{name} 完成 (耗时 {delay}s)"
    """
    # TODO: 调用 time.sleep(delay) 并返回结果字符串
    raise NotImplementedError("请实现 simulate_request_sync()")


def run_sync_batch(jobs):
    """按顺序同步执行一批任务。

    参数 jobs: 列表，每项为 (name, delay) 元组，例如 [("API-1", 0.2), ("API-2", 0.2)]
    返回: (results_list, elapsed_seconds)
    """
    # TODO: 用 time.perf_counter() 计时，依次调用 simulate_request_sync，返回 (results, elapsed)
    raise NotImplementedError("请实现 run_sync_batch()")


async def simulate_request_async(name, delay):
    """异步模拟一次耗时 delay 秒的网络 I/O 请求（必须使用 await asyncio.sleep）。

    返回值格式：f"{name} 完成 (耗时 {delay}s)"
    """
    # TODO: 使用 await asyncio.sleep(delay) 并返回结果字符串
    raise NotImplementedError("请实现 simulate_request_async()")


async def run_async_batch(jobs):
    """使用 asyncio.gather() 并发执行一批异步任务。

    参数 jobs: 列表，每项为 (name, delay) 元组
    返回: (results_list, elapsed_seconds)
    """
    # TODO: 用 time.perf_counter() 计时
    # 提示：先构造协程列表 [simulate_request_async(name, delay) for name, delay in jobs]
    # 再用 results = await asyncio.gather(*coroutines) 并发执行并返回 (list(results), elapsed)
    raise NotImplementedError("请实现 run_async_batch()")


def run_self_tests():
    """运行 Part 1 异常自测与 Part 2 同步/异步性能对比自测。"""
    # --- 测试 Part 1 ---
    assert issubclass(TaskNotFoundError, TaskAppError)
    assert issubclass(InvalidTaskError, TaskAppError)

    service = MiniTaskService()
    created = service.create_task("学习 asyncio 并发")
    assert created["id"] == 1

    try:
        service.create_task("   ")
        raise AssertionError("空标题应抛出 InvalidTaskError")
    except InvalidTaskError:
        pass

    try:
        service.get_task(999)
        raise AssertionError("不存在的 ID 应抛出 TaskNotFoundError")
    except TaskNotFoundError as err:
        assert err.task_id == 999

    ok_resp = handle_get_task_request(service, 1)
    assert ok_resp["ok"] is True and ok_resp["data"]["id"] == 1

    err_resp = handle_get_task_request(service, 999)
    assert err_resp["ok"] is False and err_resp["code"] == 404
    print("[Part 1 通过] 自定义异常层级与传播处理正确！")

    # --- 测试 Part 2 ---
    jobs = [
        ("论文检索 API", 0.2),
        ("网页搜索 API", 0.2),
        ("知识库 RAG 检索", 0.2),
        ("LLM 意图分析", 0.2),
        ("数据库历史查询", 0.2),
    ]

    sync_results, sync_elapsed = run_sync_batch(jobs)
    async_results, async_elapsed = asyncio.run(run_async_batch(jobs))

    assert len(sync_results) == len(jobs)
    assert async_results == sync_results, "异步并发返回的结果顺序和内容应与同步版本一致"
    assert sync_elapsed >= 0.9, f"同步执行 5 个 0.2s 任务耗时应 >= 0.9s，实际 {sync_elapsed:.2f}s"
    assert async_elapsed < 0.5, (
        f"异步并发执行耗时过长 ({async_elapsed:.2f}s)，检查是否误用了 time.sleep 或没有用 asyncio.gather！"
    )

    speedup = sync_elapsed / async_elapsed if async_elapsed > 0 else 0
    print(f"[Part 2 通过] 同步耗时: {sync_elapsed:.3f}s | 异步耗时: {async_elapsed:.3f}s | 加速比: {speedup:.1f}x")
    print("\n全部自测通过！你已经体会到异步 I/O 在并发网络请求中的巨大优势。")


if __name__ == "__main__":
    run_self_tests()
