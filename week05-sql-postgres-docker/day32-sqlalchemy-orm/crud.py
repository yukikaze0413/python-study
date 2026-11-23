"""Day 32 练习（3/3）：使用 SQLAlchemy 2.0 Session 实现 Task CRUD 操作。

完成 database.py、models.py 和本文件的 TODO 后，可直接运行本文件执行端到端冒烟测试：
    python crud.py

也可以临时使用内存 SQLite 验证逻辑，再切换到 PostgreSQL：
    $env:DATABASE_URL="sqlite:///:memory:"
    python crud.py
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

    步骤提示：
        1. 构造 Task(...) 实例
        2. db.add(task)
        3. db.commit()
        4. db.refresh(task)  # 回读数据库自增主键及 server_default 时间戳
        5. 返回 task
    """
    # TODO: 实现新增任务逻辑
    _ = (db, title, description, status, priority)
    raise NotImplementedError("请完成 create_task() 中的 TODO")


def get_task(db: Session, task_id: int) -> Task | None:
    """根据主键 ID 查询单条任务，不存在时返回 None。

    提示：SQLAlchemy 2.0 按主键查询最简洁的写法是 db.get(Task, task_id)。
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
    """分页查询任务列表，支持按 status 可选过滤。

    要求：
        - 使用 select(Task) 构造查询语句
        - 如果传入了 status（不为 None），添加 .where(Task.status == status)
        - 按 Task.id 升序排列，并应用 .offset(skip).limit(limit)
        - 使用 list(db.scalars(stmt).all()) 返回 Task 对象列表
    """
    # TODO: 实现任务列表查询与过滤分页逻辑
    _ = (db, status, skip, limit)
    raise NotImplementedError("请完成 list_tasks() 中的 TODO")


def update_task(db: Session, task_id: int, updates: dict[str, Any]) -> Task | None:
    """按 ID 部分更新任务字段，任务不存在时返回 None。

    要求：
        1. 先查询目标任务，不存在直接返回 None
        2. 只允许更新白名单字段：{"title", "description", "status", "priority"}
        3. 对 updates 中的合法键使用 setattr(task, key, value) 更新
        4. db.commit() 并 db.refresh(task) 后返回更新后的 task
    """
    # TODO: 实现部分更新逻辑
    _ = (db, task_id, updates)
    raise NotImplementedError("请完成 update_task() 中的 TODO")


def delete_task(db: Session, task_id: int) -> bool:
    """按 ID 删除任务，删除成功返回 True，任务不存在返回 False。

    步骤提示：
        1. 先查出任务；不存在则返回 False
        2. db.delete(task)
        3. db.commit()
        4. 返回 True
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
        t1 = create_task(db, title="接入 PostgreSQL", description="Day 32 练习", priority=3)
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
