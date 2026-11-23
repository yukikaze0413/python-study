# Day 84｜2 月 14 日：第十二周验收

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
