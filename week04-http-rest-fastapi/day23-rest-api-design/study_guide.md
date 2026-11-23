# Day 23｜12 月 15 日：REST API 设计

## 当天应掌握

- 能解释 REST（Representational State Transfer）的核心思想、Resource（资源）与 Endpoint（端点）的含义。
- 能按照 RESTful 规范设计一套结构清晰、语义一致的 CRUD API 路径、HTTP 方法与状态码。
- 能明确定义每个接口的输入参数（Path / Query / Header / Body）、成功响应结构与统一错误响应格式。
- 能独立完成一份可供前后端协作或后续编码直接落地的《任务管理（Task Manager）API 接口设计文档》。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 学习 REST 基本思想、Resource（资源抽象）与 API Endpoint 概念 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 掌握路径命名规范、状态码选择、请求参数与统一响应/错误格式，独立填写 `api_spec_template.md` |
| 14:00–14:45 | 45 分钟 | 完善任务管理 API 接口文档：补全 JSON 示例、分页/筛选、边界条件和错误响应 |
| 14:45–15:15 | 30 分钟 | 使用"接口评审清单"逐条自查设计是否合理，填写 `notes.md`，完成 Git Commit |

---

## 核心知识精讲

### 1. REST 的核心思想：围绕"资源"而非"动作"

在早期 RPC 风格接口中，路径常常是动词：
- `POST /createTask`
- `GET /getTaskById?id=1`
- `POST /deleteTask`

而在 **RESTful API** 中，我们把系统中的核心业务实体抽象为 **Resource（资源）**，例如"任务（tasks）"、"用户（users）"、"研究报告（reports）"：
- **URL 路径只用名词（通常用复数）表示资源**；
- **HTTP 方法表示对资源的动作（Verb）**；
- **HTTP 状态码表示执行结果**。

对比一下，你会立刻感受到 REST 的清晰与统一：

| 业务意图 | 不推荐（动词混用） | 推荐（RESTful） | HTTP 状态码 |
|---|---|---|---|
| 获取任务列表 | `GET /getAllTasks` | `GET /api/v1/tasks` | `200 OK` |
| 创建新任务 | `POST /addTask` | `POST /api/v1/tasks` | `201 Created` |
| 查看单条任务 | `GET /taskInfo?id=5` | `GET /api/v1/tasks/5` | `200 OK` / `404 Not Found` |
| 全量更新任务 | `POST /updateTask/5` | `PUT /api/v1/tasks/5` | `200 OK` / `404 Not Found` |
| 部分更新状态 | `POST /markTaskDone` | `PATCH /api/v1/tasks/5` | `200 OK` / `404 Not Found` |
| 删除任务 | `GET /deleteTask?id=5` | `DELETE /api/v1/tasks/5` | `204 No Content` / `404 Not Found` |

### 2. API 路径与参数设计规范

1. **命名风格统一**：
   - URL 路径全部小写，多词使用短横线 `kebab-case`（如 `/research-tasks`），避免大小写混用和尾部多余斜杠。
   - JSON 字段名在 Python/FastAPI 后端生态中常用 `snake_case`（如 `created_at`、`due_date`），同一套 API 内保持绝对一致。
2. **版本控制（Versioning）**：
   - 在路径前缀加上 `/api/v1/...`，这样未来升级不兼容字段时可以平滑推出 `/api/v2/...`，不破坏旧客户端。
3. **Path Parameter vs Query Parameter 怎么选？**
   - **Path Parameter（路径参数）**：用来唯一标识一个资源，是**必填**的。例如 `/api/v1/tasks/{task_id}`。
   - **Query Parameter（查询参数）**：用来对集合进行**筛选、排序、分页、搜索**，通常是**可选**的。例如：
     `GET /api/v1/tasks?status=todo&priority=high&sort_by=created_at&limit=20&offset=0`
4. **嵌套资源不要超过两层**：
   - 合理：`GET /api/v1/tasks/{task_id}/comments`（某条任务下的评论）。
   - 过度嵌套（避免）：`/users/{uid}/projects/{pid}/tasks/{tid}/comments/{cid}` -> 超过两层会让 URL 难以维护，通常直接平铺为 `/comments/{cid}`。

### 3. 状态码设计速查（后端契约）

不要让所有接口无论成功失败都返回 `200 OK`！正确使用状态码能让客户端、浏览器、网关、监控告警系统自动理解结果：

- `200 OK`：`GET`、`PUT`、`PATCH` 成功并返回响应体。
- `201 Created`：`POST` 创建新资源成功（建议在响应体返回创建后的完整对象，含后端生成的 `id` 和 `created_at`）。
- `204 No Content`：`DELETE` 成功且不返回 Body（注意：`204` 响应**不能**带 JSON body）。
- `400 Bad Request`：请求语法错误或业务前置条件不满足（例如重复提交非法状态流转）。
- `401 Unauthorized`：缺少或无效的认证凭证（API Key / Token）。
- `403 Forbidden`：已认证，但无权访问或修改该资源。
- `404 Not Found`：路径对应的资源 ID 不存在。
- `409 Conflict`：资源状态冲突（例如唯一标题/邮箱已存在）。
- `422 Unprocessable Entity`：请求是合法 JSON，但字段类型、范围或业务规则校验未通过（FastAPI 默认校验错误码）。
- `500 Internal Server Error`：服务端未预期异常（切记**不要**在生产环境把堆栈直接暴露给客户端）。

### 4. 请求体与响应体设计原则

以一个"读书笔记"资源为例，展示**输入模型、输出模型与错误响应分离**的设计思想（注意这不是今天的任务管理答案，而是参考范式）：

```json
// POST /api/v1/notes 请求体（只让客户端传它应该决定的字段）
{
  "title": "REST 设计原则",
  "content": "使用名词复数表示资源，使用 HTTP 方法表达动作",
  "tags": ["backend", "http"]
}

// 201 Created 响应体（由服务端补全 id、时间戳等只读字段）
{
  "id": 12,
  "title": "REST 设计原则",
  "content": "使用名词复数表示资源，使用 HTTP 方法表达动作",
  "tags": ["backend", "http"],
  "created_at": "2026-12-15T10:30:00Z",
  "updated_at": "2026-12-15T10:30:00Z"
}

// 列表查询 GET /api/v1/notes?limit=10&offset=0 响应体（带分页元数据，比裸数组更易扩展）
{
  "items": [ ... ],
  "total": 42,
  "limit": 10,
  "offset": 0
}

// 统一错误响应结构（与 FastAPI HTTPException / 自定义错误结构对齐）
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "Note with id=999 does not exist",
    "details": null
  }
}
```

> **为什么列表响应建议返回 `{"items": [...], "total": ...}` 而不是直接返回 `[...]`？**
> 一旦未来需要支持分页（前端要知道总共有多少条以便渲染页码），把裸数组 `[...]` 改成对象 `{...}` 是一个**破坏性变更（Breaking Change）**；从第一天起使用对象包装，后续增加 `total`、`next_cursor` 都能向后兼容。

---

## 动手练习说明

请打开本目录下的 [api_spec_template.md](./api_spec_template.md)，**独立设计**明天开始要编码实现的《任务管理（Task Manager）API 接口规范文档》。

### 设计背景与业务要求
你要为后续第 4–5 周持续迭代的 **Task Manager（任务管理）后端服务**编写完整接口文档，至少需要覆盖以下需求：
1. **核心资源字段设计**：一条任务（Task）包含哪些字段？哪些是用户创建时必填、哪些可选有默认值、哪些由服务端只读生成？（思考：`id`、`title`、`description`、`status`、`priority`、`tags`、`due_date`、`created_at`、`updated_at` 等）
2. **至少设计 6 个核心端点**：
   - 健康检查端点（例如 `GET /health`）
   - 创建任务
   - 获取任务列表（需支持按状态/优先级过滤、关键词搜索、分页参数 `limit` / `offset`）
   - 获取单条任务详情
   - 更新任务（思考并明确选择 `PUT` 还是 `PATCH`，或两者都支持的区别）
   - 删除任务
3. **每个接口必须写清楚**：HTTP 方法、URL 路径、Path/Query 参数表、请求 JSON 示例、成功状态码与响应 JSON 示例、可能的错误状态码与错误响应示例。
4. **完成文末的"接口合理性自检表"**，检查是否存在动词路径、状态码误用、字段命名不一致等问题。

> 特别提醒：今天设计好的文档将直接作为 **Day 24–28 编码与测试的蓝图**，写得越清晰，后面写 FastAPI 与 Pydantic 就越顺手！

---

## 常见坑与排错指南

1. **用 `GET` 接口执行删除或修改操作**
   - **危害**：`GET` 被浏览器、CDN、搜索引擎爬虫视为安全只读操作，可能被预加载或自动重试，造成数据意外删除。
   - **原则**：凡是会修改服务器状态的操作，必须使用 `POST` / `PUT` / `PATCH` / `DELETE`。
2. **让客户端传 `id` 或 `created_at` 等服务端字段**
   - **危害**：客户端可以伪造主键导致冲突，或者不同客户端时区混乱。
   - **原则**：创建接口的 Request Body 不接受 `id` 和时间戳，统一由后端生成并返回。
3. **混用全量更新（`PUT`）和部分更新（`PATCH`）语义**
   - **现象**：接口叫 `PUT /tasks/{id}`，但前端只传了 `{"status": "done"}`，结果后端把没传的 `description` 误清空为 `null`。
   - **原则**：明确约定：`PUT` 要求传完整可更新字段；只想改一两个字段时提供 `PATCH`，并且只更新客户端显式传入的字段（Pydantic 中用 `model_dump(exclude_unset=True)`）。
4. **忽略空列表与资源不存在的区别**
   - **区分**：查询任务列表 `GET /tasks?status=archived` 没查到数据，应返回 `200 OK` 和 `{"items": [], "total": 0}`，**不要**返回 `404`！只有查询单个确定资源 `GET /tasks/999` 找不到时才返回 `404 Not Found`。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么 REST 推荐 `DELETE /api/v1/tasks/42` 而不是 `POST /api/v1/deleteTask`？
2. `GET /api/v1/tasks?status=done` 返回空结果时应该用 `200` 还是 `404`？为什么？
3. 设计更新任务接口时，`PUT` 和 `PATCH` 在请求体字段要求上应该如何区分？
4. 为什么很多成熟 API 会在列表响应外包一层 `{"items": [...], "total": N}`，而不是直接返回 JSON 数组？
5. 在给前端写错误响应文档时，除了 HTTP 状态码，为什么还建议包含机器可读的 `code` 和人类可读的 `message`？

---

## 延伸阅读

- RESTful API 设计原则详解：https://restfulapi.net/resource-naming/
- Microsoft REST API Guidelines：https://github.com/microsoft/api-guidelines/blob/vNext/azure/Guidelines.md
- FastAPI 路径操作设计参考：https://fastapi.tiangolo.com/tutorial/first-steps/
