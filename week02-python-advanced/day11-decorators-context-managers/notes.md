# Day 11 学习笔记｜12 月 3 日：装饰器与上下文管理器

## 1. 今日学会的核心知识点

- **闭包的核心特征**：
  - Python 中函数是**一等对象**，可以赋值给变量、作为参数传递、作为返回值返回，也可以直接给函数对象挂载属性（如 `wrapper.last_elapsed = elapsed`）。
  - 当**内层函数引用了外层函数的局部变量**，且外层函数返回该内层函数后，内层函数依然能“记住”外层变量——这就是闭包（如 `timer` 中的 `wrapper` 记住了 `func`，`retry` 中的 `wrapper` 记住了 `max_attempts` 和 `func`）。
- **装饰器的执行流程与 `@functools.wraps` 的作用**：
  - **执行流程**：`@timer` 写在 `def slow_multiply(...):` 上方等价于 `slow_multiply = timer(slow_multiply)`。装饰阶段只返回 `wrapper` 函数对象（不能立即调用 `func()`），真正调用时才执行 `wrapper(*args, **kwargs)`。
  - **返回值与异常安全**：`wrapper` 需用 `*args, **kwargs` 兼容任意参数；在 `try` 中 `return func(*args, **kwargs)`、在 `finally` 中统计 `time.perf_counter()` 耗时，既能保证先执行 `finally` 再把返回值交出，又能在抛异常时照常记录耗时且不吞掉异常。
  - **带参数装饰器（三层嵌套）**：如 `@retry(max_attempts=3)`，外层接配置参数并校验（`max_attempts < 1` 时 `raise ValueError`）→ 中层 `decorator(func)` 接目标函数 → 内层 `wrapper` 循环重试，达到上限后用 bare `raise` 原样抛出最后一次异常。
  - **`@functools.wraps(func)` 的作用**：把原函数的 `__name__`、`__doc__` 等元信息复制到 `wrapper` 上，避免调试、日志或测试时所有被装饰函数的名字都变成 `"wrapper"`。
- **装饰器在后端 / AI Agent 中的常见应用**：
  - **Web 路由与鉴权**：FastAPI 接口路由 `@app.get("/tasks")`、登录态与权限校验。
  - **日志与耗时监控**：统一记录入参/返回值与执行时间（如 `@timer`）。
  - **网络容错与自动重试**：调用外部 API 或 LLM 接口遇到临时网络抖动时自动重试（如 `@retry(max_attempts=3)`）。
  - **工具注册、缓存与测试**：Agent 工具声明 `@tool`、缓存 `@functools.lru_cache`、测试夹具 `@pytest.fixture`。
- **`with` 与 `__enter__` / `__exit__`（以及 `@contextmanager`）的工作方式**：
  - **类协议实现（如 `CodeTimer`）**：进入 `with` 块时调用 `__enter__(self)`，返回值赋给 `as` 后的变量（`return self` 以便外部读取 `ct.elapsed`）；离开 `with` 块时无论正常结束还是报错，都会自动调用 `__exit__(self, exc_type, exc_val, exc_tb)`。可通过 `exc_type is not None` 区分正常完成与异常中断，并返回 `False` 确保不吞掉异常。
  - **`@contextmanager` 实现（如 `managed_task_file`）**：用生成器简写上下文管理器，`yield` 之前相当于 `__enter__`（`yield` 出的值赋给 `as` 变量），`yield` 之后相当于 `__exit__`。手动 `open()` 时须把 `yield` 放进 `try ... finally` 中调用 `f.close()`；直接用 `with open(...) as f: yield f` 时由内层 `with` 自动负责关闭，无需重复 `close()`。

## 2. 仍然模糊 / 卡壳的地方

- 刚开始对装饰器的多层嵌套（特别是带参数装饰器 `retry` 的三层结构）以及 `try: return ... finally:` 的执行先后顺序不太直观，亲手写完并对照自测后理清了“暂存返回值 → 执行 `finally` → 返回结果（异常时仍会执行 `finally` 并原样抛出）”的机制。
- 写 `retry` 异常分支时容易把“准备重试”和“最后一次失败”的日志时机写反，需要看清 `if i == max_attempts: raise` 的控制流位置。
- 用 `@contextmanager` 封装文件时，容易把 `with open(...)` 和手写 `try ... finally: f.close()` 混写在一起；现在明确了两者的分工（二选一即可）。

## 3. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| 日志文案时机与实际不符（重试过程中多次打印“最后一次报错”） | `retry()` 捕获异常后打印错误信息时 | 把 `print(f"最后一次报错{e}")` 写在了 `if i == max_attempts: raise` 之后，导致达到上限时被 `raise` 跳过，反而是前面几次准备重试时打印了该提示 | 将打印移入 `if i == max_attempts:` 分支的 `raise` 之前，确保仅在耗尽重试次数、即将抛异常前输出 |
| 文件对象重复关闭（结构冗余） | 实现 `@contextmanager` 装饰的 `managed_task_file()` 时 | 同时套了 `with open(...) as f:` 和 `try ... finally: f.close()`，而 `with` 块退出时本身就会自动关闭文件 | 精简为 `with open(filepath, mode, encoding="utf-8") as f: yield f`（若需练习手动清理，则改用 `f = open(...)` 配 `try ... finally: f.close()`） |

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day11): 完成装饰器与上下文管理器练习与学习笔记`）

## 5. 明日待办（Day 12：虚拟环境、包管理与模块）

- [ ] 准备把任务管理器拆分为多个模块（`models.py`、`storage.py`、`main.py`）
- [ ] 提前确认本机 `python --version` 和 `pip --version` 可正常执行
