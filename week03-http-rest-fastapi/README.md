# 第 3 周：HTTP、REST API、Pydantic、pytest 与 FastAPI

- **所属阶段**：第二阶段：后端开发与数据库
- **学习周期**：2026.12.14—2026.12.18（Day 14 — Day 18，每周 5 天制）
- **本周目标**：掌握 Web 后端基本工作方式，能够独立设计、开发并测试符合规范的 REST API，完成一个可运行的**任务管理（Task Manager）API**服务。

---

## 本周为什么重要（与 AI Agent 的联系）

进入第二阶段后，我们不再只写命令行脚本，而是开始构建**可被网络调用的后端服务**。在后续的 AI Agent 项目中：
1. **调用 LLM / 外部工具**本质上就是发送 HTTP JSON 请求、处理状态码、超时与重试（Day 14）。
2. **暴露 Agent 服务给前端或其他系统**需要清晰规范的 REST API 接口（Day 14–15）。
3. **LLM 结构化输出（Structured Output）与 Function Calling 参数校验**大量依赖 Pydantic v2 模型（Day 16）。
4. **高并发调用大模型 API 与数据库会话注入**需要熟练掌握 FastAPI 的 `Depends()` 与 `async/await`（Day 17）。
5. **工程可维护性**离不开 `TestClient` 自动化接口测试与统一错误处理（Day 18）。

---

## 推荐学习资料

- **FastAPI 官方教程（必读，中文/英文均可）**：https://fastapi.tiangolo.com/tutorial/
- **MDN HTTP 指南（权威基础）**：https://developer.mozilla.org/en-US/docs/Web/HTTP
- **MDN HTTP 状态码参考**：https://developer.mozilla.org/en-US/docs/Web/HTTP/Status
- **Pydantic v2 官方文档**：https://docs.pydantic.dev/latest/
- **Python `requests` 官方文档**：https://requests.readthedocs.io/en/latest/
- **RESTful API 设计最佳实践（Microsoft / Zalando 参考）**：https://restfulapi.net/

### 环境准备（第 3 周依赖）

建议在虚拟环境中安装以下包：

```bash
pip install "fastapi[standard]" pydantic requests httpx pytest
```

> 说明：`fastapi[standard]` 会一并安装 `uvicorn`、`pydantic`、`httpx` 等常用组件，方便运行服务和 `TestClient` 测试。

---

## 每日学习导航

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日笔记 |
|---|---|---|---|---|---|
| Day 14 | 12 月 14 日 | HTTP 基础与 REST API 设计规范 | [study_guide.md](./day14-http-rest-basics/study_guide.md) | [api_spec_template.md](./day14-http-rest-basics/api_spec_template.md) / [exercise.py](./day14-http-rest-basics/exercise.py) | [notes.md](./day14-http-rest-basics/notes.md) |
| Day 15 | 12 月 15 日 | FastAPI 路由与任务 CRUD 实战 | [study_guide.md](./day15-fastapi-intro/study_guide.md) | [app.py](./day15-fastapi-intro/app.py) | [notes.md](./day15-fastapi-intro/notes.md) |
| Day 16 | 12 月 16 日 | 类型标注、Pydantic v2 与 FastAPI 数据验证 | [study_guide.md](./day16-typing-pydantic-validation/study_guide.md) | [app.py](./day16-typing-pydantic-validation/app.py) / [pydantic_basics_exercise.py](./day16-typing-pydantic-validation/pydantic_basics_exercise.py) / [schemas.py](./day16-typing-pydantic-validation/schemas.py) | [notes.md](./day16-typing-pydantic-validation/notes.md) |
| Day 17 | 12 月 17 日 | FastAPI 依赖注入与异步接口 | [study_guide.md](./day17-fastapi-di-async/study_guide.md) | [app.py](./day17-fastapi-di-async/app.py) | [notes.md](./day17-fastapi-di-async/notes.md) |
| Day 18 | 12 月 18 日 | pytest 单元测试、API 接口测试与本周验收 | [study_guide.md](./day18-pytest-api-testing/study_guide.md) | [acceptance_checklist.md](./day18-pytest-api-testing/acceptance_checklist.md) / [smoke_acceptance_exercise.py](./day18-pytest-api-testing/smoke_acceptance_exercise.py) / [task_service.py](./day18-pytest-api-testing/task_service.py) / [test_api.py](./day18-pytest-api-testing/test_api.py) / [test_task_service.py](./day18-pytest-api-testing/test_task_service.py) | [notes.md](./day18-pytest-api-testing/notes.md) |

---

## 本周验收标准（对应计划总纲）

周五收尾复盘时逐项核对，**全部打勾后再进入第 4 周（SQL、PostgreSQL 与 Docker）**：

- [ ] 能使用 `uvicorn` 或 `fastapi dev` 正常启动 FastAPI 服务，并访问 `/docs`（Swagger UI）。
- [ ] 实现完整的任务管理 CRUD 接口（创建、列表查询/过滤、单条查询、更新、删除）。
- [ ] 使用 Pydantic v2 模型校验请求体、路径/查询参数，并定义清晰的响应模型。
- [ ] 使用 `pytest` + `TestClient` 编写并运行通过**至少 10 个**覆盖正常与异常场景的 API 自动化测试。
- [ ] 能不看笔记、清晰口述一次完整的 HTTP 请求从客户端发出到 FastAPI 返回响应的处理过程。
- [ ] 已整理好接口文档，并将本周代码规范提交到 GitHub（详见 [week_review.md](./week_review.md)）。
