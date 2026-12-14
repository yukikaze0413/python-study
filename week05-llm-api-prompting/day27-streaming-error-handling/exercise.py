"""Day 27（第 5 周）动手练习：SSE 流式输出与超时 / 重试 / Rate Limit 错误处理。

学习目标 / 业务背景：
    LLM 外部 API 相比普通数据库慢 100~1000 倍，且频繁遭遇 429 限流、5xx 抖动与网络读超时。
    如果直接裸调接口，用户将面对几十秒白屏甚至因盲目重试 401/400 错误导致账单与雪崩风险。
    本练习带你构建生产级 LLM 韧性（Resilience）与流式传输能力：
    - 精准区分可重试异常 vs 不可重试异常
    - 带随机抖动（Jitter）的指数退避重试，避免并发惊群效应（Thundering Herd）
    - 细粒度 HTTP 超时配置与禁止 SDK 嵌套双重重试（``max_retries=0``）
    - 标准 Server-Sent Events（SSE）协议帧封装与流中途异常优雅降级
    - 实时流式生成与首字延迟（TTFT, Time To First Token）观测

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install openai httpx python-dotenv
    2. 运行脚本（离线故障注入测试不依赖网络和 API Key，0 毫秒即可完成）：
       python week05-llm-api-prompting/day27-streaming-error-handling/exercise.py

任务清单：
    1. ``is_retryable_exception(exc)``：准确判定异常是否应触发重试。
    2. ``compute_backoff_delay(attempt, base_delay=0.5, max_delay=8.0, jitter_ratio=0.25)``：计算指数退避+抖动秒数。
    3. ``execute_with_retry(func, *, max_retries=3, base_delay=0.5, max_delay=8.0, sleep_fn=time.sleep)``：通用重试执行器。
    4. ``format_sse_event(data, event=None)``：按 W3C SSE 规范编码单帧（含多行 ``data:`` 处理）。
    5. ``stream_as_sse(chunks)``：将文本块流包装为带 ``[DONE]`` 与 ``event: error`` 兜底的 SSE 生成器。
    6. ``stream_chat(prompt, *, ...)``：流式调用 LLM（仅建连阶段重试）并观测 TTFT 与总耗时。
    7. ``run_fault_injection_tests()``：通过注入假异常和 fake ``sleep_fn`` 验证 4 大核心容错场景。

核心工具与函数参数速查（API Reference）：
    1. OpenAI SDK 异常分类（``from openai import ...``）：
       - 可重试（瞬态故障）：
         * ``APITimeoutError``（请求超时）
         * ``APIConnectionError``（网络断开/DNS/连接重置）
         * ``RateLimitError``（HTTP 429 触发限流）
         * ``InternalServerError``（HTTP 500/502/503/504 上游服务端错误）
       - 不可重试（客户端确定性错误，重试 100 次也必失败）：
         * ``AuthenticationError``（401 API Key 无效）
         * ``PermissionDeniedError``（403 无权访问该模型）
         * ``BadRequestError``（400 参数非法/上下文超长）
         * ``NotFoundError``（404 模型名不存在）

    2. httpx.Timeout(
           timeout: float | None = None,
           *,
           connect: float | None = None,
           read: float | None = None,
           write: float | None = None,
           pool: float | None = None,
       )
       - 参数：
         * ``connect=5.0``：TCP/TLS 握手超时（应短，快速发现网络不可达）
         * ``read=timeout_seconds``：等待单个响应块到达的读超时（流式场景指相邻两块的最大沉默间隔）
         * ``write=10.0``：发送请求体超时；``pool=5.0``：等待连接池空闲连接超时。
       - 异常基类：``httpx.TimeoutException``（涵盖 ConnectTimeout / ReadTimeout / WriteTimeout / PoolTimeout）。

    3. openai.OpenAI(..., timeout=httpx.Timeout(...), max_retries=0)
       - CRITICAL 坑点：``OpenAI`` SDK 默认内置 ``max_retries=2``！当你外层又套 ``execute_with_retry(max_retries=3)`` 时，
         如果不把 SDK 设为 ``max_retries=0``，总请求次数会相乘爆炸成 ``(1+3)*(1+2) = 12`` 次！

    4. client.chat.completions.create(..., stream=True) -> Stream[ChatCompletionChunk]
       - 迭代方式：``for chunk in stream:``
       - 防御性解析：部分心跳帧或末尾 usage 帧的 ``chunk.choices`` 可能为空列表 ``[]``，
         或 ``chunk.choices[0].delta.content`` 为 ``None``（例如首帧仅含 ``role="assistant"``），
         必须先判空再 ``yield``！

    5. random.uniform(a: float, b: float) -> float
       - 返回值：均匀分布于闭区间 ``[a, b]`` 的随机浮点数，用于为退避延迟叠加随机抖动（Jitter）。

    6. SSE（Server-Sent Events）线协议规范：
       - 每帧由若干行字段组成，以**空行（``\\n\\n``）**作为帧结束定界符。
       - 可选事件类型行：``event: <event_name>\\n``（缺省时客户端按 ``message`` 处理）。
       - 数据行：若负载文本含换行符 ``\\n``，**每一行**都必须以 ``"data: "`` 开头，否则换行后的文本会被浏览器/解析器丢弃或破坏帧结构！
         例如 ``"a\\nb"`` 必须编码为 ``"data: a\\ndata: b\\n\\n"``。

    7. 异常链与泛型工具：
       - ``raise LLMRetryableError(...) from last_exc``：保留原始异常堆栈 ``__cause__``，极大方便线上排障。
       - ``TypeVar("T")`` + ``Callable[[], T]``：使 ``execute_with_retry`` 保持原函数返回类型推导。
       - ``logging.getLogger(name)``：支持 ``logger.info / warning / error / exception`` 结构化日志输出。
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
logger = logging.getLogger("day27.llm_resilience")

T = TypeVar("T")


class LLMServiceError(Exception):
    """LLM 调用层统一基础异常。"""


class LLMRetryableError(LLMServiceError):
    """可重试异常（如超时、网络抖动、429 限流、5xx 服务端错误）。"""


class LLMNonRetryableError(LLMServiceError):
    """不可重试异常（如 401 鉴权失败、400 参数错误、404 模型不存在）。"""


def is_retryable_exception(exc: Exception) -> bool:
    """判断捕获到的异常是否属于瞬态可重试类型。

    Args:
        exc (Exception): 捕获到的异常实例。

    Returns:
        bool: 若属于可重试异常返回 ``True``，否则返回 ``False``。

    Raises:
        无。

    判定规则与边界条件：
        - 可重试（返回 ``True``）：
          ``LLMRetryableError``、``TimeoutError``、``httpx.TimeoutException``、
          ``APITimeoutError``、``APIConnectionError``、``RateLimitError``、``InternalServerError``。
        - 不可重试（返回 ``False``）：
          ``LLMNonRetryableError``、``AuthenticationError``、``BadRequestError``、
          ``PermissionDeniedError``、``NotFoundError``、``ValueError`` 等所有其他未知异常。
        - 提示：先显式排除不可重试类型，再用 ``isinstance(exc, (...))`` 白名单匹配可重试类型最安全
          （注意在 OpenAI SDK 中 ``APITimeoutError`` 继承自 ``APIConnectionError``，两者都放白名单即可）。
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
    """计算第 ``attempt`` 次重试（从 0 开始计数）的指数退避 + 随机抖动等待时长（秒）。

    Args:
        attempt (int): 当前失败轮次索引（0 代表第 1 次失败后的等待，1 代表第 2 次，依此类推），应 ``>= 0``。
        base_delay (float): 初始退避基准秒数，默认 ``0.5``。
        max_delay (float): 指数退避封顶秒数（不含抖动），默认 ``8.0``。
        jitter_ratio (float): 随机抖动比例，默认 ``0.25``（在 ``[0, exp_delay * jitter_ratio]`` 间均匀随机）。

    Returns:
        float: 建议休眠等待的非负秒数（``exp_delay + jitter``）。

    Raises:
        ValueError: （可选防御）若 ``attempt < 0`` 或 ``base_delay < 0`` 时可抛 ``ValueError``。

    实现步骤与边界条件：
        1. ``exp_delay = min(base_delay * (2 ** attempt), max_delay)``。
        2. ``jitter = random.uniform(0.0, exp_delay * jitter_ratio)``。
        3. 返回 ``exp_delay + jitter``。
        - 示例：``base_delay=0.5, max_delay=8.0, jitter_ratio=0.25`` 时：
          attempt=0 -> ``0.5 ~ 0.625s``；attempt=1 -> ``1.0 ~ 1.25s``；attempt=5 -> ``8.0 ~ 10.0s``。
    """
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
    """执行目标可调用对象，在遇到可重试异常时自动执行指数退避重试。

    Args:
        func (Callable[[], T]): 无参可调用对象（通常用 ``lambda: client.chat.completions.create(...)`` 包装）。
        max_retries (int): 首次失败后最多额外重试次数，默认 ``3``（总尝试次数 = ``1 + max_retries``）。
        base_delay (float): 初始退避秒数，默认 ``0.5``。
        max_delay (float): 最大退避上限秒数，默认 ``8.0``。
        sleep_fn (Callable[[float], None]): 休眠函数，默认 ``time.sleep``；
            单元测试中可注入 ``delays.append`` 实现 0 毫秒瞬间验证等待次数与时长。

    Returns:
        T: ``func()`` 成功执行后的返回值。

    Raises:
        LLMRetryableError: 可重试异常在耗尽 ``max_retries`` 次重试后仍失败时抛出
            （务必使用 ``raise LLMRetryableError(...) from exc`` 保留原始异常链）。
        Exception: 遇到不可重试异常时立即原样向上抛出，不进行任何重试或休眠。

    实现步骤与边界条件：
        1. 循环 ``for attempt in range(max_retries + 1):``：
           - ``try: return func()``
           - ``except Exception as exc:``
             * 若 ``not is_retryable_exception(exc)``：用 ``logger.error(...)`` 记录后直接 ``raise``。
             * 若 ``attempt == max_retries``：用 ``logger.error(...)`` 记录后
               ``raise LLMRetryableError(f"重试 {max_retries} 次后仍失败: {exc}") from exc``。
             * 否则计算 ``delay = compute_backoff_delay(attempt, base_delay, max_delay)``，
               用 ``logger.warning(...)`` 记录第几次重试及等待秒数，再调用 ``sleep_fn(delay)``。
        - 边界用例：``max_retries=0`` 时最多执行 1 次，不调用 ``sleep_fn``，遇到可重试异常直接转为 ``LLMRetryableError``。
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
    """将负载数据格式化为符合 W3C 规范的标准 SSE 帧字符串（以双换行 ``\\n\\n`` 结尾）。

    Args:
        data (str | dict[str, Any]): 帧负载内容；若为 ``dict`` 则先以 UTF-8 序列化为 JSON 字符串；
            若为多行字符串，每一行都会添加 ``"data: "`` 前缀。
        event (str | None): 可选事件名（如 ``"error"``）；为 ``None`` 或空字符串时不输出 ``event:`` 行。

    Returns:
        str: 编码完成的 SSE 帧字符串。示例::

            format_sse_event({"delta": "你好"})
            # -> 'data: {"delta": "你好"}\\n\\n'

            format_sse_event({"error": "timeout"}, event="error")
            # -> 'event: error\\ndata: {"error": "timeout"}\\n\\n'

            format_sse_event("line1\\nline2")
            # -> 'data: line1\\ndata: line2\\n\\n'

    Raises:
        TypeError: 当 ``data`` 为包含不可 JSON 序列化对象的字典时由 ``json.dumps`` 抛出。

    实现步骤与边界条件：
        1. 若 ``isinstance(data, dict)``，执行 ``payload = json.dumps(data, ensure_ascii=False)``；否则 ``payload = str(data)``。
        2. 构造行列表 ``lines: list[str] = []``：
           - 若 ``event`` 非空，追加 ``f"event: {event}"``。
           - 将 ``payload.splitlines()``（注意空字符串 ``""`` 时至少生成一条 ``"data: "``）逐行加上 ``"data: "`` 前缀。
        3. 返回 ``"\\n".join(lines) + "\\n\\n"``。
    """
    # TODO:
    # 1. 若 data 是 dict，使用 json.dumps(data, ensure_ascii=False) 序列化。
    # 2. 若 event 非空，拼接 "event: {event}\n"。
    # 3. 处理多行 data（SSE 规范要求每行都带 "data: " 前缀），末尾加上 "\n\n"。
    _ = json.dumps
    raise NotImplementedError("请实现 format_sse_event()")


def stream_as_sse(chunks: Iterator[str]) -> Iterator[str]:
    """将纯文本增量迭代器包装为标准 SSE 事件流，含结束帧与异常降级帧。

    Args:
        chunks (Iterator[str]): 持续产出模型文本增量的迭代器或生成器。

    Yields:
        str: 标准 SSE 事件帧：
            - 正常文本块（非空字符串）-> ``format_sse_event({"delta": chunk})``
            - 正常迭代结束 -> ``format_sse_event("[DONE]")``
            - 中途捕获异常 -> ``format_sse_event({"message": str(exc)}, event="error")``（不再向上抛导致连接粗暴中断）

    Raises:
        无（流中途异常会被捕获并转换为 ``event: error`` 帧优雅告知前端）。

    实现步骤与边界条件：
        1. 用 ``try: ... except Exception as exc:`` 包裹 ``for chunk in chunks:``。
        2. 跳过空字符串块（``if not chunk: continue``），对每个非空 ``chunk`` 执行
           ``yield format_sse_event({"delta": chunk})``。
        3. 循环正常完成后 ``yield format_sse_event("[DONE]")``。
        4. 在 ``except Exception as exc:`` 分支用 ``logger.exception(...)`` 记录错误，
           并 ``yield format_sse_event({"message": str(exc)}, event="error")``。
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
    """调用 OpenAI 兼容流式 API，逐块 ``yield`` 文本增量，并统计首字延迟（TTFT）与总耗时。

    Args:
        prompt (str): 用户提示词。
        system_prompt (str): 系统角色设定，默认 ``"你是一个简洁的技术助手。"``。
        timeout_seconds (float): 流式读超时秒数（``httpx.Timeout(read=...)``），默认 ``20.0``。
        max_retries (int): 建连阶段最大重试次数，默认 ``2``。

    Yields:
        str: 模型实时生成的非空文本增量片段。

    Raises:
        LLMNonRetryableError: 缺少 ``LLM_API_KEY`` 或上游返回 401/400/404 等不可重试错误时抛出。
        LLMRetryableError: 建连阶段耗尽重试仍失败时由 ``execute_with_retry`` 抛出。

    实现步骤与边界条件：
        1. 读取 ``LLM_API_KEY`` / ``LLM_BASE_URL`` / ``LLM_MODEL``；缺失 Key 时立即抛出 ``LLMNonRetryableError``。
        2. 创建 ``timeout = httpx.Timeout(connect=5.0, read=timeout_seconds, write=10.0, pool=5.0)``
           与 ``client = OpenAI(api_key=..., base_url=..., timeout=timeout, max_retries=0)``（禁用 SDK 内置重试！）。
        3. 记录起始时间 ``start = time.perf_counter()``，**仅对建立流连接**调用 ``execute_with_retry``::

               stream = execute_with_retry(
                   lambda: client.chat.completions.create(
                       model=model,
                       messages=messages,
                       stream=True,
                   ),
                   max_retries=max_retries,
               )

           （设计原则：一旦开始向用户输出 token，就绝不能中途静默重头重试导致前半句重复！）
        4. 遍历 ``stream``：若 ``not chunk.choices`` 跳过；提取 ``delta = chunk.choices[0].delta.content``，
           若非空则首次记录 ``ttft_ms = (time.perf_counter() - start) * 1000.0`` 并 ``yield delta``。
        5. 循环结束后计算总耗时 ``total_ms`` 并用 ``logger.info(...)`` 打印 TTFT 与总耗时。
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
    """离线故障注入测试：使用 fake ``sleep_fn`` 在 0 毫秒内验证 4 大容错与 SSE 场景。

    Args:
        无。

    Returns:
        None: 全部断言通过时正常返回。

    Raises:
        AssertionError: 任意容错逻辑与预期不符时触发失败。

    需实现的 4 组断言用例：
        1. **429 限流恢复**：模拟前 2 次抛 ``LLMRetryableError("429 rate limit")``、第 3 次返回 ``"OK"``
           -> 断言返回 ``"OK"``，调用计数 ``== 3``，记录的休眠时长列表长度 ``== 2``。
        2. **401 鉴权立即失败**：模拟第 1 次即抛 ``LLMNonRetryableError("401 invalid key")``
           -> 断言立刻抛出 ``LLMNonRetryableError``，调用计数严格 ``== 1``，休眠列表为空 ``[]``。
        3. **超时耗尽重试**：模拟每次都抛 ``TimeoutError("read timeout")``，传 ``max_retries=2``
           -> 断言最终抛出 ``LLMRetryableError``（且 ``__cause__`` 为 ``TimeoutError``），总尝试次数 ``== 3``。
        4. **SSE 流中途断流**：构造先 ``yield "第一段"``、再 ``raise RuntimeError("stream broken")`` 的生成器，
           传给 ``stream_as_sse()`` 并 ``list(...)`` 收集帧
           -> 断言共 2 帧：第 1 帧包含 ``"第一段"``，第 2 帧包含 ``"event: error"`` 与 ``"stream broken"``。
    """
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
