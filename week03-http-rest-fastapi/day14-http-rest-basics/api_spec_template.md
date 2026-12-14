# 任务管理（Task Manager）REST API 接口设计文档

> **填写说明**：本文件是 **Day 14（第 3 周）** 的 API 设计动手练习脚手架。请先阅读下方速查表，再根据今日所学的 REST 规范，将文档中所有 `<!-- TODO: ... -->` 与占位 JSON 补充完整，使其成为 **Day 15–18** FastAPI 编码与自动化测试的正式设计蓝图。
>
> **练习目标**：先写契约（Contract-First Design），再写代码。确保每个接口的路径、方法、状态码、请求/响应 Schema、分页与错误边界清晰无歧义。

- **服务名称**：Task Manager API
- **API 版本**：`v1`
- **Base URL**：`http://127.0.0.1:8000/api/v1`
- **数据格式**：请求体与响应体均使用 `application/json; charset=utf-8`
- **设计人**：<!-- TODO: 填写你的名字 -->
- **更新日期**：<!-- TODO: 填写完成日期，例如 2026-12-15 -->

---

## 0. RESTful API 设计核心规范速查表（填写参考）

### 0.1 HTTP 方法语义速查

| HTTP 方法 | 语义 | 是否安全（只读） | 是否幂等 | 允许请求体 | 典型路径示例 | 常见成功状态码 |
|---|---|---:|---:|---:|---|---:|
| `GET` | 查询资源列表或单条详情 | 是 | 是 | 否 | `/tasks`、`/tasks/{task_id}` | `200 OK` |
| `POST` | 创建新资源（或触发非幂等动作） | 否 | 否 | 是 | `/tasks` | `201 Created` |
| `PUT` | **全量替换**指定资源（未传字段可能被覆盖/重置） | 否 | 是 | 是 | `/tasks/{task_id}` | `200 OK` |
| `PATCH` | **部分更新**指定资源（仅修改传入字段） | 否 | 视实现 | 是 | `/tasks/{task_id}` | `200 OK` |
| `DELETE` | 删除指定资源 | 否 | 是（结果态） | 否 | `/tasks/{task_id}` | `204 No Content`（或 `200`） |

### 0.2 常见 HTTP 状态码与边界判定

| 状态码 | 含义 | 典型触发场景与易错点 |
|---:|---|---|
| `200 OK` | 请求成功并返回响应体 | 查询列表（**空列表也是 200，不是 404！**）、查询单条、更新成功 |
| `201 Created` | 资源创建成功 | `POST /tasks` 成功，响应体返回新创建的完整资源（含服务端生成的 `id`） |
| `204 No Content` | 成功且**无响应体** | `DELETE /tasks/{task_id}` 成功（响应体必须为空字节 `b""`） |
| `400 Bad Request` | 语法或通用业务请求错误 | 请求 JSON 语法非法、空 PATCH 更新体、或自定义业务前置条件不满足 |
| `401 Unauthorized` | 缺少或无效的身份认证凭证 | 写接口缺少或传错 `X-API-Key` / Bearer Token（Day 17 会正式接入） |
| `404 Not Found` | 路径或指定资源 ID 不存在 | 查询/更新/删除一个不存在的 `task_id` |
| `422 Unprocessable Entity` | 请求体/参数类型或约束校验失败 | FastAPI + Pydantic 校验失败的默认状态码（如空标题、非法枚举、超范围分页） |
| `500 Internal Server Error` | 服务端未捕获异常 | 数据库宕机、代码 Bug（绝不能把内部堆栈直接泄露给生产客户端） |

### 0.3 命名、类型与分页设计约定

- **路径命名**：使用小写复数名词（`/tasks`），多词用连字符 `-`，禁止动词路径（❌ `/createTask`、`/delete_task`）。
- **字段命名**：JSON 键名全局统一 `snake_case`（如 `due_date`、`created_at`）。
- **常用 JSON / OpenAPI 类型**：`integer`、`string`、`boolean`、`array[string]`、`string (date-time, ISO 8601 UTC，如 "2026-12-31T23:59:59Z")`、`nullable`（允许 `null`）。
- **分页规范**：`limit`（每页条数，建议默认 `10` 或 `20`，必须设上限如 `<= 100` 防止一次拖垮内存）+ `offset`（偏移量，默认 `0`，必须 `>= 0`）；响应体返回 `items`、`total`、`limit`、`offset`。

---

## 1. 核心资源数据模型（Resource Schema）

请定义 `Task` 资源的所有字段、类型、约束、默认值，以及"创建时是否必填 / 服务端是否只读"。

| 字段名 | 类型 | 是否只读 | 约束 / 枚举值 | 默认值 | 说明 |
|---|---|---:|---|---|---|
| `id` | `integer` | 是 | 自增正整数 | 服务端生成 | 任务唯一标识 |
| `title` | <!-- TODO --> | <!-- TODO --> | <!-- TODO: 例如 1~100 字符 --> | <!-- TODO --> | 任务标题 |
| `description` | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> | 任务详细描述 |
| `status` | <!-- TODO --> | <!-- TODO --> | <!-- TODO: 例如 todo / in_progress / done --> | <!-- TODO --> | 任务状态 |
| `priority` | <!-- TODO --> | <!-- TODO --> | <!-- TODO: 例如 low / medium / high --> | <!-- TODO --> | 任务优先级 |
| `tags` | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> | 标签列表 |
| `due_date` | <!-- TODO --> | <!-- TODO --> | <!-- TODO: ISO 8601 日期时间或 null --> | <!-- TODO --> | 截止时间 |
| `created_at` | <!-- TODO --> | 是 | ISO 8601 UTC | 服务端生成 | 创建时间 |
| `updated_at` | <!-- TODO --> | 是 | ISO 8601 UTC | 服务端生成 | 最后更新时间 |

> **思考**：是否还需要其他字段（如 `assignee` 负责人）？如果需要，请自行添加行并说明理由。

---

## 2. 统一状态码与错误响应规范

### 2.1 状态码约定

| 状态码 | 触发场景（结合本任务系统说明） |
|---:|---|
| `200 OK` | <!-- TODO --> |
| `201 Created` | <!-- TODO --> |
| `204 No Content` | <!-- TODO --> |
| `400 Bad Request` | <!-- TODO --> |
| `404 Not Found` | <!-- TODO --> |
| `422 Unprocessable Entity` | <!-- TODO --> |
| `500 Internal Server Error` | <!-- TODO --> |

### 2.2 统一错误响应体格式

```json
{
  "detail": "TODO: 决定采用 FastAPI 默认 detail 结构，还是自定义 error_code + message + details 结构，并写出示例"
}
```

---

## 3. API 端点总览

| 编号 | 功能 | HTTP 方法 | 路径（相对于 Base URL 或根路径） | 成功状态码 |
|---|---|---|---|---:|
| 3.1 | 服务健康检查 | `GET` | `/health` | `200` |
| 3.2 | 创建任务 | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> |
| 3.3 | 查询任务列表（筛选 + 分页） | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> |
| 3.4 | 获取单条任务详情 | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> |
| 3.5 | 更新任务（全量或部分） | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> |
| 3.6 | 删除任务 | <!-- TODO --> | <!-- TODO --> | <!-- TODO --> |

---

## 4. 接口详细定义

### 4.1 健康检查

- **Endpoint**：`GET /health`
- **成功响应 (`200 OK`)**：
```json
{
  "status": "ok"
}
```

---

### 4.2 创建任务

- **Endpoint**：<!-- TODO: 填写方法与路径 -->
- **请求头**：`Content-Type: application/json`
- **请求体示例**：
```json
{
  "TODO": "填写合法的创建任务 JSON 示例（注意不要包含只读字段）"
}
```
- **成功响应（状态码：<!-- TODO -->）**：
```json
{
  "TODO": "填写创建成功后的完整响应 JSON 示例"
}
```
- **错误响应示例**：
  - `422 Unprocessable Entity`（例如 `title` 为空或 `priority` 非法）：
```json
{
  "TODO": "写出错误响应示例"
}
```

---

### 4.3 查询任务列表

- **Endpoint**：<!-- TODO: 填写方法与路径 -->
- **Query 参数设计**：

| 参数名 | 类型 | 必填 | 默认值 | 校验规则 | 说明 |
|---|---|---:|---|---|---|
| `status` | `string` | 否 | `null` | <!-- TODO --> | 按状态过滤 |
| `priority` | `string` | 否 | `null` | <!-- TODO --> | 按优先级过滤 |
| `q` | `string` | 否 | `null` | <!-- TODO --> | 标题/描述关键词搜索 |
| `limit` | `integer` | 否 | <!-- TODO --> | <!-- TODO: 例如 1~100 --> | 每页条数 |
| `offset` | `integer` | 否 | <!-- TODO --> | <!-- TODO: >= 0 --> | 偏移量 |

- **成功响应（状态码：<!-- TODO -->）**：
```json
{
  "TODO": "设计列表分页响应结构（建议包含 items、total、limit、offset）"
}
```
- **边界情况说明**：当没有匹配任务时返回什么状态码和 JSON？
  - <!-- TODO -->

---

### 4.4 获取单条任务详情

- **Endpoint**：<!-- TODO: 填写方法与路径 -->
- **Path 参数**：
  - `task_id` (`integer`, 必填, `>= 1`)：任务 ID
- **成功响应（状态码：<!-- TODO -->）**：
```json
{
  "TODO": "填写单条任务响应示例"
}
```
- **错误响应**：
  - `404 Not Found`：当 `task_id` 不存在时返回：
```json
{
  "TODO": "填写 404 错误响应示例"
}
```

---

### 4.5 更新任务

> **设计决策**：请说明你是选择 `PUT`（全量更新）、`PATCH`（部分更新），还是两者都提供，并解释原因。
> - 你的决策：<!-- TODO -->

- **Endpoint**：<!-- TODO -->
- **Path 参数**：`task_id` (`integer`, 必填)
- **请求体示例**：
```json
{
  "TODO": "填写更新任务的请求体示例"
}
```
- **成功响应（状态码：<!-- TODO -->）**：
```json
{
  "TODO": "填写更新成功后的响应示例（注意 updated_at 应变化）"
}
```
- **错误响应**：列出所有可能错误状态码（例如 `404`、`422`、`400`）及触发条件。
  - <!-- TODO -->

---

### 4.6 删除任务

- **Endpoint**：<!-- TODO -->
- **Path 参数**：`task_id` (`integer`, 必填)
- **成功响应（状态码：<!-- TODO: 204 或 200？说明选择理由 -->）**：
  - <!-- TODO: 若为 204，注明无响应体；若为 200，写出响应 JSON -->
- **错误响应**：
  - `404 Not Found`：<!-- TODO -->

---

## 5. 接口设计自检清单

逐项核对你的设计文档，全部打勾即通过 Day 14 设计验收：

- [ ] 所有路径均使用名词复数表示资源，没有出现 `/createTask`、`/deleteTask` 等动词路径。
- [ ] 没有用 `GET` 方法执行任何会修改数据的操作。
- [ ] 所有接口的 JSON 字段命名风格完全一致（统一 `snake_case`）。
- [ ] 创建接口不要求客户端传 `id`、`created_at`、`updated_at` 等服务端生成字段。
- [ ] 列表接口支持分页（且限制了 `limit` 最大值防止一次拖垮内存），空结果返回 `200` 而非 `404`。
- [ ] 每个接口都明确写出了至少一个异常状态码（如 `404` 或 `422`）及其响应示例。
- [ ] `PUT` / `PATCH` 的语义与请求体字段必填性完全匹配，没有歧义。
