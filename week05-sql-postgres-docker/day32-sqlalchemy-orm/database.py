"""Day 32 练习（1/3）：SQLAlchemy 2.0 数据库引擎、Session 工厂与依赖注入。

请按 TODO 提示补全本文件，随后继续完成 models.py 和 crud.py。
"""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# 可选：自动加载 .env 文件中的 DATABASE_URL
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


# 默认连接本机 PostgreSQL；如果你暂时想用 SQLite 快速调试，可设置环境变量：
#   $env:DATABASE_URL="sqlite:///./day32_dev.db"
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/tasks_db",
)


class Base(DeclarativeBase):
    """所有 SQLAlchemy ORM 模型类的声明式基类。"""


def build_engine(url: str = DATABASE_URL, *, echo: bool = False) -> Engine:
    """根据连接字符串创建 SQLAlchemy Engine。

    Args:
        url: 数据库连接 URL（例如 postgresql+psycopg://... 或 sqlite:///...）。
        echo: 是否在控制台打印生成的 SQL 语句，学习调试阶段可设为 True。

    Returns:
        配置好的 SQLAlchemy Engine 实例。
    """
    # TODO: 使用 create_engine(url, ...) 创建并返回 Engine：
    #   1. 开启 pool_pre_ping=True（自动检测失效连接）
    #   2. 传入 echo=echo
    #   3. 提示：如果是 sqlite 连接（url.startswith("sqlite")），
    #      FastAPI 多线程下通常需要 connect_args={"check_same_thread": False}
    _ = (url, echo, create_engine)
    raise NotImplementedError("请完成 build_engine() 中的 TODO")


# TODO: 完成 build_engine 后，取消下方注释或按需初始化全局 engine 与 SessionLocal
# 提示：
#   engine = build_engine(DATABASE_URL, echo=True)
#   SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
engine: Engine | None = None
SessionLocal: sessionmaker[Session] | None = None


def get_db() -> Generator[Session, None, None]:
    """FastAPI 数据库会话依赖（配合 Depends(get_db) 使用）。

    每个请求独立创建一个 Session，请求结束（无论成功或异常）后必须关闭释放连接。
    """
    if SessionLocal is None:
        raise RuntimeError("请先在 database.py 中初始化 engine 和 SessionLocal")

    # TODO: 实现标准 try / yield / finally 模式：
    #   db = SessionLocal()
    #   try:
    #       yield db
    #   finally:
    #       db.close()
    raise NotImplementedError("请完成 get_db() 中的 TODO")
