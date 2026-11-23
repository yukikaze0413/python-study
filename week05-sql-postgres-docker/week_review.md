# 第 5 周复盘记录（2026.12.21 — 2026.12.27）

> 复盘时间：2026 年 12 月 27 日（周日）  
> 本周主题：SQL、PostgreSQL 与 Docker

---

## 一、每周进度记录表

| 项目 | 记录 |
|---|---|
| 本周完成内容 | |
| 本周 GitHub 提交次数 | |
| 完成的练习数量 | |
| 本周项目进度 | |
| 仍然不理解的知识点 | |
| 遇到的主要 Bug | |
| 是否达到本周验收标准 | |
| 下周需要补充的内容 | |

---

## 二、本周验收标准检查清单

请逐项实际运行验证，**只有亲手跑通且能口头讲清原理的项目才能打勾**：

- [ ] **Task Management API 接入 PostgreSQL**：重启 FastAPI 容器/进程后，之前创建的任务数据仍然存在。
- [ ] **使用 SQLAlchemy ORM**：使用 `DeclarativeBase`、模型类、`Session` 与依赖注入 `get_db()` 完成 CRUD，而非手拼不安全的字符串 SQL。
- [ ] **完成基本数据库关系设计**：建立 `users` 与 `tasks` 的 1:N 外键关联，并验证了外键约束及事务回滚（Rollback）。
- [ ] **使用 Docker Compose 启动服务**：`docker-compose.yml` 编排了 `api` 与 `db` 两个服务，配置了健康检查、数据卷与环境变量。
- [ ] **至少 15 个测试用例**：运行 `pytest` 全部通过，覆盖正常 CRUD、边界输入、不存在的资源（404）、用户-任务关联等场景。
- [ ] **一条命令启动开发环境**：执行 `docker compose down -v && docker compose up --build` 后，可从零初始化并正常访问 `/docs`。

---

## 三、深度复盘问答

1. **本周最有成就感的突破是什么？**  
   - 

2. **如果面试官问你“在你的 Task API 中，一次 POST /tasks 请求从 FastAPI 到 PostgreSQL 落盘经历了哪些步骤？”，你现在能用 2 分钟讲清楚吗？**  
   - 关键链路自检：HTTP 请求 -> Pydantic 校验 -> `Depends(get_db)` 获取 Session -> 构造 ORM Model -> `db.add()` -> `db.commit()`（生成 INSERT SQL 并提交事务）-> `db.refresh()` -> 序列化为 Response Model 返回 -> `finally: db.close()`。
   - 我的薄弱环节：

3. **在 SQL、PostgreSQL、SQLAlchemy、Docker 四个模块中，哪一块最容易踩坑？你总结了哪些排错习惯？**  
   - 

4. **本周查看 Python 后端实习岗位 JD 的收获（选填）：**  
   - 高频出现的数据库 / Docker 相关技能点：
   - 与自己当前状态的差距：

5. **下周（第 6 周：测试、日志、异步与后端完善）开始前，需要优先补齐的 1–2 个遗留问题：**  
   - [ ] 
   - [ ] 
