"""Day 13（第 2 周）动手练习：自定义异常层级设计 + 同步 vs 异步 I/O 并发耗时对比实验。

学习目标 / 业务背景：
    后端服务与 AI Agent 编排系统经常需要同时面对两类核心工程问题：
    1. 分层错误处理：底层 Service 不应该直接 `print()` 吞掉错误，而是抛出语义清晰的自定义异常
       （如 `TaskNotFoundError`、`InvalidTaskError`），由上层 API / CLI 统一捕获并转为结构化响应（如 404/400）。
    2. I/O 并发加速：当一个 Agent 请求需要同时调用检索 API、数据库查询、LLM 接口等多个耗时 I/O 时，
       同步串行会让延迟线性叠加，而 `asyncio` 协程并发（`asyncio.gather`）可让总耗时接近最慢的单次请求。

前置依赖与运行方式（Windows PowerShell，在 day13-exceptions-async-review 目录执行）：
    1. 仅使用 Python 标准库（`asyncio`、`time`），无需额外安装第三方包。
    2. 完成全部 TODO 后运行自测：
       python exercise.py

任务清单：
    Part 1（自定义异常与分层传播）：
        1. 完善 `TaskNotFoundError.__init__(self, task_id)`。
        2. 实现 `MiniTaskService.create_task(self, title)` 与 `get_task(self, task_id)`。
        3. 实现上层适配函数 `handle_get_task_request(service, task_id)`。
    Part 2（同步 vs 异步并发实验）：
        4. 实现同步模拟函数 `simulate_request_sync(name, delay)` 与串行批量执行 `run_sync_batch(jobs)`。
        5. 实现异步模拟函数 `simulate_request_async(name, delay)` 与并发批量执行 `run_async_batch(jobs)`。

核心工具与函数参数速查（API Reference）：
    1. super().__init__(*args)（异常子类初始化）
       - 用法：在自定义异常的 `__init__` 中保存业务属性（如 `self.task_id = task_id`），
         并调用 `super().__init__(message)` 设置 `str(err)` 返回的错误描述。
       - 注意：忘记调用 `super().__init__(...)` 会导致 `str(err)` 为空字符串！

    2. issubclass(cls: type, classinfo: type | tuple[type, ...]) -> bool
       - 参数：`cls` 为待检类；`classinfo` 为父类或父类元组。
       - 返回：`cls` 是否继承自 `classinfo`（类本身也视为自己的子类）。

    3. time.sleep(secs: float) -> None
       - 参数：`secs` 为阻塞休眠秒数（可为浮点数如 `0.2`）。
       - 坑点：它是同步阻塞调用，**绝对不要在 `async def` 协程中使用 `time.sleep`**，
         否则会卡死整个事件循环，并发优势归零！

    4. time.perf_counter() -> float
       - 参数：无。
       - 返回：单调递增的高精度性能计时器时间戳（单位：秒，仅用于计算两个时间点的差值 `end - start`）。
       - 注意：不要用 `time.time()` 测耗时（系统时钟可能被 NTP 回拨）；测耗时始终首选 `time.perf_counter()`。

    5. asyncio.sleep(delay: float, result: Any = None) -> Awaitable[Any]
       - 参数：`delay` 为非阻塞等待秒数；`result` 为可选返回值（默认 `None`）。
       - 用法：必须在 `async def` 协程内配合 `await asyncio.sleep(delay)` 使用，主动让出事件循环控制权给其他协程。

    6. asyncio.gather(*aws, return_exceptions: bool = False) -> Future[list[Any]]
       - 参数：
         - `*aws`：解包传入多个协程对象或 Task（如 `await asyncio.gather(*coroutines)`）；
         - `return_exceptions=False`：默认任一协程抛异常即向上传播；设为 `True` 则把异常对象作为结果元素返回。
       - 返回：与输入顺序严格一致的结果列表（即使后面的任务先完成，结果顺序也与输入参数顺序一致！）。
       - 坑点：常见错误是写成 `asyncio.gather(coroutines)` 忘记 `*` 解包，会触发 `TypeError: An asyncio.Future, a coroutine or an awaitable is required`。

    7. asyncio.run(main: Coroutine, *, debug: bool | None = None) -> Any
       - 参数：`main` 为顶层协程对象（如 `run_async_batch(jobs)`）。
       - 返回：顶层协程的返回值。
       - 注意：自动创建事件循环、运行协程直至结束并关闭循环；不要在已经运行事件循环的协程内部再次调用 `asyncio.run()`。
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
        """初始化未找到任务异常，记录缺失的 `task_id` 并设置错误消息。

        Args:
            task_id (int): 未查询到的任务 ID。

        实现步骤与边界条件:
            1. 保存业务上下文属性：`self.task_id = task_id`（供上层捕获后做日志/错误码处理）。
            2. 调用 `super().__init__(f"找不到任务 ID: {task_id}")`，保证 `str(err)` 有可读提示。
        """
        self.task_id = task_id
        super().__init__(f"找不到任务 ID: {task_id}")


class InvalidTaskError(TaskAppError):
    """当任务标题或参数不合法时抛出。"""


class MiniTaskService:
    """演示分层抛出自定义异常的迷你任务服务层（底层不直接 print 错误）。"""

    def __init__(self):
        self._tasks = {}
        self._next_id = 1

    def create_task(self, title):
        """校验标题并创建一条新任务存入内存字典。

        Args:
            title (str): 任务标题，必须是非空字符串（去除首尾空白后长度 >= 1）。

        Returns:
            dict[str, object]: 新建任务字典，结构为 `{"id": int, "title": str}`。

        Raises:
            InvalidTaskError: 当 `title` 不是 `str` 或 `title.strip()` 为空时抛出。

        实现步骤与边界条件:
            1. 检查 `isinstance(title, str)` 及 `cleaned = title.strip()` 非空，不满足则 `raise InvalidTaskError(...)`。
            2. 分配当前 `task_id = self._next_id`，构造 `task = {"id": task_id, "title": cleaned}`。
            3. 存入 `self._tasks[task_id] = task`，自增 `self._next_id += 1`，返回 `task`。
        """
        if not isinstance(title, str) or not title.strip():
            raise InvalidTaskError("任务标题必须是非空字符串")
        cleaned = title.strip()
        task_id = self._next_id
        task = {"id": task_id, "title": cleaned}
        self._tasks[task_id] = task
        self._next_id += 1
        return task

    def get_task(self, task_id):
        """按 ID 获取任务；不存在时抛出 `TaskNotFoundError`。

        Args:
            task_id (int): 要查询的任务 ID。

        Returns:
            dict[str, object]: 对应的任务字典 `{"id": int, "title": str}`。

        Raises:
            TaskNotFoundError: 当 `task_id` 不在 `self._tasks` 中时抛出 `TaskNotFoundError(task_id)`。

        实现步骤与边界条件:
            1. 使用 `task = self._tasks.get(task_id)` 查找。
            2. 若 `task is None`，抛出 `TaskNotFoundError(task_id)`；否则返回 `task`。
        """
        task = self._tasks.get(task_id)
        if task is None:
            raise TaskNotFoundError(task_id)
        return task


def handle_get_task_request(service, task_id):
    """模拟上层接口 / CLI 统一捕获业务异常并转为友好结构化返回。

    Args:
        service (MiniTaskService): 任务服务实例。
        task_id (int): 客户端请求查询的任务 ID。

    Returns:
        dict[str, object]: 统一响应字典：
            - 查询成功：`{"ok": True, "data": task_dict}`
            - 找不到任务：`{"ok": False, "error": str(err), "code": 404}`

    Raises:
        非 `TaskNotFoundError` 的意外异常不在此静默吞掉，应继续向上暴露。

    实现步骤与边界条件:
        1. 在 `try` 块中调用 `task = service.get_task(task_id)` 并返回成功字典。
        2. 使用 `except TaskNotFoundError as err:` 捕获异常，返回包含 `ok=False`、`error=str(err)`、`code=404` 的字典。
    """
    try:
        task = service.get_task(task_id)
        return {"ok": True, "data": task}
    except TaskNotFoundError as err:
        return {"ok": False, "error": str(err), "code": 404}


# ============================================================
# Part 2: 同步 vs 异步并发对比实验
# ============================================================


def simulate_request_sync(name, delay):
    """同步模拟一次耗时 `delay` 秒的网络 I/O 请求（使用 `time.sleep`）。

    Args:
        name (str): 请求或下游服务名称（例如 `"论文检索 API"`）。
        delay (float): 模拟网络等待耗时（秒）。

    Returns:
        str: 完成描述字符串，严格遵循格式 `f"{name} 完成 (耗时 {delay}s)"`。

    实现步骤与边界条件:
        1. 调用 `time.sleep(delay)` 模拟阻塞等待。
        2. 返回 `f"{name} 完成 (耗时 {delay}s)"`（注意空格与括号须与异步版本完全一致以便断言比对）。
    """
    time.sleep(delay)
    return f"{name} 完成 (耗时 {delay}s)"


def run_sync_batch(jobs):
    """按顺序同步串行执行一批模拟请求，并统计总耗时。

    Args:
        jobs (list[tuple[str, float]]): 任务列表，每项为 `(name, delay)` 元组，
            例如 `[("API-1", 0.2), ("API-2", 0.2)]`。

    Returns:
        tuple[list[str], float]: `(results_list, elapsed_seconds)`，
            `results_list` 顺序与 `jobs` 一致，`elapsed_seconds` 为总耗时秒数。

    实现步骤与边界条件:
        1. 用 `start = time.perf_counter()` 记录开始时间。
        2. 依次遍历 `jobs` 调用 `simulate_request_sync(name, delay)` 收集结果列表。
        3. 计算 `elapsed = time.perf_counter() - start`，返回 `(results, elapsed)`。
        4. 边界：若 `jobs` 为空列表，应返回 `([], elapsed)`。
    """
    start = time.perf_counter()
    results = [simulate_request_sync(name, delay) for name, delay in jobs]
    elapsed = time.perf_counter() - start
    return results, elapsed


async def simulate_request_async(name, delay):
    """异步模拟一次耗时 `delay` 秒的网络 I/O 请求（必须使用 `await asyncio.sleep`）。

    Args:
        name (str): 请求或下游服务名称。
        delay (float): 模拟异步网络等待耗时（秒）。

    Returns:
        str: 完成描述字符串，格式严格为 `f"{name} 完成 (耗时 {delay}s)"`。

    实现步骤与边界条件:
        1. 使用 `await asyncio.sleep(delay)` 挂起当前协程（切勿误用同步阻塞的 `time.sleep`！）。
        2. 返回 `f"{name} 完成 (耗时 {delay}s)"`。
    """
    await asyncio.sleep(delay)
    return f"{name} 完成 (耗时 {delay}s)"


async def run_async_batch(jobs):
    """使用 `asyncio.gather()` 并发执行一批异步任务，并统计总耗时。

    Args:
        jobs (list[tuple[str, float]]): 任务列表，每项为 `(name, delay)` 元组。

    Returns:
        tuple[list[str], float]: `(results_list, elapsed_seconds)`，
            其中 `results_list` 与 `jobs` 顺序一致，5 个 0.2s 任务的并发总耗时应远小于 0.5s。

    实现步骤与边界条件:
        1. 用 `start = time.perf_counter()` 记录开始时间。
        2. 先构造协程列表：`coroutines = [simulate_request_async(name, delay) for name, delay in jobs]`。
           切勿在 `for` 循环中逐个 `await simulate_request_async(...)`，否则会退化成串行执行！
        3. 用 `results = await asyncio.gather(*coroutines)` 并发执行（注意星号 `*` 解包）。
        4. 计算 `elapsed = time.perf_counter() - start`，返回 `(list(results), elapsed)`。
    """
    start = time.perf_counter()
    coroutines = [simulate_request_async(name, delay) for name, delay in jobs]
    results = await asyncio.gather(*coroutines)
    elapsed = time.perf_counter() - start
    return list(results), elapsed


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
