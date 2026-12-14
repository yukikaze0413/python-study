# 第 4 周：SQL、PostgreSQL 与 Docker

> **阶段**：阶段二（Web 后端、数据库与工程基础）  
> **日期**：2026.12.21 — 2026.12.25（Day 19 — Day 23，每周 5 天制）  
> **本周目标**：让后端服务具备真正的数据持久化能力，并学会基础部署。

---

## 本周背景与承接

第 4 周你已经用 FastAPI 搭起了一个可运行的 **Task Management API**，但当时的数据只存在内存（如 Python `list` / `dict`）中——服务一重启，所有数据就会清零。  
从本周开始，你将完成真实后端工程最关键的一跃：

1. **掌握关系型数据库与 SQL 语言**（Day 19）：理解表、主键、外键、CRUD、多表 JOIN、聚合统计与子查询。
2. **上手生产级数据库 PostgreSQL**（Day 20）：学会安装/用 Docker 启动 PostgreSQL、创建数据库与用户、用 DDL 定义严格的表结构与约束。
3. **用 SQLAlchemy 2.0 ORM 连接 FastAPI 与 PostgreSQL**（Day 21–22）：掌握 Model/Session/CRUD、1:N 关联关系、事务（Commit/Rollback）与索引基础，把内存版任务 API 升级为持久化版本。
4. **容器化与一键启动**（Day 23）：编写 `Dockerfile` 与 `docker-compose.yml`，用一条命令同时拉起 FastAPI 与 PostgreSQL，并补齐至少 15 个自动化测试用例。

> **求职节奏提醒**（对应总计划第四部分）：从第 4 周开始，可以同步关注各平台的 **Python 后端开发实习生** 岗位 JD，留意岗位对 SQL、PostgreSQL、ORM、Docker 的真实要求，带着问题学效果最好。

---

## 推荐学习资料

- **SQLBolt（交互式 SQL 入门，强烈推荐）**：<https://sqlbolt.com/>
- **PostgreSQL 官方文档**：<https://www.postgresql.org/docs/>
- **SQLAlchemy 2.0 官方教程**：<https://docs.sqlalchemy.org/en/20/tutorial/>
- **FastAPI + SQL Databases 指南**：<https://fastapi.tiangolo.com/tutorial/sql-databases/>
- **Docker Get Started 官方入门**：<https://docs.docker.com/get-started/>
- **Docker Compose 官方文档**：<https://docs.docker.com/compose/>

---

## 每日学习导航

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日笔记 |
|---|---|---|---|---|---|
| Day 19 | 12 月 21 日 | SQL 核心查询、多表 JOIN 与聚合统计 | [study_guide.md](./day19-sql-core-joins/study_guide.md) | [exercises_part1_basics.sql](./day19-sql-core-joins/exercises_part1_basics.sql) / [exercises_part2_joins.sql](./day19-sql-core-joins/exercises_part2_joins.sql) | [notes.md](./day19-sql-core-joins/notes.md) |
| Day 20 | 12 月 22 日 | PostgreSQL 建表约束与连接检查 | [study_guide.md](./day20-postgresql-basics/study_guide.md) | [check_connection.py](./day20-postgresql-basics/check_connection.py) / [init_tasks_db.sql](./day20-postgresql-basics/init_tasks_db.sql) | [notes.md](./day20-postgresql-basics/notes.md) |
| Day 21 | 12 月 23 日 | SQLAlchemy 2.0 ORM 建模与 CRUD | [study_guide.md](./day21-sqlalchemy-orm/study_guide.md) | [crud.py](./day21-sqlalchemy-orm/crud.py) / [database.py](./day21-sqlalchemy-orm/database.py) / [models.py](./day21-sqlalchemy-orm/models.py) | [notes.md](./day21-sqlalchemy-orm/notes.md) |
| Day 22 | 12 月 24 日 | 数据库表关系、级联与事务回滚 | [study_guide.md](./day22-db-relations-transactions/study_guide.md) | [exercise.py](./day22-db-relations-transactions/exercise.py) | [notes.md](./day22-db-relations-transactions/notes.md) |
| Day 23 | 12 月 25 日 | Docker 容器化与 Docker Compose 编排验收 | [study_guide.md](./day23-docker-compose-deploy/study_guide.md) | [.dockerignore.template](./day23-docker-compose-deploy/.dockerignore.template) / [.env.example](./day23-docker-compose-deploy/.env.example) / [docker-compose.template.yml](./day23-docker-compose-deploy/docker-compose.template.yml) / [Dockerfile.template](./day23-docker-compose-deploy/Dockerfile.template) | [notes.md](./day23-docker-compose-deploy/notes.md) |

---

## 本周验收标准（周日逐项核对）

- [ ] Task Management API 成功接入 PostgreSQL（重启服务后数据不丢失）。
- [ ] 使用 SQLAlchemy ORM 完成核心模型定义与数据读写操作。
- [ ] 完成基本数据库关系设计（例如 `User` 与 `Task` 的一对多外键关系，以及基础事务处理）。
- [ ] 使用 Docker Compose 同时启动 FastAPI 与 PostgreSQL 服务。
- [ ] 至少编写并通过 15 个自动化测试用例（覆盖 CRUD、关联查询、参数校验、错误处理等）。
- [ ] 可以通过一条命令（如 `docker compose up --build`）在空环境中启动完整开发环境。

完成本周学习后，请填写 [week_review.md](./week_review.md) 做周五收尾复盘。
