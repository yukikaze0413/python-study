# 第 12 周：Agent 工程化与部署

- **阶段**：第四阶段 · Agent 工作流、记忆、MCP 与工程化
- **日期**：2027.02.08 — 2027.02.14（Day 78 — Day 84）
- **本周目标**：让项目具备真实服务的基本运行能力——引入 Redis 缓存、异步并发控制、限流/超时/重试弹性机制、工具权限与安全边界，并通过 Docker Compose 与 Debian VPS 完成端到端生产级部署与排错。

---

## 本周学习路线

前 11 周你已经打通了 Python、FastAPI、PostgreSQL、LLM API、Function Calling、RAG、LangGraph、Memory/MCP 以及评估观测。但"本地能跑通 demo"和"作为真实在线服务稳定运行"之间，还差一层关键的 **工程化与部署能力**：

1. **性能与状态层（Day 78–79）**：用 Redis 做低延迟缓存与限流状态存储；用 `asyncio` + `Semaphore` 安全地并发执行多个搜索/检索任务。
2. **稳定性与安全性（Day 80–81）**：面对 LLM API 限流（429）、超时和工具异常，用限流 + 超时 + 指数退避重试兜底；用最小权限白名单、文件沙箱、输入校验和密钥规范守住 Agent 安全底线。
3. **容器化与上线运维（Day 82–84）**：用 Docker Compose 一键拉起 `FastAPI + PostgreSQL + Redis` 完整栈，部署到 Debian VPS，学会通过日志排查问题并完成全链路冷启动验收。

---

## 每日学习目录

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日复盘 |
|---|---|---|---|---|---|
| Day 78 | 2 月 8 日 | Redis 基础与缓存实践 | [study_guide.md](./day78-redis-basics/study_guide.md) | [redis_cache.py](./day78-redis-basics/redis_cache.py) | [notes.md](./day78-redis-basics/notes.md) |
| Day 79 | 2 月 9 日 | 异步 I/O 与并发控制 | [study_guide.md](./day79-async-concurrency/study_guide.md) | [async_search_lab.py](./day79-async-concurrency/async_search_lab.py) | [notes.md](./day79-async-concurrency/notes.md) |
| Day 80 | 2 月 10 日 | 限流、超时与重试 | [study_guide.md](./day80-ratelimit-timeout-retry/study_guide.md) | [resilience.py](./day80-ratelimit-timeout-retry/resilience.py) | [notes.md](./day80-ratelimit-timeout-retry/notes.md) |
| Day 81 | 2 月 11 日 | Agent 权限和安全 | [study_guide.md](./day81-agent-security-permissions/study_guide.md) | [security_guard.py](./day81-agent-security-permissions/security_guard.py) · [security_checklist.md](./day81-agent-security-permissions/security_checklist.md) | [notes.md](./day81-agent-security-permissions/notes.md) |
| Day 82 | 2 月 12 日 | Docker Compose 完整部署 | [study_guide.md](./day82-docker-compose-full/study_guide.md) | [Dockerfile.template](./day82-docker-compose-full/Dockerfile.template) · [docker-compose.template.yml](./day82-docker-compose-full/docker-compose.template.yml) · [.env.example](./day82-docker-compose-full/.env.example) | [notes.md](./day82-docker-compose-full/notes.md) |
| Day 83 | 2 月 13 日 | Linux VPS 部署 | [study_guide.md](./day83-linux-vps-deploy/study_guide.md) | [deploy_debian_vps.sh.template](./day83-linux-vps-deploy/deploy_debian_vps.sh.template) · [vps_deploy_runbook.md](./day83-linux-vps-deploy/vps_deploy_runbook.md) | [notes.md](./day83-linux-vps-deploy/notes.md) |
| Day 84 | 2 月 14 日 | 第十二周验收 | [study_guide.md](./day84-week12-review/study_guide.md) | [acceptance_checklist.md](./day84-week12-review/acceptance_checklist.md) · [health_smoke_test.py](./day84-week12-review/health_smoke_test.py) | [notes.md](./day84-week12-review/notes.md) |

- 周日复盘模板：[week_review.md](./week_review.md)

---

## 推荐资料

- **Redis 官方文档**：https://redis.io/docs/
- **redis-py 官方文档**：https://redis.readthedocs.io/en/stable/
- **Python asyncio 官方文档**：https://docs.python.org/3/library/asyncio.html
- **HTTPX 异步客户端文档**：https://www.python-httpx.org/async/
- **Tenacity 重试库文档**：https://tenacity.readthedocs.io/
- **OWASP Top 10 for LLM Applications**：https://owasp.org/www-project-top-10-for-large-language-model-applications/
- **Docker 官方文档**：https://docs.docker.com/
- **Docker Compose 文档**：https://docs.docker.com/compose/
- **FastAPI Advanced User Guide**：https://fastapi.tiangolo.com/advanced/

---

## 本周验收标准

- [ ] 使用 Docker Compose 启动完整服务栈（FastAPI + PostgreSQL + Redis）。
- [ ] 在项目中正确接入 PostgreSQL 和 Redis（含持久化与缓存过期策略）。
- [ ] 为 LLM / 外部工具调用实现基本的限流、超时和指数退避重试，单点异常不会拖垮整体服务。
- [ ] 建立 Agent 工具权限控制（工具白名单、文件访问沙箱、输入校验、无密钥泄露）。
- [ ] 能将项目完整部署到 Debian VPS，并完成远程访问验证。
- [ ] 能通过容器日志、系统日志和健康检查定位并排查基础部署与运行问题。

---

## 求职同步提醒（第 12 周）

按总计划安排，第 11–12 周应结合目标岗位 JD（如 AI Agent 开发实习生、LLM 应用开发实习生、Python 后端开发实习生）持续核对你的项目技术栈：本周补齐的 **Redis 缓存、异步并发限流、安全权限边界、Docker Compose + Linux VPS 线上部署** 正是简历中最能区分"玩具 Demo"与"工程化项目"的亮点。
