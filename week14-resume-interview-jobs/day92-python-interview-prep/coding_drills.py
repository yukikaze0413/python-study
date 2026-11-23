"""Day 92 练习：5 道高频 Python 面试编程题（限时 45 分钟）。

使用说明：
1. 先不看参考答案，逐题补全 TODO 部分。
2. 直接运行本文件执行全部断言测试：
   python coding_drills.py
3. 全部通过后，在 notes.md 中记录每题的时间/空间复杂度和踩坑点。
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

    要求：
    - 时间复杂度 O(n)，空间复杂度 O(n)。
    - 保证 i < j；若不存在满足条件的组合，返回 None。
    - 同一个下标不能重复使用两次。
    """
    # TODO: 使用字典记录已遍历过的 {数值: 下标}，边遍历边查找补数 (target - num)
    # 提示：先查字典再写入当前元素，避免同一元素被用两次
    raise NotImplementedError("请完成题目 1：two_sum_indices")


# =============================================================================
# 题目 2：字母异位词分组（考察字典不可变键与分组聚合）
# =============================================================================
def group_anagrams(words: list[str]) -> list[list[str]]:
    """将互为字母异位词（包含相同字母且出现次数相同）的单词分组返回。

    示例：
        输入: ["eat", "tea", "tan", "ate", "nat", "bat"]
        输出（组间顺序不限，组内保持输入顺序）:
            [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]]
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
    """构造一个重试装饰器。

    要求：
    - 当被装饰函数抛出 `exceptions` 中的异常时，最多重试 `max_retries` 次
      （即总调用次数最多为 1 + max_retries 次）。
    - 如果重试后成功，立即返回结果。
    - 如果超出最大重试次数仍失败，重新抛出最后一次捕获的异常。
    - 如果抛出不在 `exceptions` 中的异常，不要重试，直接向上抛出。
    - 必须使用 @functools.wraps 保留原函数的 __name__ 和 __doc__。
    - 若 max_retries < 0，应抛出 ValueError。
    """
    # TODO: 实现三层嵌套的带参装饰器（外层接参数 -> 中层接 func -> 内层 wrapper）
    # 提示：检查 max_retries < 0；在 wrapper 里用 for attempt in range(max_retries + 1)
    raise NotImplementedError("请完成题目 3：retry_on_exception")


# =============================================================================
# 题目 4：惰性分批生成器（考察迭代器、yield、内存 O(chunk_size)）
# =============================================================================
def chunked_stream(iterable: Iterable[T], chunk_size: int) -> Iterator[list[T]]:
    """按固定大小 chunk_size 惰性切分任意可迭代对象。

    要求：
    - chunk_size <= 0 时抛出 ValueError。
    - 不能先将整个 iterable 转成 list（必须支持生成器或超大流式数据）。
    - 最后一批不足 chunk_size 时，按实际剩余元素 yield。
    - 输入为空时，不 yield 任何内容。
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

    要求：
    - max_concurrency <= 0 时抛出 ValueError。
    - 返回值列表的顺序必须与输入的 coro_factories 一一对应。
    - 同一时刻处于执行状态的协程数量严格 <= max_concurrency。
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
    print("\n恭喜！Day 92 全部 5 道 Python 面试题通过！")


if __name__ == "__main__":
    _run_tests()
