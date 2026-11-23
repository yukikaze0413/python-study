"""Day 33 练习：User–Task 一对多关系、预加载查询与事务 Commit/Rollback 实验。

运行方式：
    # 1) 默认使用内存 SQLite（已自动开启 PRAGMA foreign_keys=ON），零配置即可验证
    python exercise.py

    # 2) 切换到本地 PostgreSQL 验证（注意：会重建 day33_users / day33_tasks 实验表）
    $env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/tasks_db"
    python exercise.py
"""

from __future__ import annotations

import os
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Engine,
    ForeignKey,
    Integer,
    String,
    create_engine,
    event,
    select,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    selectinload,
    sessionmaker,
)

# 占位，避免未完成 TODO 时产生未使用警告；完成 TODO 后可移除
_ = (CheckConstraint, ForeignKey, Integer, String, select, Mapped, mapped_column, relationship, selectinload)


class Base(DeclarativeBase):
    """Day 33 实验专用基类。"""


# ============================================================================
# TODO 1: 定义 User 与 Task 的 1:N 双向关联模型
# ============================================================================
# 注意：为避免与你主项目的 users / tasks 表冲突，这里使用 day33_users / day33_tasks 表名。
#
# User 模型字段要求：
#   - __tablename__ = "day33_users"
#   - id       : 主键自增整数
#   - username : String(50), unique=True, nullable=False, index=True
#   - email    : String(120), unique=True, nullable=False
#   - tasks    : Mapped[list["Task"]] = relationship(
#                    back_populates="owner",
#                    cascade="all, delete-orphan",
#                )
#
# Task 模型字段要求：
#   - __tablename__ = "day33_tasks"
#   - __table_args__ = (
#         CheckConstraint("priority BETWEEN 1 AND 3", name="ck_day33_tasks_priority"),
#     )
#   - id       : 主键自增整数
#   - title    : String(200), nullable=False
#   - status   : String(20), nullable=False, default="todo"
#   - priority : Integer, nullable=False, default=2
#   - user_id  : ForeignKey("day33_users.id", ondelete="CASCADE"), nullable=False, index=True
#   - owner    : Mapped["User"] = relationship(back_populates="tasks")


class User(Base):
    """用户模型（1 的一侧）。"""

    __tablename__ = "day33_users"

    # TODO: 补全 User 字段与 tasks relationship
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)


class Task(Base):
    """任务模型（N 的一侧）。"""

    __tablename__ = "day33_tasks"

    # TODO: 补全 __table_args__、字段、user_id 外键（带 index=True）与 owner relationship
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)


# ============================================================================
# TODO 2: 原子性事务实验 — 同时创建用户和初始任务（遇错必须整体回滚）
# ============================================================================
def create_user_with_tasks(
    db: Session,
    *,
    username: str,
    email: str,
    task_specs: list[dict[str, Any]],
) -> User:
    """在同一个事务中创建用户并批量创建任务；若任何步骤失败，整体回滚。

    Args:
        db: SQLAlchemy Session。
        username: 用户名。
        email: 用户邮箱。
        task_specs: 任务字典列表，每个元素形如 {"title": "...", "priority": 2}。

    Raises:
        ValueError: 若某条任务 title 去掉空格后为空字符串，应主动抛出 ValueError 并回滚。
        sqlalchemy.exc.IntegrityError: 若违反唯一/CHECK 约束（如 priority=99），回滚并重新抛出。

    提示：
        1. 使用 try / except Exception: db.rollback(); raise
        2. 创建 user -> db.add(user) -> db.flush()（拿到 user.id 但尚未 commit！）
        3. 遍历 task_specs，先校验 title 非空，再构造 Task(..., user_id=user.id) 并 db.add()
        4. 全部成功后执行 db.commit() 和 db.refresh(user)，返回 user
    """
    # TODO: 实现原子性创建 + 异常回滚逻辑
    _ = (db, username, email, task_specs)
    raise NotImplementedError("请完成 create_user_with_tasks() 中的 TODO")


# ============================================================================
# TODO 3: 关联预加载查询（避免 N+1 查询）
# ============================================================================
def get_user_with_tasks(db: Session, user_id: int) -> User | None:
    """查询指定用户并预加载其全部任务。

    提示：
        stmt = (
            select(User)
            .options(selectinload(User.tasks))
            .where(User.id == user_id)
        )
        return db.scalars(stmt).first()
    """
    # TODO: 实现预加载查询
    _ = (db, user_id)
    raise NotImplementedError("请完成 get_user_with_tasks() 中的 TODO")


# ============================================================================
# TODO 4: 跨用户转移任务事务实验
# ============================================================================
def transfer_tasks(
    db: Session,
    *,
    from_user_id: int,
    to_user_id: int,
    fail_midway: bool = False,
) -> int:
    """将 from_user 的所有任务转移给 to_user，返回转移的任务数量。

    Args:
        db: SQLAlchemy Session。
        from_user_id: 原负责人 ID。
        to_user_id: 新负责人 ID。
        fail_midway: 实验开关；为 True 时在更新到一半时人为抛出 RuntimeError，
                     用于验证事务回滚后原负责人的任务一条都不会丢失！

    Raises:
        ValueError: 若 from_user 或 to_user 不存在。
        RuntimeError: 当 fail_midway=True 时模拟中途故障。

    提示：
        1. 用 try / except Exception: db.rollback(); raise 包裹
        2. 校验两个用户都存在
        3. 查出 from_user 的全部任务并逐条把 task.user_id 改为 to_user_id
        4. 每次修改后可 db.flush()，若 fail_midway=True 则在修改完第一条后 raise RuntimeError("模拟中途故障")
        5. 全部成功后 db.commit() 并返回转移条数
    """
    # TODO: 实现任务转移与中途故障回滚逻辑
    _ = (db, from_user_id, to_user_id, fail_midway)
    raise NotImplementedError("请完成 transfer_tasks() 中的 TODO")


# ============================================================================
# 基础设施与自测脚本（无需修改）
# ============================================================================
def _create_lab_engine() -> Engine:
    url = os.getenv("DATABASE_URL", "sqlite:///:memory:")
    engine = create_engine(url, echo=False, pool_pre_ping=True)

    # SQLite 默认关闭外键检查，通过连接事件自动开启以对齐 PostgreSQL 行为
    if url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    return engine


def run_lab() -> None:
    """运行完整的 1:N 关联与事务回滚验收测试。"""
    engine = _create_lab_engine()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    with session_factory() as db:
        # 1. 正常创建用户 + 多条任务
        alice = create_user_with_tasks(
            db,
            username="alice",
            email="alice@example.com",
            task_specs=[
                {"title": "设计 User-Task 关系", "priority": 3},
                {"title": "验证事务回滚", "priority": 2},
            ],
        )
        bob = create_user_with_tasks(
            db,
            username="bob",
            email="bob@example.com",
            task_specs=[],
        )

        # 2. 预加载查询验证
        loaded_alice = get_user_with_tasks(db, alice.id)
        assert loaded_alice is not None
        assert len(loaded_alice.tasks) == 2
        print(f"[PASS] 1:N 关联与预加载成功：alice 有 {len(loaded_alice.tasks)} 条任务")

        # 3. 事务回滚实验 A：第二条任务标题为空 -> 整笔事务回滚，charlie 不能残留在库中
        rollback_triggered = False
        try:
            create_user_with_tasks(
                db,
                username="charlie",
                email="charlie@example.com",
                task_specs=[
                    {"title": "正常任务", "priority": 2},
                    {"title": "   ", "priority": 2},  # 非法标题，触发异常
                ],
            )
        except ValueError:
            rollback_triggered = True

        assert rollback_triggered, "非法任务标题应当触发异常并回滚"
        charlie_check = db.scalars(select(User).where(User.username == "charlie")).first()
        assert charlie_check is None, "回滚失败！charlie 不应该残留在数据库中！"
        print("[PASS] 事务回滚实验 A 通过：异常发生后用户和第一条任务均已回滚")

        # 4. 事务回滚实验 B：中途故障转移任务 -> alice 的 2 条任务必须完好无损
        midway_failed = False
        try:
            transfer_tasks(db, from_user_id=alice.id, to_user_id=bob.id, fail_midway=True)
        except RuntimeError:
            midway_failed = True

        assert midway_failed, "fail_midway=True 应当抛出 RuntimeError"
        db.expire_all()
        alice_after_fail = get_user_with_tasks(db, alice.id)
        bob_after_fail = get_user_with_tasks(db, bob.id)
        assert alice_after_fail is not None and len(alice_after_fail.tasks) == 2
        assert bob_after_fail is not None and len(bob_after_fail.tasks) == 0
        print("[PASS] 事务回滚实验 B 通过：中途故障后任务归属完全未变")

        # 5. 正常转移任务：alice -> bob
        moved = transfer_tasks(db, from_user_id=alice.id, to_user_id=bob.id, fail_midway=False)
        assert moved == 2
        db.expire_all()
        bob_after_move = get_user_with_tasks(db, bob.id)
        assert bob_after_move is not None and len(bob_after_move.tasks) == 2
        print(f"[PASS] 正常任务转移通过：bob 现拥有 {len(bob_after_move.tasks)} 条任务")

    print("\n恭喜！Day 33 全部关联关系与事务回滚实验通过！")


if __name__ == "__main__":
    try:
        run_lab()
    except NotImplementedError as exc:
        print(f"[尚未完成] {exc}")
    except Exception as exc:  # noqa: BLE001
        print(f"[实验失败] {type(exc).__name__}: {exc}")
        raise
