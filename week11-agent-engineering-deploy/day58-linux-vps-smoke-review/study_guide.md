# Day 58｜2 月 12 日：Linux VPS 上线部署与健康冒烟验收

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 83｜2 月 13 日：Linux VPS 部署

> **所属周**：第 12 周 · Agent 工程化与部署
> **日期**：2027 年 2 月 13 日（周六）
> **当天应掌握**：
> - 熟练掌握部署排错高频 Linux 命令（SSH、文件权限、端口/进程检查、日志查看）。
> - 能独立在 **Debian VPS** 上完成 Docker + Docker Compose 环境搭建、代码拉取、`.env` 安全配置与服务启动。
> - 能通过公网访问测试接口，配置基础防火墙与反向代理思路，并编写清晰的部署说明文档。

---

## 今日时间表

| 时间段 | 学习内容 | 产出目标 |
|---|---|---|
| 09:00–10:00 | Linux 常用命令、SSH 密钥登录与安全、进程与端口检查、日志排查工具 | 掌握后端工程师必备的 Linux 排错"三板斧" |
| 10:15–12:15 | 登录 Debian VPS，安装 Docker Compose，部署代码与 `.env`，启动服务栈 | VPS 上成功拉起 FastAPI + Postgres + Redis |
| 14:00–14:45 | 测试远程公网访问（`curl` / 浏览器 `/docs` & `/health`），演练日志查看与排错 | 确认外网可访问且服务无隐性报错 |
| 14:45–15:15 | 完善部署脚本 `deploy_debian_vps.sh` 与 `vps_deploy_runbook.md` 运维手册 | 完成部署说明、`notes.md` 与 Git Commit |

---

## 一、核心知识精讲

### 1. SSH 登录与基础安全加固

不要每天输入复杂密码登录服务器，推荐使用 **SSH 密钥对（Ed25519）**：

```bash
# 1. 在本地电脑生成密钥对（若已有可跳过）
ssh-keygen -t ed25519 -C "your_email@example.com"

# 2. 将公钥拷贝到 Debian VPS 的部署用户（例如 deploy）
ssh-copy-id deploy@<VPS_IP>

# 3. 本地 ~/.ssh/config 配置别名后，只需 ssh agent-vps 即可一键登录
# Host agent-vps
#     HostName <VPS_IP>
#     User deploy
#     IdentityFile ~/.ssh/id_ed25519
```

上线 VPS 前必做的 3 件安全基线：
1. **使用非 root 普通用户**（加入 `sudo` 和 `docker` 组）日常操作。
2. **启用 UFW 防火墙**：仅放行必需端口（`22/tcp` SSH、`80/tcp` HTTP、`443/tcp` HTTPS，或临时测试的 `8000/tcp`），**严禁对公网开放 5432（PostgreSQL）和 6379（Redis）**！
3. **保护 `.env` 权限**：`chmod 600 .env`，只允许属主读写。

### 2. 后端排错必备 Linux 命令速查

| 排查问题 | 常用命令 | 说明 |
|---|---|---|
| 看磁盘是不是满了 | `df -h` / `du -sh *` | Docker 镜像/日志占满磁盘会导致 Postgres 和服务直接崩溃 |
| 看内存与 CPU 负载 | `free -h` / `htop` / `docker stats` | 检查是否因内存不足触发 OOM Killer 杀进程 |
| 看端口是谁在监听 | `sudo ss -tulpn` | 确认 `8000`/`80`/`443` 是监听 `0.0.0.0` 还是仅 `127.0.0.1` |
| 看运行中进程 | `ps aux \| grep uvicorn` | 检查进程是否存活 |
| 看容器实时日志 | `docker compose logs -f --tail=100 api` | 第一时间定位 Python 异常堆栈 |
| 看系统服务日志 | `sudo journalctl -u nginx -n 50 --no-pager` | 排查 Nginx / Docker / systemd 守护进程问题 |
| 按关键词搜日志 | `docker compose logs api \| grep -iE "error\|traceback\|timeout"` | 快速筛选错误行 |

### 3. 服务托管方式：`docker compose`（`restart: unless-stopped`）vs `systemd`

- **容器化部署（推荐主路线）**：只要 Docker 守护进程设置了开机自启（`sudo systemctl enable docker`），并且 `docker-compose.yml` 中所有服务配置了 `restart: unless-stopped`，VPS 重启后所有容器会自动拉起，维护成本最低。
- **裸机 / `systemd` 托管（了解对比）**：如果不用 Docker 而在 Linux 直接跑 `uvicorn`，千万不要用 `python main.py &`（断开 SSH 会话进程就被杀掉！），而应该写成 `/etc/systemd/system/research-agent.service` 交给 `systemd` 管理（自动拉起、日志归入 `journalctl`）。

### 4. Nginx 反向代理 + HTTPS 简介（加分项）

直接把 `uvicorn:8000` 裸露在公网虽然能跑通，但标准生产架构是在前面加一层 **Nginx**：

```text
用户浏览器 / 客户端
   │  HTTPS (443) / HTTP (80)
   ▼
Nginx 反向代理（TLS 证书、超时配置、流式输出关闭缓冲、隐藏内部端口）
   │  HTTP (127.0.0.1:8000)
   ▼
FastAPI 容器 ──► PostgreSQL 容器 + Redis 容器
```

> **AI Agent 专属提醒**：如果你的 FastAPI 提供 **SSE 流式输出（Streaming）**，Nginx 反向代理配置里必须加上 `proxy_buffering off;` 和较大的 `proxy_read_timeout 120s;`，否则流式响应会被 Nginx 攒成一整块，或者 Agent 思考超过 60 秒就被 Nginx 返回 `504 Gateway Timeout`！

### 5. 线上排错"四步定位法"

当远程访问 `http://<VPS_IP>:8000/health` 不通时，按从内到外顺序排查，5 分钟内必能定位：

1. **查容器自身**：`docker compose ps` 看是不是 `Restarting` / `Exit 1`；立刻看 `docker compose logs --tail=80 api`。
2. **查 VPS 本机回环**：在 VPS 内执行 `curl -i http://127.0.0.1:8000/health`。如果本机通、外网不通，说明代码没问题，一定是**端口映射 / 防火墙 / 云厂商安全组**的问题！
3. **查监听地址与防火墙**：`sudo ss -tulpn | grep 8000` 确认监听 `0.0.0.0:8000`（或由 Nginx 监听 `0.0.0.0:80`）；`sudo ufw status` 确认端口已放行；同时检查**云服务商网页控制台的安全组（Security Group / Firewall）**！
4. **查容器间依赖**：如果 `/health` 返回 503，看报错是连不上 Postgres 还是 Redis，检查 `.env` 与 `docker compose config` 输出。

---

## 二、动手练习说明

本目录包含两个实操模板：
1. 部署脚本脚手架：[deploy_debian_vps.sh.template](./deploy_debian_vps.sh.template)
2. 完整运维部署手册：[vps_deploy_runbook.md](./vps_deploy_runbook.md)

### 任务要求

1. **按 `vps_deploy_runbook.md` 在 Debian VPS 上完成一次真实部署**（如果暂时没有可用的公网 VPS，也可以先在本地 Debian 虚拟机 / WSL2 Debian 中完整演练全部命令，拿到 VPS 后直接复现）：
   - 完成用户与防火墙基础检查；
   - 安装 Docker Engine 与 Docker Compose 插件；
   - 克隆你的项目仓库，在服务器上创建 `.env` 并设置 `chmod 600 .env`；
   - 启动 `docker compose up -d --build`。
2. **补全 `deploy_debian_vps.sh.template`**（重命名为 `deploy_debian_vps.sh`）：
   - 补全脚本中的所有 `# TODO`：检查 `docker` 与 `.env` 是否存在、拉取最新代码、构建并无缝重启 Compose 栈、循环等待 `/health` 返回 200、清理悬空旧镜像（`docker image prune -f`）。
   - 注意确保脚本行尾符为 `LF`，并赋予可执行权限 `chmod +x deploy_debian_vps.sh`。
3. **远程验证与日志演练**：
   - 从本地电脑用 `curl http://<VPS_IP>:8000/health`（或域名）验证响应；
   - 故意在测试中触发一次异常请求（如非法参数 422 或不存在任务 404），在 VPS 上用 `docker compose logs` 精准找到对应日志行。
4. **填写 `vps_deploy_runbook.md` 中的部署验收记录**，把这份文档整理成你项目仓库里专业、可复现的 `DEPLOYMENT.md`。

---

## 三、常见坑与排错指南

1. **云厂商安全组 + 系统 UFW 双层防火墙只开了一层**
   - *现象*：VPS 本机 `curl 127.0.0.1:8000/health` 正常，UFW 也放行了，但外网一直超时无响应。
   - *排查*：去云厂商控制台（如阿里云/腾讯云/Hetzner/DigitalOcean/Vultr）检查**入站规则（Inbound Rules）**是否放行了对应端口。
2. **在 VPS 上直接 `sudo ufw enable` 忘了先放行 SSH 22 端口**
   - *惨痛后果*：直接把自己锁在服务器外面！
   - *铁律*：启用 UFW 之前，**第一条命令永远是 `sudo ufw allow OpenSSH`（或你的自定义 SSH 端口）**！
3. **小内存 VPS（1GB–2GB RAM）构建镜像或跑容器时 OOM 卡死**
   - *排查*：`dmesg -T | grep -i oom` 或 `free -h`。
   - *缓解*：为小内存 Debian VPS 配置 2GB Swap 空间，并在 `docker-compose.yml` 中限制 Redis 最大内存（`--maxmemory 128mb`）与 Uvicorn worker 数量（`--workers 1` 或 `2`）。
4. **忘记关闭终端直接裸跑 `uvicorn`，SSH 断开后服务就挂了**
   - *解决*：永远用 `docker compose up -d`（后台守护）或 `systemd` 托管服务，不要在前台终端直接挂着跑生产服务。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 当你把项目部署到 Debian VPS 后，外网访问 `http://<IP>:8000/health` 超时，你会按哪几个步骤从内到外快速排查？
2. 为什么说启用 UFW 防火墙前必须先放行 SSH 端口？为什么数据库 5432 和 Redis 6379 不应该对公网放行？
3. 在 Nginx 反向代理 AI Agent 接口时，为什么常常需要配置 `proxy_read_timeout` 和 `proxy_buffering off`？
4. 如何查看一个正在运行的 Docker 容器的最近 100 行实时日志、内存/CPU 占用以及磁盘空间使用情况？
5. Bash 部署脚本开头为什么要写 `set -euo pipefail`？它能防止什么线上事故？

---

## 五、延伸阅读

- Docker 官方 Debian 安装指南：https://docs.docker.com/engine/install/debian/
- Debian 官方 UFW 防火墙说明：https://wiki.debian.org/Uncomplicated%20Firewall%20%28ufw%29
- Nginx 反向代理与超时配置文档：https://nginx.org/en/docs/http/ngx_http_proxy_module.html
- FastAPI 官方部署概念指南：https://fastapi.tiangolo.com/deployment/concepts/

---

## 模块 2：Day 84｜2 月 14 日：第十二周验收

> **所属周**：第 12 周 · Agent 工程化与部署
> **日期**：2027 年 2 月 14 日（周日）
> **当天目标**：
> - 从零冷启动完整部署一次系统，证明部署流程可复现、不依赖手工黑魔法。
> - 端到端验证 Agent、PostgreSQL、Redis、限流重试、工具权限与日志排错全链路。
> - 完成第 12 周 6 条硬验收标准、完善项目部署文档，并填写 [week_review.md](../week_review.md)。

---

## 今日时间表

| 时间段 | 学习内容 | 产出目标 |
|---|---|---|
| 09:00–10:00 | 检查当前本地与 VPS 服务运行状态、磁盘/内存、容器日志与 `.env` 安全 | 盘点所有待修复细节 |
| 10:15–12:15 | 执行一次"从零冷启动"完整部署（清旧容器 -> `docker compose up -d --build` -> 迁移/初始化） | 证明系统可 10 分钟内从头拉起 |
| 14:00–14:45 | 补全并运行 `health_smoke_test.py`，端到端测试 Agent、数据库、Redis、限流与安全边界 | 全部冒烟测试项 PASS |
| 14:45–15:15 | 整理项目部署文档（`DEPLOYMENT.md`），逐项勾选 `acceptance_checklist.md` 与 `week_review.md` | 完成周复盘并推送 GitHub |

---

## 一、核心知识精讲：如何像成熟后端工程师一样做上线验收？

### 1. 为什么一定要做"从零冷启动部署"？

很多初学者本地跑通是因为"三个月前顺手装过某个全局包"或"手动往数据库建过一张表"，换一台干净服务器就瞬间全崩。

真正的部署验收标准是 **Reproducibility（可复现性）**：
- 在一个干净目录重新 `git clone` 仓库；
- 复制 `.env.example` 填写 `.env`；
- 执行 `docker compose up -d --build`；
- 不靠任何手工改容器内部文件，所有服务自动变成 `healthy` 且接口可用。

### 2. 设计一个高质量的 `/health` 端点（Liveness vs Readiness）

不要把 `/health` 只写成 `return {"status": "ok"}`！那只能说明 Python 进程活着（Liveness），不能说明数据库和 Redis 正常（Readiness）。

推荐的健康检查返回结构：

```python
# 概念示例（FastAPI 路由）
from fastapi import FastAPI, Response, status

app = FastAPI()


@app.get("/health")
async def health_check(response: Response) -> dict:
    db_ok = await check_postgres()   # 执行 SELECT 1
    redis_ok = await check_redis()   # 执行 PING
    all_ok = db_ok and redis_ok
    if not all_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ok" if all_ok else "degraded",
        "dependencies": {
            "postgres": "up" if db_ok else "down",
            "redis": "up" if redis_ok else "down",
        },
    }
```

### 3. 冒烟测试（Smoke Test）应该测什么？

"冒烟测试"源自硬件测试——通电后先看机器冒不冒烟。对你的 Research Agent 线上服务来说，每次部署完成后 30 秒内跑一遍自动化冒烟脚本，能瞬间确认主链路没断：

1. **服务存活与依赖检查**：`GET /health` 返回 200 且 `postgres == "up"`、`redis == "up"`。
2. **缓存层检查**：Redis 可连接、可写入带 TTL 的探针 Key 并正确读出、清理。
3. **持久化层检查**：通过 API 创建一条测试任务（或直接探活数据库），重启容器后记录依然可查询。
4. **安全护栏负向测试**：发送明显非法输入（空字符串 / 超长输入 / 越权路径参数），确认接口返回 `400/422/403` 而非 `500` 堆栈泄露。
5. **限流/并发与核心 Agent 链路检查**：验证短时批量请求触发限流或稳定返回，且至少完成一次最小 Agent 查询（可用测试模式/低成本模型控制费用）。

### 4. 故障演练：故意弄坏一次，验证你的排错能力

本周验收标准包含 **"能通过日志排查基础问题"**。今天强烈建议主动做 2 个 5 分钟小演练：
- **演练 A（模拟 Redis 短暂中断）**：执行 `docker compose stop redis`，再次请求 `/health` 和搜索接口，观察 `/health` 是否如实反映 Redis 状态、日志是否有清晰报错、主业务是否能降级不崩溃；测完后执行 `docker compose start redis` 恢复。
- **演练 B（模拟配置缺失）**：在测试副本里故意漏配一个必需环境变量，运行 `docker compose config` 和 `docker compose logs api`，体会如何 10 秒内从日志定位缺失字段。

---

## 二、动手练习说明

本目录为你准备了两个验收文件：
1. 自动化冒烟测试脚手架：[health_smoke_test.py](./health_smoke_test.py)
2. 第 12 周验收总清单：[acceptance_checklist.md](./acceptance_checklist.md)

### 任务要求

1. **补全 `health_smoke_test.py` 中的所有 `# TODO`**：
   - `check_http_health(base_url, timeout)`：请求 `{base_url}/health`，验证 HTTP 200 及 JSON 结构，记录响应延迟（ms）。
   - `check_openapi_docs(base_url, timeout)`：验证 `{base_url}/openapi.json` 可正常返回且包含预期路由路径。
   - `check_redis_roundtrip(redis_url)`：若配置了 `REDIS_URL`（本地直连或 SSH 隧道），写入一个带 10s TTL 的探针 Key、读回校验一致后立刻删除。
   - `check_invalid_input_guard(base_url, endpoint)`：向 Agent 接口发送非法/空负载，确认服务端返回 `400/403/422` 而不是 `500` 崩溃，且响应中不包含 `Traceback` 或 `sk-` 密钥信息。
   - `check_agent_smoke_task(base_url, endpoint)`（可选开关 `--run-agent`）：提交一个轻量级测试查询，验证接口返回预期 JSON 字段且在超时预算内完成。
   - 汇总打印所有测试项的 `PASS / FAIL / SKIP` 表格，有任何 `FAIL` 时以非零退出码（`sys.exit(1)`）退出（这样未来可直接接入 CI/CD！）。
2. **运行冒烟测试指向你的本地 Compose 与 Debian VPS**：
   ```bash
   # 测本地 Docker Compose
   python health_smoke_test.py --base-url http://127.0.0.1:8000

   # 测 Debian VPS 远程部署
   python health_smoke_test.py --base-url http://<你的VPS_IP>:8000
   ```
3. **逐项填写 [acceptance_checklist.md](./acceptance_checklist.md) 和本周复盘 [week_review.md](../week_review.md)**。

---

## 三、常见坑与排错指南

1. **在验收脚本里硬编码 `http://127.0.0.1:8000`，无法复用到 VPS**
   - *解决*：通过命令行参数 `--base-url` 或环境变量 `SMOKE_BASE_URL` 注入，同一套脚本既能测本地也能测线上。
2. **线上测试产生一堆垃圾数据污染数据库/Redis**
   - *解决*：探针 Key 使用固定前缀（如 `smoke_test:...`）并设置短 TTL + 测完立即 `DELETE`；数据库测试数据使用可识别前缀或专用测试标志。
3. **冒烟测试失败了却依然返回退出码 0**
   - *后果*：放进部署脚本或 GitHub Actions 时会被误判为"部署成功"。
   - *解决*：只要有任意 `FAIL` 项，脚本必须 `raise SystemExit(1)`。
4. **只验证了代码能跑，忘了核对 Git 仓库文档与清洁度**
   - *检查*：确认 `git status` 干净、`.env` 未被跟踪、项目根 `README.md` 已补充 Docker Compose 启动说明与环境变量表。

---

## 四、自测问答（模拟面试快问快答）

1. 请用 2 分钟介绍：你的 Research Agent 是如何通过 Docker Compose 和 Linux VPS 部署上线的？包含哪些组件、彼此如何通信？
2. 线上运行中，如果外部搜索 API 频繁报 429 或超时，你的系统做了哪些保护措施防止整体不可用？
3. 如果某天线上服务突然无法访问，请完整描述你从收到告警到定位根因的排查步骤与用到的 Linux/Docker 命令。
4. 你的项目引入了 Redis，具体用来解决什么问题？如果 Redis 重启数据清空了，会影响已生成的历史研究报告吗？
5. 在 Agent 工程化落地中，你做了哪些安全防护措施？为什么这些防护必须写在后端代码里而不是只写在 Prompt 里？

---

## 五、延伸阅读与下周预告

- FastAPI 生产部署检查清单：https://fastapi.tiangolo.com/deployment/concepts/
- The Twelve-Factor App（云原生后端 12 要素，重点读 III Config、XI Logs）：https://12factor.net/zh_cn/
- **下周预告（第 13 周：Research Agent 项目完善）**：下周进入第五阶段，我们将把前 12 周打磨好的所有模块（Planner、RAG、搜索工具、LangGraph、PostgreSQL/Redis、评估报告、Docker 部署）整合成一份简历级、可演示的完整 GitHub 代表作！
