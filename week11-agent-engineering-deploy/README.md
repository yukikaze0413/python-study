# 第 11 周：Agent 工程化与部署

- **阶段**：第四阶段 · Agent 工作流、记忆、MCP 与工程化
- **日期**：2027.02.08 — 2027.02.14（Day 54—58）
- **本周目标**：让项目具备真实服务的基本运行能力——引入 Redis 缓存、异步并发控制、限流/超时/重试弹性机制、工具权限与安全边界，并通过 Docker Compose 与 Debian VPS 完成端到端生产级部署与排错。

---

## 本周学习路线

前 11 周你已经打通了 Python、FastAPI、PostgreSQL、LLM API、Function Calling、RAG、LangGraph、Memory/MCP 以及评估观测。但"本地能跑通 demo"和"作为真实在线服务稳定运行"之间，还差一层关键的 **工程化与部署能力**：

1. **性能与状态层（Day 54）**：用 Redis 做低延迟缓存与限流状态存储；用 `asyncio` + `Semaphore` 安全地并发执行多个搜索/检索任务。
2. **稳定性与安全性（Day 55–56）**：面对 LLM API 限流（429）、超时和工具异常，用限流 + 超时 + 指数退避重试兜底；用最小权限白名单、文件沙箱、输入校验和密钥规范守住 Agent 安全底线。
3. **容器化与上线运维（Day 57–58）**：用 Docker Compose 一键拉起 `FastAPI + PostgreSQL + Redis` 完整栈，部署到 Debian VPS，学会通过日志排查问题并完成全链路冷启动验收。

---

## 每日学习目录

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日笔记 |
|---|---|---|---|---|---|
| Day 54 | 2 月 8 日 | Redis 缓存与异步并发控制实战 | [study_guide.md](./day54-redis-async-concurrency/study_guide.md) | [async_search_lab.py](./day54-redis-async-concurrency/async_search_lab.py) / [redis_cache.py](./day54-redis-async-concurrency/redis_cache.py) | [notes.md](./day54-redis-async-concurrency/notes.md) |
| Day 55 | 2 月 9 日 | 限流、超时与指数退避重试机制 | [study_guide.md](./day55-ratelimit-timeout-retry/study_guide.md) | [resilience.py](./day55-ratelimit-timeout-retry/resilience.py) | [notes.md](./day55-ratelimit-timeout-retry/notes.md) |
| Day 56 | 2 月 10 日 | Agent 权限隔离与安全防护 | [study_guide.md](./day56-agent-security-permissions/study_guide.md) | [security_checklist.md](./day56-agent-security-permissions/security_checklist.md) / [security_guard.py](./day56-agent-security-permissions/security_guard.py) | [notes.md](./day56-agent-security-permissions/notes.md) |
| Day 57 | 2 月 11 日 | FastAPI + PostgreSQL + Redis 全栈 Docker Compose | [study_guide.md](./day57-docker-compose-full/study_guide.md) | [.env.example](./day57-docker-compose-full/.env.example) / [docker-compose.template.yml](./day57-docker-compose-full/docker-compose.template.yml) / [Dockerfile.template](./day57-docker-compose-full/Dockerfile.template) | [notes.md](./day57-docker-compose-full/notes.md) |
| Day 58 | 2 月 12 日 | Linux VPS 上线部署与健康冒烟验收 | [study_guide.md](./day58-linux-vps-smoke-review/study_guide.md) | [acceptance_checklist.md](./day58-linux-vps-smoke-review/acceptance_checklist.md) / [deploy_debian_vps.sh.template](./day58-linux-vps-smoke-review/deploy_debian_vps.sh.template) / [health_smoke_test.py](./day58-linux-vps-smoke-review/health_smoke_test.py) / [vps_deploy_runbook.md](./day58-linux-vps-smoke-review/vps_deploy_runbook.md) | [notes.md](./day58-linux-vps-smoke-review/notes.md) |

- 周五收尾复盘模板：[week_review.md](./week_review.md)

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

## 求职同步提醒（第 11 周）

按总计划安排，第 11–12 周应结合目标岗位 JD（如 AI Agent 开发实习生、LLM 应用开发实习生、Python 后端开发实习生）持续核对你的项目技术栈：本周补齐的 **Redis 缓存、异步并发限流、安全权限边界、Docker Compose + Linux VPS 线上部署** 正是简历中最能区分"玩具 Demo"与"工程化项目"的亮点。
