# Day 93 练习：后端面试高频问答演练表（HTTP / REST / FastAPI / Pydantic / Docker）

> **练习方式**：先合上资料，针对每道题用 3–5 句简洁、有条理的要点写下你的口述提纲（尽量结合你的 Research Agent 项目举例），再对照 `study_guide.md` 查漏补缺。

---

### Q1. 请从客户端发请求开始，完整描述一个 FastAPI 后端接口处理请求到返回响应的全链路。
- **TODO（你的回答要点）**：
  - 

### Q2. REST API 设计中，GET / POST / PUT / PATCH / DELETE 的语义区别是什么？什么是接口幂等性，POST 接口如何防重复提交？
- **TODO（你的回答要点）**：
  - 

### Q3. 为什么在 Research Agent 项目中，创建研究任务适合做成“异步任务（返回 task_id + 202 Accepted）”而不是一直阻塞 HTTP 连接等 60 秒？
- **TODO（你的回答要点）**：
  - 

### Q4. FastAPI 中 Pydantic 扮演什么角色？如果客户端传的 JSON 字段类型不对或缺失，FastAPI 会怎样处理？
- **TODO（你的回答要点）**：
  - 

### Q5. FastAPI 的 `Depends` 依赖注入有什么好处？你在项目里用它做了哪些事（如 DB Session、配置、鉴权或测试 Mock）？
- **TODO（你的回答要点）**：
  - 

### Q6. PostgreSQL 和 Redis 在你的后端架构中各自承担什么职责？为什么不把所有数据都放 Redis 或都放 PostgreSQL？
- **TODO（你的回答要点）**：
  - 

### Q7. 解释一下数据库事务的 ACID 特性，以及什么情况下索引会失效？
- **TODO（你的回答要点）**：
  - 

### Q8. 用 Docker Compose 部署 FastAPI + PostgreSQL + Redis 时，服务间如何互相访问？如何保证重启容器后数据库数据不丢失？
- **TODO（你的回答要点）**：
  - 

---

### 自检打分（完成后勾选）
- [ ] 每道题都能在不看笔记的情况下用 1–2 分钟流畅口述出来
- [ ] 至少有 4 道题结合了 Research Agent 项目的真实代码或架构决策
