# 第 4 周验收核对清单（Day 28）

> 请在 2026 年 12 月 20 日逐项实际运行验证后再打勾。如发现未达标项，请先补齐再进入第 5 周。

---

## 1. 服务启动与 OpenAPI 文档

- [ ] 能在终端使用 `uvicorn` 正常启动任务管理 FastAPI 服务，启动日志无报错或弃用警告。
- [ ] 浏览器访问 `/health` 返回 `200 OK` 及健康状态 JSON。
- [ ] 浏览器访问 `/docs`（Swagger UI）正常渲染，所有接口按 `tags` 分组清晰，包含 Request/Response Schema 说明。
- [ ] 浏览器访问 `/openapi.json` 可正常获取完整的 OpenAPI JSON 文档。

## 2. 完整 CRUD 与 REST 规范

- [ ] `POST /api/v1/tasks` 创建任务成功并返回 `201 Created`（含后端生成的 `id`、`created_at`、`updated_at`）。
- [ ] `GET /api/v1/tasks` 支持状态/优先级筛选与 `limit`/`offset` 分页，空列表返回 `200 OK` 而非 `404`。
- [ ] `GET /api/v1/tasks/{task_id}` 正常返回单条任务，不存在的 ID 返回 `404 Not Found`。
- [ ] `PATCH` / `PUT /api/v1/tasks/{task_id}` 正确更新任务并刷新 `updated_at`，部分更新不会误清空未传字段。
- [ ] `DELETE /api/v1/tasks/{task_id}` 删除成功返回 `204 No Content`（无响应体），再次查询返回 `404`。

## 3. Pydantic v2 数据验证

- [ ] Request Model（创建/更新）与 Response Model（单条/列表）职责分离。
- [ ] 使用了 Pydantic v2 语法（`ConfigDict`、`Field`、`model_dump`、`@field_validator`）。
- [ ] 非法输入（空标题、非法枚举、未知多余字段、越界分页参数、非法路径 ID）均能稳定返回 `422 Unprocessable Entity`。
- [ ] 配置 `response_model` 后，不会泄露服务端内部字段。

## 4. 依赖注入与异步

- [ ] 使用 `Depends()` 抽取了公共依赖（仓库依赖、分页参数、API Key 鉴权）。
- [ ] 使用 `lifespan` 管理服务启动与关闭生命周期（未再使用已弃用的 `@app.on_event`）。
- [ ] 至少实现了 1 个 `async def` 异步接口，且确认内部无同步阻塞调用（用并发测试验证非阻塞特性）。

## 5. 自动化测试与冒烟测试

- [ ] `pytest -v` 运行通过**至少 10 个** API 自动化测试用例，无跳过、无失败。
- [ ] 测试用例使用了 `TestClient` 和测试隔离（`dependency_overrides`），重复运行结果 100% 稳定。
- [ ] 运行 Day 28 的 `exercise.py` 对本地运行的 FastAPI 服务执行端到端冒烟测试，所有检查项均 `PASS`。

## 6. 概念口述与 GitHub 提交

- [ ] 已能脱稿清晰讲出一次完整的 HTTP 请求从客户端到 FastAPI 再返回响应的处理全流程。
- [ ] 已填写 [week_review.md](../week_review.md) 中的每周进度表与复盘反思。
- [ ] 已检查 `git status`，确认无无关缓存/虚拟环境文件，并将第 4 周代码推送到 GitHub 远程仓库。
