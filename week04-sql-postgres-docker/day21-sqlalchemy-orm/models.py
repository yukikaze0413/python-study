"""Day 21（第 4 周）动手练习（2/3）：使用 SQLAlchemy 2.0 定义 Task ORM 模型。

学习目标 / 业务背景：
    SQLAlchemy 2.0 引入了强类型声明风格 ``Mapped[T]`` + ``mapped_column(...)``，
    将 Python 类型注解与数据库表结构定义合二为一：既能获得 IDE 自动补全与 mypy/pyright 静态类型检查，
    又能直接在模型层声明数据库 CHECK 约束与服务端默认时间戳。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install "sqlalchemy>=2.0" "psycopg[binary]" python-dotenv
    2. 本文件定义 ORM 模型并被 ``crud.py`` 导入；完成 database.py、models.py 和 crud.py 后运行：
       python week04-sql-postgres-docker/day21-sqlalchemy-orm/crud.py

任务清单：
    1. 在 ``Task`` 类中配置 ``__table_args__``，添加 ``status`` 与 ``priority`` 的 ``CheckConstraint``。
    2. 使用 ``Mapped[...]`` 与 ``mapped_column(...)`` 补全 ``title``、``description``、``status``、
       ``priority``、``created_at``、``updated_at`` 共 6 个字段（``id`` 已作为示例给出）。

核心工具与函数参数速查（API Reference）：
    1. sqlalchemy.orm.Mapped[T]
       - 作用：声明 ORM 属性的 Python 类型，并自动推导列的 ``nullable`` 默认值：
         * ``Mapped[str]``        -> 默认 ``nullable=False``（非空列）
         * ``Mapped[str | None]`` -> 默认 ``nullable=True``（允许 NULL）
         * ``Mapped[datetime]``   -> 对应 ``DateTime`` 列

    2. sqlalchemy.orm.mapped_column(
           *args: TypeEngine | ForeignKey | ...,
           primary_key: bool = False,
           autoincrement: bool | Literal["auto"] = "auto",
           nullable: bool | None = None,
           default: Any = None,
           server_default: str | ClauseElement | None = None,
           onupdate: Any = None,
           unique: bool | None = None,
           index: bool | None = None,
       ) -> MappedColumn
       - 关键参数区别（高频面试/实战考点）：
         * ``default="todo"``：Python 侧默认值，仅当通过 SQLAlchemy ORM 插入且未传该字段时生效。
         * ``server_default=func.now()``：数据库 DDL 侧默认值（生成 ``DEFAULT now()``），
           即便有人用 psql 原生 SQL 插入也能自动填充！注意 ``server_default`` 的时间戳必须用 ``db.refresh(obj)`` 回读。
         * ``onupdate=func.now()``：每次 ORM 执行 UPDATE 时自动更新该列为当前时间。

    3. 常用列数据类型（sqlalchemy）：
       - ``Integer``                  ：整数类型（PostgreSQL INTEGER）
       - ``String(length=200)``       ：定长上限字符串（VARCHAR(200)）
       - ``Text``                     ：长文本（TEXT），不限长度
       - ``DateTime(timezone=True)``  ：带时区时间戳（PostgreSQL TIMESTAMPTZ，SQLite 兼容存储）

    4. sqlalchemy.CheckConstraint(sqltext: str, name: str | None = None)
       - 参数：sqltext 为合法 SQL 布尔条件表达式（如 ``"priority BETWEEN 1 AND 3"``）；
         name 为显式约束名（如 ``"ck_tasks_priority"``），方便报错排障与 Alembic 迁移。
       - 语法坑点：在 ``__table_args__`` 元组中，若只有 1 个约束，末尾必须加逗号 ``(CheckConstraint(...),)``！

    5. sqlalchemy.func.now()
       - 作用：SQL 表达式生成器，编译为对应方言的当前时间函数（PostgreSQL 的 ``now()`` / SQLite 的 ``CURRENT_TIMESTAMP``）。

    6. getattr(object, name: str, default: Any = ...) -> Any
       - 作用：安全读取对象属性，在 ``__repr__`` 中用于兼容字段尚未定义或未赋值的状态。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

# 防止未完成 TODO 前静态检查报 unused import；完成后请移除未使用的导入
_ = (datetime, CheckConstraint, DateTime, Integer, String, Text, func, Mapped, mapped_column)


class Task(Base):
    """任务表（``tasks``）的 SQLAlchemy 2.0 ORM 模型。

    字段规格清单（请全部使用 ``Mapped[...]`` 与 ``mapped_column(...)`` 定义）：
        - ``id`` (int): 主键自增整数，``Integer, primary_key=True, autoincrement=True``（已提供）。
        - ``title`` (str): 任务标题，``String(200), nullable=False``。
        - ``description`` (str | None): 任务详细描述，``Text, nullable=True, default=None``。
        - ``status`` (str): 任务状态，``String(20), nullable=False, default="todo"``；
          配合 ``CheckConstraint`` 限制只能取 ``'todo'`` / ``'in_progress'`` / ``'done'``。
        - ``priority`` (int): 优先级，``Integer, nullable=False, default=2``；
          配合 ``CheckConstraint`` 限制取值在 ``1`` 到 ``3`` 之间。
        - ``created_at`` (datetime): 创建时间，``DateTime(timezone=True), nullable=False, server_default=func.now()``。
        - ``updated_at`` (datetime): 更新时间，``DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()``。

    边界与注意事项：
        - ``crud.py`` 的冒烟测试会调用 ``Task(title=..., description=..., status=..., priority=...)``，
          因此 ``status`` 与 ``priority`` 必须有默认值（或通过调用参数传入），``description`` 必须允许 ``None``。
        - ``created_at`` / ``updated_at`` 必须配置 ``server_default=func.now()``，否则插入时不传时间会违反 ``NOT NULL``。
    """

    __tablename__ = "tasks"

    # TODO: 取消下方 __table_args__ 注释并补全约束（可选但强烈推荐）
    # __table_args__ = (
    #     CheckConstraint("status IN ('todo', 'in_progress', 'done')", name="ck_tasks_status"),
    #     CheckConstraint("priority BETWEEN 1 AND 3", name="ck_tasks_priority"),
    # )

    # TODO: 按上方 docstring 要求，使用 Mapped[...] 与 mapped_column(...) 定义所有字段
    # 示例：
    #   id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    #   title: Mapped[str] = mapped_column(String(200), nullable=False)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    def __repr__(self) -> str:
        """方便在调试日志与终端打印对象状态。"""
        title = getattr(self, "title", "<unset>")
        status = getattr(self, "status", "<unset>")
        priority = getattr(self, "priority", "<unset>")
        return f"Task(id={self.id!r}, title={title!r}, status={status!r}, priority={priority!r})"
