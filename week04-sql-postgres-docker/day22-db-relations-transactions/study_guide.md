# Day 22｜12 月 24 日：数据库表关系、级联与事务回滚

> **所属阶段**：第 5 周 — SQL、PostgreSQL 与 Docker  
> **当天应掌握**：
> - 理解一对一（1:1）、一对多（1:N）、多对多（M:N）三种关系模型及其外键落表方式，能在 SQLAlchemy 2.0 中实现 `User` 与 `Task` 的 1:N 双向关联。
> - 理解数据库事务（Transaction）与 ACID 的核心作用，掌握 `commit()` 与 `rollback()` 在异常处理中的正确用法。
> - 理解数据库索引（Index）的基本原理、适用场景与维护成本。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出/检验标准 |
|---|---|---|
| 09:00–10:00 | 一对一、一对多、多对多关系；外键与 SQLAlchemy `relationship()` | 能画出 1:1 / 1:N / M:N 的表结构与外键位置 |
| 10:15–12:15 | 数据库事务（ACID）、`Commit` 与 `Rollback`、索引（B-Tree）基本概念 | 能用转账/批量建任务例子讲清为什么需要事务回滚 |
| 14:00–14:45 | 补全并运行本目录 `exercise.py`，建立 User–Task 1:N 关系并完成事务回滚实验 | 关联查询、级联行为、事务回滚测试全部通过 |
| 14:45–15:15 | 把 `User` 与 `Task` 关联集成到你的 Task Management API，填写 `notes.md` 并 Git Commit | API 支持按用户创建/查询任务，测试通过 |

---

## 一、核心知识精讲

### 1. 三种经典表关系怎么落地？

| 关系类型 | 真实业务示例 | 外键放在哪里？ |
|---|---|---|
| **一对一（1:1）** | 用户 `users` ↔ 用户扩展资料 `user_profiles` | 外键放任意一侧（通常放从表 `user_profiles.user_id`），并加上 **`UNIQUE`** 约束 |
| **一对多（1:N）** | 用户 `users`（1） ↔ 任务 `tasks`（N） | **永远把外键放在“多”的那一侧**（`tasks.user_id -> users.id`） |
| **多对多（M:N）** | 任务 `tasks`（M） ↔ 标签 `tags`（N） | 必须引入一张**中间关联表**（如 `task_tags(task_id, tag_id)`），用联合主键保证不重复 |

#### SQLAlchemy 2.0 中的 1:N 双向关联示例（以 Author ↔ Article 为例）

```python
from sqlalchemy import ForeignKey, String, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload

class Base(DeclarativeBase):
    pass

class Author(Base):
    __tablename__ = "authors"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)

    # 逻辑关联属性（不会在 authors 表中生成列！仅用于 ORM 导航）
    articles: Mapped[list["Article"]] = relationship(
        back_populates="author",
        cascade="all, delete-orphan",
    )

class Article(Base):
    __tablename__ = "articles"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # 真正落在数据库表中的外键列（建议为高频查询的外键加 index=True！）
    author_id: Mapped[int] = mapped_column(
        ForeignKey("authors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    author: Mapped["Author"] = relationship(back_populates="articles")
```

> **新手进阶加分项——警惕 N+1 查询问题**：  
> 如果你先查出 50 个 `Author`，然后在 `for author in authors:` 里访问 `author.articles`，默认懒加载（Lazy Loading）会额外触发 50 条 SQL（共 51 条）！  
> **解法**：使用预加载 `select(Author).options(selectinload(Author.articles))`，总共只需 2 条 SQL 就能把所有作者及其文章一次性查出。

---

### 2. 事务（Transaction）：Commit 与 Rollback

**什么是事务？**  
把**一组必须“要么全部成功，要么全部失败”的数据库操作**打包成一个不可分割的工作单元。

最经典的例子——银行转账（或“创建用户并同时初始化默认引导任务”）：
1. 账户 A 扣减 100 元（成功）
2. 程序突然崩溃 / 账户 B 触发约束异常（失败）
如果没有事务，就会出现“A 的钱扣了，B 却没收到”的严重数据不一致！

#### ACID 四大特性（面试必考，用大白话记住）：
- **A — Atomicity（原子性）**：事务内的操作要么全生效（`COMMIT`），要么全撤销（`ROLLBACK`），不存在半途而废。
- **C — Consistency（一致性）**：事务前后，数据库始终满足所有约束与业务不变量（如总金额不变、外键有效）。
- **I — Isolation（隔离性）**：并发执行的多个事务互相隔离，不会看到彼此未提交的脏数据。
- **D — Durability（持久性）**：一旦 `COMMIT` 成功，哪怕下一秒机器断电，数据也已经安全落盘不会丢失。

#### SQLAlchemy 中的两种事务回滚写法

```python
# 写法 1：显式 try / except / rollback（与 FastAPI get_db 配合很常见）
try:
    author = Author(name="alice")
    db.add(author)
    db.flush()  # 把 SQL 发给数据库以获取 author.id，但【尚未提交事务】！

    db.add(Article(title="第一篇", author_id=author.id))
    # 假设这里触发了业务错误或数据库约束异常...
    db.commit()  # 全部成功才真正提交
except Exception:
    db.rollback()  # 撤销本次事务中包括 author 在内的所有变更！
    raise

# 写法 2：使用上下文管理器自动提交/回滚（推荐用于独立事务块）
with db.begin():
    author = Author(name="bob")
    db.add(author)
    # 代码块正常退出 -> 自动 commit()
    # 代码块内抛异常 -> 自动 rollback()
```

---

### 3. 索引（Index）基本概念

- **形象理解**：没有索引时，数据库查一条 `WHERE email = 'alice@example.com'` 只能**全表扫描（Seq Scan）**，像从第一页翻到最后一页找某个词；建了索引后，数据库通过 **B-Tree** 目录只需几次跳转（$O(\log N)$）就能直接定位到目标行。
- **哪些列值得建索引？**
  1. 主键与 `UNIQUE` 列（PostgreSQL 会**自动**创建唯一索引）。
  2. **外键列**（例如 `tasks.user_id`——注意 PostgreSQL **不会自动**给外键建索引，需要我们手动加 `index=True`！）。
  3. 频繁出现在 `WHERE`、`JOIN ON`、`ORDER BY` 中的高区分度列（如 `status` + `created_at` 复合索引）。
- **索引的代价（为什么不能给每一列都建索引？）**
  1. 占用额外的磁盘和内存空间。
  2. 每次 `INSERT / UPDATE / DELETE` 不仅要改表，还要同步维护所有相关索引树，**写性能会变慢**。
- **小实验**：在 `psql` 里对任意查询加上 `EXPLAIN ANALYZE SELECT ...;`，你可以亲眼看到 PostgreSQL 走的是 `Seq Scan`（全表扫描）还是 `Index Scan`（索引扫描）。

---

## 二、动手练习说明

打开本目录下的 [`exercise.py`](./exercise.py)，按顺序完成以下 5 个 `# TODO:` 任务：

1. **定义 `User` 和 `Task` 两个 ORM 模型（1:N 双向关联）**：
   - `User`: `id`, `username`（唯一 + 索引）, `email`（唯一）, `tasks`（`relationship` 指向 `Task`）。
   - `Task`: `id`, `title`, `status`, `priority`, `user_id`（外键 `users.id`，带 `index=True`）, `owner`（`relationship` 指向 `User`）。
2. **实现 `create_user_with_tasks()`（原子性事务实验室）**：
   - 在同一个事务中，先创建用户，再批量创建该用户的一组初始任务。
   - 当某条任务标题非法（如空字符串）或触发约束错误时，**必须回滚整个事务**——确认用户本身也没有被残留在数据库中！
3. **实现 `get_user_with_tasks()`（关联预加载查询）**：
   - 使用 `select(User).options(selectinload(User.tasks)).where(User.id == user_id)` 一次性查询用户及其所有任务，避免 N+1 问题。
4. **实现 `transfer_tasks()`（跨用户转移任务事务）**：
   - 将用户 A 的所有任务转移给用户 B；如果目标用户 B 不存在或中途失败，保证事务完整回滚，A 的任务不受影响。
5. **运行验证**：
   - 默认可以直接用内存 SQLite 跑通所有断言：
     ```powershell
     python exercise.py
     ```
   - 跑通后，再切换连接到你本地的 PostgreSQL 再验证一遍：
     ```powershell
     $env:DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/tasks_db"
     python exercise.py
     ```

**下午延伸任务**：把今天验证好的 `User` 模型和 `tasks.user_id` 外键关系整合进你的 Task Management API（可新增 `POST /users`、`GET /users/{user_id}/tasks` 等接口）。

---

## 三、常见坑与排错指南

1. **忘记在 `except` 里调用 `db.rollback()`，导致同一 Session 后续所有查询报错**
   - **症状**：`sqlalchemy.exc.PendingRollbackError: This Session's transaction has been rolled back due to a previous exception during flush.`
   - **原因**：一旦某次 `flush/commit` 抛出 `IntegrityError`，该 Session 会进入“待回滚”状态，在调用 `db.rollback()` 之前无法继续复用。
   - **修复**：捕获数据库异常后，第一时间执行 `db.rollback()`。
2. **以为 `relationship()` 会在数据库里生成外键列**
   - **澄清**：数据库层面只认 `ForeignKey("users.id")`；`relationship()` 只是 Python ORM 层的便捷属性，二者必须配合使用。
3. **在 `FastAPI` 响应中直接返回未预加载的懒加载关联字段导致 `DetachedInstanceError`**
   - **症状**：Session 关闭后，Pydantic 序列化访问 `user.tasks` 触发懒加载报错。
   - **修复**：在查询时显式用 `selectinload(User.tasks)` 或 `joinedload(...)` 把关联数据提前查出来。
4. **SQLite 默认不开启外键约束检查**
   - **坑点**：如果在本地用 SQLite 跑测试，默认即使插入不存在的 `user_id = 999` 也不会报错！
   - **修复**：本目录 `exercise.py` 已经为你通过 SQLAlchemy 事件监听器自动开启了 `PRAGMA foreign_keys=ON`，在真实项目写 SQLite 测试时也要记得开启，或直接用 PostgreSQL 跑集成测试。
5. **在模型中写了 `back_populates="tasks"`，但对方模型属性名拼成了 `task`**
   - **症状**：启动建表或实例化时报错 `Mapper 'Mapper[User(users)]' has no property 'task'`。
   - **修复**：`back_populates` 的字符串必须与对方类中的**属性名**一字不差。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 在设计多对多（如 Task 与 Tag）关系时，为什么不能在 `tasks` 表里直接存一个逗号分隔字符串 `"tag1,tag2"`，而要建中间关联表？
2. `db.flush()` 和 `db.commit()` 有什么本质区别？什么场景下必须先 `flush()` 再 `commit()`？
3. 解释一下什么是 N+1 查询问题，以及在 SQLAlchemy 2.0 中如何用 `selectinload` 解决它？
4. PostgreSQL 会自动给哪些列创建索引？外键列会自动创建索引吗？
5. 为什么说“索引不是越多越好”？请从读性能和写性能两方面回答。

---

## 五、延伸阅读

- SQLAlchemy 2.0 — Basic Relationship Patterns：<https://docs.sqlalchemy.org/en/20/orm/basic_relationships.html>
- SQLAlchemy 2.0 — Transactions and Connection Management：<https://docs.sqlalchemy.org/en/20/orm/session_transaction.html>
- PostgreSQL 官方文档 — Indexes：<https://www.postgresql.org/docs/current/indexes.html>
