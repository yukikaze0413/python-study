r"""Day 55（第 11 周）动手练习：限流（滑动窗口 / 令牌桶）、单次超时控制与指数退避重试。

学习目标 / 业务背景：
    LLM API 与外部检索接口天生具有不可靠性：速率限制（HTTP 429）、服务端抖动（HTTP 502/503）、
    请求挂死（Timeout）以及配置错误（HTTP 401）。如果工具层缺少韧性保护（Resilience），一次瞬时
    抖动就会导致整条 Agent 链路 500 崩溃；反之，如果对 401 盲目无限重试又会造成雪崩与浪费。
    本练习要求手写滑动窗口限流器、令牌桶限流器、带单次超时与随机抖动（Jitter）的指数退避重试装饰器，
    并将三者与优雅降级整合进 `ResilientToolExecutor`，通过内置故障注入自测。

前置依赖与运行方式：
    - 依赖：仅使用 Python 标准库（Python 3.10+，`asyncio` / `collections.deque` / `functools` / `random`）。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week11-agent-engineering-deploy\day55-ratelimit-timeout-retry"
      python resilience.py
      ```

任务清单（按推荐实现顺序）：
    1. `SlidingWindowRateLimiter`（`_evict_expired`, `allow`, `acquire`）：基于单调时钟与双端队列实现滑动窗口限流。
    2. `TokenBucketRateLimiter`（`_refill`, `try_acquire`）：实现允许短时突发并控平均速率的令牌桶限流器。
    3. `async_retry_with_timeout(...)`：实现“每次尝试单独计时超时 + 仅对可重试异常指数退避加抖动 + 不可重试异常立即失败”的异步装饰器。
    4. `ResilientToolExecutor.safe_search(query)`：串联“限流 -> 超时+重试 -> 最终失败优雅降级”完整链路。

核心工具与函数参数速查（API Reference）：
    1. `time.monotonic() -> float`
       - 作用：返回单调递增、不受 NTP 系统时间回拨影响的时钟秒数，是实现限流器窗口与令牌补充的**唯一正确时钟**
         （切勿用 `time.time()`，系统时钟回拨会导致限流器永久卡死或令牌变成负数！）。
    2. `collections.deque(iterable=(), maxlen=None)`
       - 常用方法：`dq.append(x)` 右侧 O(1) 入队；`dq.popleft()` 左侧 O(1) 弹出最旧时间戳；`dq[0]` 查看队首最旧元素。
       - 优势：相比 `list.pop(0)`（O(n)），`deque.popleft()` 是严格 O(1) 时间复杂度。
    3. `asyncio.wait_for(aw: Awaitable[T], timeout: float | None) -> Coroutine[Any, Any, T]`
       - 参数：`aw` 待执行的协程；`timeout` 单次调用最大等待秒数（`None` 表示永不超时）。
       - 返回：协程在时限内完成则返回其结果 `T`。
       - 异常：超时后会**自动取消**内部协程并抛出 `TimeoutError`（Python 3.11+ `asyncio.TimeoutError` 即内置 `TimeoutError` 别名）。
    4. `functools.wraps(wrapped: Callable)`
       - 作用：装饰器内部包装函数必备，保留原异步函数的 `__name__`、`__doc__` 与类型注解，避免日志/监控全变成 `"wrapper"`。
    5. `random.uniform(a: float, b: float) -> float`
       - 参数：返回 `[a, b]` 区间内均匀分布的随机浮点数，用于为退避等待叠加随机抖动 `random.uniform(0, jitter)`，
         防止大量失败请求在同一毫秒齐刷刷重试引发“惊群效应（Thundering Herd）”。
    6. `asyncio.sleep(delay: float)`
       - 作用：在 `SlidingWindowRateLimiter.acquire` 与退避重试等待阶段非阻塞挂起当前协程。
"""

from __future__ import annotations

import asyncio
import functools
import random
import time
from collections import deque
from typing import Any, Awaitable, Callable, TypeVar

T = TypeVar("T")


class RetryableToolError(Exception):
    """可重试异常：如 HTTP 429、502、503、瞬时网络错误。"""


class NonRetryableToolError(Exception):
    """不可重试异常：如 HTTP 400 参数错误、401/403 密钥无效。"""


class SlidingWindowRateLimiter:
    """基于单调时钟的异步滑动窗口限流器。"""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        if max_requests <= 0 or window_seconds <= 0:
            raise ValueError("max_requests 和 window_seconds 必须大于 0")
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._timestamps: deque[float] = deque()

    def _evict_expired(self, now: float) -> None:
        """移除滑动窗口外（早于或等于 `now - self.window_seconds`）的过期时间戳。

        Args:
            now (float): 当前 `time.monotonic()` 时间戳（秒）。

        Returns:
            None（原地修改 `self._timestamps`）。

        Raises:
            无。

        实现步骤与边界条件:
            1. 计算过期边界 `cutoff = now - self.window_seconds`。
            2. 使用 `while self._timestamps and self._timestamps[0] <= cutoff:` 不断调用 `self._timestamps.popleft()`。
            3. 因为时间戳按单调递增顺序从右侧 `append`，队首永远是最旧记录，所以一旦 `self._timestamps[0] > cutoff` 即可停止。
        """
        # TODO: 循环弹出 self._timestamps 左侧已过期的记录
        # 提示: cutoff = now - self.window_seconds
        raise NotImplementedError("请在 Day 55 练习中完成 _evict_expired 的实现")

    def allow(self) -> bool:
        """非阻塞检查当前窗口是否有剩余配额；允许则记账并返回 True，否则返回 False。

        Args:
            无。

        Returns:
            bool: 允许本次请求返回 `True`（并已将当前时间戳压入队尾）；触发限流返回 `False`。

        Raises:
            无。

        实现步骤与边界条件:
            1. 获取 `now = time.monotonic()` 并调用 `self._evict_expired(now)`。
            2. 若 `len(self._timestamps) < self.max_requests`：执行 `self._timestamps.append(now)` 并返回 `True`。
            3. 否则返回 `False`。
        """
        # TODO: 获取 now = time.monotonic()，先清理过期记录，再判断 len(self._timestamps) < self.max_requests
        raise NotImplementedError("请在 Day 55 练习中完成 allow 的实现")

    async def acquire(self) -> None:
        """异步等待直到滑动窗口内有可用配额为止。

        Args:
            无。

        Returns:
            None（返回时表示已成功占用 1 个窗口配额）。

        Raises:
            无。

        实现步骤与边界条件:
            1. 使用 `while True:` 循环：若 `self.allow()` 为 `True`，立即 `return`。
            2. 若被限流，队首 `self._timestamps[0]` 是最早过期的记录，计算：
               `wait_time = (self._timestamps[0] + self.window_seconds) - time.monotonic()`。
            3. 仅在 `wait_time > 0` 时执行 `await asyncio.sleep(wait_time)`（否则直接进入下一轮，避免传递负数或陷入死等；
               多协程竞争场景下醒来后可能被别人抢走配额，因此必须用 `while` 再次校验 `self.allow()`）。
        """
        # TODO: 循环尝试 self.allow()；若被限流，计算 wait_time = (self._timestamps[0] + self.window_seconds) - time.monotonic()
        # TODO: 若 wait_time > 0，则 await asyncio.sleep(wait_time)
        raise NotImplementedError("请在 Day 55 练习中完成 acquire 的实现")


class TokenBucketRateLimiter:
    """令牌桶限流器：允许短时突发（capacity），同时控制长期平均速率（refill_rate）。"""

    def __init__(self, capacity: float, refill_rate: float) -> None:
        if capacity <= 0 or refill_rate <= 0:
            raise ValueError("capacity 和 refill_rate 必须大于 0")
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self._last_refill = time.monotonic()

    def _refill(self) -> None:
        """按距离上次补充经过的秒数，惰性补充令牌（上限封顶为 `self.capacity`）。

        Args:
            无。

        Returns:
            None（原地更新 `self.tokens` 与 `self._last_refill`）。

        Raises:
            无。

        实现步骤与边界条件:
            1. 获取 `now = time.monotonic()` 与 `elapsed = max(0.0, now - self._last_refill)`。
            2. 更新 `self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)`。
            3. 更新 `self._last_refill = now`。
        """
        # TODO: elapsed = time.monotonic() - self._last_refill
        # TODO: self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        # TODO: 更新 self._last_refill
        raise NotImplementedError("请在 Day 55 练习中完成 _refill 的实现")

    def try_acquire(self, cost: float = 1.0) -> bool:
        """尝试非阻塞消费指定数量的令牌。

        Args:
            cost (float, optional): 本次请求需要消耗的令牌数（必须 `> 0`），默认 `1.0`。

        Returns:
            bool: 桶内剩余令牌 `>= cost` 时扣除令牌并返回 `True`；否则不扣减并返回 `False`。

        Raises:
            ValueError: 当 `cost <= 0` 时建议抛出 `ValueError`。

        实现步骤与边界条件:
            1. 若 `cost <= 0`，抛出 `ValueError("cost 必须大于 0")`。
            2. 先调用 `self._refill()` 结算最新令牌余额。
            3. 若 `self.tokens >= cost`，执行 `self.tokens -= cost` 并返回 `True`；否则返回 `False`。
        """
        # TODO: 先调用 self._refill()，判断 self.tokens >= cost
        raise NotImplementedError("请在 Day 55 练习中完成 try_acquire 的实现")


def async_retry_with_timeout(
    max_attempts: int = 3,
    timeout_seconds: float = 2.0,
    base_delay: float = 0.2,
    max_delay: float = 4.0,
    jitter: float = 0.1,
    retryable_exceptions: tuple[type[BaseException], ...] = (
        RetryableToolError,
        TimeoutError,
    ),
) -> Callable[[Callable[..., Awaitable[T]]], Callable[..., Awaitable[T]]]:
    """为异步函数增加单次调用超时控制与指数退避（+随机抖动）重试的装饰器工厂。

    Args:
        max_attempts (int, optional): 最大总尝试次数（必须 `>= 1`，如 `3` 表示 1 次初次调用 + 最多 2 次重试），默认 `3`。
        timeout_seconds (float, optional): **单次尝试**的超时上限（秒，必须 `> 0`），默认 `2.0`。
        base_delay (float, optional): 第 1 次重试的基础退避延迟（秒），后续按 `2 ** (attempt - 1)` 指数翻倍，默认 `0.2`。
        max_delay (float, optional): 退避延迟上限（封顶秒数，不含 jitter），默认 `4.0`。
        jitter (float, optional): 随机抖动上限（秒），在退避时间上加 `random.uniform(0, jitter)`，默认 `0.1`。
        retryable_exceptions (tuple[type[BaseException], ...], optional): 允许触发重试的异常元组，
            默认 `(RetryableToolError, TimeoutError)`。

    Returns:
        Callable: 接收异步函数并返回增强后异步包装函数的装饰器。

    Raises:
        ValueError: 当 `max_attempts < 1` 或 `timeout_seconds <= 0` 时建议立即校验并抛出。
        BaseException: 当遇到不在 `retryable_exceptions` 中的异常（如 `NonRetryableToolError`）时**立即抛出且不重试**；
            当可重试异常耗尽 `max_attempts` 次后，重新抛出最后一次捕获到的异常。

    实现步骤与边界条件:
        在内部 `wrapper(*args, **kwargs)` 中：
        1. `for attempt in range(1, max_attempts + 1):`
        2. 在 `try:` 块内执行 `return await asyncio.wait_for(func(*args, **kwargs), timeout=timeout_seconds)`。
        3. 在 `except retryable_exceptions:` 块内：
           - 若 `attempt == max_attempts`，直接 `raise` 抛出原异常；
           - 否则计算 `delay = min(max_delay, base_delay * (2 ** (attempt - 1))) + (random.uniform(0, jitter) if jitter > 0 else 0.0)`；
           - 执行 `await asyncio.sleep(delay)` 进入下一轮。
        4. 其他未匹配 `retryable_exceptions` 的异常（如 `NonRetryableToolError`、`asyncio.CancelledError`）不要捕获，让其直接快速失败向上传播！
    """

    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            # TODO: 实现带超时与指数退避重试的核心循环
            raise NotImplementedError("请在 Day 55 练习中完成 async_retry_with_timeout 的实现")

        return wrapper

    return decorator


class FlakySearchService:
    """用于故障注入测试的模拟外部搜索服务。"""

    def __init__(self, plan: list[str]) -> None:
        """plan 定义每次调用的行为序列，例如 ['429', 'timeout', 'ok']。"""
        self.plan = plan
        self.call_count = 0

    async def search(self, query: str) -> dict[str, Any]:
        idx = min(self.call_count, len(self.plan) - 1)
        action = self.plan[idx]
        self.call_count += 1

        if action == "429":
            raise RetryableToolError("HTTP 429 Too Many Requests")
        if action == "503":
            raise RetryableToolError("HTTP 503 Service Unavailable")
        if action == "401":
            raise NonRetryableToolError("HTTP 401 Invalid API Key")
        if action == "timeout":
            await asyncio.sleep(5.0)  # 故意超过测试超时阈值
        await asyncio.sleep(0.05)
        return {"query": query, "results": [f"Result for {query}"]}


class ResilientToolExecutor:
    """将限流器、超时重试与降级策略整合到 Agent 工具调用中。"""

    def __init__(
        self,
        service: FlakySearchService,
        limiter: SlidingWindowRateLimiter,
        max_attempts: int = 3,
        timeout_seconds: float = 0.3,
    ) -> None:
        self.service = service
        self.limiter = limiter
        self.max_attempts = max_attempts
        self.timeout_seconds = timeout_seconds

    async def safe_search(self, query: str) -> dict[str, Any]:
        """执行受保护的搜索：每次尝试前先限流，再经超时+指数退避重试，最终失败时优雅降级返回字典。

        Args:
            query (str): 搜索查询字符串。

        Returns:
            dict[str, Any]: 标准化工具响应字典，避免未捕获异常导致整个 Agent 崩溃：
                - 成功时：`{"ok": True, "data": <service 返回值>, "fallback": False}`
                - 失败降级时：`{"ok": False, "data": None, "fallback": True, "error": str(exc)}`

        Raises:
            无（最终耗尽重试或遇到不可重试错误时捕获 `Exception`，返回结构化降级响应）。

        实现步骤与边界条件:
            1. 定义受 `@async_retry_with_timeout(max_attempts=self.max_attempts, timeout_seconds=self.timeout_seconds, base_delay=0.05, jitter=0.02)`
               装饰的内部异步函数 `_attempt()`：
               - 先执行 `await self.limiter.acquire()` 申请配额；
               - 再 `return await self.service.search(query)`。
               （思考：把 `limiter.acquire()` 放在 `_attempt()` 内还是外？放在内部可确保每次重试也受限流约束；
               若担心排队时间计入单次超时，也可先 `acquire()` 再 `wait_for(service.search)`，在单测窗口充裕时两者均通过。）
            2. 在 `try:` 中调用 `data = await _attempt()` 并返回成功字典。
            3. 在 `except Exception as exc:` 中捕获最终异常，返回 `{"ok": False, "data": None, "fallback": True, "error": str(exc) or type(exc).__name__}`
               （提示：`TimeoutError()` 无消息时 `str(exc)` 可能为空字符串，用 `or type(exc).__name__` 更具可读性！）。
        """
        # TODO: 使用 async_retry_with_timeout 包裹单次调用（注意：每次请求前先 await self.limiter.acquire()）
        # TODO: 捕获最终异常并返回降级结构，避免整个 Agent 崩溃
        raise NotImplementedError("请在 Day 55 练习中完成 ResilientToolExecutor.safe_search 的实现")


async def main() -> None:
    print("1. 测试滑动窗口限流器...")
    sw = SlidingWindowRateLimiter(max_requests=2, window_seconds=0.3)
    assert sw.allow() is True
    assert sw.allow() is True
    assert sw.allow() is False
    await asyncio.sleep(0.32)
    assert sw.allow() is True
    print("   滑动窗口限流通过！")

    print("2. 测试令牌桶限流器...")
    tb = TokenBucketRateLimiter(capacity=2.0, refill_rate=5.0)
    assert tb.try_acquire() is True
    assert tb.try_acquire() is True
    assert tb.try_acquire() is False
    await asyncio.sleep(0.25)  # 约补充 1.25 个令牌
    assert tb.try_acquire() is True
    print("   令牌桶限流通过！")

    print("3. 测试瞬时故障（429 -> 503 -> ok）指数退避自愈...")
    svc_recover = FlakySearchService(["429", "503", "ok"])

    @async_retry_with_timeout(
        max_attempts=3,
        timeout_seconds=0.5,
        base_delay=0.1,
        jitter=0.02,
    )
    async def call_recover(q: str) -> dict[str, Any]:
        return await svc_recover.search(q)

    res = await call_recover("EEG LLM")
    assert res["query"] == "EEG LLM"
    assert svc_recover.call_count == 3
    print("   瞬时故障自愈通过（共尝试 3 次）！")

    print("4. 测试不可重试错误（401）立即失败且不重试...")
    svc_auth = FlakySearchService(["401", "ok"])

    @async_retry_with_timeout(max_attempts=3, timeout_seconds=0.5, base_delay=0.05)
    async def call_auth(q: str) -> dict[str, Any]:
        return await svc_auth.search(q)

    try:
        await call_auth("secret query")
        raise AssertionError("401 错误应当立即抛出 NonRetryableToolError！")
    except NonRetryableToolError:
        assert svc_auth.call_count == 1, f"401 不应重试，实际调用 {svc_auth.call_count} 次"
    print("   不可重试异常快速失败通过！")

    print("5. 测试超时 + 耗尽重试后的优雅降级...")
    svc_slow = FlakySearchService(["timeout", "timeout"])
    limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=1.0)
    executor = ResilientToolExecutor(
        service=svc_slow,
        limiter=limiter,
        max_attempts=2,
        timeout_seconds=0.15,
    )
    degraded = await executor.safe_search("slow query")
    assert degraded["ok"] is False and degraded["fallback"] is True
    assert svc_slow.call_count == 2
    print(f"   优雅降级返回: {degraded}")
    print("\n所有故障注入测试通过！Day 55 练习达标。")


if __name__ == "__main__":
    asyncio.run(main())
