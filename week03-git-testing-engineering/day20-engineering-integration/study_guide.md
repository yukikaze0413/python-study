# Day 20｜12 月 12 日：综合工程练习

## 学习目标（当天应掌握）

- 将本周分散学习的 **Git 分支开发 + 类型标注与 Pydantic v2 + 自定义异常体系 + `logging` 日志 + 环境变量配置 + `pytest` 单元测试** 有机整合成一个完整的工程化项目。
- 理解“数据模型层 → 存储层 → 服务层 → 入口层”的职责边界，避免把校验、文件读写、业务逻辑和 `input()/print()` 揉成一团面条代码。
- 能为自己的 Task Manager 跑通完整的自动化测试套件并修复暴露出来的边界 Bug。
- 能编写一份清晰、专业、可执行的项目初版 `README.md`。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 系统复习 Git 工作流、Pydantic v2、pytest 与 logging，梳理四层工程架构图 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 完成本目录综合脚手架 `exercise.py`，并同步升级完善你自己的 Task Manager 仓库（输入校验、异常处理、日志） |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 运行全量 `pytest -v` 测试，补充漏测分支并修复所有 Bug |
| 14:45–15:15 | 30 分钟 | 编写/完善项目 `README.md` 与 `requirements.txt`，整理 `notes.md` 并通过功能分支合并提交 |

---

## 核心知识精讲

### 1. 工程化四层职责拆分（为什么这样设计？）

把小脚本升级为可维护的 Python 工程，最关键的思维转变就是**关注点分离（Separation of Concerns）**：

```text
+-------------------------------------------------------------------+
| 1. 入口层 (CLI / 未来的 FastAPI 路由)                                |
|    - 解析用户命令/参数、展示友好提示、捕获业务异常转成人话输出            |
+---------------------------------+---------------------------------+
                                  | 调用（传入 Pydantic 输入模型）
                                  v
+-------------------------------------------------------------------+
| 2. 业务服务层 (Service)                                             |
|    - 编排业务规则（查重、上限检查、状态流转、调用存储、记录 INFO/WARN 日志）|
+----------------+----------------------------------+---------------+
                 | 使用模型                          | 读写数据
                 v                                  v
+-------------------------------+  +--------------------------------+
| 3. 数据模型与异常层             |  | 4. 存储层 (Repository/Storage)  |
|    - Pydantic Model (输入校验) |  |    - JSON 文件原子读写           |
|    - 自定义 Exception 继承体系  |  |    - 解析损坏文件并抛出统一异常   |
+-------------------------------+  +--------------------------------+
```

**这套分层结构有多香？**
到了第 4 周学 FastAPI 时，你几乎不需要改第 2、3、4 层代码，只需要把最顶层的 `CLI` 换成 `FastAPI 路由`，一个命令行工具瞬间就能升级成 RESTful Web API！

### 2. 异常处理边界：在哪里 `raise`，在哪里 `except`？

初学者最常犯两个极端错误：要么完全不捕获异常让程序动不动吐出满屏堆栈吓坏用户；要么在底层函数里到处写 `try ... except Exception: print("出错了"); return None`，悄悄吞掉真正的问题。

**工程最佳实践（异常分层原则）**：
1. **底层（Model / Storage / Service）**：专注发现问题并**抛出语义明确的自定义异常**（例如 `TaskValidationError`、`TaskNotFoundError`、`StorageError`），不要吞掉异常，也不要在底层调用 `sys.exit()` 或 `print()`。
2. **错误转换（Exception Chaining）**：把第三方异常（如 Pydantic 的 `ValidationError`、`OSError`、`JSONDecodeError`）翻译成自己领域的异常时，务必使用 `raise StorageError("...") from exc` 保留原始异常链。
3. **顶层入口（CLI / API 路由）**：集中 `try ... except TaskManagerError as exc:`，一边用 `logger.warning/error` 记录排查信息，一边向用户输出清晰友好的提示。

```python
class AppError(Exception):
    """项目统一异常基类。"""

class ValidationAppError(AppError):
    """输入或模型校验失败。"""

class StorageAppError(AppError):
    """数据持久化读写失败。"""


# 底层：转换并保留原始堆栈（raise ... from exc）
def load_json_safely(raw_text: str) -> dict:
    import json
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as exc:
        raise StorageAppError("数据文件不是有效的 JSON 格式") from exc
```

### 3. 文件写入安全小技巧：原子替换（Atomic Write）

如果程序在 `open("tasks.json", "w")` 写到一半时突然断电或报错，原来的 `tasks.json` 就会被清空损坏！
一个非常经典的工程技巧是**先写临时文件，再原子替换目标文件**：

```python
from pathlib import Path


def atomic_write_text(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_file = target.with_suffix(target.suffix + ".tmp")
    tmp_file.write_text(content, encoding="utf-8")
    tmp_file.replace(target)  # 在同一文件系统上近乎原子操作
```

### 4. 如何写出一份让面试官眼前一亮的 README？

即使是一个中小型项目，一份结构完整的 `README.md` 也能立刻体现你的工程素养。必备 6 个板块：
1. **项目简介与核心特性**：3 句话讲清它解决什么问题、有哪些功能与技术栈。
2. **目录结构**：用简洁树状图说明每个模块负责什么。
3. **快速开始（Quick Start）**：创建虚拟环境 → 安装依赖 → 配置 `.env` → 运行命令（每一条命令都能直接复制粘贴跑通！）。
4. **使用示例**：给出典型 CLI 命令和真实终端输出示例。
5. **运行测试**：一条 `pytest -v` 命令说明如何验证测试。
6. **环境变量说明表**：列出 `.env.example` 中每个键的含义与默认值。

---

## 动手练习说明

请分两步完成今天的综合工程任务：

### 第一步：完成本目录综合整合脚手架 [exercise.py](./exercise.py)
`exercise.py` 将第 17–19 天学到的所有组件浓缩在一个端到端练习中，包含：
- 自定义异常继承体系（`TaskManagerError` → `TaskValidationError` / `TaskNotFoundError` / `TaskLimitExceededError` / `TaskStorageError`）
- Pydantic v2 模型（`TaskInput`、`TaskItem`、`TaskSnapshot`）
- 持久化存储类（`JsonTaskStorage`，含原子写入与损坏文件异常转换）
- 核心服务类（`EngineeringTaskService`，串联校验、业务规则、持久化与 `logging` 日志）
- 顶层安全命令分发器（`dispatch_command`，集中捕获业务异常返回用户友好结果）

完成所有 `# TODO` 后运行 `python exercise.py`，直到全部端到端验收断言通过！

### 第二步：升级你的 Task Manager GitHub 仓库
在你的独立 Task Manager 项目中开一条新分支（如 `feat/week3-engineering-refactor`）：
1. 核对并整合：Pydantic 模型 + 自定义异常 + `logging` + `.env` 配置 + 至少 10 个有效 `pytest` 测试。
2. 执行 `pytest -v` 确认全部变绿，检查日志文件正常落盘、没有残留 `print` 调试语句。
3. 编写项目初版 `README.md` 和干净的 `requirements.txt`。
4. 提交并通过 Pull Request 合并到 `main`，为明天（Day 21）的周验收做好准备！

---

## 常见坑与排错指南

1. **坑 1：捕获了所有 `Exception` 却什么都不打印、不记日志**
   - **现象**：程序静默失败，数据莫名其妙没保存，排查半天找不到原因。
   - **解决**：只在最外层做兜底捕获，并且必须用 `logger.exception("未预期异常")` 把完整堆栈写进日志。
2. **坑 2：循环导入（`ImportError: cannot import name ... from partially initialized module`）**
   - **原因**：`service.py` 导入了 `models.py`，而 `models.py` 又反过来导入了 `service.py`。
   - **解决**：严格遵守单向依赖：`cli -> service -> (models, storage, exceptions, config, logger)`，底层的 `models.py` 和 `exceptions.py` 不要依赖上层的 `service.py`！
3. **坑 3：路径硬编码成 `"data/tasks.json"` 导致在不同目录运行命令时找不到文件**
   - **原因**：相对路径是相对于当前终端所在工作目录（CWD），而不是 `.py` 文件所在目录。
   - **解决**：通过环境变量配置路径，或者基于 `Path(__file__).resolve().parent` 计算默认路径，并在读写前确保父目录存在（`mkdir(parents=True, exist_ok=True)`）。
4. **坑 4：测试里直接用真实 `data/tasks.json`，跑完 `pytest` 把自己平时记的任务全清空了**
   - **解决**：`Service` / `Storage` 必须通过构造函数参数注入文件路径（依赖注入思想！），生产传配置路径，测试传 `tmp_path / "tasks.json"`。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么要把 `CLI 入口`、`Service 业务逻辑`、`Storage 文件读写`、`Models 数据模型` 分成不同模块？
2. 为什么推荐使用 `raise TaskStorageError("...") from exc`，而不是直接 `raise TaskStorageError("...")`？
3. 什么是**依赖注入**（比如把 `storage` 或 `data_file` 通过 `__init__` 传给 `TaskService`）？它为什么让单元测试变得极其容易？
4. 写 JSON 文件时为什么推荐“先写 `.tmp` 临时文件再 `.replace()` 替换目标文件”？

---

## 延伸阅读

- Python 官方文档 —— Exception Chaining (`raise ... from`)：https://docs.python.org/3/tutorial/errors.html#exception-chaining
- Real Python —— Python Application Layouts: A Reference：https://realpython.com/python-application-layouts/
- Make a README（优秀 README 编写指南）：https://www.makeareadme.com/
