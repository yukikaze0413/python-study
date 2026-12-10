"""Day 12（第 2 周）动手练习：logging 日志系统与环境变量配置管理。

学习目标 / 业务背景：
    生产级 Python 后端与 AI Agent 服务不能靠 `print()` 排错，也不能把配置/密钥硬编码进源码。
    本练习带你掌握两大工程基石：
    1. 12-Factor 配置管理：通过 `.env` 文件与系统环境变量构造不可变、强校验的 `AppConfig`；
    2. 规范化 `logging` 体系：区分 `DEBUG/INFO/WARNING/ERROR`，避免 Handler 重复挂载与日志冒泡，
       同时输出到终端与自动轮转的 UTF-8 日志文件，并在异常场景保留完整堆栈。

前置依赖与运行方式（Windows PowerShell，在 day12-venv-modules-logging 目录执行）：
    1. 安装依赖（可选但推荐，用于加载 `.env` 文件）：
       pip install python-dotenv
    2. 运行自测脚本：
       python logging_config_exercise.py

任务清单：
    1. 实现 `load_config(env_file)`：加载 `.env` 与环境变量并做类型转换和合法性校验。
    2. 实现 `setup_logging(config, logger_name)`：幂等初始化应用专属 Logger（控制台 + 滚动文件双 Handler）。
    3. 实现 `LoggedTaskManager.add_task()`：使用规范级别与 `%s` 占位符记录业务日志。
    4. 实现 `LoggedTaskManager.export_summary()`：写文件并在 `OSError` 时用 `logger.exception()` 记录堆栈后重新抛出。

核心工具与函数参数速查（API Reference）：
    1. @dataclasses.dataclass(frozen: bool = False, ...)
       - 参数：`frozen=True` 使生成的实例不可变，尝试修改属性会抛出 `FrozenInstanceError`（`AttributeError` 子类）。
       - 用途：保护全局配置 `AppConfig` 在运行期不被业务代码意外篡改。

    2. dotenv.load_dotenv(dotenv_path=None, override: bool = False, encoding: str = 'utf-8') -> bool
       - 参数：
         - `dotenv_path`：`.env` 文件路径（`Path | str | None`），为 `None` 时自动向上查找 `.env`；
         - `override=False`（关键！）：不覆盖进程中已存在的系统环境变量（保证“环境变量优先级 > .env 文件”）。
       - 返回：成功找到并加载文件返回 `True`，否则返回 `False`。

    3. os.getenv(key: str, default: str | None = None) -> str | None
       - 参数：`key` 为环境变量名；`default` 为缺失时的默认返回值。
       - 返回：环境变量的字符串值或 `default`。
       - 注意：环境变量永远是字符串，数值项（如 `MAX_TASKS`）需手动 `int(...)` 转换并捕获 `ValueError`。

    4. pathlib.Path 常用方法
       - `Path(path_str)`：构造跨平台路径对象；
       - `Path.exists() -> bool`：判断路径是否存在；
       - `Path.parent: Path`：获取父目录路径对象；
       - `Path.mkdir(parents: bool = False, exist_ok: bool = False) -> None`：`parents=True` 递归建父目录，`exist_ok=True` 已存在不报错；
       - `Path.write_text(data: str, encoding: str | None = None) -> int`：以 UTF-8 覆盖写入文本；
       - `Path.read_text(encoding: str | None = None) -> str`：以 UTF-8 读取全部文本。

    5. logging.getLogger(name: str | None = None) -> logging.Logger
       - 参数：`name` 为日志器名称（同名全局单例；`None` 返回 root logger）。
       - 关键属性与方法：
         - `logger.setLevel(level: int | str)`：设置日志阈值（可直接传 `"DEBUG"` 或 `getattr(logging, "DEBUG")`）；
         - `logger.propagate: bool`：设为 `False` 可阻止日志向父/root logger 冒泡，防止重复打印；
         - `logger.handlers: list[logging.Handler]`：当前挂载的处理器列表；
         - `logger.addHandler(hdlr)` / `logger.removeHandler(hdlr)`：增删处理器（移除前应先 `hdlr.close()` 释放 Windows 文件锁！）。

    6. logging.Formatter(fmt: str | None = None, datefmt: str | None = None, style: str = '%')
       - 参数：`fmt` 为日志模板（如 `"%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s | %(message)s"`）；
         `datefmt` 为时间格式（如 `"%Y-%m-%d %H:%M:%S"`）。
       - 用法：通过 `handler.setFormatter(formatter)` 绑定到每个 Handler。

    7. logging.StreamHandler(stream=None)
       - 参数：`stream` 默认为 `sys.stderr`（输出到控制台终端）。
       - 返回：控制台日志处理器实例。

    8. logging.handlers.RotatingFileHandler(filename, mode='a', maxBytes=0, backupCount=0, encoding=None, delay=False)
       - 参数：
         - `filename`：日志文件路径（创建前其父目录必须已存在，否则抛 `FileNotFoundError`）；
         - `maxBytes`：单个日志文件最大字节数（例如 `1_024 * 1_024` 即 1MB），超过后自动滚动切分；
         - `backupCount`：保留的历史备份文件数（例如 `3` 会保留 `.log.1` ~ `.log.3`）；
         - `encoding="utf-8"`：Windows 下必须显式指定，防止中文乱码。

    9. Logger 日志记录方法：debug / info / warning / error / exception
       - 签名：`logger.info(msg: str, *args, exc_info: bool = False)`
       - 参数：`msg` 使用 `%s`/`%d` 延迟格式化占位符（不要用 f-string！因为低级别日志被过滤时可跳过字符串拼接开销）。
       - `logger.exception(msg, *args)`：等价于 `logger.error(msg, *args, exc_info=True)`，只能在 `except` 块内调用，会自动附加完整 Traceback 堆栈。
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
except ImportError:  # 允许未安装 python-dotenv 时也能先运行基础环境变量部分
    load_dotenv = None

VALID_LOG_LEVELS: set[str] = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}


# =============================================================================
# Part 1：集中式环境变量配置
# =============================================================================


@dataclass(frozen=True)
class AppConfig:
    """应用运行配置（不可变数据类）。"""

    app_name: str
    app_env: str
    log_level: str
    log_file: Path
    data_file: Path
    max_tasks: int


def load_config(env_file: Optional[Path] = None) -> AppConfig:
    """加载 `.env` 文件（若存在）与系统环境变量，构造并校验 `AppConfig`。

    Args:
        env_file (Optional[Path], optional): 指定的 `.env` 文件路径。
            若不为 `None` 且文件存在，则从中加载未设置的环境变量；否则尝试默认路径加载。

    Returns:
        AppConfig: 经过类型转换与合法性校验的不可变应用配置对象。

    Raises:
        ValueError: 当 `LOG_LEVEL` 不在 `VALID_LOG_LEVELS` 中，或 `MAX_TASKS` 无法转为整数 / 小于 1 时抛出。

    环境变量名与默认值要求：
        - `APP_NAME`: 默认 `"TaskManager"`
        - `APP_ENV`: 默认 `"development"`
        - `LOG_LEVEL`: 默认 `"INFO"`（转大写并校验必须在 `VALID_LOG_LEVELS` 中）
        - `LOG_FILE`: 默认 `"logs/task_manager.log"`（转为 `Path`）
        - `DATA_FILE`: 默认 `"data/tasks.json"`（转为 `Path`）
        - `MAX_TASKS`: 默认 `"100"`（转为 `int` 且必须 `>= 1`）

    实现步骤与边界条件：
        1. 如果 `load_dotenv is not None`：
           - 当 `env_file is not None and env_file.exists()` 时调用 `load_dotenv(dotenv_path=env_file, override=False)`；
           - 否则调用 `load_dotenv(override=False)`。
           注意 `override=False` 确保系统已有环境变量优先于 `.env` 文件。
        2. 用 `os.getenv(...)` 读取各配置，对 `LOG_LEVEL` 做 `.strip().upper()` 后校验合法性。
        3. 用 `int(raw_max_tasks)` 转换最大任务数，若格式非法或 `< 1` 则抛出 `ValueError`。
        4. 返回 `AppConfig(...)` 实例。
    """
    if load_dotenv is not None:
        if env_file is not None and Path(env_file).exists():
            load_dotenv(dotenv_path=env_file, override=False)
        else:
            load_dotenv(override=False)

    app_name = os.getenv("APP_NAME", "TaskManager")
    app_env = os.getenv("APP_ENV", "development")

    log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    if log_level not in VALID_LOG_LEVELS:
        raise ValueError(
            f"无效的 LOG_LEVEL: {log_level!r}，必须是 {sorted(VALID_LOG_LEVELS)} 之一"
        )

    log_file = Path(os.getenv("LOG_FILE", "logs/task_manager.log"))
    data_file = Path(os.getenv("DATA_FILE", "data/tasks.json"))

    raw_max_tasks = os.getenv("MAX_TASKS", "100")
    try:
        max_tasks = int(raw_max_tasks)
    except ValueError as exc:
        raise ValueError(f"无效的 MAX_TASKS: {raw_max_tasks!r}，必须为整数") from exc

    if max_tasks < 1:
        raise ValueError(f"MAX_TASKS 必须大于等于 1，当前值为 {max_tasks}")

    return AppConfig(
        app_name=app_name,
        app_env=app_env,
        log_level=log_level,
        log_file=log_file,
        data_file=data_file,
        max_tasks=max_tasks,
    )


# =============================================================================
# Part 2：统一日志系统初始化
# =============================================================================


def setup_logging(config: AppConfig, logger_name: str = "task_manager") -> logging.Logger:
    """根据 `AppConfig` 初始化并返回应用专属 `Logger`。

    Args:
        config (AppConfig): 应用配置对象，提供 `log_level` 与 `log_file`。
        logger_name (str, optional): Logger 名称，默认 `"task_manager"`。

    Returns:
        logging.Logger: 已挂载控制台与滚动文件两个 Handler 且关闭冒泡的 Logger 实例。

    Raises:
        OSError: 当日志目录无创建权限或日志文件无法打开时可能抛出。

    实现步骤与边界条件：
        1. 通过 `logging.getLogger(logger_name)` 获取 Logger，调用 `logger.setLevel(config.log_level)`。
        2. 设置 `logger.propagate = False`，避免日志冒泡到 root logger 产生重复输出。
        3. 幂等处理：遍历 `list(logger.handlers)`，逐个调用 `handler.close()` 并 `logger.removeHandler(handler)`，
           确保多次调用 `setup_logging()` 不会叠加重复 Handler，也避免 Windows 文件句柄泄漏。
        4. 构造统一格式 `logging.Formatter`：
           - `fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s | %(message)s"`
           - `datefmt="%Y-%m-%d %H:%M:%S"`
        5. 确保父目录存在：`config.log_file.parent.mkdir(parents=True, exist_ok=True)`。
        6. 创建并配置两个 Handler 后添加到 `logger`：
           - `logging.StreamHandler()`（输出到终端）
           - `RotatingFileHandler(config.log_file, maxBytes=1_024 * 1_024, backupCount=3, encoding="utf-8")`
           两个 Handler 均需绑定上述 `formatter` 并设置日志级别。
        7. 返回配置完成的 `logger`。
    """
    logger = logging.getLogger(logger_name)
    logger.setLevel(config.log_level)
    logger.propagate = False

    for handler in list(logger.handlers):
        handler.close()
        logger.removeHandler(handler)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    config.log_file.parent.mkdir(parents=True, exist_ok=True)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(config.log_level)
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        config.log_file,
        maxBytes=1_024 * 1_024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(config.log_level)
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


# =============================================================================
# Part 3：将 print 调试改造成规范 logging
# =============================================================================


class LoggedTaskManager:
    """演示如何在业务类中正确使用不同级别的日志。"""

    def __init__(self, config: AppConfig, logger: logging.Logger) -> None:
        self.config = config
        self.logger = logger
        self._tasks: list[dict[str, str]] = []
        self.logger.debug(
            "初始化 LoggedTaskManager: env=%s max_tasks=%d",
            config.app_env,
            config.max_tasks,
        )

    def add_task(self, title: str, priority: str = "medium") -> dict[str, str]:
        """添加任务并记录规范级别的日志。

        Args:
            title (str): 任务标题，去除首尾空白后不能为空。
            priority (str, optional): 任务优先级字符串，默认 `"medium"`。

        Returns:
            dict[str, str]: 新创建的任务字典 `{"title": cleaned_title, "priority": priority}`。

        Raises:
            ValueError: 当 `title.strip()` 为空时抛出 `"任务标题不能为空"`。
            RuntimeError: 当 `len(self._tasks) >= self.config.max_tasks` 时抛出 `"已达到最大任务数量上限"`。

        实现步骤与边界条件：
            1. 清洗标题 `cleaned_title = title.strip()`；若为空，先调用 `self.logger.warning(...)` 再 `raise ValueError("任务标题不能为空")`。
            2. 若 `len(self._tasks) >= self.config.max_tasks`，先调用 `self.logger.warning(...)` 再 `raise RuntimeError("已达到最大任务数量上限")`。
            3. 组装任务字典并追加到 `self._tasks`。
            4. 调用 `self.logger.info("添加任务成功: title=%s priority=%s", cleaned_title, priority)`（使用 `%s` 延迟格式化，不用 f-string）。
            5. 返回新建任务字典。
        """
        cleaned_title = title.strip()
        if not cleaned_title:
            self.logger.warning("添加任务失败: 标题为空 (raw_title=%r)", title)
            raise ValueError("任务标题不能为空")

        if len(self._tasks) >= self.config.max_tasks:
            self.logger.warning(
                "添加任务失败: 已达到最大任务数量上限 (current=%d max_tasks=%d)",
                len(self._tasks),
                self.config.max_tasks,
            )
            raise RuntimeError("已达到最大任务数量上限")

        task = {"title": cleaned_title, "priority": priority}
        self._tasks.append(task)
        self.logger.info("添加任务成功: title=%s priority=%s", cleaned_title, priority)
        return task

    def export_summary(self, output_path: Path) -> None:
        """导出任务摘要文本到指定路径；发生 OSError 时记录完整异常堆栈并重新抛出。

        Args:
            output_path (Path): 摘要文本输出路径（`pathlib.Path` 对象）。

        Returns:
            None

        Raises:
            OSError: 当路径不可写、父目录不存在或文件 I/O 失败时，在记录 `logger.exception` 后原样向上抛出。

        实现步骤与边界条件：
            1. 构造摘要文本，内容需包含 `self.config.app_name` 与当前任务总数 `len(self._tasks)`。
            2. 在 `try` 块中调用 `output_path.write_text(summary, encoding="utf-8")`。
            3. 写入成功后使用 `self.logger.info("导出摘要成功: path=%s count=%d", output_path, len(self._tasks))`。
            4. 在 `except OSError:` 块中先调用 `self.logger.exception("导出摘要失败: path=%s", output_path)`，再使用裸 `raise` 重新抛出原异常。
        """
        lines = [
            f"应用名称: {self.config.app_name}",
            f"运行环境: {self.config.app_env}",
            f"任务总数: {len(self._tasks)}",
        ]
        for idx, task in enumerate(self._tasks, start=1):
            lines.append(f"{idx}. [{task['priority']}] {task['title']}")
        summary = "\n".join(lines) + "\n"

        try:
            output_path.write_text(summary, encoding="utf-8")
        except OSError:
            self.logger.exception("导出摘要失败: path=%s", output_path)
            raise

        self.logger.info("导出摘要成功: path=%s count=%d", output_path, len(self._tasks))


# =============================================================================
# 自测入口：完成 TODO 后运行 `python logging_config_exercise.py` 验证
# =============================================================================


def _run_self_checks() -> None:
    print("开始运行 Day 12 日志与配置自测...")
    base_dir = Path(__file__).resolve().parent
    test_log_file = base_dir / "_tmp_test_logs" / "day12.log"

    # 通过临时环境变量覆盖配置，避免污染系统环境
    original_env = {
        k: os.environ.get(k)
        for k in ("APP_NAME", "LOG_LEVEL", "LOG_FILE", "MAX_TASKS")
    }
    try:
        os.environ["APP_NAME"] = "TaskManagerDemo"
        os.environ["LOG_LEVEL"] = "DEBUG"
        os.environ["LOG_FILE"] = str(test_log_file)
        os.environ["MAX_TASKS"] = "2"

        cfg = load_config(env_file=base_dir / ".env.example")
        assert cfg.app_name == "TaskManagerDemo"
        assert cfg.log_level == "DEBUG"
        assert cfg.max_tasks == 2

        # 连续调用两次 setup_logging，验证不会重复叠加 Handler
        logger = setup_logging(cfg, logger_name="day12_test")
        logger = setup_logging(cfg, logger_name="day12_test")
        assert len(logger.handlers) == 2, f"预期 2 个 handler，实际有 {len(logger.handlers)} 个"

        manager = LoggedTaskManager(cfg, logger)
        t1 = manager.add_task("配置 logging", priority="high")
        t2 = manager.add_task("整理项目目录", priority="medium")
        assert t1["title"] == "配置 logging" and t2["priority"] == "medium"

        # 验证空标题触发 ValueError
        try:
            manager.add_task("   ")
        except ValueError:
            pass
        else:
            raise AssertionError("空标题应抛出 ValueError")

        # 验证超过 MAX_TASKS 上限触发 RuntimeError
        try:
            manager.add_task("第 3 条任务应超限")
        except RuntimeError:
            pass
        else:
            raise AssertionError("超过 max_tasks 应抛出 RuntimeError")

        # 验证导出摘要成功
        summary_file = base_dir / "_tmp_test_logs" / "summary.txt"
        manager.export_summary(summary_file)
        assert summary_file.exists()

        # 验证日志文件已真实生成且包含日志内容
        for h in logger.handlers:
            h.flush()
        log_content = test_log_file.read_text(encoding="utf-8")
        assert "配置 logging" in log_content
        assert "WARNING" in log_content

        # 清理 handler 句柄以便后续可自由删除临时日志目录
        for h in list(logger.handlers):
            h.close()
            logger.removeHandler(h)

        print("\n恭喜！Day 12 日志与配置全部自测项通过！你可以打开以下文件查看真实日志输出：")
        print(f"  {test_log_file}")
    finally:
        for key, value in original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


if __name__ == "__main__":
    _run_self_checks()
