# Day 21｜12 月 23 日：SQLAlchemy 2.0 ORM 建模与 CRUD

> **所属阶段**：第 5 周 — SQL、PostgreSQL 与 Docker  
> **当天应掌握**：
> - 理解 ORM（Object-Relational Mapping）的核心思想，以及 ORM Model 与数据库 Table、Pydantic Schema 之间的分工。
> - 熟练使用 SQLAlchemy 2.0 现代语法（`DeclarativeBase`、`Mapped`、`mapped_column`、`Session`、`select()`）完成数据库 CRUD。
> - 能通过 FastAPI 的 `Depends(get_db)` 将任务管理 API 接入 PostgreSQL，并完整追踪一次请求在 API 与数据库之间的数据流。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出/检验标准 |
|---|---|---|
| 09:00–10:00 | ORM 概念；Model 与 Table 的关系；SQLAlchemy Model vs Pydantic Schema | 能清晰区分 ORM Model 与 Pydantic Schema 的各自职责 |
| 10:15–12:15 | SQLAlchemy 2.0：`Engine`、`Session`、`DeclarativeBase` 与 CRUD 操作 | 补全本目录 `database.py`、`models.py`、`crud.py` 并跑通本地 CRUD |
| 14:00–14:45 | 把第 4 周的 Task Management API 接入 PostgreSQL（替换内存列表） | `POST/GET/PUT/DELETE /tasks` 全部真实读写 PostgreSQL |
| 14:45–15:15 | 测试数据库读写与重启持久化，填写 `notes.md` 并 Git Commit | 重启 Uvicorn 后之前创建的任务仍在，Swagger 与 `psql` 均可查到 |

---

## 一、核心知识精讲

### 1. 什么是 ORM？Model 与 Table 是什么关系？

**ORM（对象关系映射，Object-Relational Mapping）** 把数据库世界和面向对象（Python 类）世界做一一对应：

| 数据库世界（SQL） | Python ORM 世界（SQLAlchemy） |
|---|---|
| 数据表（Table：`notes`） | 模型类（Model Class：`class Note(Base)`） |
| 列（Column：`title VARCHAR(100)`） | 类属性（`title: Mapped[str] = mapped_column(String(100))`） |
| 表中的一行记录（Row） | 类的一个实例对象（`note = Note(title="...")`） |

#### 千万别混淆：SQLAlchemy Model vs Pydantic Schema

在 FastAPI 项目中，**同一个业务实体通常会定义两套类**，初学者最容易把它们混为一谈：

| 对比维度 | SQLAlchemy ORM Model（`models.py`） | Pydantic Schema（`schemas.py`） |
|---|---|---|
| 职责 | 映射数据库表结构，负责**持久化读写** | 校验 HTTP 请求入参 & 序列化响应出参 |
| 继承基类 | `DeclarativeBase` | `pydantic.BaseModel` |
| 典型例子 | `Task`（对应数据库 `tasks` 表） | `TaskCreate`、`TaskUpdate`、`TaskResponse` |
| 为什么分开？ | 数据库有内部字段（如 `password_hash`、`is_deleted`）不应直接暴露给前端；创建与更新接口需要的字段也各不相同 |

> **关键配置**：在 Pydantic v2 的响应模型上加 `model_config = ConfigDict(from_attributes=True)`，FastAPI 就能直接把 SQLAlchemy ORM 对象自动转换成 JSON 响应！

---

### 2. SQLAlchemy 2.0 四大核心组件

下面以 `Note`（笔记）为例，演示 SQLAlchemy 2.0 的标准现代写法（**注意：不要抄网上过时的 1.x `session.query(...)` 旧写法**）：

```python
from datetime import datetime
from sqlalchemy import DateTime, String, Text, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

# 1) Engine：管理数据库连接池（整个应用通常只创建一次）
engine = create_engine(
    "postgresql+psycopg://postgres:postgres@localhost:5432/tasks_db",
    echo=True,          # 开发期打印生成的 SQL，方便学习与排错；生产环境改为 False
    pool_pre_ping=True, # 取连接前自动探活，防止数据库重启后拿到失效连接
)

# 2) SessionLocal：会话工厂，每个 HTTP 请求创建一个独立的 Session
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# 3) DeclarativeBase + ORM Model
class Base(DeclarativeBase):
    pass


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


# 4) 使用 Session 完成 CRUD（SQLAlchemy 2.0 风格）
def demo_crud() -> None:
    with SessionLocal() as db:
        # Create
        note = Note(title="学习 SQLAlchemy 2.0", content="使用 select() 替代 query()")
        db.add(note)
        db.commit()       # 提交事务，真正执行 INSERT
        db.refresh(note)  # 从数据库回读自增 id 与 server_default 字段

        # Read（按主键查）
        found = db.get(Note, note.id)

        # Read（条件列表查）
        stmt = select(Note).where(Note.title.contains("SQLAlchemy")).order_by(Note.id.desc())
        notes = list(db.scalars(stmt).all())

        # Update
        if found is not None:
            found.title = "已掌握 SQLAlchemy 2.0"
            db.commit()
            db.refresh(found)

        # Delete
        if found is not None:
            db.delete(found)
            db.commit()
```

---

### 3. FastAPI + SQLAlchemy 请求数据流（`Depends(get_db)`）

```python
from collections.abc import Generator
from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()  # 无论请求成功还是抛异常，都保证释放连接回连接池！
```

一次 `POST /tasks` 请求的完整链路：
1. 客户端发来 JSON 请求体 → FastAPI 用 `TaskCreate`（Pydantic）做字段验证。
2. FastAPI 调用依赖 `get_db()`，从连接池借出一个 `Session` 注入路由函数。
3. 路由调用 `crud.create_task(db, ...)` → `db.add()` → `db.commit()`（驱动向 PostgreSQL 发 `INSERT` 并提交事务）→ `db.refresh()`。
4. 路由返回 ORM 实例 → FastAPI 按 `response_model=TaskResponse`（带 `from_attributes=True`）序列化为 JSON 返回给客户端。
5. 响应结束后，FastAPI 执行 `get_db()` 的 `finally` 块，关闭 `Session` 归还数据库连接。

---

## 二、动手练习说明

### 前置准备
在虚拟环境中安装依赖：
```powershell
pip install "sqlalchemy>=2.0" "psycopg[binary]" python-dotenv
```

### 练习 A：完成本目录 ORM 三件套（`database.py` → `models.py` → `crud.py`）
按顺序打开并补全本目录下的 3 个脚手架文件：
1. [`database.py`](./database.py)：
   - 读取环境变量 `DATABASE_URL`（为了方便快速测试，默认可回退到本地 PostgreSQL，也可临时传 `sqlite:///./dev.db`）。
   - 创建 `engine`、`SessionLocal`、`Base(DeclarativeBase)`、`get_db()` 生成器依赖。
2. [`models.py`](./models.py)：
   - 使用 SQLAlchemy 2.0 `Mapped` + `mapped_column` 定义 `Task` 模型（对应表 `tasks`），包含 `id`、`title`、`description`、`status`、`priority`、`created_at`、`updated_at`。
3. [`crud.py`](./crud.py)：
   - 实现 5 个纯函数：`create_task`、`get_task`、`list_tasks`（支持按 `status` 过滤及 `skip`/`limit` 分页）、`update_task`（支持部分字段更新）、`delete_task`。
   - 直接运行 `python crud.py`，通过底部内置的冒烟测试（Smoke Test）验证全部 CRUD 行为！

### 练习 B：把第 4 周的 Task Management API 接入 PostgreSQL
把你刚写好并验证通过的 `database.py`、`models.py`、`crud.py` 集成到第 4 周的 FastAPI 任务管理项目中：
1. 在响应模型 `TaskResponse` 中加上 `model_config = ConfigDict(from_attributes=True)`。
2. 在各路由函数参数中添加 `db: Session = Depends(get_db)`，将原先操作内存列表的代码替换为调用 `crud.*`。
3. 启动 Uvicorn，用 Swagger UI（`/docs`）创建几条任务，**关掉 Uvicorn 再重启**，确认 `GET /tasks` 依然能查出刚才的数据，且在 `psql` 里 `SELECT * FROM tasks;` 也能看到。

---

## 三、常见坑与排错指南

1. **忘记调用 `db.commit()` 导致“看起来没报错，数据库里却没数据”**
   - **原因**：`db.add(obj)` 只是把对象加入当前 Session 的暂存区，还没有提交事务；Session 关闭后会自动回滚。
   - **修复**：增删改操作后必须执行 `db.commit()`（并在需要读取数据库生成的自增 `id` 时执行 `db.refresh(obj)`）。
2. **`Session` 没有关闭导致连接池耗尽（`QueuePool limit of size 5 overflow 10 reached`）**
   - **原因**：每次请求都 `SessionLocal()` 却忘了 `db.close()`，很快耗光 PostgreSQL 连接数。
   - **修复**：路由中始终通过 `Depends(get_db)` + `try ... finally: db.close()` 管理生命周期；脚本中使用 `with SessionLocal() as db:` 上下文管理器。
3. **返回 ORM 对象时报错 `ResponseValidationError` 或无法序列化**
   - **原因**：Pydantic v2 默认只从 `dict` 读取字段，不能直接读 ORM 对象属性。
   - **修复**：在响应 Schema 中添加 `model_config = ConfigDict(from_attributes=True)`。
4. **`Base.metadata.create_all(bind=engine)` 执行了，但数据库里没建表**
   - **原因**：调用 `create_all` 之前，定义模型的模块（如 `models.py`）从未被 `import` 过，导致 `Base.metadata.tables` 是空的！
   - **修复**：确保在调用 `create_all` 之前显式 `import models`（或导入具体模型类）。
5. **在 `update_task` 时误把用户没传的 `None` 覆盖掉原有值**
   - **场景**：前端发 `PATCH /tasks/1` 只传 `{"status": "done"}`，若不加区分直接赋值，可能把 `description` 覆盖成 `None`。
   - **修复**：在 FastAPI 中使用 `payload.model_dump(exclude_unset=True)`，只更新调用方显式传入的字段。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 在 FastAPI 项目中，为什么需要同时维护 SQLAlchemy Model 和 Pydantic Schema？两者的职责边界是什么？
2. `Engine` 和 `Session` 分别扮演什么角色？为什么 `Engine` 全局只需一个，而 `Session` 要按每次 HTTP 请求独立创建并关闭？
3. `db.add()`、`db.flush()`、`db.commit()`、`db.refresh()` 四个方法分别做了什么？
4. 在 FastAPI 中，如果数据库操作使用同步 SQLAlchemy（`psycopg` 同步驱动），路由函数应该定义成 `def` 还是 `async def`？为什么？（结合第 4 周 Day 26 的知识思考！）
5. SQLAlchemy 如何防止 SQL 注入攻击？（提示：参数化查询 / Bound Parameters）

---

## 五、延伸阅读

- SQLAlchemy 2.0 Unified Tutorial：<https://docs.sqlalchemy.org/en/20/tutorial/>
- SQLAlchemy 2.0 ORM Quickstart：<https://docs.sqlalchemy.org/en/20/orm/quickstart.html>
- FastAPI 官方文档 — SQL (Relational) Databases：<https://fastapi.tiangolo.com/tutorial/sql-databases/>
