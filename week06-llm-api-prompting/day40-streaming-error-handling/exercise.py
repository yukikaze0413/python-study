"""Day 40 动手练习：SSE 流式输出与超时 / 重试 / Rate Limit 错误处理。

运行方式：
    python exercise.py
"""

from __future__ import annotations

import json
import logging
import os
import random
import time
from collections.abc import Callable, Iterator
from typing import Any, TypeVar

import httpx
from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    NotFoundError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
)

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("day40.llm_resilience")

T = TypeVar("T")


class LLMServiceError(Exception):
    """LLM 调用层统一基础异常。"""


class LLMRetryableError(LLMServiceError):
    """可重试异常（如超时、网络抖动、429 限流、5xx 服务端错误）。"""


class LLMNonRetryableError(LLMServiceError):
    """不可重试异常（如 401 鉴权失败、400 参数错误、404 模型不存在）。"""


def is_retryable_exception(exc: Exception) -> bool:
    """判断捕获到的异常是否属于可重试类型。

    规则：
    - 可重试（True）：LLMRetryableError、TimeoutError、httpx.TimeoutException、
      APITimeoutError、APIConnectionError、RateLimitError、InternalServerError
    - 不可重试（False）：LLMNonRetryableError、AuthenticationError、BadRequestError、
      PermissionDeniedError、NotFoundError、ValueError 等其他异常
    """
    # TODO: 使用 isinstance(...) 准确判断并返回 bool。
    _ = (
        APIConnectionError,
        APITimeoutError,
        AuthenticationError,
        BadRequestError,
        InternalServerError,
        NotFoundError,
        PermissionDeniedError,
        RateLimitError,
        httpx.TimeoutException,
    )
    raise NotImplementedError("请实现 is_retryable_exception()")


def compute_backoff_delay(
    attempt: int,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    jitter_ratio: float = 0.25,
) -> float:
    """计算第 attempt 次重试（从 0 开始）的指数退避 + 随机抖动等待时长（秒）。"""
    # TODO:
    # 1. exp_delay = min(base_delay * (2 ** attempt), max_delay)
    # 2. jitter = random.uniform(0.0, exp_delay * jitter_ratio)
    # 3. 返回 exp_delay + jitter
    _ = random.uniform
    raise NotImplementedError("请实现 compute_backoff_delay()")


def execute_with_retry(
    func: Callable[[], T],
    *,
    max_retries: int = 3,
    base_delay: float = 0.5,
    max_delay: float = 8.0,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> T:
    """执行目标函数，在遇到可重试异常时执行指数退避重试。

    Args:
        func: 无参可调用对象（通常用 lambda 包装实际 API 请求）。
        max_retries: 失败后最多额外重试次数（总尝试次数 = 1 + max_retries）。
        base_delay: 初始退避秒数。
        max_delay: 最大退避上限秒数。
        sleep_fn: 休眠函数，默认 time.sleep；单元测试中可传入自定义函数记录等待时间。

    Returns:
        func() 的返回值。

    Raises:
        LLMRetryableError: 重试次数耗尽仍失败时抛出（使用 `raise ... from last_exc` 保留原始堆栈）。
        Exception: 遇到不可重试异常时立即原样抛出，不重试。
    """
    # TODO:
    # 循环 attempt in range(max_retries + 1)：
    # - 尝试调用 func()，成功则直接返回
    # - 捕获 Exception as exc：
    #   - 若 not is_retryable_exception(exc)：记录 error 日志并直接 raise
    #   - 若 attempt == max_retries：抛出 LLMRetryableError(f"重试 {max_retries} 次后仍失败: {exc}") from exc
    #   - 否则计算 delay = compute_backoff_delay(attempt, base_delay, max_delay)，
    #     记录 warning 日志后调用 sleep_fn(delay)
    raise NotImplementedError("请实现 execute_with_retry()")


def format_sse_event(data: str | dict[str, Any], event: str | None = None) -> str:
    """将负载数据格式化为标准 SSE 帧字符串（以双换行 \\n\\n 结尾）。

    示例：
        format_sse_event({"delta": "你好"}) -> 'data: {"delta": "你好"}\\n\\n'
        format_sse_event({"error": "timeout"}, event="error")
            -> 'event: error\\ndata: {"error": "timeout"}\\n\\n'
    """
    # TODO:
    # 1. 若 data 是 dict，使用 json.dumps(data, ensure_ascii=False) 序列化。
    # 2. 若 event 非空，拼接 "event: {event}\n"。
    # 3. 处理多行 data（SSE 规范要求每行都带 "data: " 前缀），末尾加上 "\n\n"。
    _ = json.dumps
    raise NotImplementedError("请实现 format_sse_event()")


def stream_as_sse(chunks: Iterator[str]) -> Iterator[str]:
    """将文本增量生成器包装为 SSE 事件流。

    正常流程：
        每收到一个非空文本块 -> yield format_sse_event({"delta": chunk})
        全部结束 -> yield format_sse_event("[DONE]")
    异常流程：
        若中途抛出异常 -> 记录日志并 yield format_sse_event({"message": str(exc)}, event="error")
    """
    # TODO: 使用 try / except 包裹对 chunks 的遍历，实现上述正常与异常 SSE 帧输出。
    raise NotImplementedError("请实现 stream_as_sse()")


def stream_chat(
    prompt: str,
    *,
    system_prompt: str = "你是一个简洁的技术助手。",
    timeout_seconds: float = 20.0,
    max_retries: int = 2,
) -> Iterator[str]:
    """调用 OpenAI 兼容流式 API，逐块 yield 文本增量，并统计首字延迟（TTFT）。

    注意：
    - 初始化 OpenAI(..., max_retries=0, timeout=httpx.Timeout(...)) 避免与外层重试叠加。
    - 仅对“建立连接并拿到 stream 对象”这一步应用 execute_with_retry；
      拿到流之后开始迭代输出，不再静默重头重试。
    """
    # TODO:
    # 1. 读取环境变量 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL，缺失 Key 时抛出 LLMNonRetryableError。
    # 2. 构造 httpx.Timeout(connect=5.0, read=timeout_seconds, write=10.0, pool=5.0)。
    # 3. 使用 execute_with_retry 创建 stream = client.chat.completions.create(..., stream=True)。
    # 4. 遍历 stream，跳过空的 choices 或空的 delta.content；记录首块到达时间（TTFT）并 yield delta。
    # 5. 流结束后打印/记录 TTFT 和总耗时。
    _ = (OpenAI, os.getenv)
    raise NotImplementedError("请实现 stream_chat()")


def run_fault_injection_tests() -> None:
    """离线故障注入测试：验证 429 重试、401 不重试、超时耗尽与 SSE 中途报错。"""
    # TODO: 实现以下 4 个断言测试（全部使用 fake sleep_fn，0 毫秒即可跑完）：
    # 1. 模拟前 2 次抛 LLMRetryableError("429 rate limit")，第 3 次返回 "OK"
    #    -> 断言结果为 "OK"，尝试次数为 3，sleep 列表长度为 2
    # 2. 模拟第 1 次就抛 LLMNonRetryableError("401 invalid key")
    #    -> 断言立刻抛出 LLMNonRetryableError，尝试次数严格为 1，sleep 列表为空
    # 3. 模拟每次都抛 TimeoutError("read timeout")，max_retries=2
    #    -> 断言抛出 LLMRetryableError，总尝试次数为 3
    # 4. 构造一个先 yield "第一段"、再抛 RuntimeError("stream broken") 的生成器，传给 stream_as_sse()
    #    -> 断言第 1 帧包含 "第一段"，第 2 帧包含 "event: error"
    raise NotImplementedError("请实现 run_fault_injection_tests()")


if __name__ == "__main__":
    print("=== 1. 离线超时 / 限流 / 异常注入测试 ===")
    try:
        run_fault_injection_tests()
        print("所有离线容错与 SSE 测试通过！")
    except NotImplementedError as exc:
        print(f"[待实现] {exc}")

    print("\n=== 2. 在线流式输出测试（观察 TTFT 与打字机效果）===")
    if not os.getenv("LLM_API_KEY"):
        print("未检测到 LLM_API_KEY，跳过在线流式测试。")
    else:
        try:
            print("实时输出：", end="", flush=True)
            for token_chunk in stream_chat("用 4 句话通俗解释为什么 LLM 接口需要流式输出。"):
                print(token_chunk, end="", flush=True)
            print("\n--- 流式结束 ---")
        except NotImplementedError as exc:
            print(f"[待实现] {exc}")
