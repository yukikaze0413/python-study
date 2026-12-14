# Day 14｜12 月 14 日：HTTP 基础与 REST API 设计规范

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 22｜12 月 14 日：HTTP 基础

## 当天应掌握

- 能用自己的话解释浏览器、移动端或 Python 客户端如何向后端服务器发起请求并获得响应。
- 能清晰区分 `GET`、`POST`、`PUT`、`PATCH`、`DELETE` 五种常见 HTTP 方法的语义、安全性和幂等性。
- 能读懂 HTTP 请求报文与响应报文的组成部分（请求行/状态行、URL、Header、Body）及常见状态码含义。
- 能使用 Python `requests` 库发送带查询参数、请求头和 JSON 请求体的 HTTP 请求，并正确处理超时与状态码异常。

---

## 今日时间表（约 4 小时 15 分钟）

| 时间 | 时长 | 学习任务 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 理解 Client / Server 架构、HTTP Request 与 Response 结构、URL / Header / Body |
| 10:00–10:15 | 15 分钟 | 休息，离开屏幕活动一下 |
| 10:15–12:15 | 120 分钟 | 深入掌握 HTTP 方法（GET/POST/PUT/PATCH/DELETE）、状态码分类、JSON 请求与响应，完成 `exercise.py` |
| 14:00–14:45 | 45 分钟 | 运行并调试 `requests` 客户端实验，尝试抓错（超时、404、非 JSON 响应）并完善错误处理 |
| 14:45–15:15 | 30 分钟 | 不看笔记画出/写出完整 HTTP 请求流程，填写 `notes.md`，完成今日 Git Commit |

---

## 核心知识精讲

### 1. Client 与 Server（请求-响应模型）

HTTP（HyperText Transfer Protocol）是 Web 世界最核心的应用层协议，采用经典的 **Client-Server（客户端-服务器）请求-响应模型**：

1. **Client（客户端）**：主动发起请求的一方，可能是浏览器、Postman、手机 App，也可以是你的 Python 程序（例如调用 OpenAI API 或爬虫脚本）。
2. **Server（服务端）**：持续监听某个 IP 和端口（如 `127.0.0.1:8000`），收到请求后执行业务逻辑、读写数据库，再返回响应。
3. **无状态性（Stateless）**：HTTP 协议本身不记住"上一次请求是谁发的"。每次请求都必须携带足够的信息（如 `Authorization` Token 或 `Cookie`），服务端才能识别身份。

### 2. URL 的结构拆解

一个完整的 URL（Uniform Resource Locator）长这样：

```text
https://api.example.com:443/v1/tasks/42?status=pending&limit=10#section1
└─┬─┘   └──────┬──────┘ └┬┘└────┬────┘ └──────────┬──────────┘ └───┬───┘
Scheme        Host      Port   Path         Query String        Fragment
(协议)        (主机)    (端口) (路径)         (查询参数)        (仅浏览器用，不发给后端)
```

- **Path（路径）**：定位服务器上的某个具体资源（例如 `/v1/tasks/42`）。
- **Query String（查询参数）**：`?` 之后用 `&` 拼接的键值对，通常用于过滤、排序、分页。
- **Fragment（锚点）**：`#` 后面的部分只在浏览器页面内定位，**不会**随 HTTP 请求发给后端。

### 3. HTTP Request 与 Response 报文结构

**HTTP Request（请求报文）**包含三部分：

```http
POST /v1/tasks?notify=true HTTP/1.1
Host: api.example.com
Content-Type: application/json
Authorization: Bearer sk-demo-token

{"title": "学习 HTTP 协议", "priority": "high"}
```

- **请求行**：`方法 + 路径(含查询参数) + 协议版本`。
- **请求头（Headers）**：键值对形式的元数据，例如：
  - `Content-Type`：告诉服务端"我发给你的 Body 是什么格式"（如 `application/json`）。
  - `Accept`：告诉服务端"我希望你返回什么格式"。
  - `Authorization`：身份认证凭据（如 Bearer Token、API Key）。
  - `User-Agent`：标识客户端类型。
- **空行 + 请求体（Body）**：实际携带的数据载荷（`GET`/`DELETE` 通常不带 Body，`POST`/`PUT`/`PATCH` 常带 JSON Body）。

**HTTP Response（响应报文）**同样包含三部分：

```http
HTTP/1.1 201 Created
Content-Type: application/json; charset=utf-8
X-Request-Id: req_98ab12

{"id": 101, "title": "学习 HTTP 协议", "status": "todo"}
```

- **状态行**：`协议版本 + 状态码 + 原因短语`。
- **响应头（Headers）**：如 `Content-Type`、`Content-Length`、`Set-Cookie`、`Cache-Control`。
- **空行 + 响应体（Body）**：服务端返回的具体内容（Web API 中最常见的是 JSON 字符串）。

### 4. 五大核心 HTTP 方法

| 方法 | 语义 | 是否有请求体 | 安全性（只读不改状态） | 幂等性（执行 N 次结果同 1 次） | 典型场景 |
|---|---|---:|---:|---:|---|
| `GET` | 获取资源 | 通常无 | 是 | 是 | 查询任务列表、读取任务详情 |
| `POST` | 创建资源或触发动作 | 有 | 否 | 否 | 创建新任务、调用 LLM 生成回答 |
| `PUT` | **全量**替换资源 | 有 | 否 | 是 | 用完整新对象覆盖更新某条任务 |
| `PATCH` | **部分**更新资源 | 有 | 否 | 通常视实现而定 | 仅把任务 `status` 改为 `done` |
| `DELETE` | 删除资源 | 通常无 | 否 | 是 | 删除指定 ID 的任务 |

> **关键理解（面试常考）**：为什么 `POST` 不是幂等的，而 `PUT` 和 `DELETE` 是幂等的？
> 连续发送两次相同的 `POST /tasks`，可能会创建出 2 条不同 ID 的任务（服务器状态不断变化）；而连续发送两次相同的 `PUT /tasks/1` 把标题设为 `"A"`，结果这条任务最终状态依然是 `"A"`；删除 `DELETE /tasks/1` 两次，最终结果都是 ID 为 1 的任务不存在。

### 5. 常见 HTTP 状态码分类

| 类别 | 范围 | 常见状态码与含义 |
|---|---|---|
| **1xx 信息** | 100–199 | `101 Switching Protocols`（升级为 WebSocket） |
| **2xx 成功** | 200–299 | `200 OK`（通用成功）、`201 Created`（资源创建成功）、`204 No Content`（成功但无响应体，常用于 DELETE） |
| **3xx 重定向** | 300–399 | `301 Moved Permanently`（永久重定向）、`302 Found`（临时重定向）、`304 Not Modified`（命中缓存） |
| **4xx 客户端错误** | 400–499 | `400 Bad Request`（请求格式错误）、`401 Unauthorized`（未认证/Token 无效）、`403 Forbidden`（已认证但无权限）、`404 Not Found`（资源不存在）、`422 Unprocessable Entity`（FastAPI/Pydantic 参数校验失败）、`429 Too Many Requests`（触发限流，调 LLM API 时很常见） |
| **5xx 服务端错误** | 500–599 | `500 Internal Server Error`（后端代码未捕获异常）、`502 Bad Gateway`（上游网关异常）、`503 Service Unavailable`（服务过载或维护）、`504 Gateway Timeout`（上游响应超时） |

### 6. 使用 Python `requests` 发送 JSON 请求（概念示例）

下面是一段演示 `requests` 关键用法的最小示例（并非今天的练习答案）：

```python
import requests

# 使用 Session 可以复用底层 TCP 连接，并设置公共 Header
with requests.Session() as session:
    session.headers.update({"Accept": "application/json"})

    try:
        # 始终传入 timeout，避免网络卡死导致程序无限阻塞！
        resp = session.get(
            "https://httpbin.org/get",
            params={"course": "fastapi", "week": 4},
            timeout=5.0,
        )
        # 如果状态码是 4xx 或 5xx，主动抛出 HTTPError
        resp.raise_for_status()

        # 查看响应元数据
        print("Status:", resp.status_code)
        print("Content-Type:", resp.headers.get("Content-Type"))

        # 将 JSON 响应体解析为 Python dict
        payload = resp.json()
        print("服务端收到的查询参数:", payload["args"])
    except requests.Timeout:
        print("请求超时，请检查网络或调大 timeout")
    except requests.HTTPError as exc:
        print(f"HTTP 状态异常: {exc.response.status_code}")
    except requests.RequestException as exc:
        print(f"网络请求失败: {exc}")
```

**特别注意 `json=` 与 `data=` 的区别**：
- `requests.post(url, json={"a": 1})`：自动将 dict 序列化为 JSON 字符串，并自动设置 `Content-Type: application/json`。
- `requests.post(url, data={"a": 1})`：默认按表单格式 `application/x-www-form-urlencoded` 发送（即 `a=1`），很多 JSON API 会因此返回 `400` 或 `422`！

---

## 动手练习说明

请打开本目录下的 [exercise.py](./exercise.py)，按文件中的 `# TODO` 完成一个 **HTTP 客户端实验工具**（默认对接公开测试服务 `https://httpbin.org`，也可通过参数替换为本地地址或 `https://jsonplaceholder.typicode.com`）。

### 任务要求
1. **`inspect_get_request(base_url, params, headers)`**：
   - 发送带查询参数与自定义请求头（例如 `X-Student-Name`）的 `GET` 请求，设置超时时间为 `10` 秒。
   - 提取并返回字典：`status_code`、`request_url`、`received_args`、`received_headers`、`elapsed_ms`（耗时毫秒数）。
2. **`send_json_mutation(base_url, method, payload)`**：
   - 支持 `"POST"`、`"PUT"`、`"PATCH"`、`"DELETE"` 四种方法（非法方法抛出 `ValueError`）。
   - 向对应端点（如 `{base_url}/post`、`{base_url}/put`、`{base_url}/patch`、`{base_url}/delete`）发送请求；对于有 payload 的请求以 JSON 格式发送。
   - 返回字典：`method`、`status_code`、`content_type`、`echoed_json`（服务端回显的 JSON 数据）。
3. **`check_status_code(base_url, code)`**：
   - 请求 `{base_url}/status/{code}`，测试 `200`、`201`、`404`、`500` 等不同状态码。
   - 使用 `resp.ok` 和 `resp.raise_for_status()` 捕获异常，并返回结构化结果（包含 `status_code`、`ok`、`category` 如 `"2xx"/"4xx"/"5xx"`、`error_message`）。
4. **`safe_fetch_json(url, timeout)`**：
   - 封装一个健壮的 GET 请求函数：分别妥善处理**超时（`Timeout`）**、**HTTP 错误状态码（`HTTPError`）**、**响应体不是合法 JSON（`ValueError`）**以及**连接失败（`RequestException`）**，禁止让程序直接崩溃，统一返回清晰的结果字典。

### 运行与验证
```bash
python exercise.py
```
> 提示：如果 `https://httpbin.org` 偶尔网络较慢或返回 `502/503`，这是公共测试站常见现象——正好检验你的超时与错误处理逻辑是否健壮！也可以把 `DEFAULT_BASE_URL` 临时切换为其他镜像或在 `test` 中打印详细错误。

---

## 常见坑与排错指南

1. **忘记传 `timeout` 参数**
   - **现象**：网络抖动或目标服务器无响应时，Python 脚本卡住几十分钟甚至永久挂起。
   - **解决**：生产代码和实验代码**永远**显式传入 `timeout=5` 或 `timeout=(3.0, 10.0)`（连接超时 3 秒、读取超时 10 秒）。
2. **混用 `data=` 和 `json=` 导致后端收不到 JSON**
   - **现象**：调用 REST API 时后端报错 `422 Unprocessable Entity` 或 `body is not valid JSON`。
   - **解决**：发送 JSON 时务必用 `json=payload`，或手动 `json.dumps(payload)` 并显式加上 `headers={"Content-Type": "application/json"}`。
3. **未检查状态码就直接调用 `resp.json()`**
   - **现象**：服务器返回 `502 Bad Gateway`（内容是一段 HTML 错误页），直接 `resp.json()` 抛出 `requests.exceptions.JSONDecodeError`。
   - **解决**：先检查 `resp.raise_for_status()`，并对 `resp.json()` 做好异常捕获。
4. **把 `401` 和 `403` 混为一谈**
   - **区分**：`401 Unauthorized` 意思是"**你是谁？你没登录或 Token 过期了**"（未认证）；`403 Forbidden` 意思是"**我知道你是谁，但你没有权限操作这个资源**"（无授权）。

---

## 自测问答（不看资料能讲出来才算过）

1. 当你在 Python 里执行 `requests.post("https://api.example.com/tasks?dry_run=1", json={"title": "A"}, headers={"Authorization": "Bearer xxx"})` 时，HTTP 请求报文的请求行、请求头、请求体分别包含什么？
2. `PUT` 和 `PATCH` 在更新资源时的语义区别是什么？`POST` 和 `PUT` 谁是幂等的？
3. `400`、`401`、`403`、`404`、`422`、`429`、`500` 分别代表什么错误？各举一个真实开发场景。
4. 为什么 HTTP 被称为"无状态协议"？在实际 Web 后端中我们如何识别同一个用户的多次请求？
5. 在 `requests` 中复用 `requests.Session()` 相比反复调用 `requests.get()` 有什么好处？

---

## 延伸阅读

- MDN HTTP 概述：https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview
- MDN HTTP 请求方法：https://developer.mozilla.org/en-US/docs/Web/HTTP/Methods
- MDN HTTP 状态码：https://developer.mozilla.org/en-US/docs/Web/HTTP/Status
- Python `requests` 快速上手：https://requests.readthedocs.io/en/latest/user/quickstart/

---

## 模块 2：Day 23｜12 月 15 日：REST API 设计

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
