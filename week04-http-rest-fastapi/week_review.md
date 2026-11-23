# 第 4 周学习复盘（2026.12.14 — 2026.12.20）

**主题**：HTTP、REST API 与 FastAPI  
**复盘日期**：2026 年 12 月 20 日（周日）

---

## 一、每周进度记录表

> 对应总计划「七、每周进度记录模板」，请据实填写。

| 项目 | 记录 |
|---|---|
| 本周完成内容 | |
| 本周 GitHub 提交次数 | |
| 完成的练习数量 | |
| 本周项目进度（任务管理 API） | |
| 仍然不理解的知识点 | |
| 遇到的主要 Bug | |
| 是否达到本周验收标准 | |
| 下周需要补充的内容 | |

---

## 二、第 4 周验收标准核对

- [ ] **能运行 FastAPI 服务**：能独立使用 `uvicorn` 启动服务，理解 `--reload`、host、port 参数含义，并能通过 Swagger UI (`/docs`) 调试接口。
- [ ] **实现完整 CRUD**：任务管理 API 具备 `POST /tasks`、`GET /tasks`、`GET /tasks/{task_id}`、`PUT/PATCH /tasks/{task_id}`、`DELETE /tasks/{task_id}`。
- [ ] **使用 Pydantic 验证输入**：Request Model 与 Response Model 分离，具备字段约束（长度、枚举/范围、嵌套结构或自定义校验器），非法输入返回标准 `422` 错误。
- [ ] **至少 10 个 API 测试**：使用 `pytest` + `TestClient` 覆盖正常流程、边界条件、错误输入（422）、资源不存在（404）等场景，且全部 `PASSED`。
- [ ] **能解释一次完整的 HTTP 请求处理过程**：能口头讲清 URL 解析 → HTTP 请求报文（方法/Header/Body）→ ASGI/Uvicorn → FastAPI 路由匹配 → 依赖注入 `Depends()` → Pydantic 校验 → 业务处理 → JSON 序列化与状态码返回。

---

## 三、深度复盘思考

1. **本周最有收获的 3 个概念或工程技巧是什么？**
   - 
   - 
   - 

2. **如果面试官问："GET、POST、PUT、PATCH、DELETE 有什么区别？哪些是幂等的？" 你现在会怎么回答？**
   - 

3. **在写 FastAPI 接口时，同步函数 `def` 和异步函数 `async def` 在底层执行机制上有什么区别？如果把阻塞的 `requests.get()` 放进 `async def` 路由会发生什么？**
   - 

4. **当前的任务管理 API 把数据存在内存字典/列表中，重启就会丢失数据。进入第 5 周（PostgreSQL + Docker）后，你打算如何平滑替换数据层？**
   - 

5. **时间与节奏复盘：本周每日 4–5 小时的执行率如何？下周需要调整什么习惯？**
   - 
