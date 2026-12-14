# Day 13｜12 月 11 日：自定义异常、异步编程入门与第 2 周验收

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 13｜12 月 5 日：异常设计与异步编程入门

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

---

## 模块 2：Day 14｜12 月 6 日：第二周复盘与验收

## 当天应掌握（本周验收标准）

- 能创建结构清晰的 Python 项目。
- 能使用类、模块、虚拟环境。
- 能读懂基础异步代码。
- **任务管理器不再是单文件脚本**（具备清晰的多文件结构、异常处理、装饰器/上下文管理或异步扩展，以及稳定的 JSON 数据持久化）。

---

## 今日学习时间表

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 复习本周核心知识：OOP（类/继承/组合/特殊方法）、高级语法、装饰器与 `with`、模块与 `venv`、异常与异步 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 独立重构多文件版任务管理器（参考下方目录蓝图与 `refactor_checklist.md`） |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 全面检查运行流程、异常边界和数据持久化（运行 `exercise.py` 验收脚本） |
| 14:45–15:15 | 30 分钟 | 整理项目 README、补齐本周笔记，填写 `../week_review.md` 并完成本周最终 Git Commit |

---

## 核心知识精讲：第二周知识全景串讲

经过这一周的刻意练习，你已经完成了从“能写脚本”到“能组织 Python 项目”的第一次关键跃迁。今天不引入新概念，而是把 Day 8–13 的 6 块拼图组装成一套完整的工程思维：

```text
第 2 周能力地图
 ├── Day 8–9  面向对象设计  ──► 用 User / Task / TaskManager 封装状态与行为，优先使用组合
 ├── Day 10   进阶语法工具  ──► 用推导式、lambda、yield 生成器写出简洁且省内存的代码
 ├── Day 11   切面与资源管理 ──► 用装饰器复用横切逻辑（计时/日志/重试），用 with 安全管理资源
 ├── Day 12   项目工程结构  ──► 按职责拆分模块与包，用 venv + requirements.txt 隔离依赖
 └── Day 13   健壮性与并发  ──► 用自定义异常表达业务错误，用 async/await 应对高并发 I/O
```

### 多文件任务管理器推荐架构（Day 14 重构蓝图）

建议你在 `day13-exceptions-async-review/` 下新建一个独立子项目文件夹（例如 `task_manager_v2/`），将本周全部所学自然地融入其中：

```text
task_manager_v2/
├── task_manager/
│   ├── __init__.py       # 统一对外导出核心类和异常
│   ├── exceptions.py     # 自定义异常：TaskAppError, TaskNotFoundError, InvalidTaskError, StorageError
│   ├── models.py         # User, Task, UrgentTask（继承 + 特殊方法 __str__/__repr__）
│   ├── storage.py        # JSON 持久化（使用 with 安全读写 + 异常处理）
│   ├── manager.py        # TaskManager（组合 User/Task + 委托 storage + 使用 @timer 装饰器可选）
│   └── utils.py          # 计时装饰器 @timer 或异步模拟通知协程（可选加分项）
├── main.py               # 清晰简洁的 CLI 入口（统一捕获 TaskAppError，展示友好提示）
├── requirements.txt      # 依赖清单
└── README.md             # 写清楚项目结构、虚拟环境启动步骤与功能说明
```

> **核心检验标准**：
> - 任何模块之间都**没有循环导入**（依赖关系为 `main.py` → `manager.py` → `models.py` / `storage.py` → `exceptions.py`）。
> - `models.py`、`manager.py`、`storage.py` 内部**不直接写 `input()`**，错误通过抛出自定义异常交给 `main.py` 处理。
> - 关闭程序再重新打开，历史任务不会丢失，且新增任务的 ID 不会和旧任务重复。

---

## 动手练习说明

今天的任务分三步完成：

1. **按清单独立重构**：打开 [refactor_checklist.md](refactor_checklist.md)，按照里面的架构清单、功能清单和边界测试清单，独立搭建你的多文件任务管理器 `task_manager_v2/`（建议在独立 `.venv` 中验证）。
2. **编写并运行验收脚本**：打开 [exercise.py](exercise.py)，将你的多文件项目接入验收测试函数，验证：
   - CRUD 完整闭环（新增普通/紧急任务、查看、筛选、完成、删除）
   - 异常健壮性（空标题、非法优先级、不存在的 ID、损坏的 JSON 文件）
   - 持久化重启恢复（新建第二个 `TaskManager` 实例读取同一份文件）
   - 基础异步能力复核（能够读懂并运行脚本里的异步批量提醒模拟）
3. **文档与周复盘收尾**：
   - 为你的 `task_manager_v2/` 写一份简洁专业的 `README.md`（包含项目结构、环境安装、运行方式）。
   - 填完今日的 [notes.md](notes.md) 和本周的 [../week_review.md](../week_review.md)。

### 运行验收脚手架

```powershell
python exercise.py
```

---

## 常见坑与排错指南

1. **重构时把所有代码先删光，结果改到一半跑不起来心态崩了**
   - 解决：**小步渐进式重构**！先拆出 `exceptions.py` 和 `storage.py` 跑通测试，再拆 `models.py` 和 `manager.py`，每走稳一步就 `git commit` 一次。

2. **在 `main.py` 之外的业务模块里写满 `print()` 和 `input()`**
   - 后果：业务逻辑和命令行界面死死绑在一起，下周学 `pytest` 做自动化单元测试时会非常难测！
   - 解决：业务方法只接收参数、返回数据或抛出异常；把 `input()` 和菜单打印都留在 `main.py`。

3. **JSON 持久化时忘记处理 `UrgentTask` 的 `deadline` 字段**
   - 症状：保存再重启后，紧急任务退化成了普通 `Task`，或者 `from_dict()` 报 `KeyError: 'deadline'`。
   - 解决：在 `to_dict()` 中增加一个 `"type": "urgent"` / `"type": "normal"` 字段（或根据 `"deadline"` 是否存在），在 `from_dict()` 中据此还原对应的类。

4. **把 `.venv/` 或临时生成的 `tasks.json` 测试垃圾文件一起提交到 Git**
   - 解决：提交前永远先执行 `git status` 检查变更文件列表！

---

## 自测问答（第 2 周终极面试模拟题）

不看任何笔记，试着大声讲出以下 5 个问题的答案（每题 1–2 分钟）：

1. 请介绍一下你重构后的多文件任务管理器的目录结构，每个文件分别负责什么职责？为什么这样拆？
2. 面向对象编程中，封装、继承、组合、多态在你的项目里分别是怎么体现的？
3. 解释一下 Python 中生成器（`yield`）、装饰器（`@decorator`）和上下文管理器（`with`）各自解决什么工程问题？
4. 如果别人从 GitHub 克隆了你的 Python 项目，怎么保证在他电脑上能用完全一致的依赖跑起来？
5. 什么是同步和异步？为什么后续开发 FastAPI 接口和 AI Agent（调用多个外部工具和 LLM API）时需要异步编程？

---

## 延伸阅读

- Python Packaging User Guide（项目结构参考）：https://packaging.python.org/en/latest/
- 第 3 周预告：下周我们将进入 **Git 协作、类型注解（Type Hints）、`pytest` 单元测试、日志与配置管理**，为你第 4 周正式上手 FastAPI 后端做最后冲刺！
