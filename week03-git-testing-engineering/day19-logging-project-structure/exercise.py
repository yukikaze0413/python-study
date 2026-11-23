"""Day 19 动手练习：logging 日志系统与环境变量配置管理。

运行方式：
    pip install python-dotenv
    python exercise.py

练习目标：
1. 实现从环境变量与 .env 文件加载强类型配置 `AppConfig`。
2. 实现可复用、防重复输出的 `setup_logging()`，同时支持控制台与滚动文件输出。
3. 在 `LoggedTaskManager` 中用规范的 logging 级别记录业务事件与异常堆栈。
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
    """加载 .env 文件（若存在）与系统环境变量，构造并校验 AppConfig。

    环境变量名与默认值要求：
    - APP_NAME: 默认 "TaskManager"
    - APP_ENV: 默认 "development"
    - LOG_LEVEL: 默认 "INFO"（转大写并校验必须在 VALID_LOG_LEVELS 中，否则 raise ValueError）
    - LOG_FILE: 默认 "logs/task_manager.log"（转为 Path）
    - DATA_FILE: 默认 "data/tasks.json"（转为 Path）
    - MAX_TASKS: 默认 "100"（转为 int 且必须 >= 1，否则 raise ValueError）

    # TODO: 实现配置读取与校验逻辑。
    # 提示：
    # 1. 如果 load_dotenv is not None：
    #    当 env_file 不为 None 且存在时调用 load_dotenv(dotenv_path=env_file, override=False)
    #    否则调用 load_dotenv(override=False)
    # 2. 使用 os.getenv(...) 读取各配置项并做类型转换和合法性检查。
    """
    raise NotImplementedError("请完成 load_config")


# =============================================================================
# Part 2：统一日志系统初始化
# =============================================================================


def setup_logging(config: AppConfig, logger_name: str = "task_manager") -> logging.Logger:
    """根据 AppConfig 初始化并返回应用专属 Logger。

    要求：
    1. 获取名称为 logger_name 的 Logger，按 config.log_level 设置日志级别。
    2. 设置 `logger.propagate = False`，避免日志冒泡到 root logger 产生重复输出。
    3. 幂等处理：如果该 logger 已经挂载过 handlers，先关闭并清空旧 handlers（或避免重复挂载），
       确保多次调用 `setup_logging()` 不会导致同一条日志被重复打印。
    4. 使用统一格式：
       fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(funcName)s | %(message)s"
       datefmt="%Y-%m-%d %H:%M:%S"
    5. 同时挂载两个 Handler：
       - `logging.StreamHandler()`（输出到终端）
       - `RotatingFileHandler(config.log_file, maxBytes=1_024 * 1_024, backupCount=3, encoding="utf-8")`
         注意：创建文件 Handler 前务必确保 `config.log_file.parent.mkdir(parents=True, exist_ok=True)`！

    # TODO: 实现 setup_logging 并返回配置好的 logger。
    """
    raise NotImplementedError("请完成 setup_logging")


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
        """添加任务并记录规范日志。

        要求：
        - 如果 title 去除空白后为空：记录 `WARNING` 日志并抛出 `ValueError("任务标题不能为空")`。
        - 如果当前任务数已达到 `self.config.max_tasks`：记录 `WARNING` 日志并抛出 `RuntimeError("已达到最大任务数量上限")`。
        - 正常添加成功后：记录 `INFO` 日志（包含任务标题和优先级，使用占位符 `%s`，不要用 f-string）。
        - 返回新创建的任务字典 `{"title": cleaned_title, "priority": priority}`。

        # TODO: 实现 add_task 逻辑与日志记录。
        """
        raise NotImplementedError("请完成 LoggedTaskManager.add_task")

    def export_summary(self, output_path: Path) -> None:
        """导出任务摘要文本到指定路径；发生 OSError 时使用 logger.exception 记录堆栈并重新抛出。

        # TODO:
        # 1. 尝试写入文本（包含 self.config.app_name 与任务总数）到 output_path
        # 2. 成功后记录 INFO 日志
        # 3. 捕获 OSError：调用 self.logger.exception(...) 后 `raise` 向上传播
        """
        raise NotImplementedError("请完成 LoggedTaskManager.export_summary")


# =============================================================================
# 自测入口：完成 TODO 后运行 `python exercise.py` 验证
# =============================================================================


def _run_self_checks() -> None:
    print("开始运行 Day 19 自测...")
    base_dir = Path(__file__).resolve().parent
    test_log_file = base_dir / "_tmp_test_logs" / "day19.log"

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
        logger = setup_logging(cfg, logger_name="day19_test")
        logger = setup_logging(cfg, logger_name="day19_test")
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

        print("\n恭喜！Day 19 全部自测项通过！你可以打开以下文件查看真实日志输出：")
        print(f"  {test_log_file}")
    finally:
        for key, value in original_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


if __name__ == "__main__":
    _run_self_checks()
