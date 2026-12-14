# Day 57｜2 月 11 日：FastAPI + PostgreSQL + Redis 全栈 Docker Compose

> **所属周**：第 12 周 · Agent 工程化与部署
> **日期**：2027 年 2 月 12 日（周五）
> **当天应掌握**：
> - 能编写生产可用的 Python/FastAPI `Dockerfile`（合理利用构建缓存、非 root 用户、无硬编码密钥）。
> - 能用 `docker-compose.yml` 一键编排 **FastAPI + PostgreSQL + Redis** 完整服务栈。
> - 理解容器间 DNS 通信、环境变量注入、数据卷持久化与健康检查（`healthcheck` + `depends_on`）。

---

## 今日时间表

| 时间段 | 学习内容 | 产出目标 |
|---|---|---|
| 09:00–10:00 | 复习 Dockerfile 构建层缓存与最佳实践、Docker Compose 网络/卷/健康检查 | 吃透"为什么容器内不能连 `localhost`"等核心原理 |
| 10:15–12:15 | 基于模板补全 `Dockerfile`、`docker-compose.yml`、`.env`，拉起 FastAPI + PostgreSQL + Redis | 三容器全部 `healthy` / `running` |
| 14:00–14:45 | 测试容器之间通信（FastAPI -> Postgres & Redis）、测试数据持久化与重启恢复 | 验证接口健康检查与跨容器读写正常 |
| 14:45–15:15 | 整理一键启停/排错命令与部署笔记 | 完成 `notes.md` 与 Git Commit |

---

## 一、核心知识精讲

### 1. 容器网络头号核心：为什么容器里不能写 `localhost`？

新手把本地项目放进 Docker Compose 后，90% 会遇到这个报错：
`Connection refused: 127.0.0.1:5432` 或 `127.0.0.1:6379`。

**原因**：每个容器都有自己独立的网络命名空间！在 `api` 容器内部，`localhost`（`127.0.0.1`）指向的是 **`api` 容器自己**，而不是宿主机，也不是 `postgres` 或 `redis` 容器！

**正确做法**：Docker Compose 会自动创建一个默认内部网络（Bridge Network），并为每个服务注册内置 DNS，**服务名就是主机名**：

```text
宿主机本地开发时：
DATABASE_URL=postgresql+psycopg://app:secret@127.0.0.1:5432/research_agent
REDIS_URL=redis://127.0.0.1:6379/0

Docker Compose 容器内运行时：
DATABASE_URL=postgresql+psycopg://app:secret@postgres:5432/research_agent
REDIS_URL=redis://redis:6379/0
```

> 注意：端口也永远使用容器**内部端口**（5432 / 6379），即使宿主机映射成了 `5433:5432`，容器之间依然通过 `postgres:5432` 通信！

### 2. Dockerfile 生产级编写要点

1. **固定小体积基础镜像**：优先 `python:3.11-slim`（或 `3.12-slim`），不要用 `latest`（避免某天镜像升级破坏依赖）。
2. **利用 Docker 层缓存（先装依赖，再拷业务代码）**：
   - `COPY requirements.txt .` -> `RUN pip install --no-cache-dir -r requirements.txt` -> `COPY . .`。
   - 这样改一行 Python 代码重新 build 只需要 2 秒，不用每次重装几百 MB 依赖！
3. **环境变量优化**：
   - `PYTHONDONTWRITEBYTECODE=1`（不生成 `.pyc`）
   - `PYTHONUNBUFFERED=1`（日志立刻实时刷新到 `docker logs`，不缓冲丢失！）
4. **使用非 root 用户运行**：提升容器安全性，降低被突破后的破坏范围。
5. **配置 `.dockerignore`**：排除 `.git`、`.venv`、`__pycache__`、`.env`、本地大文件，避免构建上下文巨大和误把 `.env` 打进镜像！

### 3. `depends_on` + `healthcheck`：彻底解决"数据库还没启动好 App 就崩了"

只写 `depends_on: [postgres, redis]` **只能保证容器启动顺序，不能保证 PostgreSQL 已经能接受连接**！Postgres 容器刚启动时需要 2–5 秒初始化，此时 FastAPI 连上去会直接报错退出。

正确写法是给 `postgres` 和 `redis` 加上 `healthcheck`，并让 `api` 等待它们真正健康（`condition: service_healthy`）：

```yaml
services:
  postgres:
    image: postgres:16-alpine
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 5s
      timeout: 5s
      retries: 10

  redis:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 10

  api:
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
```

### 4. 数据持久化（Named Volumes）与端口暴露安全

- **PostgreSQL 必须挂载命名卷**：例如 `postgres_data:/var/lib/postgresql/data`。这样执行 `docker compose down` 再 `up` 后，历史任务表数据不会丢失！（警告：`docker compose down -v` 会删卷，生产慎用！）
- **生产端口暴露最小化**：在 VPS 上通常**只暴露 FastAPI（或 Nginx 80/443）**；PostgreSQL 的 `5432` 和 Redis 的 `6379` 最好**只绑定到 `127.0.0.1:5432:5432` 或干脆不映射到宿主机**，避免数据库公网裸奔被扫爆！

### 5. 常用 Compose 联调与排错命令速查

```bash
# 校验 compose 配置及环境变量替换结果（极其好用！）
docker compose config

# 构建镜像并后台启动全部服务
docker compose up -d --build

# 查看各容器状态和健康度 (healthy / unhealthy)
docker compose ps

# 实时跟踪某个服务日志
docker compose logs -f api
docker compose logs --tail=100 postgres

# 进入 api 容器内部测试与 postgres / redis 连通性
docker compose exec api python -c "import redis; print(redis.Redis.from_url('redis://redis:6379/0').ping())"

# 进入 postgres 容器用 psql 查表
docker compose exec postgres psql -U agent_user -d research_agent -c "\dt"

# 停止并移除容器（保留持久化数据卷）
docker compose down
```

---

## 二、动手练习说明

本目录为你准备了 3 个生产风格模板文件：
1. [Dockerfile.template](./Dockerfile.template)
2. [docker-compose.template.yml](./docker-compose.template.yml)
3. [.env.example](./.env.example)

### 任务要求

请把这 3 个模板复制到你的 FastAPI/Research Agent 项目根目录（重命名为 `Dockerfile`、`docker-compose.yml`、`.env`，同时补充 `.dockerignore`），并补全其中所有 `# TODO`：

1. **补全 `Dockerfile`**：
   - 指定 Python slim 基础镜像、设置 `PYTHONDONTWRITEBYTECODE=1` 和 `PYTHONUNBUFFERED=1`。
   - 先复制依赖清单并安装，再复制项目代码。
   - 创建非 root 用户 `appuser` 并切换用户。
   - 补全 `uvicorn` 启动命令（必须绑定 `--host 0.0.0.0`，否则容器外部无法访问！）。
2. **补全 `docker-compose.yml`**：
   - 配置 `postgres`（`postgres:16-alpine` + 命名卷持久化 + `pg_isready` 健康检查）。
   - 配置 `redis`（`redis:7-alpine` + 密码/内存上限策略可选 + `redis-cli ping` 健康检查）。
   - 配置 `api`（构建本地 `Dockerfile`、注入 `.env` 并用服务名覆盖 `DATABASE_URL` 和 `REDIS_URL`、配置 `depends_on: condition: service_healthy`、`restart: unless-stopped`）。
3. **补全 `.env`（基于 `.env.example`）**：
   - 填入本地开发配置与测试密钥，确保 `.env` 在 `.gitignore` 中。
4. **容器通信与持久化验证**：
   - 启动 `docker compose up -d --build`，确认 `docker compose ps` 中 3 个服务状态正常。
   - 请求 `http://127.0.0.1:8000/health`，确认同时检测了 PostgreSQL 与 Redis 连通性。
   - 写入一条测试任务到数据库 -> 执行 `docker compose down` -> 再 `docker compose up -d` -> 确认历史任务依然存在！

---

## 三、常见坑与排错指南

1. **FastAPI 在容器里启动了，宿主机访问 `localhost:8000` 却提示 `Connection reset / refused`**
   - *原因*：`uvicorn` 默认监听 `127.0.0.1:8000`（容器内部回环地址），宿主机端口映射进不去。
   - *解决*：容器内启动命令必须加 **`--host 0.0.0.0 --port 8000`**。
2. **`.env` 被复制进了 Docker 镜像层**
   - *风险*：如果把镜像推到 Docker Hub，你的 API Key 就全泄露了！
   - *解决*：立刻编写 `.dockerignore`，把 `.env`、`.env.*`、`.git`、`__pycache__` 全部排除，仅在运行时通过 Compose `env_file` 或 `environment` 注入。
3. **修改了 `.env` 的 `POSTGRES_PASSWORD`，但 Postgres 启动后还是旧密码报错**
   - *原因*：`POSTGRES_PASSWORD` 仅在数据卷**首次初始化**时生效，已有 Volume 不会重设密码。
   - *解决*：本地测试环境可先 `docker compose down -v` 清空旧测试卷后重新初始化（生产环境用 SQL `ALTER USER` 修改）。
4. **Windows 行尾符 `CRLF` 导致容器内 `.sh` 脚本报 `/bin/bash^M: bad interpreter`**
   - *解决*：在 VS Code 右下角将 `.sh` 文件换行符切换为 **`LF`**，或配置 `.gitattributes` 强制 `*.sh text eol=lf`。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 在 Docker Compose 中，FastAPI 容器连接 PostgreSQL 和 Redis 时，Host 应该填什么？为什么不能填 `127.0.0.1`？
2. 为什么 Dockerfile 里要把 `COPY requirements.txt` 和 `pip install` 放在 `COPY . .` 之前？
3. `depends_on` 默认只管什么？怎样配合 `healthcheck` 才能保证数据库完全就绪后再启动 FastAPI？
4. `docker compose down` 和 `docker compose down -v` 有什么致命区别？
5. 为什么生产环境不应该把 PostgreSQL 的 `5432` 和 Redis 的 `6379` 直接暴露成 `0.0.0.0:5432`？

---

## 五、延伸阅读

- Docker Compose 官方规范文档：https://docs.docker.com/compose/compose-file/
- Dockerfile 最佳实践（官方必读）：https://docs.docker.com/build/building/best-practices/
- FastAPI in Containers - Docker 官方指南：https://fastapi.tiangolo.com/deployment/docker/
