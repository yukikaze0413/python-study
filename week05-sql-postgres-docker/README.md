# 第 5 周：SQL、PostgreSQL 与 Docker

> **阶段**：阶段二（Web 后端、数据库与工程基础）  
> **日期**：2026.12.21 — 2026.12.27（Day 29 – Day 35）  
> **本周目标**：让后端服务具备真正的数据持久化能力，并学会基础部署。

---

## 本周背景与承接

第 4 周你已经用 FastAPI 搭起了一个可运行的 **Task Management API**，但当时的数据只存在内存（如 Python `list` / `dict`）中——服务一重启，所有数据就会清零。  
从本周开始，你将完成真实后端工程最关键的一跃：

1. **掌握关系型数据库与 SQL 语言**（Day 29–30）：理解表、主键、外键、CRUD、多表 JOIN、聚合统计与子查询。
2. **上手生产级数据库 PostgreSQL**（Day 31）：学会安装/用 Docker 启动 PostgreSQL、创建数据库与用户、用 DDL 定义严格的表结构与约束。
3. **用 SQLAlchemy 2.0 ORM 连接 FastAPI 与 PostgreSQL**（Day 32–33）：掌握 Model/Session/CRUD、1:N 关联关系、事务（Commit/Rollback）与索引基础，把内存版任务 API 升级为持久化版本。
4. **容器化与一键启动**（Day 34–35）：编写 `Dockerfile` 与 `docker-compose.yml`，用一条命令同时拉起 FastAPI 与 PostgreSQL，并补齐至少 15 个自动化测试用例。

> **求职节奏提醒**（对应总计划第四部分）：从第 5 周开始，可以同步关注各平台的 **Python 后端开发实习生** 岗位 JD，留意岗位对 SQL、PostgreSQL、ORM、Docker 的真实要求，带着问题学效果最好。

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

| 天数 | 日期 | 主题 | 核心目标 | 目录与入口 |
|---|---|---|---|---|
| Day 29 | 12 月 21 日（一） | SQL 基础 | 理解库/表/行/列、主外键；熟练编写基本 CRUD 与过滤排序分页 | [day29-sql-basics](./day29-sql-basics/study_guide.md) |
| Day 30 | 12 月 22 日（二） | 关系型数据库进阶 | 掌握 `INNER/LEFT JOIN`、`GROUP BY/HAVING`、聚合函数与子查询 | [day30-sql-joins-aggregation](./day30-sql-joins-aggregation/study_guide.md) |
| Day 31 | 12 月 23 日（三） | PostgreSQL 基础 | 运行 PostgreSQL，管理库与用户，编写带约束的建表 DDL 并测试连接 | [day31-postgresql-basics](./day31-postgresql-basics/study_guide.md) |
| Day 32 | 12 月 24 日（四） | SQLAlchemy ORM | 理解 ORM 与 Session，使用 SQLAlchemy 2.0 接入 PostgreSQL 实现 CRUD | [day32-sqlalchemy-orm](./day32-sqlalchemy-orm/study_guide.md) |
| Day 33 | 12 月 25 日（五） | 数据库关系与事务 | 设计 User–Task 1:N 关系，掌握事务 Commit/Rollback 与索引基础 | [day33-db-relations-transactions](./day33-db-relations-transactions/study_guide.md) |
| Day 34 | 12 月 26 日（六） | Docker 基础 | 理解镜像/容器/端口映射/Volume/环境变量，将 FastAPI 容器化 | [day34-docker-basics](./day34-docker-basics/study_guide.md) |
| Day 35 | 12 月 27 日（日） | Docker Compose 与验收 | 编写 Compose 编排 FastAPI + PostgreSQL，空环境一键启动并完成周验收 | [day35-docker-compose-review](./day35-docker-compose-review/study_guide.md) |

---

## 本周验收标准（周日逐项核对）

- [ ] Task Management API 成功接入 PostgreSQL（重启服务后数据不丢失）。
- [ ] 使用 SQLAlchemy ORM 完成核心模型定义与数据读写操作。
- [ ] 完成基本数据库关系设计（例如 `User` 与 `Task` 的一对多外键关系，以及基础事务处理）。
- [ ] 使用 Docker Compose 同时启动 FastAPI 与 PostgreSQL 服务。
- [ ] 至少编写并通过 15 个自动化测试用例（覆盖 CRUD、关联查询、参数校验、错误处理等）。
- [ ] 可以通过一条命令（如 `docker compose up --build`）在空环境中启动完整开发环境。

完成本周学习后，请填写 [week_review.md](./week_review.md) 做周日复盘。
