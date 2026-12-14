"""Day 22（第 4 周）动手练习：User–Task 一对多关系、预加载查询与事务 Commit/Rollback 实验。

学习目标 / 业务背景：
    真实业务数据往往存在多表关联与跨步写入（例如“注册用户并创建初始引导任务”或“离职交接转移全部任务”）。
    若不掌握外键关联、预加载策略与事务回滚，系统极易出现 N+1 查询性能雪崩或“中途报错导致半吊子脏数据”的严重事故。
    本实验通过独立隔离表（``day33_users`` / ``day33_tasks``）让你亲手验证 1:N 双向映射、``selectinload``
    与原子性事务回滚（All-or-Nothing）。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install "sqlalchemy>=2.0" "psycopg[binary]"
    2. 运行方式：
       # 方式 1：默认使用内存 SQLite（已自动通过事件钩子开启 PRAGMA foreign_keys=ON），零配置即可验证
       python week04-sql-postgres-docker/day22-db-relations-transactions/exercise.py

       # 方式 2：切换到本地 PostgreSQL 验证（注意：会重建 day33_users / day33_tasks 独立实验表）
       $env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/tasks_db"
       python week04-sql-postgres-docker/day22-db-relations-transactions/exercise.py

任务清单：
    1. TODO 1：完善 ``User`` 与 ``Task`` 模型的字段、外键、CHECK 约束、索引与双向 ``relationship``。
    2. TODO 2：实现 ``create_user_with_tasks()`` —— 原子性同时创建用户与多条任务，异常时整体回滚。
    3. TODO 3：实现 ``get_user_with_tasks()`` —— 使用 ``selectinload`` 预加载关联任务，避免 N+1 查询。
    4. TODO 4：实现 ``transfer_tasks()`` —— 跨用户转移全部任务，并通过 ``fail_midway=True`` 验证中途故障回滚。

核心工具与函数参数速查（API Reference）：
    1. sqlalchemy.ForeignKey(column: str, *, ondelete: str | None = None, onupdate: str | None = None)
       - 参数：
         * column (str)：目标表名与列名字符串（如 ``"day33_users.id"``，注意是【数据库表名】不是 Python 类名！）。
         * ondelete (str | None)：数据库级外键级联行为（``"CASCADE"`` / ``"SET NULL"`` / ``"RESTRICT"``）。
       - 索引习惯：PostgreSQL 不会自动给外键列建索引，请务必在 ``mapped_column(..., index=True)`` 中显式建索引以加速 JOIN。

    2. sqlalchemy.orm.relationship(
           argument: str | None = None,
           *,
           back_populates: str | None = None,
           cascade: str = "save-update, merge",
           lazy: str = "select",
       ) -> Mapped[Any]
       - 参数：
         * back_populates (str)：另一端模型中对应的关系属性名，实现双向内存同步（如 ``User.tasks`` <-> ``Task.owner``）。
         * cascade (str)：ORM 级联策略；父对象侧设为 ``"all, delete-orphan"`` 表示删用户或移出 ``user.tasks`` 时同步删除子任务。
         * 类型标注技巧：因启用了 ``from __future__ import annotations``，相互引用可写 ``Mapped[list["Task"]]`` 与 ``Mapped["User"]``。

    3. sqlalchemy.orm.selectinload(*attrs) 与 Select.options(*args)
       - 调用方式：``select(User).options(selectinload(User.tasks)).where(User.id == user_id)``
       - 原理：先执行 1 条 ``SELECT ... FROM day33_users``，再自动发 1 条 ``SELECT ... FROM day33_tasks WHERE user_id IN (...)``
         批量加载关联子表（恒定 2 条 SQL），彻底消除循环访问 ``u.tasks`` 导致的 N+1 查询问题！
       - 注意：对 1:N 集合关系优先用 ``selectinload``（避免 ``joinedload`` 造成父表行笛卡尔膨胀与去重开销）。

    4. Session 事务控制核心方法对比（极重要！）：
       - ``db.flush()``      ：将挂起的 INSERT/UPDATE 发送到数据库并拿到自增主键（如 ``user.id``），
                               但【尚未提交事务】！后续只要调用 ``db.rollback()``，flush 过的变更也会全部撤销！
       - ``db.commit()``     ：永久提交当前事务到数据库，所有变更对其他连接可见且不可再回滚。
       - ``db.rollback()``   ：撤销当前事务自上次 commit 以来的全部未提交变更，并恢复 Session 到干净可用状态
                               （若不 rollback，后续在该 Session 上执行任何查询都会报 ``PendingRollbackError``！）。
       - ``db.refresh(obj)`` ：重新查库刷新单个对象状态。
       - ``db.expire_all()`` ：使 Session 缓存中全部对象属性失效，强制下次访问重新查库（本实验自测中用于验证真实库状态）。

    5. sqlalchemy.event.listens_for(target: Engine, identifier: str)
       - 作用：注册底层事件监听器；本文件基础设施用 ``@event.listens_for(engine, "connect")`` 在 SQLite 每次建连时
         自动执行 ``PRAGMA foreign_keys=ON``，确保 SQLite 严格校验外键与 ``ON DELETE CASCADE``。

    6. sqlalchemy.exc.IntegrityError
       - 触发时机：违反数据库 UNIQUE、FOREIGN KEY、NOT NULL 或 CHECK 约束时由 ``flush()`` / ``commit()`` 抛出。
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
    """Day 22 关联与事务实验专用基类。"""


# ============================================================================
# TODO 1: 定义 User 与 Task 的 1:N 双向关联模型
# ============================================================================
# 注意：为避免与主项目的 users / tasks 表冲突，这里使用独立实验表名 day33_users / day33_tasks。
#
# User 模型字段要求：
#   - __tablename__ = "day33_users"
#   - id       : 主键自增整数 (Integer, primary_key=True, autoincrement=True)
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
#   - id       : 主键自增整数 (Integer, primary_key=True, autoincrement=True)
#   - title    : String(200), nullable=False
#   - status   : String(20), nullable=False, default="todo"
#   - priority : Integer, nullable=False, default=2
#   - user_id  : ForeignKey("day33_users.id", ondelete="CASCADE"), nullable=False, index=True
#   - owner    : Mapped["User"] = relationship(back_populates="tasks")


class User(Base):
    """用户模型（1:N 关系中“1”的一侧，对应表 ``day33_users``）。

    需补全属性：
        - ``username`` (Mapped[str]): 唯一非空索引列，最大长度 50。
        - ``email`` (Mapped[str]): 唯一非空列，最大长度 120。
        - ``tasks`` (Mapped[list[Task]]): 一对多反向关系，``back_populates="owner"`` 且 ``cascade="all, delete-orphan"``。
    """

    __tablename__ = "day33_users"

    # TODO: 补全 User 字段与 tasks relationship
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)


class Task(Base):
    """任务模型（1:N 关系中“N”的一侧，对应表 ``day33_tasks``）。

    需补全内容：
        - ``__table_args__``: 添加 ``CheckConstraint("priority BETWEEN 1 AND 3", name="ck_day33_tasks_priority")``（注意单元素元组末尾逗号！）。
        - ``title`` (Mapped[str]): ``String(200), nullable=False``。
        - ``status`` (Mapped[str]): ``String(20), nullable=False, default="todo"``。
        - ``priority`` (Mapped[int]): ``Integer, nullable=False, default=2``。
        - ``user_id`` (Mapped[int]): ``ForeignKey("day33_users.id", ondelete="CASCADE"), nullable=False, index=True``。
        - ``owner`` (Mapped[User]): 多对一关系，``back_populates="tasks"``。
    """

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
        db (Session): SQLAlchemy 数据库会话。
        username (str): 用户名（全局唯一）。
        email (str): 用户邮箱（全局唯一）。
        task_specs (list[dict[str, Any]]): 初始任务规格列表，可为空列表 ``[]``；
            每个字典形如 ``{"title": "设计关系", "priority": 3}``，可选键 ``"status"``（默认 ``"todo"``）
            与 ``"priority"``（默认 ``2``）。

    Returns:
        User: 提交成功后经 ``db.refresh()`` 刷新的持久化 ``User`` 实例。

    Raises:
        ValueError: 若任意一条任务的 ``title`` 缺失或去掉首尾空格后为空字符串，回滚并抛出。
        sqlalchemy.exc.IntegrityError: 若违反唯一约束（重复 username/email）或 CHECK 约束（如 ``priority=99``），
            回滚并重新抛出。

    实现步骤与边界条件：
        1. 用 ``try: ... except Exception: db.rollback(); raise`` 包裹完整写入流程，确保任何错误都不留脏数据。
        2. 构造 ``user = User(username=username, email=email)``，执行 ``db.add(user)`` 后立刻 ``db.flush()``
           以获取数据库分配的 ``user.id``（切勿在此处 ``commit()``！）。
        3. 遍历 ``task_specs``：
           - 提取 ``title = str(spec.get("title", "")).strip()``，若为空则 ``raise ValueError("任务标题不能为空")``。
           - 构造 ``Task(title=title, status=spec.get("status", "todo"), priority=spec.get("priority", 2), user_id=user.id)``
             并调用 ``db.add(task)``。
        4. 全部任务加入后统一执行一次 ``db.commit()`` 和 ``db.refresh(user)``，返回 ``user``。
        - 边界用例：``task_specs=[]`` 时也应正常创建无任务的用户（自测中 bob 即为此场景）。
    """
    # TODO: 实现原子性创建 + 异常回滚逻辑
    _ = (db, username, email, task_specs)
    raise NotImplementedError("请完成 create_user_with_tasks() 中的 TODO")


# ============================================================================
# TODO 3: 关联预加载查询（避免 N+1 查询）
# ============================================================================
def get_user_with_tasks(db: Session, user_id: int) -> User | None:
    """查询指定用户并通过 ``selectinload`` 一次性预加载其全部任务。

    Args:
        db (Session): SQLAlchemy 数据库会话。
        user_id (int): 目标用户主键 ID。

    Returns:
        User | None: 查找到的 ``User`` 实例（其 ``user.tasks`` 已预加载完毕，访问不会再触发懒加载 SQL）；
            若用户不存在则返回 ``None``。

    Raises:
        无。

    实现步骤与边界条件：
        1. 构造带预加载选项的查询语句::

               stmt = (
                   select(User)
                   .options(selectinload(User.tasks))
                   .where(User.id == user_id)
               )

        2. 返回 ``db.scalars(stmt).first()``。
        - 边界用例：当用户没有任何任务时，``user.tasks`` 应为空列表 ``[]``。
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
    """将 ``from_user`` 的所有任务原子性地转移给 ``to_user``，返回转移的任务数量。

    Args:
        db (Session): SQLAlchemy 数据库会话。
        from_user_id (int): 原负责人用户 ID。
        to_user_id (int): 新负责人用户 ID。
        fail_midway (bool): 事务回滚实验开关，默认 ``False``；
            当设为 ``True`` 时，在修改并 ``flush()`` 完第一条任务后人为抛出 ``RuntimeError``，
            用于验证事务回滚后原负责人的所有任务归属完好无损。

    Returns:
        int: 成功转移的任务总条数（原负责人无任务时返回 ``0``）。

    Raises:
        ValueError: 若 ``from_user_id`` 或 ``to_user_id`` 对应的用户不存在。
        RuntimeError: 当 ``fail_midway=True`` 且至少存在 1 条待转移任务时（或中途故障触发时）抛出，
            抛出前必须已调用 ``db.rollback()``。

    实现步骤与边界条件：
        1. 用 ``try: ... except Exception: db.rollback(); raise`` 包裹全部逻辑。
        2. 使用 ``db.get(User, from_user_id)`` 和 ``db.get(User, to_user_id)`` 校验两个用户均存在，
           任意一方为 ``None`` 时抛出 ``ValueError``。
        3. 查询 ``from_user_id`` 名下的所有任务（``select(Task).where(Task.user_id == from_user_id)``）。
        4. 遍历每条任务（可用 ``enumerate(tasks)``）：
           - 将 ``task.user_id = to_user_id`` 并调用 ``db.flush()`` 把变更先刷入未提交事务。
           - 若 ``fail_midway`` 为 ``True``（例如在 ``idx == 0`` 后），立即 ``raise RuntimeError("模拟中途故障")``。
        5. 循环全部完成后执行 ``db.commit()``，并返回 ``len(tasks)``。
        - 边界提示：若 ``from_user_id == to_user_id``，无需报错，可直接返回任务数或 ``0``。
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

    print("\n恭喜！Day 22 全部关联关系与事务回滚实验通过！")


if __name__ == "__main__":
    try:
        run_lab()
    except NotImplementedError as exc:
        print(f"[尚未完成] {exc}")
    except Exception as exc:  # noqa: BLE001
        print(f"[实验失败] {type(exc).__name__}: {exc}")
        raise
