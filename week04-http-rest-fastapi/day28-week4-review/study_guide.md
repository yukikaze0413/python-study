# Day 28｜12 月 20 日：第四周验收

## 当天应掌握（本周总验收目标）

今天是第 4 周的**周日验收与复盘日**。根据总计划原则：**如果没有达到本周的验收标准，不要为了赶进度而直接跳过薄弱知识点**。

到今天结束时，你必须能够独立确认以下 5 项硬指标全部达标：
1. **能运行 FastAPI 服务**：能用 `uvicorn` 正常启动任务管理 API 并访问 `/docs`（Swagger UI）。
2. **实现完整 CRUD**：创建、列表筛选分页、单条详情、更新、删除全部运行无误。
3. **使用 Pydantic 验证输入**：Request Model / Response Model 分离，非法输入稳定拦截为 `422`。
4. **至少 10 个 API 测试**：`pytest` 运行全部通过，覆盖正常流程、422、404、401 等场景。
5. **能解释一次完整的 HTTP 请求处理过程**：不看笔记，能像面试回答一样完整讲清客户端到 FastAPI 再回到客户端的全链路。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 逐个检查任务管理 API 的所有接口、状态码、Pydantic 模型、依赖注入与错误处理 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 完善最终版任务管理 API，完成本目录 `exercise.py` 端到端冒烟测试脚本并跑通真实运行中的服务 |
| 14:00–14:45 | 45 分钟 | 运行全量 `pytest` 测试套件、逐项检查 Swagger UI (`/docs`) 文档与 `acceptance_checklist.md` |
| 14:45–15:15 | 30 分钟 | 填写 `week_review.md` 与 `notes.md`，整理仓库并提交推送到 GitHub |

---

## 核心知识精讲：串起第 4 周全景（面试级口述模板）

本周最后一个验收标准是**"能解释一次完整的 HTTP 请求处理过程"**。下面为你梳理一条端到端的执行链路，**请理解它，然后合上页面用自己的话复述出来**：

```text
[1] Client (浏览器 / requests / httpx / 前端)
    │  构造 HTTP Request:
    │  POST /api/v1/tasks HTTP/1.1
    │  Headers: Content-Type: application/json, X-API-Key: dev-secret-key
    │  Body: {"title": "准备第5周 SQL", "priority": "high"}
    ▼
[2] 网络传输 (DNS 解析 -> TCP 三次握手 -> 若 HTTPS 则 TLS 握手)
    ▼
[3] ASGI Server (Uvicorn 监听 127.0.0.1:8000)
    │  解析原始字节流为 ASGI scope / receive / send 事件，交给 FastAPI(Starlette)
    ▼
[4] FastAPI 路由匹配 (Method + Path)
    │  匹配不到路径 -> 404 Not Found
    │  路径对但方法不对 -> 405 Method Not Allowed
    ▼
[5] 依赖注入解析 Depends()
    │  依次执行 verify_api_key (失败直接抛 401)、get_task_repo 等依赖
    ▼
[6] 参数提取与 Pydantic v2 校验
    │  解析 Path / Query / Header / JSON Body 并做类型转换与规则校验
    │  校验不通过 -> 自动返回 422 Unprocessable Entity（路由函数不执行）
    ▼
[7] 执行路由函数 (async def 在主事件循环 / def 在线程池)
    │  调用 Repository / Service 完成业务逻辑（读写存储）
    │  业务异常（如 ID 不存在）-> 抛出 HTTPException (404) 或自定义异常
    ▼
[8] 响应序列化与过滤 (response_model=TaskResponse)
    │  按响应模型校验并剔除内部敏感字段 -> 序列化为 JSON 字节流 + 状态码 201 + 响应头
    ▼
[9] Uvicorn 将 HTTP Response 报文发回给 Client，Client 解析状态码与 JSON Body
```

### 单元测试 (`TestClient`) vs 冒烟测试 (`exercise.py` 对真实运行服务发请求)

- **单元测试（Day 27 `TestClient`）**：在进程内模拟 ASGI 调用，极快、隔离度高，用来验证每个接口和边界逻辑。
- **端到端冒烟测试（Day 28 `exercise.py`）**：真正用 `uvicorn` 把服务跑在 `http://127.0.0.1:8000` 上，再用外部 HTTP 客户端（`requests`）按真实用户流程从头走到尾（健康检查 → 鉴权失败 → 校验失败 → 创建 → 查询 → 更新 → 异步分析 → 删除 → 404），验证网络端口、序列化、OpenAPI 文档和整体集成没有任何遗漏！

---

## 动手练习说明

今天的验收包含两项动手产出：

### 1. 端到端 API 冒烟测试脚本：[exercise.py](./exercise.py)
补全 `exercise.py` 中的 `# TODO`，使其能够对**真实启动在 `http://127.0.0.1:8000` 的任务管理 FastAPI 服务**执行自动化端到端验收：
1. `check_health_and_docs(base_url)`：验证 `GET /health` 返回 `200`，且 `GET /openapi.json` 返回合法 OpenAPI 规范 JSON（包含 `/api/v1/tasks` 路径）。
2. `check_auth_and_validation(base_url)`：验证不带 API Key 创建任务返回 `401`，非法请求体（如空标题）返回 `422`。
3. `check_full_crud_lifecycle(base_url, api_key)`：完整跑通 **POST(201) → GET列表(200) → GET单条(200) → PATCH(200) → DELETE(204) → 再次GET(404)**，每步断言状态码与关键字段。
4. `check_async_endpoint(base_url, api_key)`：创建临时任务并调用异步分析接口，验证返回 `200` 后清理该临时任务。
5. 运行脚本并打印清晰的逐项 PASS/FAIL 汇总报告：
   ```bash
   # 终端 1：启动你的最终版任务管理 API（例如 day26-fastapi-di-async/app.py）
   uvicorn app:app --host 127.0.0.1 --port 8000

   # 终端 2：运行 Day 28 端到端验收脚本
   python exercise.py
   ```

### 2. 完整验收核对与周复盘
1. 逐条勾选 [acceptance_checklist.md](./acceptance_checklist.md)。
2. 填写 [../week_review.md](../week_review.md) 中的本周进度表与深度复盘思考题。
3. 使用 `git status` 检查没有提交 `__pycache__`、`.pytest_cache`、`.venv` 等垃圾文件，然后执行规范的 Git Commit 并 `git push` 到 GitHub。

---

## 常见坑与排错指南

1. **运行 `exercise.py` 时报错 `ConnectionRefusedError` / `requests.exceptions.ConnectionError`**
   - **原因**：还没有在另一个终端启动 `uvicorn app:app --port 8000`，或者端口号不一致。
   - **解决**：先确认浏览器能打开 http://127.0.0.1:8000/health ，再运行 `exercise.py`。
2. **冒烟测试执行完后，仓库里残留了测试数据**
   - **最佳实践**：端到端测试脚本创建的资源尽量在测试结束后通过 `DELETE` 清理（可以使用 `try ... finally`），保持运行环境整洁。
3. **Git 提交前把 `.pytest_cache`、`__pycache__` 或临时密钥一起提交了**
   - **解决**：运行 `git status` 和 `git diff --staged` 仔细检查待提交文件列表，确认 `.gitignore` 正常工作。
4. **口述 HTTP 流程时只背术语，讲不出具体细节**
   - **自查方法**：拿一个具体请求举例，比如 `PATCH /api/v1/tasks/3` Body `{"status": "done"}`，一步步说出它在你的 `app.py` 里依次经过了哪几行代码！

---

## 自测问答（第 4 周模拟面试速查）

1. 请完整解释一次 `POST /api/v1/tasks` 请求从客户端发出到 FastAPI 返回 `201` 响应的全过程。
2. `PUT` 和 `PATCH` 有什么区别？在 FastAPI + Pydantic v2 中你如何优雅地实现 `PATCH`？
3. FastAPI 中 `def` 路由和 `async def` 路由各适用于什么场景？如果误在 `async def` 中调用同步阻塞库会带来什么后果？
4. 你在任务管理 API 中用到了哪些 `Depends()` 依赖？它们在单元测试中带来了什么好处？
5. 如果第 5 周要把现在的内存仓库换成 PostgreSQL 数据库，你的哪些文件需要改动，哪些层（路由签名、Pydantic 模型、测试用例）基本可以不动？

---

## 延伸阅读

- FastAPI Deployment 概念概览（理解 Uvicorn 与进程模型）：https://fastapi.tiangolo.com/deployment/concepts/
- FastAPI Larger Applications（多文件 `APIRouter` 拆分，第 5 周项目可用）：https://fastapi.tiangolo.com/tutorial/bigger-applications/
- OpenAPI 规范简介：https://swagger.io/specification/
