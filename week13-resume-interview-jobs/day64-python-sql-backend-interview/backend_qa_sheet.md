# Day 64（第 13 周）动手练习：后端面试高频问答演练表（HTTP / REST / FastAPI / Pydantic / Docker）

> **练习目标与方法**：
> 1. 先合上笔记，用 **1–2 分钟口述节奏**（每题写 3–5 条结构化提纲）独立完成 Q1–Q8 的 `TODO` 区域；
> 2. 推荐采用 **“总分总 + 项目落地”** 答题框架：**① 一句话核心结论 → ② 关键原理/流程（2–3 点）→ ③ 结合 Research Agent 真实代码举例 → ④ 常见坑点/权衡取舍**；
> 3. 写完后再对照 `study_guide.md` 查漏补缺，并用手机录音做一次脱稿模拟口述。

---

## 核心概念与状态码速查表（答题工具箱，仅做维度提示）

### 1. 高频 HTTP 状态码速查（面试口述精准度加分项）

| 状态码 | 英文名称 | 典型后端 / Agent 业务场景 |
|---|---|---|
| `200` | OK | 查询任务详情、健康检查 `/health`、同步操作成功 |
| `201` | Created | 同步创建资源成功（如写入一条研究任务记录） |
| `202` | Accepted | **异步长任务受理成功**（立即返回 `task_id`，后台 Worker 执行） |
| `400` | Bad Request | 通用客户端请求语法或业务前置校验错误 |
| `401` / `403` | Unauthorized / Forbidden | 未认证（缺 Token）vs 已认证但无权限 |
| `404` | Not Found | 查询或恢复不存在的 `task_id` |
| `409` | Conflict | **状态机冲突**（如对 `completed` 任务重复发起 `/resume` 或幂等键冲突） |
| `422` | Unprocessable Entity | FastAPI / Pydantic 自动拦截字段缺失、类型错误、边界校验失败 |
| `429` | Too Many Requests | 触发限流（如 Redis 滑动窗口限流或上游 LLM/ArXiv 限流） |
| `500` / `503` / `504` | Internal Error / Unavailable / Gateway Timeout | 未捕获服务端异常 / 依赖服务不可用 / 反向代理超时 |

### 2. 面试回答自评维度（Grading Rubric）

| 评估维度 | 合格线（及格） | 优秀线（高分录用） |
|---|---|---|
| **准确性** | 概念无硬伤，能说清基本定义 | 能区分易混概念（如 `PUT` vs `PATCH`、`401` vs `403`、并发 vs 并行） |
| **工程落地** | 停留在八股文背诵 | 结合 Research Agent 的真实组件（如 `Depends`、`dependency_overrides`、PostgreSQL+Redis 分工） |
| **边界与异常意识** | 只讲 Happy Path | 主动提及超时、重试幂等、索引失效、容器持久化数据卷等生产问题 |

---

## 高频问答演练（请补全每题 TODO）

### Q1. 请从客户端发请求开始，完整描述一个 FastAPI 后端接口处理请求到返回响应的全链路。
- *考察维度提示*：ASGI 服务器（Uvicorn）→ 中间件（CORS/TraceID/日志）→ 路由匹配 → `Depends` 依赖解析 → Pydantic 请求校验 → 路由处理函数（`async def` 事件循环 vs `def` 线程池）→ `response_model` 序列化与过滤 → 全局异常处理返回。
- **TODO（你的回答要点）**：
  - 

### Q2. REST API 设计中，GET / POST / PUT / PATCH / DELETE 的语义区别是什么？什么是接口幂等性，POST 接口如何防重复提交？
- *考察维度提示*：安全性（Safe）vs 幂等性（Idempotent）对比；`PUT`（全量替换）vs `PATCH`（局部更新）；防重提交手段（`Idempotency-Key` + Redis `SET NX EX` / 数据库唯一约束 + 状态机）。
- **TODO（你的回答要点）**：
  - 

### Q3. 为什么在 Research Agent 项目中，创建研究任务适合做成“异步任务（返回 task_id + 202 Accepted）”而不是一直阻塞 HTTP 连接等 60 秒？
- *考察维度提示*：网关/Nginx/浏览器连接超时（504）、Worker 连接池耗尽雪崩、客户端弱网断连导致结果丢失、如何配合轮询（`GET /tasks/{id}`）或 SSE 流式推送进度与状态持久化。
- **TODO（你的回答要点）**：
  - 

### Q4. FastAPI 中 Pydantic 扮演什么角色？如果客户端传的 JSON 字段类型不对或缺失，FastAPI 会怎样处理？
- *考察维度提示*：入参校验与类型强转（`BaseModel`）、出参脱敏过滤（`response_model`）、自动生成 OpenAPI/Swagger 文档、统一配置管理（`BaseSettings`）；报错默认返回 HTTP `422` 及结构化 `detail` 列表（`loc` / `msg` / `type`）。
- **TODO（你的回答要点）**：
  - 

### Q5. FastAPI 的 `Depends` 依赖注入有什么好处？你在项目里用它做了哪些事（如 DB Session、配置、鉴权或测试 Mock）？
- *考察维度提示*：解耦业务逻辑与基础设施、`yield` 依赖自动管理资源生命周期（如 DB Session 自动关闭/回滚）、单请求内依赖缓存复用、测试期通过 `app.dependency_overrides` 实现零外部依赖隔离测试。
- **TODO（你的回答要点）**：
  - 

### Q6. PostgreSQL 和 Redis 在你的后端架构中各自承担什么职责？为什么不把所有数据都放 Redis 或都放 PostgreSQL？
- *考察维度提示*：ACID 事务持久存储 + 复杂联表/分页/pgvector（PostgreSQL）vs 内存级低延迟键值/TTL 过期/缓存/分布式锁/限流/任务队列（Redis）；成本、持久化可靠性与查询表达力权衡。
- **TODO（你的回答要点）**：
  - 

### Q7. 解释一下数据库事务的 ACID 特性，以及什么情况下索引会失效？
- *考察维度提示*：A/C/I/D 各用一句话讲清（结合“落库报告 + 更新任务状态”举例）；常见索引失效场景（违反最左前缀、索引列上做函数/运算、`LIKE '%xxx'` 前导通配符、隐式类型转换、`OR` 未全命中索引、数据区分度极低优化器选择全表扫描）。
- **TODO（你的回答要点）**：
  - 

### Q8. 用 Docker Compose 部署 FastAPI + PostgreSQL + Redis 时，服务间如何互相访问？如何保证重启容器后数据库数据不丢失？
- *考察维度提示*：Docker Compose 默认 bridge 网络与内置 DNS（通过服务名如 `postgres:5432`、`redis:6379` 通信，**切勿填 `localhost`**）；Named Volume / Bind Mount 数据卷挂载；`depends_on` + `healthcheck` 避免应用抢跑连库失败。
- **TODO（你的回答要点）**：
  - 

---

### 自检打分（完成后勾选）
- [ ] 每道题都能在不看笔记的情况下用 1–2 分钟流畅口述出来
- [ ] 至少有 4 道题结合了 Research Agent 项目的真实代码或架构决策
- [ ] 每道题都主动覆盖了至少 1 个异常/边界或工程权衡点
