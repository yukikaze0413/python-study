# Day 19｜12 月 11 日：日志与项目结构

## 学习目标（当天应掌握）

- 理解为什么生产级 Python 项目必须使用 `logging` 模块替代随意的 `print()` 调试。
- 掌握 `logging` 的 5 个日志级别（`DEBUG`、`INFO`、`WARNING`、`ERROR`、`CRITICAL`）、日志格式（`Formatter`）与多路输出（控制台 `StreamHandler` + 滚动文件 `RotatingFileHandler`）。
- 理解**配置与代码分离**原则，能使用环境变量与 `.env` 文件（`python-dotenv`）管理敏感信息与运行参数。
- 掌握标准的 Python 项目目录规范（`src/`、`tests/`、`requirements.txt`、`.env.example`、`README.md`），并开始整理自己的 Task Manager 项目结构。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 学习 Python `logging` 核心架构、日志级别选择原则与自定义日志格式 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 学习环境变量、`.env` 配置管理与标准项目目录规范，完成 `exercise.py` |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 给自己的 Task Manager 接入配置模块与日志系统，替换所有调试用 `print()` |
| 14:45–15:15 | 30 分钟 | 按规范整理项目目录与 `requirements.txt`，填写 `notes.md` 并 Commit |

---

## 核心知识精讲

### 1. 为什么不能用 `print()` 当日志？

写小脚本时 `print("走到这里了")` 很顺手，但一旦部署到服务器或跑复杂的 AI Agent 工作流时，`print()` 会立刻暴露致命缺陷：
- **没有时间戳、没有模块来源**：半夜服务挂了，你根本不知道错误发生在几点、哪个文件。
- **没有严重程度分级**：调试信息和致命报错混在一起，无法通过改一个配置就屏蔽调试输出。
- **难以持久化与轮转**：控制台关掉输出就没了；而 `logging` 可以同时输出到终端和日志文件，并按大小自动切分文件防止撑爆硬盘。

### 2. 日志级别（Log Levels）的正确使用指南

Python `logging` 从低到高有 5 个标准级别。设置日志级别为 `INFO` 时，低于 `INFO` 的 `DEBUG` 会被自动忽略：

| 级别 | 数值 | 适用场景 | 示例 |
|---|---:|---|---|
| `DEBUG` | 10 | 详细排查信息（仅开发期开启） | `加载到原始 JSON 字节数: 1024` |
| `INFO` | 20 | 关键业务流程正常推进的里程碑 | `成功创建任务 id=3 title='学 logging'` |
| `WARNING` | 30 | 出现异常苗头但程序仍可降级运行 | `未找到 .env 文件，使用默认配置` |
| `ERROR` | 40 | 某次操作失败，需要关注修复 | `保存 tasks.json 失败: PermissionError` |
| `CRITICAL` | 50 | 严重系统级故障，程序可能无法继续运行 | `数据库主连接不可用，服务被迫退出` |

### 3. `logging` 核心四件套：Logger / Handler / Formatter / Level

不要只停留在 `logging.basicConfig()`，工程项目推荐显式组装 `Logger`、`Handler` 和 `Formatter`：

```python
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def create_demo_logger(log_file: Path, level: str = "INFO") -> logging.Logger:
    # 1. 按模块名或项目名获取 Logger（避免到处污染 root logger）
    logger = logging.getLogger("demo_app")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 防止重复添加 Handler 导致同一条日志打印两遍！
    if logger.handlers:
        return logger

    # 2. 定义统一的日志格式（时间 | 级别 | 模块名 | 消息）
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 3. 控制台处理器（输出到终端）
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # 4. 滚动文件处理器（单个文件最大 1MB，最多保留 3 个历史备份）
    log_file.parent.mkdir(parents=True, exist_ok=True)
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=1_024 * 1_024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    return logger
```

> **记录异常的黄金技巧**：在 `except` 块里记录错误时，使用 `logger.exception("保存任务失败")`（或 `logger.error("...", exc_info=True)`），会自动把完整的 **Traceback 堆栈** 写入日志，排查线上 Bug 效率翻倍！
> **占位符最佳实践**：写 `logger.info("创建任务 id=%s title=%s", task_id, title)`，而不是 `logger.info(f"...")`，因为级别不满足时可以省去不必要的字符串拼接开销。

### 4. 配置与代码分离：环境变量与 `.env`

**铁律：代码里绝对不能硬编码环境相关路径、端口和任何密钥（API Key / 数据库密码）！**

标准做法：
1. 在项目根目录放一个 **`.env.example`**（提交到 GitHub），列出所有需要的配置项名称和示例值，**不含真实密钥**。
2. 每个开发者/服务器在本地复制一份为 **`.env`**（写入 `.gitignore`，**绝不提交**），填入自己机器上的真实配置。
3. Python 启动时用 `python-dotenv` 的 `load_dotenv()` 将 `.env` 加载到环境变量，再用 `os.getenv("KEY", "default")` 读取并做类型转换。

```python
import os
from dotenv import load_dotenv

load_dotenv()  # 读取当前目录或上层目录的 .env 文件（不覆盖系统已有的环境变量）

log_level = os.getenv("LOG_LEVEL", "INFO")
max_tasks = int(os.getenv("MAX_TASKS", "100"))
```

### 5. 标准 Python 项目目录规范

从第 3 周起，告别把所有代码堆在根目录的习惯。一个清晰、专业的 Python 工程目录通常长这样：

```text
task-manager/
├── .gitignore               # 忽略 .venv/、__pycache__/、.env、logs/ 等
├── .env.example             # 环境变量模板（可提交）
├── README.md                # 项目说明、安装与运行指南
├── requirements.txt         # 第三方依赖列表（可用 pip freeze 或手工精简维护）
├── src/                     # 源代码目录（或直接用包名 task_manager/）
│   └── task_manager/
│       ├── __init__.py
│       ├── config.py        # 读取环境变量与集中配置
│       ├── logger.py        # 统一日志初始化
│       ├── models.py        # Pydantic 数据模型
│       ├── exceptions.py    # 自定义异常体系
│       ├── storage.py       # JSON 持久化读写
│       ├── service.py       # 核心业务逻辑
│       └── cli.py           # 命令行交互入口
└── tests/                   # 自动化测试目录（与源码分离！）
    ├── conftest.py          # 公共 pytest fixtures
    ├── test_models.py
    └── test_service.py
```

**分层职责清晰的好处**：
- `cli.py` 只负责“接收用户命令行输入 + 漂亮地展示输出”（这里用 `print()` 给用户看是完全合理的！）。
- `service.py` / `storage.py` 只负责“业务规则 + 读写数据 + 用 `logging` 记日志”，不依赖终端交互，因此**极易编写单元测试**，而且下周可以直接无痛套上 FastAPI 变成 Web API！

---

## 动手练习说明

请查看同目录下的 [.env.example](./.env.example) 并打开 [exercise.py](./exercise.py)，按 `# TODO` 完成：

1. **Part 1：`AppConfig` 与 `load_config()`**：支持从 `.env` 与操作系统环境变量读取 `APP_NAME`、`APP_ENV`、`LOG_LEVEL`、`LOG_FILE`、`DATA_FILE`、`MAX_TASKS`，并对非法数值或日志级别做校验。
2. **Part 2：`setup_logging(config)`**：配置同时输出到控制台和 `RotatingFileHandler` 的日志器，包含统一格式，且多次调用不会导致日志重复输出。
3. **Part 3：`LoggedTaskManager` 改造**：将核心方法中的调试输出规范化为 `DEBUG / INFO / WARNING / ERROR / exception` 日志，并妥善处理超出 `MAX_TASKS` 限制和文件异常。
4. 运行 `python exercise.py`，观察终端彩色/结构化日志输出，并检查生成的日志文件是否真实写入磁盘！

---

## 常见坑与排错指南

1. **坑 1：同一条日志在终端重复打印 2 遍甚至 3 遍**
   - **原因 1**：初始化函数被调用多次，反复 `logger.addHandler(...)`。
   - **原因 2**：子 logger 默认 `propagate = True`，日志传给父级 root logger 后又被 root 的 handler 打了一遍。
   - **解决**：添加 handler 前先判断 `if logger.handlers:`（或先 `clear()`），必要时设置 `logger.propagate = False`。
2. **坑 2：日志文件中文乱码（Windows 尤其高发！）**
   - **原因**：Windows 上 `FileHandler` / `RotatingFileHandler` 默认编码常是 `gbk`/`cp936`。
   - **解决**：创建文件 Handler 时**务必显式传入 `encoding="utf-8"`**。
3. **坑 3：把真实 `.env` 提交到了 GitHub，或者漏掉了 `.env.example`**
   - **后果**：提交 `.env` 会泄露密钥；没有 `.env.example` 则别人克隆你的项目后根本不知道需要配置哪些环境变量。
   - **解决**：`.gitignore` 屏蔽 `.env`，同时加一行 `!.env.example` 放行模板文件。
4. **坑 4：直接 `pip freeze > requirements.txt` 导出了整个大环境里 80 个无关包**
   - **解决**：永远为每个项目创建独立的虚拟环境 `.venv`，只安装项目真正用到的依赖，并定期检查 `requirements.txt` 是否干净。

---

## 自测问答（不看资料能讲出来才算过）

1. 在一个 CLI 工具（如 Task Manager）里，哪些信息应该用 `print()`，哪些信息应该用 `logging`？
2. `DEBUG`、`INFO`、`WARNING`、`ERROR`、`CRITICAL` 五个级别分别适合记录什么内容？如果设置了级别为 `WARNING`，`logger.info()` 会输出吗？
3. 为什么线上文件日志推荐使用 `RotatingFileHandler` 而不是普通的 `FileHandler`？
4. `logger.error("failed")` 和 `logger.exception("failed")` 在 `except` 代码块中有什么关键区别？
5. 为什么配置文件（`.env`）要和源代码分离？`.env` 和 `.env.example` 分别应该怎么被 Git 对待？

---

## 延伸阅读

- Python 官方 Logging 基础教程：https://docs.python.org/3/howto/logging.html
- Python 官方 Logging Handlers 文档：https://docs.python.org/3/library/logging.handlers.html
- `python-dotenv` 官方文档：https://saurabh-kumar.com/python-dotenv/
- The Twelve-Factor App —— 第 III 条：在环境中存储配置：https://12factor.net/zh_cn/config
