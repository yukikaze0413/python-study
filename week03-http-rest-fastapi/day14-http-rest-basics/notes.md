# Day 14 学习笔记｜12 月 14 日：HTTP 基础与 REST API 设计规范

## 1. 今日学会的核心知识点

- **HTTP 协议基础与报文结构**：
  - HTTP 采用 **Client-Server 请求-响应模型**，且本身是**无状态（Stateless）**的，每次请求需自行携带身份凭证（如 `Authorization` Token 或 `Cookie`）。
  - **URL 组成**：`Scheme（协议）://Host（主机）:Port（端口）/Path（路径）?Query String（查询参数）#Fragment（锚点，仅浏览器使用，不发给后端）`。
  - **请求报文 / 响应报文三段式**：请求行（或状态行） + Headers（如 `Content-Type`、`Accept`、`Authorization`） + 空行 + Body（Web API 通常为 JSON）。
- **五大 HTTP 方法的语义、安全性与幂等性**：
  - `GET`：只读查询（安全、幂等，通常无 Body）。
  - `POST`：创建资源或触发动作（非安全、**非幂等**，重复提交可能创建多条记录）。
  - `PUT`：**全量替换**资源（非安全、幂等，未传字段会被覆盖或重置）。
  - `PATCH`：**部分更新**资源（非安全，仅修改传入字段，在 FastAPI/Pydantic 中常配合 `model_dump(exclude_unset=True)`）。
  - `DELETE`：删除资源（非安全、结果态幂等，常返回 `204 No Content`）。
- **HTTP 状态码分类与常见边界**：
  - `1xx` 信息、`2xx` 成功（`200 OK`、`201 Created`、`204 No Content` 无响应体）、`3xx` 重定向、`4xx` 客户端错误、`5xx` 服务端错误。
  - **核心区分**：
    - `401 Unauthorized`（未认证 / Token 缺失或失效）vs `403 Forbidden`（已认证但无权限）。
    - `404 Not Found`（单个确定资源不存在）vs 查询列表无匹配结果（应返回 `200 OK` + 空列表 `{"items": [], "total": 0}`，**不能**返回 `404`）。
    - `422 Unprocessable Entity`（FastAPI / Pydantic 请求参数或字段校验失败默认码）；`429 Too Many Requests`（调用外部/LLM API 触发限流）。
- **Python `requests` 客户端实战（`exercise.py`）**：
  - **动态方法发送**：`requests.request(normalized_method, url, json=payload, timeout=timeout)` 可统一发送 `POST`/`PUT`/`PATCH`/`DELETE`。
  - **`json=` vs `data=`**：发送 JSON 必须传 `json=payload`（自动序列化并设置 `Content-Type: application/json`，且 `payload=None` 时不会发请求体）；`data=payload` 默认按表单编码，容易导致 JSON 接口报 `400`/`422`。
  - **超时必传**：所有请求显式传入 `timeout`，避免网络卡死导致程序永久阻塞；用 `base_url.rstrip("/")` 防止拼接出双斜杠。
  - **`Response` 常用属性与方法**：
    - `resp.url`：拼接查询参数（及重定向）后的最终请求 URL。
    - `resp.ok`（全小写）：布尔值，状态码 `< 400` 为 `True`，`>= 400` 为 `False`，**不抛异常**；`resp.raise_for_status()` 在 `4xx/5xx` 时抛出 `requests.HTTPError`。
    - `resp.headers` 为不区分大小写的 `CaseInsensitiveDict`；`round(resp.elapsed.total_seconds() * 1000, 2)` 换算毫秒耗时；`f"{resp.status_code // 100}xx"` 用整除取百位快速归类状态码。
  - **异常捕获层级（从具体到抽象）**：
    - 顺序必须是 `requests.Timeout` → `requests.HTTPError` → `ValueError`（`requests.exceptions.JSONDecodeError` 是其子类）→ `requests.RequestException`（基类兜底），否则基类会提前吞掉子类异常导致无法区分错误类型。
- **RESTful API 设计规范**：
  - URL 使用小写复数名词（如 `/api/v1/tasks`），多词用 `kebab-case`，禁止 `/createTask` 等动词路径；JSON 字段统一 `snake_case`。
  - **Path Parameter** 唯一标识单个必填资源（`/tasks/{task_id}`）；**Query Parameter** 用于集合筛选、搜索、排序与分页（`?status=todo&limit=20&offset=0`，并限制 `limit` 上限）。
  - **模型分离**：创建请求体不接受 `id`、`created_at`、`updated_at` 等服务端只读字段；列表响应包装为 `{"items": [...], "total": ..., "limit": ..., "offset": ...}` 以向后兼容分页扩展；设计统一错误响应结构。

## 2. 仍然模糊 / 卡壳的地方

- **`requests.request()` 与 `json=None` 的处理**：刚开始写 `send_json_mutation` 时不太确定四种写方法怎么统一调用以及 `DELETE` 传 `payload=None` 要不要单独分支，理清后确认直接用 `requests.request(normalized_method, url, json=payload, timeout=timeout)` 即可。
- **状态码归类与 `resp.ok` 细节**：一开始对 `f"{resp.status_code // 100}xx"` 的整除取百位写法以及 `resp.ok`（注意是全小写，区别于 `raise_for_status()` 抛异常）不够熟悉，已结合示例厘清。
- **异常传播边界（何时抛、何时捕）**：在写 `inspect_get_request` 时下意识加了 `try/except` 吞掉异常，事后对照 docstring 明确了分工——工具底层函数（如 `inspect_get_request`、`send_json_mutation`）应让 `HTTPError`/`RequestException` 向上抛出，只有明确承诺结构化容错的函数（如 `check_status_code` 只捕 `HTTPError`、`safe_fetch_json` 捕获全部常见网络与解析异常）才在内部消化。
- **模块 2 实操待补齐**：`api_spec_template.md` 里的 Task Manager REST API 详细接口规范模板尚未填写完成，需要补全后再进入 Day 15 的 FastAPI 编码。

## 3. 报错与解决记录表

| 报错信息 | 出现场景 | 根因分析 | 解决方法 |
|---|---|---|---|
| `inspect_get_request()` 返回 `None` | 初版实现 `inspect_get_request` 并打印结果时 | 构造完字典赋给了变量 `dict` 却漏写 `return`，同时 `dict` 命名遮蔽了内置类型 | 删去临时变量 `dict`，直接 `return {...}` |
| `request_url` 不含查询参数 | 检查 `inspect_get_request` 返回字典时 | `"request_url"` 填成了拼接前的 `url`（`.../get`）而非实际请求后的最终 URL | 改为 `"request_url": resp.url`，并使用 `data.get("args", {})` / `data.get("headers", {})` 防 `KeyError` |
| 异常被吞掉且返回 `None` | `inspect_get_request` 发生 `HTTPError` 或网络异常时 | 额外套了 `try/except` 仅 `print` 错误信息，违背函数 `Raises` 契约；且单次请求无需新建 `Session` | 移除 `try/except` 与多余的 `requests.Session()`，直接调用 `requests.get(...)` 并让 `resp.raise_for_status()` 自然抛错 |
| `AttributeError`（易错点） | 误将 `resp.ok` 写成大写 `resp.OK` 时 | Python 区分大小写，`requests.Response` 的布尔状态属性是全小写 `ok` | 统一使用 `resp.ok` 判断状态码是否 `< 400` |
| `HTTPError` 分支判断与取值对象不一致 | 实现 `safe_fetch_json` 捕获 `requests.HTTPError` 时 | 条件检查了 `exc.response is not None`，取值却写了 `resp.status_code`，且未把 `{exc}` 拼入 `error` 信息 | 改为 `exc.response.status_code if exc.response is not None else None`，并在各异常分支中将 `{exc}` 详情写入 `error` |

## 4. Git Commit 记录

- Commit Hash / Message：待提交（参考：`feat(day14): 完成HTTP 基础与 REST API 设计规范练习与笔记`）

## 5. 明日待办（Day 15：FastAPI 路由与任务 CRUD 实战）

- [ ] 补全 [api_spec_template.md](./api_spec_template.md) 中的 Task Manager API 接口规范，作为 Day 15–18 的开发蓝图
- [ ] 在 `day14-http-rest-basics` 下运行 `python exercise.py` 实测所有 4 个函数对 `httpbin.org` 的输出
- [ ] 学习 FastAPI 基础路由装饰器（`@app.get` / `post` / `put` / `patch` / `delete`）、Path/Query 参数声明与 `uvicorn` 热重载启动
- [ ] 完成 Day 15 的内存版任务管理 CRUD 接口，并在 Swagger UI (`/docs`) 中逐一验证正常与异常 ID 场景
