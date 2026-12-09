"""Day 11 练习：编写函数计时装饰器、重试装饰器与自定义上下文管理器。

运行方式：
    python exercise.py

练习目标：
1. 实现基础装饰器 timer(func)，掌握闭包、*args/**kwargs、@functools.wraps。
2. 实现带参数装饰器 retry(max_attempts=3)，体会三层嵌套结构。
3. 分别用“类协议（__enter__/__exit__）”和“@contextmanager”两种方式实现自定义上下文管理器。
"""

from contextlib import contextmanager
import functools
import os
import time


def timer(func):
    """统计被装饰函数执行耗时的装饰器。

    要求：
    - 使用 @functools.wraps(func) 保留原函数 __name__ 和 __doc__。
    - 使用 time.perf_counter() 计算耗时 elapsed（秒）。
    - 将耗时保存到 wrapper.last_elapsed = elapsed，并打印耗时日志。
    - 正确返回原函数的返回值（即使原函数抛异常，也要保证不吞掉异常）。
    """
    # TODO: 实现 timer 装饰器
    # 提示：可以用 try ... finally 确保记录耗时，同时在正常执行时 return result
    @functools.wraps(func)
    def wrapper(*args,**kwargs):
        start = time.perf_counter()
        try:
            return func(*args,**kwargs)
        finally:
            elapsed = time.perf_counter() - start
            wrapper.last_elapsed = elapsed
            print(f"函数{func.__name__}执行用时{elapsed}")
    return wrapper


def retry(max_attempts=3):
    """带参数的重试装饰器：当函数抛出异常时自动重试，最多尝试 max_attempts 次。

    提示（三层函数结构）：
        def decorator(func):
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                ...
            return wrapper
        return decorator

    规则：
    - max_attempts 必须 >= 1，否则 raise ValueError。
    - 如果某次尝试成功，立即返回结果。
    - 如果连续失败 max_attempts 次，重新抛出最后一次捕获到的异常。
    """
    # TODO: 实现带参数的 retry 装饰器
    if max_attempts < 1:
        raise ValueError
    def decorator(func): 
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for i in range(1,max_attempts+1):
                try:
                    return func(*args,**kwargs)
                except Exception as e:
                    if i == max_attempts:
                        print(f"最后一次报错{e}")  
                        raise                    
        return wrapper
    return decorator


class CodeTimer:
    """基于 __enter__ / __exit__ 的代码块计时上下文管理器。

    使用示例：
        with CodeTimer("加载模型") as ct:
            time.sleep(0.05)
        print(ct.elapsed)
    """

    def __init__(self, label="代码块"):
        # TODO: 初始化 self.label、self._start = None、self.elapsed = 0.0
        self.label = label
        self._start = None
        self.elapsed = 0.0

    def __enter__(self):
        # TODO: 记录开始时间 self._start = time.perf_counter()，并返回 self
        self._start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        # TODO: 计算 self.elapsed = time.perf_counter() - self._start 并打印耗时
        # TODO: 返回 False，确保代码块内的异常不会被吞掉
        self.elapsed = time.perf_counter() - self._start
        print(f"耗时：{self.elapsed}")
        if exc_type is not None:
            print(f"异常中断：{self.label}({exc_type.__name__}:{exc_val})")
        else:
            print(f"完成{self.label}")
        return False


@contextmanager
def managed_task_file(filepath, mode="r"):
    """基于 @contextmanager 的安全文件上下文管理器（强制 UTF-8 编码）。

    要求：
    - 打开文件 open(filepath, mode, encoding="utf-8")
    - 在 try ... finally 中 yield 文件对象，确保退出时无论是否报错都调用 f.close()
    """
    # TODO: 实现基于生成器的上下文管理器
    with open(filepath,mode,encoding="utf-8") as f:
            yield f

def run_self_tests():
    """验证装饰器与上下文管理器的所有核心要求。"""
    # 1. 测试 timer 装饰器
    @timer
    def slow_multiply(a, b, delay=0.05):
        """将两个数相乘并模拟耗时。"""
        time.sleep(delay)
        return a * b

    res = slow_multiply(6, 7, delay=0.05)
    assert res == 42, f"原函数返回值丢失！期望 42，实际 {res}"
    assert slow_multiply.__name__ == "slow_multiply", "忘记使用 @functools.wraps(func) 了！"
    assert "相乘" in (slow_multiply.__doc__ or ""), "原函数 docstring 丢失！"
    assert hasattr(slow_multiply, "last_elapsed") and slow_multiply.last_elapsed >= 0.04

    # 2. 测试 retry 装饰器
    attempts = {"count": 0}

    @retry(max_attempts=3)
    def flaky_api_call():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ConnectionError("临时网络抖动")
        return "200 OK"

    assert flaky_api_call() == "200 OK"
    assert attempts["count"] == 3

    @retry(max_attempts=2)
    def always_fail():
        raise RuntimeError("服务不可用")

    try:
        always_fail()
        raise AssertionError("超过最大重试次数后应抛出原异常")
    except RuntimeError:
        pass

    # 3. 测试 CodeTimer 上下文管理器（正常与异常路径）
    with CodeTimer("模拟数据处理") as ct:
        time.sleep(0.05)
    assert ct.elapsed >= 0.04

    try:
        with CodeTimer("模拟报错代码块") as ct_err:
            time.sleep(0.02)
            raise ValueError("故意触发异常")
        raise AssertionError("CodeTimer 不应吞掉异常！")
    except ValueError:
        assert ct_err.elapsed >= 0.015, "即使发生异常，__exit__ 也应该记录耗时"

    # 4. 测试 managed_task_file 上下文管理器
    tmp_path = os.path.join(os.path.dirname(__file__), "_tmp_day11_test.txt")
    try:
        with managed_task_file(tmp_path, mode="w") as f:
            f.write("装饰器与上下文管理器测试\n")
            file_handle = f
        assert file_handle.closed is True, "离开 with 块后文件必须已关闭"

        with managed_task_file(tmp_path, mode="r") as f:
            content = f.read()
        assert "装饰器与上下文管理器测试" in content
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    print("\n全部自测通过！你已经掌握了装饰器与上下文管理器的核心机制。")


if __name__ == "__main__":
    run_self_tests()
