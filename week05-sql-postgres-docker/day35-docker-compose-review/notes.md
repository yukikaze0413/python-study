# Day 35 学习笔记｜Docker Compose 与第 5 周验收

> 日期：2026-12-27

## 一、今日学会的核心知识点

- Docker Compose 编排机制与容器内网 DNS 服务发现：
  - 
- `depends_on` + `healthcheck` 解决数据库启动竞态问题：
  - 
- `docker compose down` vs `docker compose down -v` 与数据卷持久化：
  - 

## 二、仍然模糊 / 卡壳的地方

- 

## 三、报错与解决记录表

| 报错信息 / 异常现象 | 触发命令或场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| | | | |

## 四、第 5 周最终验收自检

- [ ] `docker compose down -v && docker compose up --build` 从空环境一键启动成功
- [ ] 重启服务后 PostgreSQL 数据仍然保留
- [ ] `pytest` 至少 15 个测试用例全部通过（实际通过数：___）
- [ ] 项目 `README.md` 部署文档已完善
- [ ] 已完成 [`../week_review.md`](../week_review.md) 周复盘

## 五、Git Commit 记录

- Commit Hash / Message：

## 六、下周待办（第 6 周：测试、日志、异步与后端完善）

- [ ] 准备学习结构化日志、异常处理、异步编程（`asyncio` / `httpx`）与 Redis 基础
