# AI Agent 实习准备 · 13 周精简实战学习总索引（5 天制）

> 本目录依据 [readme.md](./readme.md) 构建，覆盖 **2026 年 11 月 23 日 — 2027 年 2 月 26 日** 共 **13 周 / 68 天**（后续按 **周一至周五每周 5 天** 推进），原第 3 周 Git 内容精简为 [GIT_CHEATSHEET.md](./GIT_CHEATSHEET.md)，Pydantic / pytest / logging 已无缝融入主线实战。

## 目录结构与使用方式

```text
d:\python study\
├── readme.md                          # 13 周精简实战总学习计划（5 天制）
├── STUDY_INDEX.md                     # 本总索引（快速跳转每一周、每一天）
├── GIT_CHEATSHEET.md                  # Git 常用命令速查表（原第 3 周精简备查）
├── .gitignore                         # 通用 Python / Docker / .env 忽略规则
├── week01-python-basics/              # ✅ 已完成（Day 01–07）
├── week02-python-advanced/            # ✅ 已完成（Day 08–13）
├── week03-http-rest-fastapi/          # 5 天制（Day 14–18，含 Pydantic + pytest）
└── ... (week04 ~ week13，每周严格 5 天，共至 Day 68)
```

### 每日学习标准流程（周一至周五，周末休整/查漏补缺）

1. **09:00–10:00（概念理解）**：打开当天目录的 `study_guide.md`，阅读核心概念与示例，结合官方资料理解原理。
2. **10:15–12:15（独立编码）**：打开当天练习脚本（`exercise.py` / `app.py` / SQL / Dockerfile 等），先阅读文件头部的**任务说明与核心工具/函数参数速查**，再按 `# TODO` 独立实现。
3. **14:00–14:45（调试完善）**：运行自测 / `pytest` 与边界测试，处理异常情况。
4. **14:45–15:15（复盘提交）**：填写当天的 `notes.md`（学会了什么、卡点、报错与解决、明日目标），执行一次 `git commit`。
5. **每周五收尾（周验收）**：完成当天集成/验收测试，并填写本周 `week_review.md`。

---

## 第一阶段：Python 编程与工程基础（第 1–2 周）

### [第 1 周：Python 基础语法](./week01-python-basics/README.md)（2026.11.23—2026.12.03 · 已完成）· [周复盘](./week01-python-basics/week_review.md)
- ✅ [Day 01｜11 月 23 日：Python 环境、变量与基本输入输出](./week01-python-basics/day01-env-io/study_guide.md)
- ✅ [Day 02｜11 月 24 日：字符串与运算符](./week01-python-basics/day02-strings-operators/study_guide.md)
- ✅ [Day 03｜11 月 25 日：条件判断与循环](./week01-python-basics/day03-conditionals-loops/study_guide.md)
- ✅ [Day 04｜11 月 30 日：列表、元组、字典与集合](./week01-python-basics/day04-data-structures/study_guide.md)
- ✅ [Day 05｜12 月 1 日：函数与代码复用](./week01-python-basics/day05-functions-scope/study_guide.md)
- ✅ [Day 06｜12 月 2 日：文件操作、异常与 JSON](./week01-python-basics/day06-files-exceptions-json/study_guide.md)
- ✅ [Day 07｜12 月 3 日：第一周复盘与验收](./week01-python-basics/day07-week1-review/study_guide.md)

### [第 2 周：Python 进阶与工程基础](./week02-python-advanced/README.md)（2026.12.04—2026.12.11 · 已完成）· [周复盘](./week02-python-advanced/week_review.md)
- ✅ [Day 08｜12 月 4 日：面向对象编程基础](./week02-python-advanced/day08-oop-basics/study_guide.md)
- ✅ [Day 09｜12 月 7 日：继承、组合与特殊方法](./week02-python-advanced/day09-inheritance-composition/study_guide.md)
- ✅ [Day 10｜12 月 8 日：Python 常用高级特性](./week02-python-advanced/day10-advanced-syntax/study_guide.md)
- ✅ [Day 11｜12 月 9 日：装饰器与上下文管理器](./week02-python-advanced/day11-decorators-context-managers/study_guide.md)
- ✅ [Day 12｜12 月 10 日：虚拟环境、多模块拆分与 logging / .env 配置](./week02-python-advanced/day12-venv-modules-logging/study_guide.md)
- ✅ [Day 13｜12 月 11 日：自定义异常、异步编程入门与第 2 周验收](./week02-python-advanced/day13-exceptions-async-review/study_guide.md)

---

## 第二阶段：后端开发与数据库（第 3–4 周）

### [第 3 周：HTTP、REST API、Pydantic、pytest 与 FastAPI](./week03-http-rest-fastapi/README.md)（2026.12.14—2026.12.18 · 待开始）· [周复盘](./week03-http-rest-fastapi/week_review.md)
- [Day 14｜12 月 14 日：HTTP 基础与 REST API 设计规范](./week03-http-rest-fastapi/day14-http-rest-basics/study_guide.md)
- [Day 15｜12 月 15 日：FastAPI 路由与任务 CRUD 实战](./week03-http-rest-fastapi/day15-fastapi-intro/study_guide.md)
- [Day 16｜12 月 16 日：类型标注、Pydantic v2 与 FastAPI 数据验证](./week03-http-rest-fastapi/day16-typing-pydantic-validation/study_guide.md)
- [Day 17｜12 月 17 日：FastAPI 依赖注入与异步接口](./week03-http-rest-fastapi/day17-fastapi-di-async/study_guide.md)
- [Day 18｜12 月 18 日：pytest 单元测试、API 接口测试与本周验收](./week03-http-rest-fastapi/day18-pytest-api-testing/study_guide.md)

### [第 4 周：SQL、PostgreSQL 与 Docker](./week04-sql-postgres-docker/README.md)（2026.12.21—2026.12.25 · 待开始）· [周复盘](./week04-sql-postgres-docker/week_review.md)
- [Day 19｜12 月 21 日：SQL 核心查询、多表 JOIN 与聚合统计](./week04-sql-postgres-docker/day19-sql-core-joins/study_guide.md)
- [Day 20｜12 月 22 日：PostgreSQL 建表约束与连接检查](./week04-sql-postgres-docker/day20-postgresql-basics/study_guide.md)
- [Day 21｜12 月 23 日：SQLAlchemy 2.0 ORM 建模与 CRUD](./week04-sql-postgres-docker/day21-sqlalchemy-orm/study_guide.md)
- [Day 22｜12 月 24 日：数据库表关系、级联与事务回滚](./week04-sql-postgres-docker/day22-db-relations-transactions/study_guide.md)
- [Day 23｜12 月 25 日：Docker 容器化与 Docker Compose 编排验收](./week04-sql-postgres-docker/day23-docker-compose-deploy/study_guide.md)

---

## 第三阶段：LLM API、工具调用与 RAG（第 5–7 周）

### [第 5 周：LLM API 与 Prompt Engineering](./week05-llm-api-prompting/README.md)（2026.12.28—2027.01.01 · 待开始）· [周复盘](./week05-llm-api-prompting/week_review.md)
- [Day 24｜12 月 28 日：LLM 核心原理与独立 LLMClient 封装](./week05-llm-api-prompting/day24-llm-fundamentals-client/study_guide.md)
- [Day 25｜12 月 29 日：Prompt Engineering 与模板化设计](./week05-llm-api-prompting/day25-prompt-engineering/study_guide.md)
- [Day 26｜12 月 30 日：结构化输出（JSON Schema + Pydantic 校验修复）](./week05-llm-api-prompting/day26-structured-output/study_guide.md)
- [Day 27｜12 月 31 日：流式输出（SSE）、超时重试与错误处理](./week05-llm-api-prompting/day27-streaming-error-handling/study_guide.md)
- [Day 28｜2027 年 1 月 1 日：FastAPI 论文摘要服务集成与验收测试](./week05-llm-api-prompting/day28-llm-service-testing/study_guide.md)

### [第 6 周：Function Calling 与 Tool Calling](./week06-function-tool-calling/README.md)（2027.01.04—2027.01.08 · 待开始）· [周复盘](./week06-function-tool-calling/week_review.md)
- [Day 29｜1 月 4 日：Function Calling 原理与工具注册参数解析](./week06-function-tool-calling/day29-function-calling-registry/study_guide.md)
- [Day 30｜1 月 5 日：多轮工具调用循环（Agent Loop）](./week06-function-tool-calling/day30-multi-tool-loop/study_guide.md)
- [Day 31｜1 月 6 日：工具异常处理、白名单与安全权限控制](./week06-function-tool-calling/day31-tool-safety-permissions/study_guide.md)
- [Day 32｜1 月 7 日：搜索、计算与本地文件工具集](./week06-function-tool-calling/day32-search-file-tools/study_guide.md)
- [Day 33｜1 月 8 日：Tool-using Assistant 集成与验收测试](./week06-function-tool-calling/day33-tool-assistant-review/study_guide.md)

### [第 7 周：RAG 检索增强生成](./week07-rag-knowledge-base/README.md)（2027.01.11—2027.01.15 · 待开始）· [周复盘](./week07-rag-knowledge-base/week_review.md)
- [Day 34｜1 月 11 日：RAG 原理、文档切分与 Embedding 相似度](./week07-rag-knowledge-base/day34-rag-chunking-embeddings/study_guide.md)
- [Day 35｜1 月 12 日：向量数据库（ChromaDB）入库与过滤检索](./week07-rag-knowledge-base/day35-vector-databases/study_guide.md)
- [Day 36｜1 月 13 日：端到端 RAG 检索生成与来源引用](./week07-rag-knowledge-base/day36-rag-retrieval-pipeline/study_guide.md)
- [Day 37｜1 月 14 日：RAG 优化：切分调优、Hybrid Search 与 Rerank](./week07-rag-knowledge-base/day37-rag-optimization/study_guide.md)
- [Day 38｜1 月 15 日：RAG 量化评估（Recall@K / MRR）与周验收](./week07-rag-knowledge-base/day38-rag-evaluation-review/study_guide.md)

---

## 第四阶段：Agent 框架与工程化（第 8–11 周）

### [第 8 周：LangGraph 与 Agent 工作流](./week08-langgraph-workflows/README.md)（2027.01.18—2027.01.22 · 待开始）· [周复盘](./week08-langgraph-workflows/week_review.md)
- [Day 39｜1 月 18 日：LangGraph 基础、状态管理与条件路由](./week08-langgraph-workflows/day39-langgraph-state-routing/study_guide.md)
- [Day 40｜1 月 19 日：基于 LangGraph 的 ReAct 工具调用 Agent](./week08-langgraph-workflows/day40-react-agent/study_guide.md)
- [Day 41｜1 月 20 日：Planner 与 Executor 多步任务拆解](./week08-langgraph-workflows/day41-planner-executor/study_guide.md)
- [Day 42｜1 月 21 日：Human-in-the-loop 人工审核中断与恢复](./week08-langgraph-workflows/day42-human-in-the-loop/study_guide.md)
- [Day 43｜1 月 22 日：Research Agent V1 组装与架构验收](./week08-langgraph-workflows/day43-research-agent-v1-review/study_guide.md)

### [第 9 周：Agent Memory 与 MCP](./week09-agent-memory-mcp/README.md)（2027.01.25—2027.01.29 · 待开始）· [周复盘](./week09-agent-memory-mcp/week_review.md)
- [Day 44｜1 月 25 日：Agent Memory 上下文管理与 LangGraph Checkpoint](./week09-agent-memory-mcp/day44-memory-and-checkpoints/study_guide.md)
- [Day 45｜1 月 26 日：MCP 协议基础与 MCP Server 开发](./week09-agent-memory-mcp/day45-mcp-server-basics/study_guide.md)
- [Day 46｜1 月 27 日：MCP Client 接入与工具发现调用](./week09-agent-memory-mcp/day46-mcp-client-integration/study_guide.md)
- [Day 47｜1 月 28 日：Agent 任务持久化恢复与异常重试](./week09-agent-memory-mcp/day47-task-recovery-retries/study_guide.md)
- [Day 48｜1 月 29 日：Research Agent V2 集成测试与周验收](./week09-agent-memory-mcp/day48-research-agent-v2-review/study_guide.md)

### [第 10 周：Agent 评估与可观测性](./week10-agent-eval-observability/README.md)（2027.02.01—2027.02.05 · 待开始）· [周复盘](./week10-agent-eval-observability/week_review.md)
- [Day 49｜2 月 1 日：Agent Evaluation 基础与测试集运行器](./week10-agent-eval-observability/day49-agent-eval-basics/study_guide.md)
- [Day 50｜2 月 2 日：RAG 检索指标与回答质量综合评估](./week10-agent-eval-observability/day50-rag-and-answer-eval/study_guide.md)
- [Day 51｜2 月 3 日：Langfuse Trace 链路追踪接入](./week10-agent-eval-observability/day51-langfuse-tracing/study_guide.md)
- [Day 52｜2 月 4 日：Token 用量、API 成本与延迟统计分析](./week10-agent-eval-observability/day52-token-cost-latency/study_guide.md)
- [Day 53｜2 月 5 日：Agent 评估报告生成与全链路测试验收](./week10-agent-eval-observability/day53-eval-report-review/study_guide.md)

### [第 11 周：Agent 工程化与部署](./week11-agent-engineering-deploy/README.md)（2027.02.08—2027.02.12 · 待开始）· [周复盘](./week11-agent-engineering-deploy/week_review.md)
- [Day 54｜2 月 8 日：Redis 缓存与异步并发控制实战](./week11-agent-engineering-deploy/day54-redis-async-concurrency/study_guide.md)
- [Day 55｜2 月 9 日：限流、超时与指数退避重试机制](./week11-agent-engineering-deploy/day55-ratelimit-timeout-retry/study_guide.md)
- [Day 56｜2 月 10 日：Agent 权限隔离与安全防护](./week11-agent-engineering-deploy/day56-agent-security-permissions/study_guide.md)
- [Day 57｜2 月 11 日：FastAPI + PostgreSQL + Redis 全栈 Docker Compose](./week11-agent-engineering-deploy/day57-docker-compose-full/study_guide.md)
- [Day 58｜2 月 12 日：Linux VPS 上线部署与健康冒烟验收](./week11-agent-engineering-deploy/day58-linux-vps-smoke-review/study_guide.md)

---

## 第五阶段：项目完善、简历与面试（第 12–13 周）

### [第 12 周：Research Agent 项目完善](./week12-research-agent-capstone/README.md)（2027.02.15—2027.02.19 · 待开始）· [周复盘](./week12-research-agent-capstone/week_review.md)
- [Day 59｜2 月 15 日：Capstone 项目架构整理与统一配置](./week12-research-agent-capstone/day59-architecture-settings/study_guide.md)
- [Day 60｜2 月 16 日：Agent 工作流优化与 RAG 引用溯源核验](./week12-research-agent-capstone/day60-workflow-citations-polish/study_guide.md)
- [Day 61｜2 月 17 日：数据库任务仓库与执行状态持久化](./week12-research-agent-capstone/day61-db-task-repository/study_guide.md)
- [Day 62｜2 月 18 日：端到端自动化测试套件与代码质量](./week12-research-agent-capstone/day62-testing-code-quality/study_guide.md)
- [Day 63｜2 月 19 日：项目演示脚本、README 与最终项目验收](./week12-research-agent-capstone/day63-demo-docs-acceptance/study_guide.md)

### [第 13 周：简历、面试与实习投递](./week13-resume-interview-jobs/README.md)（2027.02.22—2027.02.26 · 待开始）· [周复盘](./week13-resume-interview-jobs/week_review.md)
- [Day 64｜2 月 22 日：Python、SQL 与后端高频面试刷题](./week13-resume-interview-jobs/day64-python-sql-backend-interview/study_guide.md)
- [Day 65｜2 月 23 日：LLM 与 Agent 系统设计核心面试问答](./week13-resume-interview-jobs/day65-llm-agent-interview/study_guide.md)
- [Day 66｜2 月 24 日：Research Agent 项目 10 分钟答辩准备](./week13-resume-interview-jobs/day66-project-defense-prep/study_guide.md)
- [Day 67｜2 月 25 日：AI Agent / Python 后端实习简历精修](./week13-resume-interview-jobs/day67-resume-crafting/study_guide.md)
- [Day 68｜2 月 26 日：模拟面试、首批投递与 3 月求职执行计划](./week13-resume-interview-jobs/day68-mock-interview-job-plan/study_guide.md)
