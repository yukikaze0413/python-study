"""Day 21（第 4 周）动手练习（1/3）：SQLAlchemy 2.0 数据库引擎、Session 工厂与依赖注入。

学习目标 / 业务背景：
    在真实 FastAPI 后端项目中，数据库基础设施层通常独立维护在 ``database.py`` 中，
    负责统一管理连接池（Engine）、事务会话工厂（sessionmaker）、ORM 声明式基类（Base），
    以及请求级数据库依赖注入函数（``get_db``），确保每次 HTTP 请求独享一个 Session 并在结束后可靠归还连接。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install "sqlalchemy>=2.0" "psycopg[binary]" python-dotenv
    2. 完成本文件、models.py 和 crud.py 后，统一运行 crud.py 进行端到端冒烟验证：
       # 方式 A：使用本地 PostgreSQL
       python week04-sql-postgres-docker/day21-sqlalchemy-orm/crud.py

       # 方式 B：零配置使用内存 SQLite 验证
       $env:DATABASE_URL="sqlite:///:memory:"
       python week04-sql-postgres-docker/day21-sqlalchemy-orm/crud.py

任务清单：
    1. build_engine(url, *, echo=False)：创建带健康探测与 SQLite 线程兼容参数的 SQLAlchemy Engine。
    2. 初始化模块级全局 ``engine`` 与 ``SessionLocal``。
    3. get_db()：实现标准 ``try / yield / finally`` 生成器，供 FastAPI ``Depends(get_db)`` 调用。

核心工具与函数参数速查（API Reference）：
    1. sqlalchemy.create_engine(
           url: str | URL,
           *,
           echo: bool = False,
           pool_pre_ping: bool = False,
           pool_size: int = 5,
           max_overflow: int = 10,
           connect_args: dict[str, Any] | None = None,
       ) -> Engine
       - 参数：
         * url (str)：数据库连接串，如 ``"postgresql+psycopg://user:pass@localhost:5432/tasks_db"``
           或 ``"sqlite:///./day21_dev.db"`` / ``"sqlite:///:memory:"``。
         * echo (bool)：默认 False；设为 True 时将生成的每条 SQL 及绑定参数输出到控制台，学习调试极有用。
         * pool_pre_ping (bool)：默认 False；生产强烈建议设为 True，每次从连接池取出连接前先发轻量探活，
           防止数据库重启或空闲超时导致的 ``OperationalError: server closed the connection unexpectedly``。
         * connect_args (dict | None)：透传给底层 DBAPI 驱动的额外参数。
           - SQLite 专用坑点：SQLite 默认禁止跨线程复用连接，FastAPI 同步路由在线程池中执行，
             必须传 ``connect_args={"check_same_thread": False}``；
           - PostgreSQL 切勿传 ``check_same_thread``，否则 psycopg 会报 ``TypeError``！
       - 返回值：``sqlalchemy.Engine`` 实例（内部持有连接池，进程级单例复用，不要每请求新建！）。
       - 常见异常：``sqlalchemy.exc.ArgumentError``（URL 格式错误）、``ModuleNotFoundError``（缺少 psycopg 驱动）。

    2. sqlalchemy.orm.DeclarativeBase
       - 作用：SQLAlchemy 2.0 声明式 ORM 基类；所有模型继承 ``class Base(DeclarativeBase): pass`` 后，
         会自动注册到 ``Base.metadata``，供 ``Base.metadata.create_all(bind=engine)`` 或 Alembic 使用。

    3. sqlalchemy.orm.sessionmaker(
           bind: Engine | None = None,
           *,
           autoflush: bool = True,
           autocommit: bool = False,
           expire_on_commit: bool = True,
       ) -> sessionmaker[Session]
       - 参数：
         * bind (Engine)：绑定的引擎实例。
         * autoflush (bool)：设为 False 可避免查询前意外触发未准备好的 flush，使事务提交时机更可控。
         * autocommit (bool)：SQLAlchemy 2.0 必须为 False（显式 ``db.commit()`` / ``db.rollback()``）。
         * expire_on_commit (bool)：默认 True，提交后对象属性标记过期，再次访问需查库；常见于返回 DTO 后关闭 Session。
       - 返回值：可调用的会话工厂；调用 ``SessionLocal()`` 返回一个新的 ``Session`` 实例。

    4. Session.close() -> None 与 Generator[Session, None, None]
       - FastAPI 依赖注入协议：``def get_db() -> Generator[Session, None, None]:`` 在 ``yield db`` 之前创建会话，
         路由函数执行完毕（哪怕中途抛出 HTTPException 或未捕获异常）后，FastAPI 保证执行 ``finally: db.close()``
         将连接安全归还连接池，杜绝连接泄漏！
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
#   $env:DATABASE_URL="sqlite:///./day21_dev.db"
DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://postgres:postgres@localhost:5432/tasks_db",
)


class Base(DeclarativeBase):
    """所有 SQLAlchemy ORM 模型类的声明式基类。"""


def build_engine(url: str = DATABASE_URL, *, echo: bool = False) -> Engine:
    """根据连接字符串创建并返回配置完整的 SQLAlchemy Engine。

    Args:
        url (str): 数据库连接 URL，默认读取模块级 ``DATABASE_URL``
            （例如 ``"postgresql+psycopg://postgres:postgres@localhost:5432/tasks_db"``
            或 ``"sqlite:///:memory:"``）。
        echo (bool): 仅关键字参数，是否在控制台打印 SQLAlchemy 生成的 SQL 语句，默认 ``False``。

    Returns:
        Engine: 配置好连接健康检查与驱动参数的 SQLAlchemy ``Engine`` 实例。

    Raises:
        sqlalchemy.exc.ArgumentError: 当 ``url`` 格式不合法时抛出。
        ModuleNotFoundError: 当 URL 指定的数据库驱动（如 ``psycopg``）未安装时抛出。

    实现步骤与边界条件：
        1. 判断 ``url.startswith("sqlite")``：
           - 若为 True，构造 ``connect_args = {"check_same_thread": False}``；
           - 否则构造 ``connect_args = {}``（切忌把 SQLite 参数传给 PostgreSQL！）。
        2. 调用 ``create_engine(url, echo=echo, pool_pre_ping=True, connect_args=connect_args)`` 并返回。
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
    """FastAPI 数据库会话依赖生成器（配合 ``Depends(get_db)`` 使用）。

    Args:
        无。

    Yields:
        Session: 供单个请求使用的独立 SQLAlchemy ``Session`` 对象。

    Raises:
        RuntimeError: 当全局 ``SessionLocal`` 尚未初始化（仍为 ``None``）时抛出。

    实现步骤与边界条件：
        1. 保留开头的 ``if SessionLocal is None`` 防御校验。
        2. 创建会话 ``db = SessionLocal()``。
        3. 使用 ``try: yield db`` 将会话交给调用方，在 ``finally: db.close()`` 中确保无论业务代码
           正常返回还是抛出异常，数据库连接都会立即归还连接池而不发生泄漏。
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
