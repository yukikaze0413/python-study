# Day 34 学习笔记｜Docker 基础

> 日期：2026-12-26

## 一、今日学会的核心知识点

- 镜像（Image）、容器（Container）与镜像分层缓存原理：
  - 
- `Dockerfile` 关键指令与 `.dockerignore` 的作用：
  - 
- 端口映射（`-p`）、数据卷（`-v`）、环境变量（`-e`）与容器排错命令：
  - 

## 二、仍然模糊 / 卡壳的地方

- 

## 三、报错与解决记录表

| 报错信息 / 异常现象 | 触发命令或场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| | | | |

## 四、练习完成情况

- [ ] 编写完项目的 `Dockerfile` 与 `.dockerignore`
- [ ] 验证了改业务代码重新 `docker build` 时 `pip install` 命中缓存
- [ ] 成功启动 FastAPI 容器，宿主机浏览器可访问 `/docs` 并读写数据库
- [ ] 使用 `docker exec` 检查确认 `.env` 和 `.venv` 未被打进镜像

## 五、Git Commit 记录

- Commit Hash / Message：

## 六、明日待办（Day 35：Docker Compose 与验收）

- [ ] 编写 `docker-compose.yml` 与 `.env.example`，编排 `api` + `db` 一键启动
- [ ] 补齐至少 15 个自动化测试用例，完成第 5 周全部验收标准与周复盘
