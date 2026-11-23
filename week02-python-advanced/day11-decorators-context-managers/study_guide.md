# Day 11｜12 月 3 日：装饰器与上下文管理器

## 当天应掌握

- 理解“函数也是对象”和闭包（Closure）的基本概念。
- 能读懂常见装饰器（`@decorator`）代码，包括带 `@functools.wraps` 的规范写法。
- 能独立编写简单的函数执行时间统计装饰器。
- 理解 `with` 语句和上下文管理器（`__enter__` / `__exit__` 以及 `@contextmanager`）的工作方式。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习“函数也是对象”、闭包的基本概念、装饰器基础原理 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习 `@decorator` 语法、`functools.wraps`、上下文管理器与 `with` 的工作方式 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 在 `exercise.py` 中编写函数执行时间统计装饰器与自定义上下文管理器 |
| 14:45–15:15 | 30 分钟 | 总结装饰器的常见应用（FastAPI 路由、日志、重试、权限等），填写 `notes.md` 并 Git Commit |

---

## 核心知识精讲

### 1. 函数是一等对象（First-Class Object）

在 Python 里，函数和整数、字符串一样都是**普通对象**，可以：
1. 赋值给变量；
2. 当作参数传给另一个函数；
3. 作为另一个函数的返回值。

```python
def greet(name):
    return f"Hello, {name}!"


say_hi = greet  # 不加括号！传递的是函数对象本身
print(say_hi("Alice"))  # Hello, Alice!


def run_twice(func, arg):
    """把函数作为参数传入。"""
    print(func(arg))
    print(func(arg))


run_twice(greet, "Python")
```

---

### 2. 闭包（Closure）的基本概念

当**内层函数引用了外层函数的局部变量**，并且外层函数把内层函数返回出来时，即使外层函数已经执行结束，内层函数依然“记住”了那个外部变量——这就是**闭包**。

```python
def make_multiplier(factor):
    """外层函数：制造一个乘以固定倍数的函数。"""
    def multiply(x):
        return x * factor  # 记住了外层的 factor
    return multiply


double = make_multiplier(2)
triple = make_multiplier(3)
print(double(10))  # 20
print(triple(10))  # 30
```

闭包正是 Python 装饰器的底层基石！

---

### 3. 装饰器（Decorator）基础与 `@decorator` 语法糖

#### 装饰器解决什么问题？

你想给 10 个核心业务函数都加上“记录调用日志”或“统计耗时”的功能。如果在每个函数里复制粘贴计时代码，既丑陋又难维护。

装饰器允许你**在不修改原函数内部代码的前提下，给原函数“包一层外壳”增强功能**。

```python
import functools


def log_call(func):
    """最标准的装饰器写法。"""
    @functools.wraps(func)  # 保留原函数的 __name__ 和 __doc__
    def wrapper(*args, **kwargs):
        print(f"[LOG] 即将调用 {func.__name__}，参数: args={args}, kwargs={kwargs}")
        result = func(*args, **kwargs)  # 别忘了传参并接住返回值！
        print(f"[LOG] {func.__name__} 执行完毕，返回: {result}")
        return result  # 别忘了 return 原函数的结果！
    return wrapper


@log_call
def add(a, b):
    """返回两数之和。"""
    return a + b


# 上面的 @log_call 完全等价于：
# add = log_call(add)

print("计算结果：", add(3, 5))
print("函数名：", add.__name__)  # 因为有 @functools.wraps，这里仍是 'add' 而不是 'wrapper'
```

> **为什么一定要学懂装饰器？**
> 后面第 4 周学 FastAPI 写接口时，你每天都会写 `@app.get("/tasks")`；写 Agent 工具时会写 `@tool`；写缓存会写 `@lru_cache`；写测试会写 `@pytest.fixture`。看懂装饰器，那些框架就不再是“魔法”！

---

### 4. 上下文管理器（Context Manager）与 `with` 的工作方式

我们经常写：
```python
with open("data.txt", "r", encoding="utf-8") as f:
    content = f.read()
```

为什么就算 `with` 代码块里中途抛出异常，文件依然会被安全关闭？因为 `with` 遵循**上下文管理器协议**（两个特殊方法）：

1. 进入 `with` 块前，自动调用对象的 **`__enter__(self)`**，其返回值赋给 `as` 后面的变量。
2. 离开 `with` 块时（无论是正常结束，还是中间发生了异常！），**保证自动调用 `__exit__(self, exc_type, exc_val, exc_tb)`** 来清理资源（关闭文件、释放数据库连接、记录耗时等）。
   - 如果 `__exit__` 返回 `False`（或 `None`），异常会继续向外传播（绝大多数情况应该如此，不要悄悄吞掉异常）。
   - 如果 `__exit__` 返回 `True`，表示异常已被内部消化、不再抛出。

#### 写法一：基于类实现（最直观）

```python
class SimpleSection:
    def __init__(self, title):
        self.title = title

    def __enter__(self):
        print(f"--- 开始: {self.title} ---")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            print(f"--- 异常中断: {self.title} ({exc_type.__name__}: {exc_val}) ---")
        else:
            print(f"--- 完成: {self.title} ---")
        return False  # 不吞掉异常


with SimpleSection("数据清洗"):
    print("正在清洗中...")
```

#### 写法二：使用 `contextlib.contextmanager`（结合生成器，极简）

```python
from contextlib import contextmanager


@contextmanager
def simple_section(title):
    print(f"--- 开始: {title} ---")
    try:
        yield title  # yield 之前相当于 __enter__，产出的值赋给 as 变量
    finally:
        # yield 之后（放进 finally 确保异常也能清理）相当于 __exit__
        print(f"--- 结束: {title} ---")
```

---

## 动手练习说明

请打开同目录下的 [exercise.py](exercise.py)，完成以下三个实用工程组件：

1. **`timer(func)` 计时装饰器**：
   - 使用 `time.perf_counter()` 精确测量被装饰函数的执行时间（秒）。
   - 必须使用 `@functools.wraps(func)` 保留原函数元信息（`__name__`、`__doc__`）。
   - 必须兼容任意位置参数和关键字参数（`*args, **kwargs`），并且**正确返回原函数的返回值**。
   - 记录并打印耗时，例如：`[TIMER] slow_add 耗时 0.0512s`。
   - 额外挑战：将最近一次耗时挂到 `wrapper.last_elapsed` 属性上，方便程序验证！
2. **`retry(max_attempts=3)` 带参数的重试装饰器（进阶练习）**：
   - 思考提示：带参数的装饰器需要**三层函数嵌套**（外层接参数 `max_attempts` → 中层接 `func` → 内层 `wrapper(*args, **kwargs)`）。
   - 当被装饰函数抛出异常时自动重试，最多尝试 `max_attempts` 次；如果最后一次仍失败，则把异常重新 `raise` 出来。
   - （后续调用 LLM API 遇到网络抖动时，这个模式非常常用！）
3. **自定义计时上下文管理器 `CodeTimer`（类实现）与 `managed_task_file`（`@contextmanager` 实现）**：
   - `CodeTimer(label="代码块")`：在 `with CodeTimer("查询数据库") as t:` 结束时计算 `t.elapsed`（单位秒）并打印耗时；即使代码块里抛异常，也要完成计时并且**不吞掉异常**。
   - `managed_task_file(filepath, mode="r")`：使用 `@contextmanager` 封装文件打开与自动关闭（固定 `encoding="utf-8"`），在 `finally` 中安全关闭文件句柄。

### 运行验证

```powershell
python exercise.py
```

---

## 常见坑与排错指南

1. **装饰器里的 `wrapper` 忘了 `return result`**
   - 症状：加上 `@timer` 后，原本返回 `8` 的 `add(3, 5)` 突然变成返回 `None`！
   - 解决：永远记得接住 `result = func(*args, **kwargs)` 并在最后 `return result`。

2. **忘记加 `@functools.wraps(func)`**
   - 症状：调试时所有被装饰函数的 `__name__` 全变成了 `"wrapper"`，文档字符串 `__doc__` 全部丢失。
   - 解决：写装饰器形成肌肉记忆——定义 `wrapper` 前先加 `@functools.wraps(func)`。

3. **在装饰器定义时误调用了 `func()`**
   - 错误写法：`return func()` 或 `def timer(func): result = func() ...`
   - 症状：仅仅用 `@timer` 定义函数（还没调用它），函数体就立刻执行了。
   - 解决：装饰器定义阶段只应该**返回 `wrapper` 函数对象**，真正调用 `func(*args, **kwargs)` 必须发生在 `wrapper` 内部。

4. **用 `@contextmanager` 时忘了 `try ... finally`**
   - 症状：`with` 块内部一旦报错，直接跳出生成器，`yield` 后面的清理代码根本不会执行！
   - 解决：`@contextmanager` 中只要有资源清理逻辑，必须把 `yield` 放在 `try:` 里，把清理放在 `finally:` 里。

---

## 自测问答（不看资料能讲出来才算过）

1. `@timer` 写在 `def foo():` 上面，在 Python 底层等价于哪一行赋值语句？
2. 为什么装饰器里的内层函数通常写成 `def wrapper(*args, **kwargs):`？如果写死参数会怎样？
3. `@functools.wraps(func)` 的作用是什么？如果不加它会带来什么问题？
4. 描述一下进入和离开 `with obj as x:` 代码块时，Python 依次调用了哪些特殊方法？如果块内抛出异常会发生什么？
5. 请列举 4 个你在真实后端或 AI Agent 开发中会遇到装饰器的场景。

---

## 延伸阅读

- Python 官方文档 - `functools.wraps`：https://docs.python.org/3/library/functools.html#functools.wraps
- Python 官方文档 - `contextlib` 模块：https://docs.python.org/3/library/contextlib.html
- Python 官方文档 - `time.perf_counter()`：https://docs.python.org/3/library/time.html#time.perf_counter
