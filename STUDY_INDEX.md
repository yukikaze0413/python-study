# AI Agent 实习准备 · 14 周学习资料总索引

> 本目录依据 [readme.md](./readme.md) 构建，覆盖 **2026 年 11 月 23 日 — 2027 年 2 月 28 日** 共 **14 周 / 98 天** 的完整学习资料。

## 目录结构与使用方式

```text
d:\python study\
├── readme.md                          # 原始 14 周总学习计划
├── STUDY_INDEX.md                     # 本总索引（快速跳转每一周、每一天）
├── .gitignore                         # 通用 Python / Docker / .env 忽略规则
├── week01-python-basics/
│   ├── README.md                      # 本周目标、推荐资料、7 天导航与验收标准
│   ├── week_review.md                 # 每周日复盘记录表 + 验收检查清单
│   ├── day01-env-io/
│   │   ├── study_guide.md             # 当天核心讲义（概念详解、示例、任务、避坑、自测）
│   │   ├── exercise.py                # 练习脚手架（含 TODO 与提示，无剧透答案）
│   │   └── notes.md                   # 当日笔记、报错记录、Git 提交与明日待办模板
│   └── ...
└── ... (week02 ~ week14)
```

### 每日学习标准流程（对应 `readme.md` 第一章）

1. **09:00–10:00（概念理解）**：打开当天目录的 `study_guide.md`，阅读核心概念与示例，结合官方资料理解原理。
2. **10:15–12:15（独立编码）**：打开当天练习脚手架（`exercise.py` / SQL / Dockerfile / 测试等），按 `TODO` 提示独立完成实现，**不要直接抄答案**。
3. **14:00–14:45（调试完善）**：运行代码与边界测试，处理异常情况。
4. **14:45–15:15（复盘提交）**：填写当天的 `notes.md`（学会了什么、卡点、报错与解决、明日目标），执行一次 `git commit`。
5. **每周日（复盘验收）**：完成本周 `week_review.md` 中的复盘表与验收清单，确认达标再推进下一周。

---

## 第一阶段：Python 编程与工程基础（第 1–3 周）

### [第 1 周：Python 基础语法](./week01-python-basics/README.md)（2026.11.23—2026.11.29）· [周复盘](./week01-python-basics/week_review.md)
- [Day 01｜11 月 23 日：Python 环境、变量与基本输入输出](./week01-python-basics/day01-env-io/study_guide.md)
- [Day 02｜11 月 24 日：字符串与运算符](./week01-python-basics/day02-strings-operators/study_guide.md)
- [Day 03｜11 月 25 日：条件判断与循环](./week01-python-basics/day03-conditionals-loops/study_guide.md)
- [Day 04｜11 月 26 日：列表、元组、字典与集合](./week01-python-basics/day04-data-structures/study_guide.md)
- [Day 05｜11 月 27 日：函数与代码复用](./week01-python-basics/day05-functions-scope/study_guide.md)
- [Day 06｜11 月 28 日：文件操作、异常与 JSON](./week01-python-basics/day06-files-exceptions-json/study_guide.md)
- [Day 07｜11 月 29 日：第一周复盘与验收](./week01-python-basics/day07-week1-review/study_guide.md)

### [第 2 周：Python 进阶与工程习惯](./week02-python-advanced/README.md)（2026.11.30—2026.12.06）· [周复盘](./week02-python-advanced/week_review.md)
- [Day 08｜11 月 30 日：面向对象编程基础](./week02-python-advanced/day08-oop-basics/study_guide.md)
- [Day 09｜12 月 1 日：继承、组合与特殊方法](./week02-python-advanced/day09-inheritance-composition/study_guide.md)
- [Day 10｜12 月 2 日：Python 常用高级特性](./week02-python-advanced/day10-advanced-syntax/study_guide.md)
- [Day 11｜12 月 3 日：装饰器与上下文管理器](./week02-python-advanced/day11-decorators-context-managers/study_guide.md)
- [Day 12｜12 月 4 日：虚拟环境、包管理与模块](./week02-python-advanced/day12-venv-packages-modules/study_guide.md)
- [Day 13｜12 月 5 日：异常设计与异步编程入门](./week02-python-advanced/day13-exceptions-async-intro/study_guide.md)
- [Day 14｜12 月 6 日：第二周复盘与验收](./week02-python-advanced/day14-week2-review/study_guide.md)

### [第 3 周：Git、测试与 Python 工程化](./week03-git-testing-engineering/README.md)（2026.12.07—2026.12.13）· [周复盘](./week03-git-testing-engineering/week_review.md)
- [Day 15｜12 月 7 日：Git 基础](./week03-git-testing-engineering/day15-git-basics/study_guide.md)
- [Day 16｜12 月 8 日：Git 分支与协作基础](./week03-git-testing-engineering/day16-git-branching/study_guide.md)
- [Day 17｜12 月 9 日：类型标注与 Pydantic](./week03-git-testing-engineering/day17-typing-pydantic/study_guide.md)
- [Day 18｜12 月 10 日：pytest 单元测试](./week03-git-testing-engineering/day18-pytest-unit-testing/study_guide.md)
- [Day 19｜12 月 11 日：日志与项目结构](./week03-git-testing-engineering/day19-logging-project-structure/study_guide.md)
- [Day 20｜12 月 12 日：综合工程练习](./week03-git-testing-engineering/day20-engineering-integration/study_guide.md)
- [Day 21｜12 月 13 日：第三周验收](./week03-git-testing-engineering/day21-week3-review/study_guide.md)

---

## 第二阶段：后端开发与数据库（第 4–5 周）

### [第 4 周：HTTP、REST API 与 FastAPI](./week04-http-rest-fastapi/README.md)（2026.12.14—2026.12.20）· [周复盘](./week04-http-rest-fastapi/week_review.md)
- [Day 22｜12 月 14 日：HTTP 基础](./week04-http-rest-fastapi/day22-http-basics/study_guide.md)
- [Day 23｜12 月 15 日：REST API 设计](./week04-http-rest-fastapi/day23-rest-api-design/study_guide.md)
- [Day 24｜12 月 16 日：FastAPI 入门](./week04-http-rest-fastapi/day24-fastapi-intro/study_guide.md)
- [Day 25｜12 月 17 日：Pydantic 与数据验证](./week04-http-rest-fastapi/day25-pydantic-validation/study_guide.md)
- [Day 26｜12 月 18 日：FastAPI 依赖注入与异步](./week04-http-rest-fastapi/day26-fastapi-di-async/study_guide.md)
- [Day 27｜12 月 19 日：API 测试与错误处理](./week04-http-rest-fastapi/day27-api-testing-errors/study_guide.md)
- [Day 28｜12 月 20 日：第四周验收](./week04-http-rest-fastapi/day28-week4-review/study_guide.md)

### [第 5 周：SQL、PostgreSQL 与 Docker](./week05-sql-postgres-docker/README.md)（2026.12.21—2026.12.27）· [周复盘](./week05-sql-postgres-docker/week_review.md)
- [Day 29｜12 月 21 日：SQL 基础](./week05-sql-postgres-docker/day29-sql-basics/study_guide.md)
- [Day 30｜12 月 22 日：关系型数据库进阶](./week05-sql-postgres-docker/day30-sql-joins-aggregation/study_guide.md)
- [Day 31｜12 月 23 日：PostgreSQL 基础](./week05-sql-postgres-docker/day31-postgresql-basics/study_guide.md)
- [Day 32｜12 月 24 日：SQLAlchemy ORM](./week05-sql-postgres-docker/day32-sqlalchemy-orm/study_guide.md)
- [Day 33｜12 月 25 日：数据库关系与事务](./week05-sql-postgres-docker/day33-db-relations-transactions/study_guide.md)
- [Day 34｜12 月 26 日：Docker 基础](./week05-sql-postgres-docker/day34-docker-basics/study_guide.md)
- [Day 35｜12 月 27 日：Docker Compose 与验收](./week05-sql-postgres-docker/day35-docker-compose-review/study_guide.md)

---

## 第三阶段：LLM API、工具调用与 RAG（第 6–8 周）

### [第 6 周：LLM API 与 Prompt Engineering](./week06-llm-api-prompting/README.md)（2026.12.28—2027.01.03）· [周复盘](./week06-llm-api-prompting/week_review.md)
- [Day 36｜12 月 28 日：LLM 基础原理](./week06-llm-api-prompting/day36-llm-fundamentals/study_guide.md)
- [Day 37｜12 月 29 日：LLM API 调用](./week06-llm-api-prompting/day37-llm-api-client/study_guide.md)
- [Day 38｜12 月 30 日：Prompt Engineering](./week06-llm-api-prompting/day38-prompt-engineering/study_guide.md)
- [Day 39｜12 月 31 日：结构化输出](./week06-llm-api-prompting/day39-structured-output/study_guide.md)
- [Day 40｜2027 年 1 月 1 日：流式输出与错误处理](./week06-llm-api-prompting/day40-streaming-error-handling/study_guide.md)
- [Day 41｜1 月 2 日：LLM 应用综合练习](./week06-llm-api-prompting/day41-llm-service-integration/study_guide.md)
- [Day 42｜1 月 3 日：第六周验收](./week06-llm-api-prompting/day42-week6-review/study_guide.md)

### [第 7 周：Function Calling 与 Tool Calling](./week07-function-tool-calling/README.md)（2027.01.04—2027.01.10）· [周复盘](./week07-function-tool-calling/week_review.md)
- [Day 43｜1 月 4 日：Function Calling 原理](./week07-function-tool-calling/day43-function-calling-basics/study_guide.md)
- [Day 44｜1 月 5 日：工具注册与参数解析](./week07-function-tool-calling/day44-tool-registry-parsing/study_guide.md)
- [Day 45｜1 月 6 日：多工具调用循环](./week07-function-tool-calling/day45-multi-tool-loop/study_guide.md)
- [Day 46｜1 月 7 日：工具异常和安全控制](./week07-function-tool-calling/day46-tool-safety-permissions/study_guide.md)
- [Day 47｜1 月 8 日：搜索与文件工具](./week07-function-tool-calling/day47-search-file-tools/study_guide.md)
- [Day 48｜1 月 9 日：Tool-using Assistant](./week07-function-tool-calling/day48-tool-using-assistant/study_guide.md)
- [Day 49｜1 月 10 日：第七周验收](./week07-function-tool-calling/day49-week7-review/study_guide.md)

### [第 8 周：RAG 检索增强生成](./week08-rag-knowledge-base/README.md)（2027.01.11—2027.01.17）· [周复盘](./week08-rag-knowledge-base/week_review.md)
- [Day 50｜1 月 11 日：RAG 基本原理](./week08-rag-knowledge-base/day50-rag-fundamentals/study_guide.md)
- [Day 51｜1 月 12 日：Embedding](./week08-rag-knowledge-base/day51-embeddings-similarity/study_guide.md)
- [Day 52｜1 月 13 日：向量数据库](./week08-rag-knowledge-base/day52-vector-databases/study_guide.md)
- [Day 53｜1 月 14 日：RAG 检索流程](./week08-rag-knowledge-base/day53-rag-retrieval-pipeline/study_guide.md)
- [Day 54｜1 月 15 日：RAG 优化](./week08-rag-knowledge-base/day54-rag-optimization/study_guide.md)
- [Day 55｜1 月 16 日：RAG 评估](./week08-rag-knowledge-base/day55-rag-evaluation/study_guide.md)
- [Day 56｜1 月 17 日：第八周验收](./week08-rag-knowledge-base/day56-week8-review/study_guide.md)

---

## 第四阶段：Agent 框架与工程化（第 9–12 周）

### [第 9 周：LangGraph 与 Agent 工作流](./week09-langgraph-workflows/README.md)（2027.01.18—2027.01.24）· [周复盘](./week09-langgraph-workflows/week_review.md)
- [Day 57｜1 月 18 日：LangGraph 基础](./week09-langgraph-workflows/day57-langgraph-basics/study_guide.md)
- [Day 58｜1 月 19 日：条件边与状态管理](./week09-langgraph-workflows/day58-conditional-edges-state/study_guide.md)
- [Day 59｜1 月 20 日：ReAct Agent](./week09-langgraph-workflows/day59-react-agent/study_guide.md)
- [Day 60｜1 月 21 日：Planner 与 Executor](./week09-langgraph-workflows/day60-planner-executor/study_guide.md)
- [Day 61｜1 月 22 日：Human-in-the-loop](./week09-langgraph-workflows/day61-human-in-the-loop/study_guide.md)
- [Day 62｜1 月 23 日：Research Agent V1](./week09-langgraph-workflows/day62-research-agent-v1/study_guide.md)
- [Day 63｜1 月 24 日：第九周验收](./week09-langgraph-workflows/day63-week9-review/study_guide.md)

### [第 10 周：Agent Memory 与 MCP](./week10-agent-memory-mcp/README.md)（2027.01.25—2027.01.31）· [周复盘](./week10-agent-memory-mcp/week_review.md)
- [Day 64｜1 月 25 日：Agent Memory 基础](./week10-agent-memory-mcp/day64-agent-memory-basics/study_guide.md)
- [Day 65｜1 月 26 日：LangGraph Checkpoint](./week10-agent-memory-mcp/day65-langgraph-checkpoint/study_guide.md)
- [Day 66｜1 月 27 日：MCP 基础](./week10-agent-memory-mcp/day66-mcp-server-basics/study_guide.md)
- [Day 67｜1 月 28 日：MCP Client](./week10-agent-memory-mcp/day67-mcp-client-integration/study_guide.md)
- [Day 68｜1 月 29 日：Agent 任务恢复与异常](./week10-agent-memory-mcp/day68-task-recovery-retries/study_guide.md)
- [Day 69｜1 月 30 日：Research Agent V2](./week10-agent-memory-mcp/day69-research-agent-v2/study_guide.md)
- [Day 70｜1 月 31 日：第十周验收](./week10-agent-memory-mcp/day70-week10-review/study_guide.md)

### [第 11 周：Agent 评估与可观测性](./week11-agent-eval-observability/README.md)（2027.02.01—2027.02.07）· [周复盘](./week11-agent-eval-observability/week_review.md)
- [Day 71｜2 月 1 日：Agent Evaluation 基础](./week11-agent-eval-observability/day71-agent-eval-basics/study_guide.md)
- [Day 72｜2 月 2 日：RAG 评估](./week11-agent-eval-observability/day72-rag-eval-metrics/study_guide.md)
- [Day 73｜2 月 3 日：回答质量评估](./week11-agent-eval-observability/day73-answer-quality-eval/study_guide.md)
- [Day 74｜2 月 4 日：Langfuse 与 Trace](./week11-agent-eval-observability/day74-langfuse-tracing/study_guide.md)
- [Day 75｜2 月 5 日：Token、成本与延迟](./week11-agent-eval-observability/day75-token-cost-latency/study_guide.md)
- [Day 76｜2 月 6 日：Agent 评估报告](./week11-agent-eval-observability/day76-agent-eval-report/study_guide.md)
- [Day 77｜2 月 7 日：第十一周验收](./week11-agent-eval-observability/day77-week11-review/study_guide.md)

### [第 12 周：Agent 工程化与部署](./week12-agent-engineering-deploy/README.md)（2027.02.08—2027.02.14）· [周复盘](./week12-agent-engineering-deploy/week_review.md)
- [Day 78｜2 月 8 日：Redis 基础](./week12-agent-engineering-deploy/day78-redis-basics/study_guide.md)
- [Day 79｜2 月 9 日：异步与并发](./week12-agent-engineering-deploy/day79-async-concurrency/study_guide.md)
- [Day 80｜2 月 10 日：限流、超时与重试](./week12-agent-engineering-deploy/day80-ratelimit-timeout-retry/study_guide.md)
- [Day 81｜2 月 11 日：Agent 权限和安全](./week12-agent-engineering-deploy/day81-agent-security-permissions/study_guide.md)
- [Day 82｜2 月 12 日：Docker Compose 完整部署](./week12-agent-engineering-deploy/day82-docker-compose-full/study_guide.md)
- [Day 83｜2 月 13 日：Linux VPS 部署](./week12-agent-engineering-deploy/day83-linux-vps-deploy/study_guide.md)
- [Day 84｜2 月 14 日：第十二周验收](./week12-agent-engineering-deploy/day84-week12-review/study_guide.md)

---

## 第五阶段：项目完善、简历与面试（第 13–14 周）

### [第 13 周：Research Agent 项目完善](./week13-research-agent-capstone/README.md)（2027.02.15—2027.02.21）· [周复盘](./week13-research-agent-capstone/week_review.md)
- [Day 85｜2 月 15 日：项目架构整理](./week13-research-agent-capstone/day85-architecture-cleanup/study_guide.md)
- [Day 86｜2 月 16 日：完善 Agent 工作流](./week13-research-agent-capstone/day86-workflow-refinement/study_guide.md)
- [Day 87｜2 月 17 日：完善 RAG 和引用](./week13-research-agent-capstone/day87-rag-citations-polish/study_guide.md)
- [Day 88｜2 月 18 日：数据库与任务管理](./week13-research-agent-capstone/day88-db-task-management/study_guide.md)
- [Day 89｜2 月 19 日：测试与代码质量](./week13-research-agent-capstone/day89-testing-code-quality/study_guide.md)
- [Day 90｜2 月 20 日：项目展示与文档](./week13-research-agent-capstone/day90-demo-documentation/study_guide.md)
- [Day 91｜2 月 21 日：第十三周验收](./week13-research-agent-capstone/day91-week13-review/study_guide.md)

### [第 14 周：简历、面试与实习投递](./week14-resume-interview-jobs/README.md)（2027.02.22—2027.02.28）· [周复盘](./week14-resume-interview-jobs/week_review.md)
- [Day 92｜2 月 22 日：Python 面试复习](./week14-resume-interview-jobs/day92-python-interview-prep/study_guide.md)
- [Day 93｜2 月 23 日：SQL 与后端面试复习](./week14-resume-interview-jobs/day93-sql-backend-interview/study_guide.md)
- [Day 94｜2 月 24 日：LLM 与 Agent 面试复习](./week14-resume-interview-jobs/day94-llm-agent-interview/study_guide.md)
- [Day 95｜2 月 25 日：项目面试准备](./week14-resume-interview-jobs/day95-project-defense-prep/study_guide.md)
- [Day 96｜2 月 26 日：简历制作](./week14-resume-interview-jobs/day96-resume-crafting/study_guide.md)
- [Day 97｜2 月 27 日：模拟面试与开始投递](./week14-resume-interview-jobs/day97-mock-interview-apply/study_guide.md)
- [Day 98｜2 月 28 日：最终验收与求职计划](./week14-resume-interview-jobs/day98-final-review-plan/study_guide.md)
