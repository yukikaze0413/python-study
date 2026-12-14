# Day 21 学习笔记｜12 月 23 日：SQLAlchemy 2.0 ORM 建模与 CRUD

> 日期：2026-12-24

## 一、今日学会的核心知识点

- ORM 概念以及 SQLAlchemy Model 与 Pydantic Schema 的分工：
  - 
- SQLAlchemy 2.0 核心对象（`Engine`、`SessionLocal`、`DeclarativeBase`、`select()`）：
  - 
- 一次 FastAPI 请求与 PostgreSQL 交互的完整数据流：
  - 

## 二、仍然模糊 / 卡壳的地方

- 

## 三、报错与解决记录表

| 报错信息 / 异常现象 | 触发代码或路由 | 根因分析 | 解决方法 |
|---|---|---|---|
| | | | |

## 四、练习完成情况

- [ ] `database.py`、`models.py`、`crud.py` 全部补全并跑通 `python crud.py`
- [ ] 第 4 周 Task Management API 已接入 PostgreSQL
- [ ] 重启 FastAPI 服务后验证数据持久化成功

## 五、Git Commit 记录

- Commit Hash / Message：

## 六、明日待办（Day 33：数据库关系与事务）

- [ ] 为任务系统新增 `User` 模型，建立 `User (1) -> Task (N)` 关联关系
- [ ] 动手实验数据库事务的 `Commit` 与 `Rollback` 以及基础索引
