# Day 13｜12 月 5 日：异常设计与异步编程入门

## 当天应掌握

- 能设计清晰的自定义异常层级，并理解异常如何在函数调用栈中传播。
- 掌握日常排错与调试方法（读懂 Traceback、`logging` 替代胡乱 `print`、VS Code 断点调试）。
- 理解同步（Sync）和异步（Async）的本质区别，能看懂基础 `async` / `await` / `asyncio` 代码。
- 理解**异步 I/O 为什么特别适合网络请求、数据库查询和 LLM API 并发调用**。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习自定义异常、异常传播、日常调试方法 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习同步与异步的区别、`async`、`await`、`asyncio` 基本使用 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 在 `exercise.py` 中编写自定义异常练习，并实现同步 vs 异步任务执行对比实验 |
| 14:45–15:15 | 30 分钟 | 总结异步编程的使用场景，填写 `notes.md`，完成今日 Git Commit |

---

## 核心知识精讲

### 1. 自定义异常（Custom Exceptions）

Python 内置了 `ValueError`、`KeyError`、`FileNotFoundError` 等异常，但在真正的业务项目（如任务管理器、FastAPI 后端、Agent 系统）里，我们通常会**定义一套属于自己项目的业务异常层级**，好处是：
1. 语义一目了然：看到 `TaskNotFoundError` 立刻知道“查无此任务”（后端可精准映射为 HTTP 404），而不是含糊的 `ValueError`。
2. 调用方可以**按需精准捕获**（只捕获 `TaskNotFoundError`，或用基类 `TaskAppError` 统一兜底业务异常），而不会误捕获代码 Bug 引起的 `TypeError`。

```python
class AppError(Exception):
    """当前应用所有自定义业务异常的基类。"""


class ResourceNotFoundError(AppError):
    """资源不存在时抛出。"""

    def __init__(self, resource_id):
        self.resource_id = resource_id
        super().__init__(f"找不到 ID 为 {resource_id} 的资源")


class ValidationError(AppError):
    """输入数据不合法时抛出。"""
```

> **规则**：所有自定义异常都必须继承自 `Exception`（不要继承 `BaseException`，因为 `BaseException` 包含 `KeyboardInterrupt` 等系统级中断）。

---

### 2. 异常传播（Exception Propagation）与正确处理姿势

当底层函数抛出异常、且当前函数没有 `except` 捕获时，异常会沿着调用栈**一层层向上冒泡**，直到被某层 `try ... except` 捕获，或者冒泡到最顶层导致程序打印 Traceback 并终止。

**良好的分层处理原则：**
- **底层模块（如 `storage.py` / `models.py`）**：发现问题直接抛出语义明确的异常（例如 `TaskNotFoundError`），**不要在底层偷偷 `print("出错了")` 然后返回 `None`**！
- **顶层入口（如 `main.py` / API 路由层）**：统一捕获业务异常，转成友好的用户提示或 HTTP 错误响应。
- **异常链（`raise ... from err`）**：当你要把底层异常（如 `json.JSONDecodeError`）包装成业务异常（如 `StorageError`）时，用 `raise StorageError("数据损坏") from err` 保留原始根因，方便排错！

---

### 3. 日常高效调试三板斧

1. **从下往上读 Traceback**：Python 报错栈的**最后一行**是错误类型和原因，倒数几行是你自己代码出错的具体文件名和行号。
2. **用 VS Code 断点调试替代满屏 `print`**：在代码行号左侧点一个红点（断点），按 `F5` 启动调试，就能单步执行（`F10` 跳过 / `F11` 步入）并实时查看每个变量的值。
3. **善用内置 `breakpoint()`**：在可疑代码行直接插一句 `breakpoint()`，运行到那一行就会暂停进入交互式调试器 `pdb`（输入变量名查看值，输入 `n` 下一步，输入 `c` 继续，输入 `q` 退出）。

---

### 4. 同步（Sync）vs 异步（Async）

想象你在咖啡馆点 3 杯咖啡，每杯制作需要 2 秒（I/O 等待）：
- **同步执行（阻塞）**：点第 1 杯 → 站在柜台干等 2 秒拿走 → 再点第 2 杯 → 干等 2 秒 → 再点第 3 杯 → 干等 2 秒。总耗时 ≈ **6 秒**。
- **异步执行（非阻塞 I/O）**：连续把 3 杯单都下给咖啡师，然后你在旁边等待；哪杯做好了就立刻取哪杯。总耗时 ≈ **2 秒**！

核心概念：
- **I/O 密集型任务（I/O-bound）**：大部分时间都在“等待外部响应”，例如发 HTTP 请求、调 OpenAI/DeepSeek LLM API、查数据库、读写网络文件。**异步能带来数倍甚至数十倍的吞吐量提升！**
- **CPU 密集型任务（CPU-bound）**：CPU 一直在满载算数学题（如图像处理、大矩阵乘法、大素数计算）。单线程事件循环的 `asyncio` **不能加速** CPU 密集型任务（需要多进程 `multiprocessing`）。

---

### 5. `async`、`await` 与 `asyncio` 基础语法

```python
import asyncio
import time


async def fetch_mock_api(name, delay):
    """用 async def 定义协程函数（Coroutine Function）。"""
    print(f"开始请求 {name}（预计耗时 {delay}s）")
    await asyncio.sleep(delay)  # 非阻塞等待：把控制权交还给事件循环，去执行别的协程！
    print(f"完成请求 {name}")
    return f"{name} 的响应数据"


async def main():
    start = time.perf_counter()

    # asyncio.gather 并发调度多个协程，并按传入顺序收集返回值
    results = await asyncio.gather(
        fetch_mock_api("天气服务", 1.0),
        fetch_mock_api("论文搜索", 1.0),
        fetch_mock_api("LLM 摘要", 1.0),
    )

    elapsed = time.perf_counter() - start
    print(f"全部完成，总耗时：{elapsed:.2f}s（接近 1s 而非 3s！）")
    print("结果列表：", results)


# 在顶层同步代码中，用 asyncio.run() 启动事件循环
asyncio.run(main())
```

三个必须牢记的要点：
1. `async def` 定义的函数叫**协程函数**；直接调用 `fetch_mock_api(...)` 只会返回一个协程对象，**不会立刻执行**，必须 `await` 它或交给 `asyncio.run()` / `asyncio.gather()`。
2. `await` 只能写在 `async def` 函数内部，后面跟可等待对象（协程、`Task`、`Future`）。
3. **在 `async def` 里千万不要调用阻塞的 `time.sleep()`！** `time.sleep()` 会卡死整个事件循环，异步瞬间退化成同步；非阻塞休眠必须用 `await asyncio.sleep()`。

---

## 动手练习说明

请打开同目录下的 [exercise.py](exercise.py)，完成两部分核心练习：

### 第一部分：自定义异常与异常传播

1. 定义异常层级：
   - `TaskAppError(Exception)`：业务异常基类。
   - `TaskNotFoundError(TaskAppError)`：保存 `self.task_id` 并生成友好提示信息。
   - `InvalidTaskError(TaskAppError)`：任务参数不合法时抛出。
2. 完成 `MiniTaskService` 类：
   - `create_task(title)`：标题为空时抛出 `InvalidTaskError`。
   - `get_task(task_id)`：找不到时抛出 `TaskNotFoundError(task_id)`。
   - `handle_get_task_request(service, task_id)`：模拟上层接口/CLI，捕获 `TaskNotFoundError` 并返回结构化响应 `{"ok": False, "error": ...}`，正常时返回 `{"ok": True, "data": ...}`。

### 第二部分：同步 vs 异步并发耗时对比实验

1. 实现同步模拟请求 `simulate_request_sync(name, delay)`（使用 `time.sleep(delay)`）与 `run_sync_batch(jobs)`（顺序执行所有任务，返回 `(results, elapsed)`）。
2. 实现异步模拟请求 `simulate_request_async(name, delay)`（使用 `await asyncio.sleep(delay)`）与 `run_async_batch(jobs)`（使用 `asyncio.gather()` 并发执行，返回 `(results, elapsed)`）。
3. 运行程序观察 5 个各耗时 `0.2s` 的模拟 I/O 任务：
   - 同步总耗时约 `1.0s`
   - 异步总耗时约 `0.2s`（加速比接近 5 倍！）

### 运行验证

```powershell
python exercise.py
```

---

## 常见坑与排错指南

1. **在 `async def` 中误用 `time.sleep()` 而不是 `await asyncio.sleep()`**
   - 症状：明明用了 `asyncio.gather()`，5 个 `0.2s` 的任务跑下来竟然还是 `1.0s`！
   - 原因：`time.sleep()` 阻塞了整个单线程事件循环，其他协程根本没有机会切换执行。
   - 解决：异步代码中所有等待/网络库都要用异步版本（`asyncio.sleep`、`httpx.AsyncClient`、`aiohttp` 等）。

2. **忘记写 `await` 调用协程函数**
   - 警告：`RuntimeWarning: coroutine 'simulate_request_async' was never awaited`
   - 原因：调用 `simulate_request_async("A", 0.2)` 只是创建了协程对象，并没有真正执行它。
   - 解决：在协程内部用 `await` 调用，或将协程对象传给 `asyncio.gather(*coroutines)` / `asyncio.create_task()`。

3. **在 `except` 里裸写 `except:` 或 `except Exception:` 默默吞掉所有错误**
   - 症状：代码里把变量名拼错了（`NameError`），结果也被 `except Exception: return None` 吃掉，排查半天找不到问题。
   - 解决：只捕获你能明确处理的特定异常（如 `TaskNotFoundError`），千万不要盲目吞异常。

4. **在 `except` 顺序里把父类异常写在子类前面**
   - 错误写法：先 `except TaskAppError:` 再 `except TaskNotFoundError:`。
   - 原因：`TaskNotFoundError` 是 `TaskAppError` 的子类，永远会先匹配到第一个分支，第二个分支永远不会执行。
   - 解决：**永远先捕获具体子类异常，再捕获基类异常**。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么要设计项目自己的自定义异常类，而不是所有错误都抛 `ValueError` 或返回 `None`？
2. 解释“异常传播”的过程：底层函数抛异常后，上层应该在什么位置捕获？
3. 同步执行和异步执行的核心区别是什么？为什么说 `asyncio` 是“单线程并发”？
4. 为什么异步 I/O 特别适合后续的 FastAPI 后端和 LLM Agent（比如同时调用搜索 API、RAG 检索、多个 LLM 请求）？什么任务**不适合**只用 `asyncio` 加速？
5. 在 `async def` 函数里不小心调用了阻塞的 `time.sleep(2)` 或同步的 `requests.get()` 会发生什么后果？

---

## 延伸阅读

- Python 官方教程 - 第 8 章 错误和异常：https://docs.python.org/3/tutorial/errors.html
- Python 官方文档 - `asyncio` 协程与任务：https://docs.python.org/3/library/asyncio-task.html
- Python 官方文档 - `pdb` 调试器：https://docs.python.org/3/library/pdb.html
