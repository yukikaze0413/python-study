"""Day 80 练习脚手架：限流（滑动窗口 / 令牌桶）、超时与指数退避重试。

纯标准库可运行，内置故障注入自测：
    python resilience.py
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
        """移除窗口外（早于 now - window_seconds）的旧时间戳。"""
        # TODO: 循环弹出 self._timestamps 左侧已过期的记录
        # 提示: cutoff = now - self.window_seconds
        raise NotImplementedError("请完成 _evict_expired 的实现")

    def allow(self) -> bool:
        """非阻塞检查：允许请求则记录时间戳并返回 True，否则返回 False。"""
        # TODO: 获取 now = time.monotonic()，先清理过期记录，再判断 len(self._timestamps) < self.max_requests
        raise NotImplementedError("请完成 allow 的实现")

    async def acquire(self) -> None:
        """异步等待直到窗口内有配额可用。"""
        # TODO: 循环尝试 self.allow()；若被限流，计算 wait_time = (self._timestamps[0] + self.window_seconds) - time.monotonic()
        # TODO: 若 wait_time > 0，则 await asyncio.sleep(wait_time)
        raise NotImplementedError("请完成 acquire 的实现")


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
        """按距离上次补充经过的秒数，补充令牌（上限为 self.capacity）。"""
        # TODO: elapsed = time.monotonic() - self._last_refill
        # TODO: self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        # TODO: 更新 self._last_refill
        raise NotImplementedError("请完成 _refill 的实现")

    def try_acquire(self, cost: float = 1.0) -> bool:
        """尝试消费 cost 个令牌，成功返回 True，令牌不足返回 False。"""
        # TODO: 先调用 self._refill()，判断 self.tokens >= cost
        raise NotImplementedError("请完成 try_acquire 的实现")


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
    """为异步函数增加单次调用超时与指数退避重试的装饰器。

    要求：
    1. 最多尝试 max_attempts 次（例如 max_attempts=3 表示初次 + 最多 2 次重试）。
    2. 每次尝试必须使用 asyncio.wait_for(..., timeout=timeout_seconds) 控制超时。
    3. 如果捕获到 retryable_exceptions：
       - 若已是最后一次尝试，直接 re-raise。
       - 否则计算 delay = min(max_delay, base_delay * (2 ** (attempt - 1))) + random.uniform(0, jitter)
       - await asyncio.sleep(delay) 后进入下一次尝试。
    4. 如果捕获到不在 retryable_exceptions 中的异常（例如 NonRetryableToolError）：
       - 立即向上抛出，绝不重试！
    """

    def decorator(func: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            # TODO: 实现带超时与指数退避重试的核心循环
            raise NotImplementedError("请完成 async_retry_with_timeout 的实现")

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
        """执行受保护的搜索：先限流，再走超时+重试，最终失败时优雅降级返回字典。

        返回格式要求：
        - 成功时：{"ok": True, "data": <service 返回值>, "fallback": False}
        - 失败降级时：{"ok": False, "data": None, "fallback": True, "error": str(exc)}
        """
        # TODO: 使用 async_retry_with_timeout 包裹单次调用（注意：每次请求前先 await self.limiter.acquire()）
        # TODO: 捕获最终异常并返回降级结构，避免整个 Agent 崩溃
        raise NotImplementedError("请完成 ResilientToolExecutor.safe_search 的实现")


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
    print("\n所有故障注入测试通过！Day 80 练习达标。")


if __name__ == "__main__":
    asyncio.run(main())
