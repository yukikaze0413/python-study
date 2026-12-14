# Day 13 学习笔记｜12 月 11 日：自定义异常、异步编程入门与第 2 周验收

## 1. 今日学会的核心知识点

- **自定义业务异常层级与分层传播**：
  - 所有自定义业务异常都应继承自 `Exception`（严禁继承 `BaseException`，避免误吞 `KeyboardInterrupt`、`SystemExit` 等系统中断）。
  - 设计统一基类 `TaskAppError(Exception)`，并按业务语义细分 `TaskNotFoundError`（保存 `self.task_id` 并调用 `super().__init__(...)` 设置错误文案）、`InvalidTaskError`、`StorageError`。
  - **分层职责**：底层 `storage.py` / `models.py` / `manager.py` 只抛出明确语义异常，绝不在底层默默 `print()` 返回 `None`；顶层入口（如 `main.py` CLI 或未来的 FastAPI 路由层）统一用 `try ... except` 转为结构化响应（如 `{"ok": False, "code": 404, "error": ...}`）或友好终端提示。
  - **异常链（`raise ... from err`）**：在 `storage.py` 中将 `json.JSONDecodeError` / `OSError` 包装为 `StorageError` 时使用 `raise StorageError(...) from err`，通过 `__cause__` 完整保留原始根因，方便排错。
  - **捕获原则**：绝不裸写 `except:` 或宽泛 `except Exception:` 吞掉拼写/逻辑 Bug；多个 `except` 分支必须**先具体子类、后抽象基类**。
- **日常调试三板斧**：
  - **从下往上读 Traceback**：最后一行看异常类型与原因，往上找自己项目源码的文件名和行号。
  - **使用 `logging` 替代满屏 `print`**，保留日志级别、模块名与时间戳。
  - **交互式断点调试**：在 VS Code 中打红点断点（`F5` 启动、`F10` 跳过、`F11` 步入）或使用内置 `breakpoint()` 进入 `pdb`（`n`/`c`/`q`）。
- **同步（Sync）vs 异步（Async）与 `asyncio` 核心机制**：
  - **本质区别**：同步串行在 I/O 等待期间阻塞整个线程，延迟线性叠加；异步基于单线程事件循环（Event Loop），遇到 `await` 挂起当前协程并把控制权交还事件循环，让其他协程并发推进。
  - **适用边界**：极度适合 **I/O 密集型任务**（HTTP 请求、数据库查询、RAG 检索、并发调用多个 LLM API）；**不适合加速 CPU 密集型任务**（密集数学计算/图像处理需用多进程 `multiprocessing`）。
  - **关键语法与实战数据**：
    - `async def` 定义协程函数，直接调用只产生协程对象，必须 `await` 或交由 `asyncio.gather(*coroutines)` / `asyncio.run()` 执行。
    - 协程内部必须使用非阻塞的 `await asyncio.sleep()`（或异步客户端如 `httpx.AsyncClient`），严禁使用阻塞的 `time.sleep()`。
    - 耗时对比实测（`exercise.py`）：5 个 `0.2s` 模拟 I/O 任务，同步串行耗时 `1.003s`，`asyncio.gather(*coroutines)` 异步并发仅耗时 `0.208s`（加速比 **4.8x**），且结果顺序与输入严格一致。
- **第 2 周多文件工程化重构（`task_manager_v2/`）**：
  - 按单一职责拆分为 `exceptions.py`、`models.py`、`storage.py`、`manager.py`、`utils.py`、`__init__.py` 与入口 `main.py`，保证严格单向依赖、零循环导入、业务层不含 `input()`。
  - 完整整合了第 2 周全部知识点：`User`/`Task`/`UrgentTask` 继承与组合、`"type": "urgent"` 防反序列化退化、列表/字典推导式 + `lambda` 优先级排序、`@timer` 装饰器、`OperationTimer` 上下文管理器、`yield` 生成器、`asyncio.gather()` 批量提醒、独立 `.venv` 虚拟环境与损坏 JSON 容错降级。

## 2. 仍然模糊 / 卡壳的地方

- **并发退化陷阱**：在 `async def` 中若写成 `for name, delay in jobs: await simulate_request_async(name, delay)`，会在循环里逐个等待从而退化成同步串行；正确做法是先构造协程列表再用 `await asyncio.gather(*coroutines)`（且不能遗漏解包星号 `*`）。
- **同步库混入异步函数**：后续在 FastAPI 异步路由中很容易不小心调用同步阻塞的 `requests.get()` 或 `time.sleep()`，从而卡死整个事件循环；必须养成“异步函数里只用异步 I/O 库（如 `httpx.AsyncClient`）”的肌肉记忆。
- **子类持久化还原**：`UrgentTask` 继承自 `Task`，序列化时必须在 `to_dict()` 中显式记录 `"type": "urgent"`（或检测 `"deadline"`），否则重启读取时全部还原成普通 `Task` 会丢失截止时间字段。

## 3. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| `ParserError: Unexpected token` | Windows PowerShell 5.1 直接拼接带单引号的 `.venv\Scripts\python.exe` 绝对路径执行脚本时 | PowerShell 把带引号的路径字符串当作字面量而非可执行命令 | 在带引号的可执行文件路径前加上调用运算符 `&`，即 `& '...\python.exe' script.py` |
| `TypeError: An asyncio.Future, a coroutine or an awaitable is required`（常见易错） | 调用 `asyncio.gather(coroutines)` 传入列表时 | 忘记用星号 `*` 将协程列表解包为位置参数 | 改为 `await asyncio.gather(*coroutines)` |
| 并发耗时仍接近串行（常见易错） | `run_async_batch` 异步耗时断言未通过（`>= 0.5s`） | 在 `async def` 中误用 `time.sleep()` 或在 `for` 循环中逐个 `await` | 改用 `await asyncio.sleep()`，并先生成协程列表再统一 `await asyncio.gather(*coroutines)` |
| `str(err)` 为空字符串（常见易错） | 自定义异常 `TaskNotFoundError.__init__` 仅保存了 `self.task_id` | 忘记调用 `super().__init__(message)`，父类 `Exception.args` 为空 | 在 `__init__` 中显式调用 `super().__init__(f"找不到任务 ID: {task_id}")` |
| 损坏 JSON 文件导致启动崩溃（边界场景） | 手动往数据文件写入 `"{invalid json"` 后启动管理器 | 底层 `json.load()` 抛出 `JSONDecodeError` 未做分层封装与降级 | 在 `storage.py` 中用 `raise StorageError(...) from err` 封装异常链，在 `TaskManager.load()` 中捕获并记录告警、降级为空列表启动 |

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day13): 完成自定义异常、异步编程入门、多文件任务管理器 V2 重构与第 2 周验收`）
- 提交前自查：已通过 `git status` 确认 `task_manager_v2/.venv/` 被 `.gitignore` 忽略，且临时测试 JSON 文件均已清理。

## 5. 明日待办（第 3 周 Day 14：HTTP 基础与 REST API 设计规范）

- [ ] 复习今天构建的多文件任务管理器分层结构，思考如何把 `TaskManager` 的业务方法映射为 RESTful HTTP 接口（`GET/POST/PATCH/DELETE /tasks`）
- [ ] 学习 HTTP 请求/响应结构、常见状态码（200/201/400/404/422/500）与 REST API 设计规范
- [ ] 预习第 3 周的 FastAPI、Pydantic v2 数据校验与 `pytest` 自动化测试
