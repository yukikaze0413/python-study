"""Day 32 练习（2/3）：使用 SQLAlchemy 2.0 定义 Task ORM 模型。

目标：
    使用 Mapped[...] 与 mapped_column(...) 定义 Task 模型，映射到数据库 tasks 表。
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

# 防止未完成 TODO 前静态检查报 unused import；完成后请移除未使用的导入
_ = (datetime, CheckConstraint, DateTime, Integer, String, Text, func, Mapped, mapped_column)


class Task(Base):
    """任务表（tasks）的 ORM 模型。

    需要定义的字段：
        - id          : 主键自增整数 (Mapped[int], primary_key=True, autoincrement=True)
        - title       : 任务标题，String(200)，非空
        - description : 任务描述，Text，可空 (Mapped[str | None])
        - status      : 任务状态，String(20)，非空，默认 "todo"
                        （建议加 CheckConstraint 限制为 'todo' / 'in_progress' / 'done'）
        - priority    : 优先级，Integer，非空，默认 2
                        （建议加 CheckConstraint 限制在 1..3 之间）
        - created_at  : 创建时间，DateTime(timezone=True)，非空，server_default=func.now()
        - updated_at  : 更新时间，DateTime(timezone=True)，非空，
                        server_default=func.now(), onupdate=func.now()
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
