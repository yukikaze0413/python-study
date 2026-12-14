# Day 23｜12 月 25 日：Docker 容器化与 Docker Compose 编排验收

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 34｜12 月 26 日：Docker 基础

> **所属阶段**：第 5 周 — SQL、PostgreSQL 与 Docker  
> **当天应掌握**：
> - 清晰理解 Docker 镜像（Image）与容器（Container）的关系，以及容器解决“在我电脑上明明能跑”问题的本质。
> - 能编写规范的 Python / FastAPI `Dockerfile` 与 `.dockerignore`，并理解镜像分层缓存原理。
> - 能使用 `docker build` / `docker run` 完成端口映射（`-p`）、数据卷挂载（`-v`）、环境变量注入（`-e`）以及容器排错（`docker ps / logs / exec`）。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出/检验标准 |
|---|---|---|
| 09:00–10:00 | 镜像（Image）与容器（Container）；`Dockerfile` 核心指令与分层缓存 | 能用“类与实例”类比镜像与容器，并说出 `Dockerfile` 各指令含义 |
| 10:15–12:15 | `docker build` 构建镜像、端口映射（`-p`）、Volume（`-v`）、环境变量（`-e`） | 熟练操作镜像与容器生命周期，能解释为何容器销毁后数据需要 Volume |
| 14:00–14:45 | 参考 `Dockerfile.template` 与 `.dockerignore.template`，将 FastAPI 项目容器化 | 成功构建出 `task-api:dev` 镜像并启动容器 |
| 14:45–15:15 | 检查容器运行状态、日志、进入容器排查网络，填写 `notes.md` 并 Git Commit | 宿主机浏览器成功访问容器内的 `http://localhost:8000/docs` |

---

## 一、核心知识精讲

### 1. 镜像（Image）与容器（Container）

用 Python 面向对象来类比最直观：
- **镜像（Image）≈ 类（Class） / 只读模板**：打包了操作系统基础文件系统、Python 解释器、第三方依赖包和你的应用代码，本身是**只读、不可变**的。
- **容器（Container）≈ 实例（Instance）**：由镜像启动的一个**隔离运行中的进程**（带有薄薄一层可写层）。同一个镜像可以同时启动多个互不干扰的容器。
- **容器 vs 虚拟机（VM）**：虚拟机虚拟了一整套操作系统内核（动辄几 GB、启动几十秒）；Docker 容器直接共享宿主机 Linux 内核（Windows 上通过 WSL2 共享），只隔离进程、文件系统和网络，体积小、秒级启动。

### 2. Dockerfile 核心指令与分层缓存（Layer Cache）

Docker 镜像是由一层一层只读层叠加起来的。**哪一层没变化，重新构建时就会直接复用缓存**——这就是为什么必须**先拷贝 `requirements.txt` 安装依赖，再拷贝业务代码**！

以一个极简 CLI / Web 示例演示核心指令（非今日 FastAPI 完整答案）：

```dockerfile
# 1. 指定基础镜像（Python 项目推荐带版本号的 slim 镜像，体积小且稳定）
FROM python:3.11-slim

# 2. 设置容器内环境变量（防止生成 .pyc、让 print/logging 实时刷新到 docker logs）
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. 指定容器内的工作目录（不存在会自动创建）
WORKDIR /app

# 4. 利用层缓存：先只拷贝依赖清单并安装（业务代码改了不会触发重新 pip install！）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. 再拷贝其余业务代码
COPY . .

# 6. 声明容器监听端口（文档声明性质，真正对外暴露仍需 docker run -p）
EXPOSE 8000

# 7. 容器启动时默认执行的命令（推荐使用 JSON 数组 exec 形式，能正确接收停止信号 SIGTERM）
CMD ["python", "main.py"]
```

> **`.dockerignore` 的重要性**：  
> `docker build .` 会把当前目录（Build Context）全部发给 Docker Daemon。如果没有 `.dockerignore`，你的 `.venv/`（几百 MB）、`.git/`、`__pycache__/` 以及含密码的 `.env` 都会被打包进镜像，既慢又极度不安全！

---

### 3. 四大高频运行时参数

#### （1）端口映射：`-p 宿主机端口:容器端口`
容器拥有独立的网络命名空间。即便 FastAPI 在容器里监听了 `8000`，不映射端口宿主机依然访问不到。
```powershell
# 访问宿主机的 localhost:8000 -> 转发到容器内部的 8000
docker run -d --name demo-api -p 8000:8000 my-image:dev
```
> **生死攸关的细节**：容器里的 Uvicorn **必须监听 `0.0.0.0`**（`--host 0.0.0.0`），绝对不能监听 `127.0.0.1`！如果监听 `127.0.0.1`，只能容器内部自己访问，宿主机映射过来会直接 `Connection Reset`！

#### （2）数据卷（Volume）与绑定挂载（Bind Mount）：`-v`
容器删除后，容器内部可写层的所有文件都会永久消失。持久化数据必须靠挂载：
- **命名卷（Named Volume）**：交给 Docker 管理的持久化存储，最适合数据库数据（如 `-v pgdata:/var/lib/postgresql/data`）。
- **绑定挂载（Bind Mount）**：把宿主机代码目录直接映射到容器内，适合本地开发热重载（如 `-v "${PWD}:/app"`）。

#### （3）环境变量：`-e` 与 `--env-file`
**永远不要把数据库密码、API Key 写死在 `Dockerfile` 或代码里！** 应该在 `docker run` 时动态注入：
```powershell
docker run -d --name task-api `
  -p 8000:8000 `
  -e DATABASE_URL="postgresql+psycopg://postgres:postgres@host.docker.internal:5432/tasks_db" `
  task-api:dev
```
> **注意 `host.docker.internal`**：在容器内部，`localhost` 指的是**容器自己**，而不是你的 Windows 宿主机！如果今天你想让 FastAPI 容器连接跑在宿主机端口 `5432` 上的 PostgreSQL，连接串主机名要写 `host.docker.internal`（明天用 Docker Compose 后，两个容器在同一个内网里，直接写服务名 `db` 即可）。

#### （4）日常容器巡检与排错命令清单

| 命令 | 用途 |
|---|---|
| `docker images` | 查看本地所有镜像及体积 |
| `docker ps` / `docker ps -a` | 查看运行中的 / 所有（含已退出的）容器 |
| `docker logs -f <容器名>` | 实时查看容器标准输出日志（排错第一步！） |
| `docker exec -it <容器名> bash` | 进入运行中的容器交互终端（若无 bash 可用 `sh`） |
| `docker stop <容器名>` / `docker rm <容器名>` | 停止 / 删除容器 |
| `docker inspect <容器名>` | 查看容器完整配置、IP、挂载卷与环境变量 |

---

## 二、动手练习说明

### 任务 1：补全 `Dockerfile.template` 与 `.dockerignore.template`
1. 打开本目录下的 [`Dockerfile.template`](./Dockerfile.template) 和 [`.dockerignore.template`](./.dockerignore.template)，仔细阅读所有 `# TODO:` 和 `# 提示:`。
2. 将两份模板复制到你的 **Task Management API** 项目根目录，重命名为 `Dockerfile` 和 `.dockerignore`，并按你的项目入口文件（例如 `app.main:app` 或 `main:app`）补全所有 TODO。

### 任务 2：构建镜像并运行容器
在你的 Task Management API 项目根目录中执行：
1. 生成或检查 `requirements.txt`（确保包含 `fastapi`、`uvicorn[standard]`、`sqlalchemy`、`psycopg[binary]` 等，且不含无用的本地垃圾包）。
2. 构建镜像：
   ```powershell
   docker build -t task-api:dev .
   ```
   尝试只改一行 Python 注释，再运行一次 `docker build -t task-api:dev .`，亲眼观察 `pip install` 这一层是不是命中了 `CACHED`！
3. 启动容器并映射到宿主机 `8000` 端口，注入 `DATABASE_URL` 环境变量连接到你 Day 31 启动的 PostgreSQL。
4. 巡检验证：
   - 运行 `docker ps` 确认状态为 `Up`。
   - 运行 `docker logs -f task-api` 查看 Uvicorn 启动日志。
   - 浏览器打开 `http://localhost:8000/docs`，调用接口创建并查询一条任务。
   - 运行 `docker exec -it task-api sh` 进入容器，确认 `.env` 和 `.venv` **没有**被意外打进镜像！

---

## 三、常见坑与排错指南

1. **容器启动了但浏览器访问 `http://localhost:8000` 报“连接被重置 / 无法访问”**
   - **头号原因**：`CMD` 里的 `uvicorn` 忘了加 `--host 0.0.0.0`，默认绑在了 `127.0.0.1`。
   - **修复**：改为 `CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]`。
2. **容器内的 FastAPI 连接 `localhost:5432` 报 `Connection refused`**
   - **原因**：在 FastAPI 容器视角里，`localhost` 是 FastAPI 容器自身，它里面没有运行 PostgreSQL。
   - **修复**：独立 `docker run` 时，连宿主机端口请使用 `host.docker.internal:5432`；使用 Docker Compose（Day 35）时，使用数据库服务名（如 `db:5432`）。
3. **执行 `docker run -d` 后容器瞬间退出（`docker ps` 看不到）**
   - **排查步骤**：先运行 `docker ps -a` 找到已退出的容器（状态 `Exited (1)`），再运行 `docker logs <容器名>` 查看 Python 报错堆栈（常见如缺包 `ModuleNotFoundError`、入口模块路径写错）。
4. **每次改一行代码，`docker build` 都要重新下载安装几分钟的依赖**
   - **原因**：在 `Dockerfile` 里先写了 `COPY . .`，再写 `RUN pip install -r requirements.txt`，破坏了层缓存。
   - **修复**：务必先 `COPY requirements.txt .` + `RUN pip install ...`，最后再 `COPY . .`。
5. **在容器里看不到 `print()` 日志输出**
   - **原因**：Python 默认在非交互终端下会对 `stdout` 做缓冲。
   - **修复**：在 `Dockerfile` 中设置 `ENV PYTHONUNBUFFERED=1`。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 镜像（Image）和容器（Container）的本质区别是什么？删除容器会影响镜像吗？
2. 为什么编写 Python `Dockerfile` 时，要把 `COPY requirements.txt` 和 `RUN pip install` 放在 `COPY . .` 之前？
3. 为什么容器内的 Uvicorn 必须绑定 `--host 0.0.0.0` 而不是 `127.0.0.1`？
4. 为什么绝对不应该把 `.env` 文件和 `.venv` 目录打包进 Docker 镜像？如何防止它们进入镜像？
5. 在容器里访问 `localhost:5432` 为什么连不上宿主机或其他容器里的 PostgreSQL？

---

## 五、延伸阅读

- Docker Get Started 官方教程：<https://docs.docker.com/get-started/>
- Dockerfile Best Practices：<https://docs.docker.com/build/building/best-practices/>
- FastAPI in Containers — Docker：<https://fastapi.tiangolo.com/deployment/docker/>

---

## 模块 2：Day 35｜12 月 27 日：Docker Compose 与第 5 周验收

> **所属阶段**：第 5 周 — SQL、PostgreSQL 与 Docker  
> **当天目标 & 本周验收标准**：
> - 理解 Docker Compose 的多容器编排机制、自定义网络与服务健康检查（`healthcheck` + `depends_on`）。
> - 使用一份 `docker-compose.yml` 同时启动 FastAPI 与 PostgreSQL，实现**空环境一条命令启动开发环境**。
> - 补齐至少 **15 个自动化测试用例**，整理清晰的部署文档，完成第 5 周全部验收项与周复盘。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出/检验标准 |
|---|---|---|
| 09:00–10:00 | Docker Compose 概念、服务网络与依赖关系（`depends_on` + `healthcheck`） | 能解释为什么仅写 `depends_on` 仍可能连不上数据库 |
| 10:15–12:15 | 参考模板编写 `docker-compose.yml` 与 `.env.example`，同时启动 FastAPI 和 PostgreSQL | `docker compose up --build` 一次拉起双服务且接口正常 |
| 14:00–14:45 | 从完全空白环境启动测试（`docker compose down -v && docker compose up --build`），补齐并运行 >= 15 个 `pytest` 测试 | 空环境启动零报错；15+ 个测试全部 PASSED |
| 14:45–15:15 | 整理项目部署文档（README），填写本目录 `notes.md` 与周复盘 [`../week_review.md`](../week_review.md)，推送 GitHub | 仓库文档清晰，任何人按步骤 1 条命令即可启动 |

---

## 一、核心知识精讲

### 1. 为什么需要 Docker Compose？

昨天你体会过手动敲 `docker run`：先启 PostgreSQL、再算端口映射、再记环境变量、再启 FastAPI、还要手动建网络……一旦多加一个 Redis（后续阶段会用到），手工敲命令就彻底不可维护了。

**Docker Compose** 用一份声明式的 `docker-compose.yml` 文件统一定义所有服务、网络、数据卷和环境变量：
- **一键启动**：`docker compose up --build`（或后台启动 `-d`）。
- **自动内置私有网络**：Compose 会自动为当前项目创建一个隔离网络，**服务之间直接用服务名当主机名通信**！
  - 例如：`db` 服务在 Compose 里叫 `db`，那么 `api` 服务的连接串直接写 `postgresql+psycopg://...@db:5432/tasks_db`，彻底告别 `host.docker.internal` 或硬编码 IP！
- **一键清理**：`docker compose down`（停止并删容器和网络，但**保留数据卷**）；`docker compose down -v`（连同数据卷彻底清空，模拟全新空环境）。

### 2. 核心坑点：`depends_on` 与 `healthcheck`（必学！）

初学者最容易踩的坑是只写：

```yaml
depends_on:
  - db
```

这**只能保证 `db` 容器进程开始启动了**，但 PostgreSQL 初始化数据库往往需要 2–5 秒！在这几秒内，如果 FastAPI 抢先启动并立刻去建表/连库，就会直接报 `connection refused` 崩溃退出！

**生产级正确写法**：为 `db` 配置 `healthcheck`（利用 PostgreSQL 自带的 `pg_isready` 命令），并在 `api` 中等待 `condition: service_healthy`：

```yaml
services:
  db:
    image: postgres:16
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 5s
      timeout: 5s
      retries: 5

  api:
    build: .
    depends_on:
      db:
        condition: service_healthy
```
> 注意 YAML 中的 `$$POSTGRES_USER`：两个美元符号表示把变量转义给**容器内部的 shell** 在运行时展开，而不是由宿主机 Compose 提前替换。

### 3. Compose 常用命令速查

| 命令 | 作用 |
|---|---|
| `docker compose up --build` | 重新构建镜像并在前台启动所有服务（实时看合并日志） |
| `docker compose up -d --build` | 后台启动所有服务 |
| `docker compose ps` | 查看各服务运行状态与健康状态（`healthy`） |
| `docker compose logs -f api` | 只跟踪查看 `api` 服务的日志 |
| `docker compose exec api pytest` | 在运行中的 `api` 容器内执行测试命令 |
| `docker compose down` | 停止并移除容器与网络（保留 PostgreSQL 数据卷） |
| `docker compose down -v` | 停止并移除容器、网络**以及数据卷**（用于验收“从空环境启动”） |

---

## 二、动手练习与周验收操作清单

### 步骤 1：编写 Compose 配置与环境变量模板
1. 打开本目录下的 [`docker-compose.template.yml`](./docker-compose.template.yml) 与 [`.env.example`](./.env.example)。
2. 将它们复制到你的 **Task Management API** 项目根目录，分别命名为 `docker-compose.yml` 和 `.env.example`（再复制一份 `.env.example` 为 `.env` 供本地运行，并确认 `.env` 已加入 `.gitignore`！）。
3. 按 `docker-compose.template.yml` 中的 `# TODO:` 补全 `db` 服务、`api` 服务、`healthcheck`、`depends_on`、`volumes` 与 `ports`。

### 步骤 2：模拟“从空环境一条命令启动”
在项目根目录依次执行以下验收动作：
1. 彻底清空旧容器与旧数据卷：
   ```powershell
   docker compose down -v
   ```
2. 一条命令从零构建并启动：
   ```powershell
   docker compose up -d --build
   ```
3. 查看状态，确认 `db` 显示 `healthy`，`api` 显示 `Up`：
   ```powershell
   docker compose ps
   ```
4. 浏览器打开 `http://localhost:8000/docs`：
   - 创建一个用户（`POST /users`）和两条任务（`POST /tasks`）。
   - 执行 `docker compose restart api`（甚至 `docker compose down && docker compose up -d`，注意不带 `-v`）。
   - 再次调用 `GET /tasks`，确认之前写入的数据**仍然完整存在**（证明数据卷持久化生效！）。

### 步骤 3：补齐并运行至少 15 个自动化测试用例
检查你的 `tests/` 目录，确保 `pytest` 至少包含 **15 个有意义的测试用例**（推荐覆盖清单）：
- **用户模块（3–4 个）**：创建用户成功、重复用户名/邮箱返回 400/409、查询用户详情、查询不存在用户返回 404。
- **任务 CRUD（6–7 个）**：创建任务成功、空标题/非法优先级参数校验返回 422、查询任务列表、按 `status` 过滤及分页、查询单条任务、更新任务、删除任务、查询/更新/删除不存在任务返回 404。
- **关系与事务（3–4 个）**：给不存在的 `user_id` 创建任务被拒绝、按用户查询其关联任务列表、事务中途异常回滚不留脏数据。
- **健康检查（1 个）**：`GET /health` 返回 200（可顺带验证数据库连接正常）。

### 步骤 4：整理部署文档（更新项目 `README.md`）
在你的 Task Management API 仓库 `README.md` 中新增“快速启动（Docker Compose）”章节，至少包含：
1. 环境要求（Docker Desktop）。
2. 复制环境变量：`cp .env.example .env`。
3. 一键启动命令：`docker compose up --build`。
4. 访问地址（Swagger UI：`http://localhost:8000/docs`）。
5. 如何运行测试与如何停止/清空环境。

### 步骤 5：完成周复盘
回到上一级目录填写 [`../week_review.md`](../week_review.md)，逐项核对第 5 周的 6 条验收标准。

---

## 三、常见坑与排错指南

1. **`api` 启动比 `db` 快，第一次启动时报错退出**
   - **原因**：未配置 `healthcheck` 和 `depends_on: { db: { condition: service_healthy } }`。
   - **修复**：补全 `healthcheck` 后重新运行 `docker compose up --build`。
2. **`DATABASE_URL` 里的主机名仍然写着 `localhost` 而不是 `db`**
   - **症状**：在 Compose 里启动 `api` 后连不上 PostgreSQL，报 `connection to server at "localhost" (127.0.0.1), port 5432 failed`。
   - **修复**：容器内连同 Compose 里的数据库，主机名必须写成 Compose 服务名（如 `db`），且端口写容器内端口 `5432`（即使宿主机映射改成了 `5433:5432`，容器内网互联依然是 `db:5432`！）。
3. **修改了 `.env` 里的 `POSTGRES_PASSWORD`，但重启后依然报密码错误**
   - **原因**：PostgreSQL 官方镜像**只在数据卷为空时**才会读取 `POSTGRES_USER / POSTGRES_PASSWORD / POSTGRES_DB` 初始化数据库！旧数据卷里的密码不会被覆盖。
   - **修复**：开发环境执行 `docker compose down -v` 删除旧数据卷，再 `docker compose up -d` 重新初始化。
4. **把 `.env` 提交到了 GitHub**
   - **风险**：泄露密码或 API Key（后续接 OpenAI/LLM API Key 时更是严重安全事故）。
   - **修复**：只提交 `.env.example`（不含真实密钥的占位模板），确保 `.env` 写在 `.gitignore` 中。
5. **宿主机 5432 端口已被昨天的独立 `pg-study` 容器占用**
   - **修复**：先执行 `docker stop pg-study && docker rm pg-study` 清理旧容器，或者在 `docker-compose.yml` 中把 `db` 的宿主机映射改为 `5433:5432`（容器内部 `api` 连 `db:5432` 无需改动）。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 在 Docker Compose 中，`api` 容器连接 `db` 容器时为什么可以直接写 `db:5432` 而不用写 IP 地址？如果 `db` 的 `ports` 写成了 `"5433:5432"`，`api` 连接串里的端口应该写 `5432` 还是 `5433`？
2. 仅写 `depends_on: [db]` 和配合 `healthcheck` + `condition: service_healthy` 有什么区别？
3. `docker compose down` 和 `docker compose down -v` 的区别是什么？生产环境误敲了 `-v` 会发生什么？
4. 为什么修改 `.env` 中的 `POSTGRES_PASSWORD` 后，直接 `docker compose restart db` 密码不会生效？
5. 请从头到尾口述一遍：当一个新同事克隆了你的 GitHub 仓库后，如何只用一条核心命令把整套 FastAPI + PostgreSQL 环境跑起来？

---

## 五、延伸阅读

- Docker Compose 官方总览：<https://docs.docker.com/compose/>
- Compose 控制服务启动顺序（`depends_on` + `healthcheck`）：<https://docs.docker.com/compose/how-tos/startup-order/>
- Compose 环境变量使用指南：<https://docs.docker.com/compose/how-tos/environment-variables/set-environment-variables/>
