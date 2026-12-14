"""工程工具集：计时装饰器、自定义上下文管理器、生成器与异步批量提醒协程。"""

import asyncio
import functools
import logging
import time

logger = logging.getLogger(__name__)


def timer(func):
    """记录函数或方法执行耗时的装饰器，耗时保存在 `wrapper.last_elapsed`。"""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - start
            wrapper.last_elapsed = elapsed
            logger.debug("%s 执行耗时 %.4fs", func.__name__, elapsed)

    wrapper.last_elapsed = 0.0
    return wrapper


class OperationTimer:
    """用于统计代码块耗时的自定义上下文管理器。"""

    def __init__(self, label="操作"):
        self.label = label
        self.elapsed = 0.0
        self._start = 0.0

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.elapsed = time.perf_counter() - self._start
        logger.debug("%s 结束，耗时 %.4fs（异常=%s）", self.label, self.elapsed, exc_type is not None)
        return False


def iter_task_lines(tasks):
    """按需生成带序号的任务展示行（惰性求值，适合大数据量流式输出）。"""
    for index, task in enumerate(tasks, start=1):
        yield f"{index}. {task}"


async def send_task_reminder(task_title, delay=0.1):
    """异步模拟向单条任务发送到期提醒（例如邮件 / Webhook）。"""
    await asyncio.sleep(delay)
    return f"已提醒: {task_title}"


async def send_all_reminders(task_titles, delay=0.1):
    """使用 `asyncio.gather()` 并发发送多条任务提醒，并保持原始顺序返回。"""
    if not task_titles:
        return []
    coroutines = [send_task_reminder(title, delay=delay) for title in task_titles]
    results = await asyncio.gather(*coroutines)
    return list(results)
