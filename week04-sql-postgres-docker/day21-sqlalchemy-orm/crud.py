"""Day 21（第 4 周）动手练习（3/3）：使用 SQLAlchemy 2.0 Session 实现 Task CRUD 操作。

学习目标 / 业务背景：
    将数据库读写封装在独立的 CRUD/Repository 层中，使上层 FastAPI 路由无需关心 SQL 细节。
    本练习覆盖 SQLAlchemy 2.0 推荐的全部核心数据操作范式：``select()`` + ``db.scalars()``、
    主键快捷查询 ``db.get()``、带白名单防护的部分更新（防止 Mass Assignment 越权修改 ``id``/``created_at``），
    以及标准的 ``add / commit / refresh / delete`` 事务工作流。

前置依赖与运行方式（Windows PowerShell）：
    1. 请先完成同目录下的 ``database.py`` 和 ``models.py`` 中的 TODO。
    2. 运行端到端冒烟测试：
       # 方式 A：使用默认 PostgreSQL（DATABASE_URL）
       python week04-sql-postgres-docker/day21-sqlalchemy-orm/crud.py

       # 方式 B：使用内存 SQLite 快速验证逻辑，再切换到 PostgreSQL
       $env:DATABASE_URL="sqlite:///:memory:"
       python week04-sql-postgres-docker/day21-sqlalchemy-orm/crud.py

任务清单：
    1. create_task(db, *, title, description=None, status="todo", priority=2) -> Task
    2. get_task(db, task_id) -> Task | None
    3. list_tasks(db, *, status=None, skip=0, limit=20) -> list[Task]
    4. update_task(db, task_id, updates) -> Task | None
    5. delete_task(db, task_id) -> bool

核心工具与函数参数速查（API Reference）：
    1. sqlalchemy.select(*entities) -> Select
       链式查询方法：
       - ``stmt.where(*criteria)``           ：追加 WHERE 过滤条件，如 ``.where(Task.status == status)``。
       - ``stmt.order_by(*clauses)``         ：指定排序列，如 ``.order_by(Task.id.asc())`` 或 ``.order_by(Task.id)``。
       - ``stmt.offset(offset: int)``        ：跳过前 N 条记录（对应 SQL OFFSET）。
       - ``stmt.limit(limit: int)``          ：最多返回 M 条记录（对应 SQL LIMIT）。
       - 注意：SQLAlchemy 2.0 中 ``select()`` 构造的语句对象是【不可变】的！每次调用 ``.where()`` 必须
         重新赋值 ``stmt = stmt.where(...)``，否则过滤条件不会生效！

    2. Session.add(instance: object) -> None
       Session.commit() -> None
       Session.rollback() -> None
       Session.refresh(instance: object, attribute_names: Iterable[str] | None = None) -> None
       - 作用：
         * ``add()`` 将瞬态（transient）对象加入工作单元（Unit of Work），尚未立即写库。
         * ``commit()`` 刷出 SQL 并提交事务。
         * ``refresh()`` 重新从数据库回读最新列值（如自增 ``id``、``server_default`` 生成的 ``created_at``、
           ``onupdate`` 更新后的 ``updated_at``）。
       - 常见异常：违反 CHECK/UNIQUE/NOT NULL 约束时在 ``commit()`` 抛出 ``sqlalchemy.exc.IntegrityError``。

    3. Session.get(entity: type[T], ident: Any) -> T | None
       - 参数：entity 为 ORM 模型类（``Task``）；ident 为主键值（``int``）。
       - 返回值：命中的 ORM 实例，不存在时返回 ``None``；优先命中 Session 身份映射（Identity Map）缓存，
         是 SQLAlchemy 2.0 按主键查询的最优写法（替代已废弃的 1.x ``db.query(Task).get(...)``）。

    4. Session.scalars(statement: Select[tuple[T]]) -> ScalarResult[T]
       - 常用终止方法：
         * ``.all()`` -> ``Sequence[T]``（可外包 ``list(...)`` 转为 ``list[Task]``）
         * ``.first()`` -> ``T | None``
       - 与 ``db.execute(stmt)`` 的区别：``execute()`` 返回 ``Row`` 元组（需要 ``row[0]`` 解包），
         而 ``scalars()`` 直接自动解包第一列，直接拿到 ``Task`` 实例！

    5. Session.delete(instance: object) -> None
       - 作用：将已持久化的 ORM 实例标记为待删除，调用 ``db.commit()`` 后执行 ``DELETE FROM tasks WHERE id = ...``。

    6. setattr(obj: object, name: str, value: Any) -> None
       - 作用：按属性名字符串动态修改对象字段；用于部分更新时【必须】先对照白名单集合过滤键名，
         防止客户端传入 ``{"id": 1}`` 或非法字段破坏数据安全！

    7. Base.metadata.create_all(bind: Engine) -> None
       - 作用：根据所有继承自 ``Base`` 的模型定义自动建表（已存在的表会跳过，不会覆盖旧表结构）。
"""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import Task

_ = select  # 完成 TODO 后可删除此占位行


def create_task(
    db: Session,
    *,
    title: str,
    description: str | None = None,
    status: str = "todo",
    priority: int = 2,
) -> Task:
    """创建一条新任务并持久化到数据库。

    Args:
        db (Session): 当前活跃的 SQLAlchemy 数据库会话。
        title (str): 任务标题（非空，最长 200 字符）。
        description (str | None): 任务详细描述，可选，默认 ``None``。
        status (str): 任务初始状态，允许 ``"todo"`` / ``"in_progress"`` / ``"done"``，默认 ``"todo"``。
        priority (int): 任务优先级（1~3），默认 ``2``。

    Returns:
        Task: 已提交并经 ``db.refresh()`` 回读的持久化 ``Task`` 实例（``task.id``、``created_at`` 均已填充）。

    Raises:
        sqlalchemy.exc.IntegrityError: 若违反数据库 NOT NULL 或 CHECK 约束（如非法 status/priority）时抛出。

    实现步骤与边界条件：
        1. 构造 ``Task(title=title, description=description, status=status, priority=priority)``。
        2. 依次调用 ``db.add(task)`` -> ``db.commit()`` -> ``db.refresh(task)``。
        3. 返回 ``task``。
    """
    # TODO: 实现新增任务逻辑
    _ = (db, title, description, status, priority)
    raise NotImplementedError("请完成 create_task() 中的 TODO")


def get_task(db: Session, task_id: int) -> Task | None:
    """根据主键 ID 查询单条任务，不存在时返回 ``None``。

    Args:
        db (Session): 当前活跃的 SQLAlchemy 数据库会话。
        task_id (int): 要查询的任务主键 ID。

    Returns:
        Task | None: 找到时返回对应的 ``Task`` 实例，不存在时返回 ``None``。

    Raises:
        无（未找到记录属于正常情况，返回 ``None`` 而非抛异常）。

    实现步骤与边界条件：
        - 直接使用 SQLAlchemy 2.0 推荐写法 ``return db.get(Task, task_id)``。
    """
    # TODO: 实现按主键查询逻辑
    _ = (db, task_id)
    raise NotImplementedError("请完成 get_task() 中的 TODO")


def list_tasks(
    db: Session,
    *,
    status: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Task]:
    """分页查询任务列表，支持按 ``status`` 可选过滤。

    Args:
        db (Session): 当前活跃的 SQLAlchemy 数据库会话。
        status (str | None): 可选状态过滤条件；为 ``None`` 时不过滤，返回所有状态的任务。
        skip (int): 分页偏移量（跳过前 ``skip`` 条），默认 ``0``。
        limit (int): 单页最大返回条数，默认 ``20``。

    Returns:
        list[Task]: 按 ``Task.id`` 升序排列的 ``Task`` 对象列表（无匹配记录时返回空列表 ``[]``）。

    Raises:
        无。

    实现步骤与边界条件：
        1. 构造基础语句 ``stmt = select(Task)``。
        2. 若 ``status is not None``，务必重新赋值：``stmt = stmt.where(Task.status == status)``。
        3. 追加确定性排序与分页：``stmt = stmt.order_by(Task.id.asc()).offset(skip).limit(limit)``。
        4. 执行 ``return list(db.scalars(stmt).all())`` 返回标准 Python 列表。
    """
    # TODO: 实现任务列表查询与过滤分页逻辑
    _ = (db, status, skip, limit)
    raise NotImplementedError("请完成 list_tasks() 中的 TODO")


def update_task(db: Session, task_id: int, updates: dict[str, Any]) -> Task | None:
    """按 ID 部分更新任务字段，任务不存在时返回 ``None``。

    Args:
        db (Session): 当前活跃的 SQLAlchemy 数据库会话。
        task_id (int): 待更新的任务主键 ID。
        updates (dict[str, Any]): 待更新字段字典，例如 ``{"status": "done", "priority": 1}``；
            不在白名单内的键（如 ``"id"``、``"created_at"`` 或未知键）应被安全忽略。

    Returns:
        Task | None: 更新并刷新后的 ``Task`` 实例；若 ``task_id`` 不存在则返回 ``None``。

    Raises:
        sqlalchemy.exc.IntegrityError: 若更新后的字段值违反数据库约束（如 ``priority=99``）时抛出。

    实现步骤与边界条件：
        1. 先用 ``get_task(db, task_id)`` 查出目标任务；若为 ``None`` 直接返回 ``None``。
        2. 定义白名单集合 ``allowed_fields = {"title", "description", "status", "priority"}``。
        3. 遍历 ``updates.items()``，仅当 ``key in allowed_fields`` 时调用 ``setattr(task, key, value)``。
        4. 调用 ``db.commit()`` 与 ``db.refresh(task)`` 后返回 ``task``。
        - 边界提示：当 ``updates`` 为空字典或全部是非法键时，函数仍应安全返回原 ``task`` 而非报错。
    """
    # TODO: 实现部分更新逻辑
    _ = (db, task_id, updates)
    raise NotImplementedError("请完成 update_task() 中的 TODO")


def delete_task(db: Session, task_id: int) -> bool:
    """按 ID 删除任务，删除成功返回 ``True``，任务不存在返回 ``False``。

    Args:
        db (Session): 当前活跃的 SQLAlchemy 数据库会话。
        task_id (int): 待删除的任务主键 ID。

    Returns:
        bool: 存在并成功删除返回 ``True``；记录本就不存在返回 ``False``。

    Raises:
        无。

    实现步骤与边界条件：
        1. 先通过 ``get_task(db, task_id)`` 查询任务；不存在则直接返回 ``False``。
        2. 调用 ``db.delete(task)`` 标记删除并执行 ``db.commit()`` 提交。
        3. 返回 ``True``。
        - 幂等性验证：对同一个 ``task_id`` 连续调用两次，第一次返回 ``True``，第二次应安全返回 ``False``。
    """
    # TODO: 实现删除逻辑
    _ = (db, task_id)
    raise NotImplementedError("请完成 delete_task() 中的 TODO")


def _run_smoke_test() -> None:
    """运行基础 CRUD 冒烟测试，验证你的实现是否正确。"""
    if engine is None or SessionLocal is None:
        raise RuntimeError("请先在 database.py 中初始化 engine 和 SessionLocal！")

    # 自动建表（仅用于开发练习；生产项目后续建议使用 Alembic 管理迁移）
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        # 1. Create
        t1 = create_task(db, title="接入 PostgreSQL", description="Day 21 练习", priority=3)
        t2 = create_task(db, title="编写单元测试", status="in_progress", priority=2)
        assert t1.id is not None and t2.id is not None
        print("[PASS] Create:", t1, t2)

        # 2. Read single
        fetched = get_task(db, t1.id)
        assert fetched is not None and fetched.title == "接入 PostgreSQL"
        assert get_task(db, 999999) is None
        print("[PASS] Get single:", fetched)

        # 3. Read list & filter
        all_tasks = list_tasks(db, limit=100)
        assert len(all_tasks) >= 2
        in_progress = list_tasks(db, status="in_progress", limit=100)
        assert any(t.id == t2.id for t in in_progress)
        print(f"[PASS] List: total={len(all_tasks)}, in_progress={len(in_progress)}")

        # 4. Update
        updated = update_task(db, t1.id, {"status": "done", "priority": 1})
        assert updated is not None and updated.status == "done" and updated.priority == 1
        print("[PASS] Update:", updated)

        # 5. Delete
        assert delete_task(db, t1.id) is True
        assert delete_task(db, t2.id) is True
        assert delete_task(db, t1.id) is False
        assert get_task(db, t1.id) is None
        print("[PASS] Delete: 全部测试任务已清理完毕！")


if __name__ == "__main__":
    try:
        _run_smoke_test()
    except NotImplementedError as exc:
        print(f"[尚未完成] {exc}")
    except Exception as exc:  # noqa: BLE001
        print(f"[测试失败] {type(exc).__name__}: {exc}")
        raise
