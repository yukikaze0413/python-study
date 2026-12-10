# Day 12 学习笔记｜12 月 10 日：虚拟环境、多模块拆分与 logging / .env 配置

## 1. 今日学会的核心知识点

- **模块（Module）、包（Package）与单向分层设计**：
  - 任意 `.py` 文件是一个模块；包含 `__init__.py` 的目录是一个包。`__init__.py` 既标识目录为包，也可统一再导出对外接口（配合 `__all__`），让外部直接 `from task_app import Task, TaskManager`。
  - **避免循环导入（单向依赖）**：把任务管理器按职责拆分为 `main.py -> task_app/models.py -> task_app/storage.py`。`storage.py` 只处理纯 `list`/`dict` 与 JSON 读写，绝不反向导入 `models.py`；包内用相对导入 `from .storage import load_tasks_data, save_tasks_data`。
  - **`if __name__ == "__main__":`**：区分“直接运行脚本”和“被其他模块导入”，防止 `import` 时意外触发自测或 CLI 交互。
- **虚拟环境（`venv`）与依赖管理（`pip` / `requirements.txt`）**：
  - 用 `python -m venv .venv` 为每个项目隔离独立依赖，避免不同项目间包版本冲突；Windows PowerShell 下通过 `.\.venv\Scripts\Activate.ps1` 激活，并用 `sys.executable` / `Get-Command python` 验证解释器路径。
  - 通过 `requirements.txt` 记录项目所需第三方依赖（提交到 Git），而 `.venv/` 目录严禁提交，须加入 `.gitignore`。
- **12-Factor 配置与代码分离（`.env` + 环境变量 + `AppConfig`）**：
  - 环境路径、运行参数与 API Key 等敏感信息严禁硬编码；仓库提交模板 `.env.example`，本地私密配置放在 `.env`（由 `.gitignore` 忽略）。
  - 使用 `load_dotenv(dotenv_path=..., override=False)` 加载配置，保证**系统环境变量优先级高于 `.env` 文件**。
  - 环境变量值始终为字符串，需集中读取、显式做类型转换与边界校验（如 `LOG_LEVEL` 转大写校验、`MAX_TASKS` 转 `int` 且 `>= 1`），并封装为 `@dataclass(frozen=True)` 的不可变 `AppConfig`。
- **生产级 `logging` 日志体系（替代调试用 `print()`）**：
  - **分工原则**：CLI 给用户看的交互菜单/提示用 `print()`，业务运行轨迹、告警和错误排查用 `logging`。
  - **5 个日志级别**：`DEBUG`（开发排查）< `INFO`（关键业务节点）< `WARNING`（异常苗头/校验拦截）< `ERROR`（操作失败）< `CRITICAL`（致命故障）。
  - **核心四件套（Logger / Handler / Formatter / Level）与避坑**：
    - `logger.propagate = False` + 幂等清理旧 Handler（先 `handler.close()` 释放 Windows 文件锁再 `removeHandler()`），防止日志重复打印和句柄泄漏。
    - 同时挂载 `StreamHandler`（控制台）与 `RotatingFileHandler(..., maxBytes=1_024 * 1_024, backupCount=3, encoding="utf-8")`（按大小自动轮转，显式 UTF-8 避免 Windows 中文乱码）。
    - 日志消息使用 `%s`/`%d` 延迟格式化而非 f-string；在 `except` 块中使用 `logger.exception(...)` 自动附带完整 Traceback 堆栈后再用裸 `raise` 抛出。

## 2. 仍然模糊 / 卡壳的地方

- 捕获多种异常时下意识写成了 `except A or B as e:`，排查后彻底记住了 Python 中多异常必须使用**元组** `except (A, B) as e:`，因为 `or` 会短路，导致后面的异常永远不会被捕获。
- 写类方法 `@classmethod` 工厂函数（如 `Task.from_dict`）时，容易漏掉 `return cls(...)` 而错写成 `return cls` 返回类本身；写完后要养成立刻核对返回值类型的习惯。
- 边界条件的布尔逻辑容易写反或漏写正常返回分支（如 `if not isinstance(data, list): return []` 后忘记 `return data`，以及 `TaskManager.load()` 里误把 `if self._tasks:` 写成 `if self._next_id:`），以后写完函数先走一遍“正常路径 / 空数据 / 非法数据”三种分支再运行。
- 写完自定义校验抛异常时（`raise ValueError(...)`）建议顺手补上可读的错误信息，避免 CLI 捕获并打印 `{err}` 时出现空白提示。

## 3. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| `ValueError: max() iterable argument is empty` | 首次运行 `python main.py`，`TaskManager.__init__` 调用 `self.load()` 时 | `load()` 中误判 `if self._next_id:`（此时刚初始化为 `1`，恒为真），空列表时执行 `max(t.task_id for t in self._tasks)` 报错 | 改为判断 `if self._tasks:`（或直接用 `max((t.task_id for t in self._tasks), default=0) + 1`） |
| `TypeError: 'NoneType' object is not iterable` | `main.py` 重载 JSON 持久化文件，遍历 `raw_list` 时 | `load_tasks_data()` 中 `if isinstance(data, list)` 逻辑写反且缺少 `return data`，导致读到正常列表时隐式返回 `None` | 修正为 `if not isinstance(data, list): return []`，随后在正常分支显式 `return data` |
| `NameError: name 'parentdir' is not defined` | `save_tasks_data()` 创建缺失父目录时 | 变量名拼写错误：上面定义的是 `parent_dir`，下面漏了下划线写成 `parentdir` | 修正为 `os.makedirs(parent_dir, exist_ok=True)` |
| 多异常捕获失效 / `open()` 异常未捕获 | `storage.py` 的 `load_tasks_data()` 与 `save_tasks_data()` 异常处理处 | 使用了 `except A or B as e:`（短路只捕获前者），且 `with open(...)` 写在 `try` 块外部导致打开文件触发的 `OSError` 漏捕 | 改为元组写法 `except (json.JSONDecodeError, OSError) as e:` 与 `except (TypeError, OSError) as e:`，并将 `with open(...)` 移入 `try` 块内 |
| `Task.from_dict()` 返回类本身而非实例（会导致 `AttributeError`） | 从 JSON 字典反序列化还原 `Task` 对象时 | 只调用了 `cls(...)` 却没有返回，下一行写成了 `return cls` | 改为直接 `return cls(task_id=data["task_id"], title=data["title"], done=data.get("done", False), priority=data.get("priority", "medium"))` |
| `Task.__str__()` 输出包含多余反引号和中文说明 | 格式化单行任务展示字符串时 | 误把 docstring 中的示例注释 `` `（已完成）。 `` / `` `（未完成）。 `` 一并复制进返回值 | 去掉多余说明文字，规范输出 `f"[✓] #{self.task_id} ({self.priority}) {self.title}"` 与 `f"[ ] #{self.task_id} ({self.priority}) {self.title}"` |

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day12): 完成虚拟环境、多模块拆分与 logging / .env 配置练习与笔记`）
- 提交前自查：确认 `.venv/` 未被追踪，并清理测试生成的 `_tmp_test_logs/` 临时目录。

## 5. 明日待办（Day 13：自定义异常、异步编程入门与第 2 周验收）

- [ ] 学习如何设计业务自定义异常层级（如 `TaskAppError`、`TaskNotFoundError`、`InvalidTaskError`），替代笼统的 `ValueError`
- [ ] 学习同步 vs 异步 I/O 区别，动手练习 `async def` / `await` 与 `asyncio.gather()` 并发执行
- [ ] 完成第 2 周综合验收脚本 `week2_acceptance_exercise.py` 并整理第 2 周复盘 `week_review.md`
