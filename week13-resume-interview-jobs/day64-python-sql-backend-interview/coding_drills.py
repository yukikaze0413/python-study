r"""Day 64（第 13 周）动手练习：5 道高频 Python 面试编程题（限时 45 分钟）。

学习目标 / 业务背景：
    Python 后端与 AI Agent 岗位技术面中，手撕代码题通常围绕五大核心能力展开：
    哈希表降维优化、可哈希键分组聚合、工程级带参装饰器、低内存惰性流式生成器，
    以及高并发场景下的 `asyncio` 信号量限流控制。本练习精选 5 道最具代表性的真题，
    要求在 45 分钟内独立写完并通过全部断言测试，同时能清晰口述时间/空间复杂度与边界处理。

前置依赖与运行方式：
    1. 依赖：仅使用 Python 3.10+ 标准库，无需安装第三方包。
    2. 在 Windows PowerShell 中运行全部自测断言：
       python .\week13-resume-interview-jobs\day64-python-sql-backend-interview\coding_drills.py
       # 或进入本文件所在目录后运行：
       python .\coding_drills.py
    3. 全部通过后，建议在 `notes.md` 中总结每题的时间/空间复杂度、备选方案和边界坑点。

任务清单（按顺序完成 5 道编程题）：
    1. two_sum_indices      —— 哈希表 O(n) 查找两数之和下标
    2. group_anagrams       —— 基于不可变键（tuple / 排序字符串）做字母异位词分组
    3. retry_on_exception   —— 三层嵌套带参异常重试装饰器（保留原函数元信息）
    4. chunked_stream       —— O(chunk_size) 内存的惰性分批生成器
    5. bounded_async_gather —— 基于 asyncio.Semaphore 的有界并发异步调度器

核心工具与函数参数速查（API Reference）：
    1. enumerate(iterable: Iterable[T], start: int = 0) -> Iterator[tuple[int, T]]
       - 作用: 边遍历元素边获取索引，避免手动维护计数器或 `range(len(nums))`。

    2. dict（哈希表）与 collections.defaultdict(default_factory: Callable[[], V] | None = None)
       - 性能: `k in d`、`d[k]`、`d[k] = v` 平均时间复杂度均为 O(1)。
       - 键约束: 字典的 key 必须是可哈希（hashable）的不可变对象，如 `int`、`str`、`tuple`；
         **`list` 不可作为 dict key（会抛出 `TypeError: unhashable type: 'list'`）**！
       - `defaultdict(list)`: 访问不存在的 key 时自动初始化空列表 `[]`，常用于分组聚合。

    3. sorted(iterable, *, key=None, reverse: bool = False) -> list
       - 作用: 返回新的排序后列表（原序列不变）；配合 `tuple(sorted(word))` 或 `"".join(sorted(word))`
         可构造字母异位词的规范化不可变键（单单词耗时 O(K log K)；若均为小写英文字母，
         也可用长度 26 的计数 `tuple` 做到 O(K)）。

    4. functools.wraps(wrapped: Callable, assigned=WRAPPER_ASSIGNMENTS, updated=WRAPPER_UPDATES)
       - 作用: 装饰内部 `wrapper` 函数，将原函数的 `__name__`、`__doc__`、`__qualname__`、
         `__annotations__`、`__wrapped__` 等元信息复制到 `wrapper`，避免调试/文档/FastAPI 签名失效。

    5. iter(iterable) -> Iterator  &  itertools.islice(iterable, stop: int | None) -> Iterator
       - `iter(iterable)`: 获取可迭代对象的迭代器，确保即使传入 `list`/`tuple` 也能按进度消费。
       - `islice(it, chunk_size)`: 惰性从迭代器 `it` 最多拉取 `chunk_size` 个元素，
         内存严格控制在 O(chunk_size)，绝不把无限流或百万级生成器一次性加载进内存。

    6. 生成器 `yield` 与参数校验时机（面试高频坑点！）:
       - 若在包含 `yield` 的函数体内直接写 `if chunk_size <= 0: raise ValueError(...)`，
         调用 `chunked_stream([1, 2], 0)` 时只返回生成器对象，**直到首次 `next()`/`list()` 时才会触发异常**。
       - 工程最佳实践：外层普通函数先校验 `chunk_size <= 0` 立即抛出 `ValueError`，
         再 `return _gen()`（本文件测试调用 `list(chunked_stream([1, 2], 0))`，两种写法均可通过，
         但外层提前校验能在面试中加分！）。

    7. asyncio.Semaphore(value: int = 1)
       - 参数说明: `value` 为最大并发许可数（`< 0` 会抛出 `ValueError`）。
       - 用法: `async with sem:` 进入前获取许可（配额耗尽时挂起协程让出事件循环），
         退出时（无论正常返回还是抛异常）自动释放许可，绝不发生死锁或配额泄漏。

    8. asyncio.gather(*aws: Awaitable[T], return_exceptions: bool = False) -> Future[list[T]]
       - 参数说明:
         * `*aws`: 多个可等待对象（协程/Task），并发调度执行。
         * `return_exceptions`: `False`（默认）时任一任务抛异常立刻向外传播；`True` 时异常作为结果项返回。
       - 返回值保证: **无论各协程实际完成先后顺序如何，返回列表的顺序严格与输入参数顺序一致！**

    9. asyncio.run(coro) / asyncio.sleep(delay: float)
       - `asyncio.run(...)` 启动事件循环运行顶层协程；`await asyncio.sleep(0.02)` 模拟异步 I/O 让出控制权。
"""

from __future__ import annotations

import asyncio
import functools
from typing import Any, Awaitable, Callable, Iterable, Iterator, TypeVar

T = TypeVar("T")


# =============================================================================
# 题目 1：两数之和（哈希表，考察 dict 平均 O(1) 查找）
# =============================================================================
def two_sum_indices(nums: list[int], target: int) -> tuple[int, int] | None:
    """返回列表中两个不同下标 (i, j) 使得 nums[i] + nums[j] == target。

    Args:
        nums (list[int]): 整数列表（可包含负数、零和重复数字，无序）。
        target (int): 目标两数之和。

    Returns:
        tuple[int, int] | None: 满足 `nums[i] + nums[j] == target` 且 `i < j` 的下标二元组 `(i, j)`；
            若不存在满足条件的组合，返回 `None`。

    Raises:
        无。

    实现步骤与边界条件:
        1. 复杂度目标：时间复杂度 O(n)，空间复杂度 O(n)（严禁使用 O(n^2) 双层循环）。
        2. 维护哈希表 `seen: dict[int, int] = {}`（映射 `数值 -> 首次出现的下标`），
           使用 `for idx, num in enumerate(nums):` 单次遍历：
           - 计算补数 `complement = target - num`。
           - **先检查** `if complement in seen:`，命中则立刻返回 `(seen[complement], idx)`（天然保证 `i < j`）。
           - **后写入** `seen[num] = idx`（先查后写是避免同一元素被重复使用两次的关键！）。
        3. 边界用例：含重复值如 `nums=[3, 3], target=6` 应返回 `(0, 1)`；
           `nums=[3, 2, 4], target=6` 不能把下标 0 用两次，应返回 `(1, 2)`；空列表或无解返回 `None`。
    """
    # TODO: 使用字典记录已遍历过的 {数值: 下标}，边遍历边查找补数 (target - num)
    # 提示：先查字典再写入当前元素，避免同一元素被用两次
    raise NotImplementedError("请完成题目 1：two_sum_indices")


# =============================================================================
# 题目 2：字母异位词分组（考察字典不可变键与分组聚合）
# =============================================================================
def group_anagrams(words: list[str]) -> list[list[str]]:
    """将互为字母异位词（包含相同字母且出现次数相同）的单词分组返回。

    Args:
        words (list[str]): 单词字符串列表，例如 `["eat", "tea", "tan", "ate", "nat", "bat"]`。

    Returns:
        list[list[str]]: 分组后的二维列表；组间顺序不限，同一组内保持输入顺序，
            示例：`[["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]`。

    Raises:
        无。

    实现步骤与边界条件:
        1. 使用 `collections.defaultdict(list)`（需在函数内或模块顶部导入 `from collections import defaultdict`）
           或普通字典 `dict.setdefault(key, []).append(word)`。
        2. 为每个单词构造可哈希的不可变特征键：
           - 通用写法：`key = tuple(sorted(word))` 或 `"".join(sorted(word))`（支持任意 Unicode 字符，时间 O(N * K log K)）。
           - 进阶优化（仅限小写英文字母）：构造长度 26 的频次 `tuple`（时间 O(N * K)）。
        3. 遍历 `words` 追加到对应分组，最后返回 `list(groups.values())`。
        4. 边界用例：`words == []` 返回 `[]`；含空字符串 `[""]` 或单元素 `["a"]` 均应正确分组。
    """
    # TODO: 思考什么可以作为 dict 的不可变 key（例如排序后的 tuple 或字符计数 tuple）
    # 提示：collections.defaultdict(list) 可以让代码非常简洁
    raise NotImplementedError("请完成题目 2：group_anagrams")


# =============================================================================
# 题目 3：带参数的异常重试装饰器（考察闭包、functools.wraps、工程实践）
# =============================================================================
def retry_on_exception(
    max_retries: int = 3,
    exceptions: tuple[type[BaseException], ...] = (Exception,),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """构造一个带参数的异常重试装饰器。

    Args:
        max_retries (int, optional): 首次调用失败后允许的最大重试次数，必须 `>= 0`，默认 `3`
            （即总执行次数上限为 `1 + max_retries` 次）。
        exceptions (tuple[type[BaseException], ...], optional): 允许触发重试的异常类型元组，
            默认 `(Exception,)`；未在该元组内的异常必须立刻向上抛出、不得重试。

    Returns:
        Callable[[Callable[..., T]], Callable[..., T]]: 接收被装饰函数并返回包装函数的装饰器。

    Raises:
        ValueError: 当 `max_retries < 0` 时在构造装饰器阶段立即抛出。
        BaseException: 被装饰函数抛出不在 `exceptions` 中的异常，或耗尽重试次数后，
            重新抛出最后一次捕获到的原始异常。

    实现步骤与边界条件:
        1. 外层工厂 `retry_on_exception(max_retries, exceptions)`：
           立即校验 `if max_retries < 0: raise ValueError(...)`。
        2. 中层装饰器 `def decorator(func: Callable[..., T]) -> Callable[..., T]:`：
           使用 `@functools.wraps(func)` 装饰内层 `wrapper(*args: Any, **kwargs: Any) -> T`，
           确保保留 `func.__name__` 与 `func.__doc__`。
        3. 内层 `wrapper`：
           循环 `for attempt in range(max_retries + 1):`：
           - `try: return func(*args, **kwargs)`
           - `except exceptions:` 若 `attempt == max_retries` 直接 `raise`（保留原始 traceback），否则继续下一轮。
        4. 边界用例：`max_retries == 0` 时函数仅执行 1 次，失败即抛错；
           `TypeError` 不在 `exceptions=(ValueError,)` 中时仅调用 1 次便直接抛出。
    """
    # TODO: 实现三层嵌套的带参装饰器（外层接参数 -> 中层接 func -> 内层 wrapper）
    # 提示：检查 max_retries < 0；在 wrapper 里用 for attempt in range(max_retries + 1)
    raise NotImplementedError("请完成题目 3：retry_on_exception")


# =============================================================================
# 题目 4：惰性分批生成器（考察迭代器、yield、内存 O(chunk_size)）
# =============================================================================
def chunked_stream(iterable: Iterable[T], chunk_size: int) -> Iterator[list[T]]:
    """按固定大小 chunk_size 惰性切分任意可迭代对象。

    Args:
        iterable (Iterable[T]): 任意可迭代对象（列表、元组、文件行流或惰性生成器表达式）。
        chunk_size (int): 每批元素的最大数量，必须严格大于 `0`。

    Yields:
        list[T]: 长度至多为 `chunk_size` 的元素列表（最后一批不足时按实际剩余数量返回）。

    Raises:
        ValueError: 当 `chunk_size <= 0` 时抛出。

    实现步骤与边界条件:
        1. 首先校验 `if chunk_size <= 0: raise ValueError("chunk_size 必须大于 0")`
           （进阶建议：可将真正含 `yield` 的逻辑放到内部 `_generator()` 并由外层函数 `return _generator()`，
           这样即便尚未开始迭代也能立即校验参数）。
        2. **严禁**调用 `list(iterable)` 全量展开，必须保持空间复杂度 O(chunk_size)！
        3. 两种推荐实现方式：
           - 方式 A（手动缓冲）：维护 `batch: list[T] = []`，逐个 `append`，满 `chunk_size` 即 `yield batch` 并重置 `batch = []`；
             循环结束后若 `batch` 非空，再 `yield batch`。
           - 方式 B（标准库 `itertools.islice`）：`it = iter(iterable)`，在 `while` 循环中每次执行
             `batch = list(itertools.islice(it, chunk_size))`，为空则 `break`，否则 `yield batch`。
        4. 边界用例：空输入 `[]` 不 `yield` 任何内容；`len(data)` 不是 `chunk_size` 整数倍时（如 7 按 3 切分）
           应产出 `[[0, 1, 2], [3, 4, 5], [6]]`。
    """
    # TODO: 使用 yield 实现惰性分批输出
    # 提示：可以手动维护一个 batch: list[T] = []，满 chunk_size 就 yield 并重置，
    #       或者使用 itertools.islice(iter(iterable), chunk_size)
    raise NotImplementedError("请完成题目 4：chunked_stream")


# =============================================================================
# 题目 5：带并发上限的异步任务执行器（考察 asyncio.Semaphore 与 gather）
# =============================================================================
async def bounded_async_gather(
    coro_factories: list[Callable[[], Awaitable[T]]],
    max_concurrency: int,
) -> list[T]:
    """并发执行一组异步任务工厂函数，但同一时刻运行中的任务数不超过 max_concurrency。

    Args:
        coro_factories (list[Callable[[], Awaitable[T]]]): 无参异步任务工厂函数列表；
            每个元素调用 `factory()` 后返回一个可等待协程对象（使用工厂而非直接传协程可延迟创建，
            避免入参校验失败时触发 `RuntimeWarning: coroutine was never awaited`）。
        max_concurrency (int): 允许同时运行的协程数量上限，必须严格大于 `0`。

    Returns:
        list[T]: 所有任务的返回值列表，**顺序与输入的 `coro_factories` 严格一一对应**。

    Raises:
        ValueError: 当 `max_concurrency <= 0` 时立即抛出。

    实现步骤与边界条件:
        1. 先校验 `if max_concurrency <= 0: raise ValueError("max_concurrency 必须大于 0")`。
        2. 若 `not coro_factories`，可直接返回 `[]`。
        3. 创建信号量 `sem = asyncio.Semaphore(max_concurrency)`，并定义内部包装协程：
           `async def run_one(factory: Callable[[], Awaitable[T]]) -> T:`
           在 `async with sem:` 上下文中执行 `return await factory()`。
        4. 使用 `return list(await asyncio.gather(*(run_one(f) for f in coro_factories)))`
           并发调度所有任务并保序汇总结果。
        5. 边界用例：任务数大于 `max_concurrency` 时峰值并发严格 `<= max_concurrency`；
           若用 `async with sem:`，单个协程抛出异常时信号量也会自动释放。
    """
    # TODO: 使用 asyncio.Semaphore(max_concurrency) 包装每个任务，再用 asyncio.gather 汇总
    # 提示：定义内部 async def run_one(factory): async with sem: return await factory()
    raise NotImplementedError("请完成题目 5：bounded_async_gather")


# =============================================================================
# 自测断言（请不要修改测试用例，全部通过即达标）
# =============================================================================
def _run_tests() -> None:
    # 测试 1：two_sum_indices
    assert two_sum_indices([2, 7, 11, 15], 9) == (0, 1)
    assert two_sum_indices([3, 2, 4], 6) == (1, 2)
    assert two_sum_indices([3, 3], 6) == (0, 1)
    assert two_sum_indices([1, 2, 3], 10) is None
    print("[PASS] 题目 1: two_sum_indices")

    # 测试 2：group_anagrams
    grouped = group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"])
    normalized = sorted(sorted(g) for g in grouped)
    assert normalized == [["ate", "eat", "tea"], ["bat"], ["nat", "tan"]]
    assert group_anagrams([]) == []
    print("[PASS] 题目 2: group_anagrams")

    # 测试 3：retry_on_exception
    attempts = {"count": 0}

    @retry_on_exception(max_retries=2, exceptions=(ValueError,))
    def flaky_call() -> str:
        """测试用不稳定函数。"""
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ValueError("temporary error")
        return "ok"

    assert flaky_call.__name__ == "flaky_call"
    assert flaky_call.__doc__ == "测试用不稳定函数。"
    assert flaky_call() == "ok"
    assert attempts["count"] == 3

    # 未匹配异常不应重试
    wrong_exc_attempts = {"count": 0}

    @retry_on_exception(max_retries=3, exceptions=(ValueError,))
    def type_err_call() -> None:
        wrong_exc_attempts["count"] += 1
        raise TypeError("do not retry")

    try:
        type_err_call()
        raise AssertionError("应该抛出 TypeError")
    except TypeError:
        assert wrong_exc_attempts["count"] == 1
    print("[PASS] 题目 3: retry_on_exception")

    # 测试 4：chunked_stream
    gen = (x for x in range(7))
    chunks = list(chunked_stream(gen, 3))
    assert chunks == [[0, 1, 2], [3, 4, 5], [6]]
    assert list(chunked_stream([], 3)) == []
    try:
        list(chunked_stream([1, 2], 0))
        raise AssertionError("chunk_size <= 0 应该抛出 ValueError")
    except ValueError:
        pass
    print("[PASS] 题目 4: chunked_stream")

    # 测试 5：bounded_async_gather
    async def test_async() -> None:
        active = 0
        peak = 0

        def make_task(val: int) -> Callable[[], Awaitable[int]]:
            async def _task() -> int:
                nonlocal active, peak
                active += 1
                peak = max(peak, active)
                await asyncio.sleep(0.02)
                active -= 1
                return val * 10

            return _task

        factories = [make_task(i) for i in range(6)]
        results = await bounded_async_gather(factories, max_concurrency=2)
        assert results == [0, 10, 20, 30, 40, 50]
        assert peak <= 2, f"峰值并发 {peak} 超过了限制 2"

    asyncio.run(test_async())
    print("[PASS] 题目 5: bounded_async_gather")
    print("\n恭喜！Day 64 全部 5 道 Python 面试题通过！")


if __name__ == "__main__":
    _run_tests()
