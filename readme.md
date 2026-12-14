# AI Agent 实习准备：13 周实战学习进度文档（5 天制精简版）

**计划周期：** 2026 年 11 月 23 日—2027 年 2 月 26 日（共 13 周 / 68 天）  
**求职目标：** 2027 年 3 月开始实习，实习 3–6 个月  
**目标岗位：** Python 后端开发实习生、LLM 应用开发实习生、AI Agent 开发实习生  
**每日投入：** 4–5 小时  
**每周安排：** 后续严格 **周一至周五每周 5 天学习**（周末休整或查漏补缺，周五收尾验收）  
**调整说明（2026.12.09 更新）：**
- 已完成第 1 周（Day 01–07）与第 2 周前 4 天（Day 08–11）。
- 取消冗余的独立“原第 3 周”：原 Git 2 天精简为 [GIT_CHEATSHEET.md](./GIT_CHEATSHEET.md) 随手备查；砍掉重复写任务管理器的天数；将原第 3 周核心硬技能（`logging + .env`、类型标注与 `Pydantic v2`、`pytest` 单元测试）分别无缝融合进 **Day 12**、**Day 16**、**Day 18**。
- 自第 3 周（2026.12.14）起，后续 11 周全部精简为 **5 天/周**，总计剩余 **57 个工作日**，**2027 年 2 月 26 日（周五）** 准时完结，无缝衔接 3 月实习求职。
- 详细目录与快速跳转见 [STUDY_INDEX.md](./STUDY_INDEX.md)。

---

# 一、学习执行标准

## 1. 每天固定时间表

建议每天固定在下午或晚上学习。下面以每天 09:00 开始为例，可以整体平移，但尽量保持固定。

| 时间 | 时长 | 任务 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 阅读当天 `study_guide.md` 与官方文档，理解核心概念 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 独立完成当天练习脚本（先读头部任务描述与工具/函数参数速查，再逐个补全 `# TODO`） |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 运行自测 / `pytest`、调试边界条件、完善异常处理 |
| 14:45–15:15 | 30 分钟 | 填写 `notes.md`、Git 提交、记录踩坑与明日待办 |

每天有效学习时间约 4 小时 15 分钟。

## 2. 每天必须完成的事情

- 至少完成一个可以运行并通过自测的代码任务。
- 尽可能独立写代码，不要直接抄答案。
- 对当天的核心代码，能够解释其输入、输出、边界条件与执行流程。
- 遇到报错，在 `notes.md` 记录根因和解决过程。
- 每天至少完成一次 Git Commit（命令随时查阅 [GIT_CHEATSHEET.md](./GIT_CHEATSHEET.md)）。

## 3. 学习阶段与验收原则

| 阶段 | 周数 | 日期范围 | 核心能力 |
|---|---|---|---|
| 第一阶段 | 第 1–2 周 | 2026.11.23—2026.12.11 | Python 基础与进阶、多模块、logging/.env、异常与异步 |
| 第二阶段 | 第 3–4 周 | 2026.12.14—2026.12.25 | HTTP/REST、FastAPI、Pydantic、pytest、SQL/PostgreSQL、Docker |
| 第三阶段 | 第 5–7 周 | 2026.12.28—2027.01.15 | LLM API、Prompt、结构化输出、Function Calling、RAG 知识库 |
| 第四阶段 | 第 8–11 周 | 2027.01.18—2027.02.12 | LangGraph、Memory/Checkpoint、MCP、Eval/Langfuse、Redis/安全/部署 |
| 第五阶段 | 第 12–13 周 | 2027.02.15—2027.02.26 | Research Agent 最终项目打磨、简历、面试与实习投递 |

**重要原则：** 每周五收尾时完成验收测试并填写 `week_review.md`，周末可弹性休整或补齐薄弱点。

---

# 二、13 周逐日学习计划（共 68 天）


## 第一阶段：Python 编程与工程基础（第 1–2 周）

### 第 1 周：Python 基础语法（2026.11.23—2026.12.03 · 已完成）

> 目录：[week01-python-basics/README.md](./week01-python-basics/README.md) ｜ 周复盘：[week_review.md](./week01-python-basics/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 01 | 11 月 23 日 | [Python 环境、变量与基本输入输出](./week01-python-basics/day01-env-io/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 02 | 11 月 24 日 | [字符串与运算符](./week01-python-basics/day02-strings-operators/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 03 | 11 月 25 日 | [条件判断与循环](./week01-python-basics/day03-conditionals-loops/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 04 | 11 月 30 日 | [列表、元组、字典与集合](./week01-python-basics/day04-data-structures/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 05 | 12 月 1 日 | [函数与代码复用](./week01-python-basics/day05-functions-scope/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 06 | 12 月 2 日 | [文件操作、异常与 JSON](./week01-python-basics/day06-files-exceptions-json/study_guide.md) | ✅ 已完成 | `exercise.py`, `sample_students.json`, `students.json` |
| Day 07 | 12 月 3 日 | [第一周复盘与验收](./week01-python-basics/day07-week1-review/study_guide.md) | ✅ 已完成 | `exercise.py`, `tasks.json` |

### 第 2 周：Python 进阶与工程基础（2026.12.04—2026.12.11 · 进行中（剩 2 天））

> 目录：[week02-python-advanced/README.md](./week02-python-advanced/README.md) ｜ 周复盘：[week_review.md](./week02-python-advanced/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 08 | 12 月 4 日 | [面向对象编程基础](./week02-python-advanced/day08-oop-basics/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 09 | 12 月 7 日 | [继承、组合与特殊方法](./week02-python-advanced/day09-inheritance-composition/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 10 | 12 月 8 日 | [Python 常用高级特性](./week02-python-advanced/day10-advanced-syntax/study_guide.md) | ✅ 已完成 | `exercise.py`, `sample.log` |
| Day 11 | 12 月 9 日 | [装饰器与上下文管理器](./week02-python-advanced/day11-decorators-context-managers/study_guide.md) | ✅ 已完成 | `exercise.py` |
| Day 12 | 12 月 10 日 | [虚拟环境、多模块拆分与 logging / .env 配置](./week02-python-advanced/day12-venv-modules-logging/study_guide.md) | ⬜ 待完成 | `.env.example`, `logging_config_exercise.py`, `main.py`, `requirements.txt`, `task_app` |
| Day 13 | 12 月 11 日 | [自定义异常、异步编程入门与第 2 周验收](./week02-python-advanced/day13-exceptions-async-review/study_guide.md) | ⬜ 待完成 | `exercise.py`, `refactor_checklist.md`, `week2_acceptance_exercise.py` |


## 第二阶段：后端开发与数据库（第 3–4 周）

### 第 3 周：HTTP、REST API、Pydantic、pytest 与 FastAPI（2026.12.14—2026.12.18 · 待开始）

> 目录：[week03-http-rest-fastapi/README.md](./week03-http-rest-fastapi/README.md) ｜ 周复盘：[week_review.md](./week03-http-rest-fastapi/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 14 | 12 月 14 日 | [HTTP 基础与 REST API 设计规范](./week03-http-rest-fastapi/day14-http-rest-basics/study_guide.md) | ⬜ 待完成 | `api_spec_template.md`, `exercise.py` |
| Day 15 | 12 月 15 日 | [FastAPI 路由与任务 CRUD 实战](./week03-http-rest-fastapi/day15-fastapi-intro/study_guide.md) | ⬜ 待完成 | `app.py` |
| Day 16 | 12 月 16 日 | [类型标注、Pydantic v2 与 FastAPI 数据验证](./week03-http-rest-fastapi/day16-typing-pydantic-validation/study_guide.md) | ⬜ 待完成 | `app.py`, `pydantic_basics_exercise.py`, `schemas.py` |
| Day 17 | 12 月 17 日 | [FastAPI 依赖注入与异步接口](./week03-http-rest-fastapi/day17-fastapi-di-async/study_guide.md) | ⬜ 待完成 | `app.py` |
| Day 18 | 12 月 18 日 | [pytest 单元测试、API 接口测试与本周验收](./week03-http-rest-fastapi/day18-pytest-api-testing/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `smoke_acceptance_exercise.py`, `task_service.py`, `test_api.py`, `test_task_service.py` |

### 第 4 周：SQL、PostgreSQL 与 Docker（2026.12.21—2026.12.25 · 待开始）

> 目录：[week04-sql-postgres-docker/README.md](./week04-sql-postgres-docker/README.md) ｜ 周复盘：[week_review.md](./week04-sql-postgres-docker/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 19 | 12 月 21 日 | [SQL 核心查询、多表 JOIN 与聚合统计](./week04-sql-postgres-docker/day19-sql-core-joins/study_guide.md) | ⬜ 待完成 | `exercises_part1_basics.sql`, `exercises_part2_joins.sql` |
| Day 20 | 12 月 22 日 | [PostgreSQL 建表约束与连接检查](./week04-sql-postgres-docker/day20-postgresql-basics/study_guide.md) | ⬜ 待完成 | `check_connection.py`, `init_tasks_db.sql` |
| Day 21 | 12 月 23 日 | [SQLAlchemy 2.0 ORM 建模与 CRUD](./week04-sql-postgres-docker/day21-sqlalchemy-orm/study_guide.md) | ⬜ 待完成 | `crud.py`, `database.py`, `models.py` |
| Day 22 | 12 月 24 日 | [数据库表关系、级联与事务回滚](./week04-sql-postgres-docker/day22-db-relations-transactions/study_guide.md) | ⬜ 待完成 | `exercise.py` |
| Day 23 | 12 月 25 日 | [Docker 容器化与 Docker Compose 编排验收](./week04-sql-postgres-docker/day23-docker-compose-deploy/study_guide.md) | ⬜ 待完成 | `.dockerignore.template`, `.env.example`, `docker-compose.template.yml`, `Dockerfile.template` |


## 第三阶段：LLM API、工具调用与 RAG（第 5–7 周）

### 第 5 周：LLM API 与 Prompt Engineering（2026.12.28—2027.01.01 · 待开始）

> 目录：[week05-llm-api-prompting/README.md](./week05-llm-api-prompting/README.md) ｜ 周复盘：[week_review.md](./week05-llm-api-prompting/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 24 | 12 月 28 日 | [LLM 核心原理与独立 LLMClient 封装](./week05-llm-api-prompting/day24-llm-fundamentals-client/study_guide.md) | ⬜ 待完成 | `.env.example`, `exercise.py`, `llm_client.py` |
| Day 25 | 12 月 29 日 | [Prompt Engineering 与模板化设计](./week05-llm-api-prompting/day25-prompt-engineering/study_guide.md) | ⬜ 待完成 | `exercise.py`, `prompts.py` |
| Day 26 | 12 月 30 日 | [结构化输出（JSON Schema + Pydantic 校验修复）](./week05-llm-api-prompting/day26-structured-output/study_guide.md) | ⬜ 待完成 | `exercise.py` |
| Day 27 | 12 月 31 日 | [流式输出（SSE）、超时重试与错误处理](./week05-llm-api-prompting/day27-streaming-error-handling/study_guide.md) | ⬜ 待完成 | `exercise.py` |
| Day 28 | 2027 年 1 月 1 日 | [FastAPI 论文摘要服务集成与验收测试](./week05-llm-api-prompting/day28-llm-service-testing/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `app.py`, `test_llm_service.py` |

### 第 6 周：Function Calling 与 Tool Calling（2027.01.04—2027.01.08 · 待开始）

> 目录：[week06-function-tool-calling/README.md](./week06-function-tool-calling/README.md) ｜ 周复盘：[week_review.md](./week06-function-tool-calling/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 29 | 1 月 4 日 | [Function Calling 原理与工具注册参数解析](./week06-function-tool-calling/day29-function-calling-registry/study_guide.md) | ⬜ 待完成 | `exercise.py`, `tool_registry.py` |
| Day 30 | 1 月 5 日 | [多轮工具调用循环（Agent Loop）](./week06-function-tool-calling/day30-multi-tool-loop/study_guide.md) | ⬜ 待完成 | `agent_loop.py` |
| Day 31 | 1 月 6 日 | [工具异常处理、白名单与安全权限控制](./week06-function-tool-calling/day31-tool-safety-permissions/study_guide.md) | ⬜ 待完成 | `safe_executor.py` |
| Day 32 | 1 月 7 日 | [搜索、计算与本地文件工具集](./week06-function-tool-calling/day32-search-file-tools/study_guide.md) | ⬜ 待完成 | `sample_docs`, `tools.py` |
| Day 33 | 1 月 8 日 | [Tool-using Assistant 集成与验收测试](./week06-function-tool-calling/day33-tool-assistant-review/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `assistant.py`, `test_tool_assistant.py` |

### 第 7 周：RAG 检索增强生成（2027.01.11—2027.01.15 · 待开始）

> 目录：[week07-rag-knowledge-base/README.md](./week07-rag-knowledge-base/README.md) ｜ 周复盘：[week_review.md](./week07-rag-knowledge-base/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 34 | 1 月 11 日 | [RAG 原理、文档切分与 Embedding 相似度](./week07-rag-knowledge-base/day34-rag-chunking-embeddings/study_guide.md) | ⬜ 待完成 | `chunker.py`, `embeddings_lab.py`, `sample_papers` |
| Day 35 | 1 月 12 日 | [向量数据库（ChromaDB）入库与过滤检索](./week07-rag-knowledge-base/day35-vector-databases/study_guide.md) | ⬜ 待完成 | `vector_store.py` |
| Day 36 | 1 月 13 日 | [端到端 RAG 检索生成与来源引用](./week07-rag-knowledge-base/day36-rag-retrieval-pipeline/study_guide.md) | ⬜ 待完成 | `rag_pipeline.py` |
| Day 37 | 1 月 14 日 | [RAG 优化：切分调优、Hybrid Search 与 Rerank](./week07-rag-knowledge-base/day37-rag-optimization/study_guide.md) | ⬜ 待完成 | `rag_tuning.py` |
| Day 38 | 1 月 15 日 | [RAG 量化评估（Recall@K / MRR）与周验收](./week07-rag-knowledge-base/day38-rag-evaluation-review/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `eval_metrics.py`, `eval_questions_template.json`, `eval_report_template.md` |


## 第四阶段：Agent 框架与工程化（第 8–11 周）

### 第 8 周：LangGraph 与 Agent 工作流（2027.01.18—2027.01.22 · 待开始）

> 目录：[week08-langgraph-workflows/README.md](./week08-langgraph-workflows/README.md) ｜ 周复盘：[week_review.md](./week08-langgraph-workflows/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 39 | 1 月 18 日 | [LangGraph 基础、状态管理与条件路由](./week08-langgraph-workflows/day39-langgraph-state-routing/study_guide.md) | ⬜ 待完成 | `conditional_graph.py`, `exercise.py` |
| Day 40 | 1 月 19 日 | [基于 LangGraph 的 ReAct 工具调用 Agent](./week08-langgraph-workflows/day40-react-agent/study_guide.md) | ⬜ 待完成 | `react_agent.py` |
| Day 41 | 1 月 20 日 | [Planner 与 Executor 多步任务拆解](./week08-langgraph-workflows/day41-planner-executor/study_guide.md) | ⬜ 待完成 | `planner_executor.py` |
| Day 42 | 1 月 21 日 | [Human-in-the-loop 人工审核中断与恢复](./week08-langgraph-workflows/day42-human-in-the-loop/study_guide.md) | ⬜ 待完成 | `hitl_agent.py` |
| Day 43 | 1 月 22 日 | [Research Agent V1 组装与架构验收](./week08-langgraph-workflows/day43-research-agent-v1-review/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `architecture_template.md`, `research_agent_v1.py` |

### 第 9 周：Agent Memory 与 MCP（2027.01.25—2027.01.29 · 待开始）

> 目录：[week09-agent-memory-mcp/README.md](./week09-agent-memory-mcp/README.md) ｜ 周复盘：[week_review.md](./week09-agent-memory-mcp/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 44 | 1 月 25 日 | [Agent Memory 上下文管理与 LangGraph Checkpoint](./week09-agent-memory-mcp/day44-memory-and-checkpoints/study_guide.md) | ⬜ 待完成 | `checkpoint_lab.py`, `memory_manager.py` |
| Day 45 | 1 月 26 日 | [MCP 协议基础与 MCP Server 开发](./week09-agent-memory-mcp/day45-mcp-server-basics/study_guide.md) | ⬜ 待完成 | `mcp_server.py` |
| Day 46 | 1 月 27 日 | [MCP Client 接入与工具发现调用](./week09-agent-memory-mcp/day46-mcp-client-integration/study_guide.md) | ⬜ 待完成 | `mcp_client.py` |
| Day 47 | 1 月 28 日 | [Agent 任务持久化恢复与异常重试](./week09-agent-memory-mcp/day47-task-recovery-retries/study_guide.md) | ⬜ 待完成 | `task_recovery.py` |
| Day 48 | 1 月 29 日 | [Research Agent V2 集成测试与周验收](./week09-agent-memory-mcp/day48-research-agent-v2-review/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `research_agent_v2.py`, `test_agent_v2.py` |

### 第 10 周：Agent 评估与可观测性（2027.02.01—2027.02.05 · 待开始）

> 目录：[week10-agent-eval-observability/README.md](./week10-agent-eval-observability/README.md) ｜ 周复盘：[week_review.md](./week10-agent-eval-observability/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 49 | 2 月 1 日 | [Agent Evaluation 基础与测试集运行器](./week10-agent-eval-observability/day49-agent-eval-basics/study_guide.md) | ⬜ 待完成 | `eval_dataset_template.json`, `eval_runner.py` |
| Day 50 | 2 月 2 日 | [RAG 检索指标与回答质量综合评估](./week10-agent-eval-observability/day50-rag-and-answer-eval/study_guide.md) | ⬜ 待完成 | `answer_eval.py`, `retrieval_eval.py` |
| Day 51 | 2 月 3 日 | [Langfuse Trace 链路追踪接入](./week10-agent-eval-observability/day51-langfuse-tracing/study_guide.md) | ⬜ 待完成 | `.env.example`, `tracing_lab.py` |
| Day 52 | 2 月 4 日 | [Token 用量、API 成本与延迟统计分析](./week10-agent-eval-observability/day52-token-cost-latency/study_guide.md) | ⬜ 待完成 | `cost_latency_tracker.py` |
| Day 53 | 2 月 5 日 | [Agent 评估报告生成与全链路测试验收](./week10-agent-eval-observability/day53-eval-report-review/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `evaluation_report_template.md`, `generate_report.py`, `test_eval_pipeline.py` |

### 第 11 周：Agent 工程化与部署（2027.02.08—2027.02.12 · 待开始）

> 目录：[week11-agent-engineering-deploy/README.md](./week11-agent-engineering-deploy/README.md) ｜ 周复盘：[week_review.md](./week11-agent-engineering-deploy/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 54 | 2 月 8 日 | [Redis 缓存与异步并发控制实战](./week11-agent-engineering-deploy/day54-redis-async-concurrency/study_guide.md) | ⬜ 待完成 | `async_search_lab.py`, `redis_cache.py` |
| Day 55 | 2 月 9 日 | [限流、超时与指数退避重试机制](./week11-agent-engineering-deploy/day55-ratelimit-timeout-retry/study_guide.md) | ⬜ 待完成 | `resilience.py` |
| Day 56 | 2 月 10 日 | [Agent 权限隔离与安全防护](./week11-agent-engineering-deploy/day56-agent-security-permissions/study_guide.md) | ⬜ 待完成 | `security_checklist.md`, `security_guard.py` |
| Day 57 | 2 月 11 日 | [FastAPI + PostgreSQL + Redis 全栈 Docker Compose](./week11-agent-engineering-deploy/day57-docker-compose-full/study_guide.md) | ⬜ 待完成 | `.env.example`, `docker-compose.template.yml`, `Dockerfile.template` |
| Day 58 | 2 月 12 日 | [Linux VPS 上线部署与健康冒烟验收](./week11-agent-engineering-deploy/day58-linux-vps-smoke-review/study_guide.md) | ⬜ 待完成 | `acceptance_checklist.md`, `deploy_debian_vps.sh.template`, `health_smoke_test.py`, `vps_deploy_runbook.md` |


## 第五阶段：项目完善、简历与面试（第 12–13 周）

### 第 12 周：Research Agent 项目完善（2027.02.15—2027.02.19 · 待开始）

> 目录：[week12-research-agent-capstone/README.md](./week12-research-agent-capstone/README.md) ｜ 周复盘：[week_review.md](./week12-research-agent-capstone/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 59 | 2 月 15 日 | [Capstone 项目架构整理与统一配置](./week12-research-agent-capstone/day59-architecture-settings/study_guide.md) | ⬜ 待完成 | `architecture_doc_template.md`, `settings_template.py` |
| Day 60 | 2 月 16 日 | [Agent 工作流优化与 RAG 引用溯源核验](./week12-research-agent-capstone/day60-workflow-citations-polish/study_guide.md) | ⬜ 待完成 | `citation_verifier.py`, `workflow_refinement.py` |
| Day 61 | 2 月 17 日 | [数据库任务仓库与执行状态持久化](./week12-research-agent-capstone/day61-db-task-repository/study_guide.md) | ⬜ 待完成 | `task_repository.py` |
| Day 62 | 2 月 18 日 | [端到端自动化测试套件与代码质量](./week12-research-agent-capstone/day62-testing-code-quality/study_guide.md) | ⬜ 待完成 | `test_capstone_suite.py` |
| Day 63 | 2 月 19 日 | [项目演示脚本、README 与最终项目验收](./week12-research-agent-capstone/day63-demo-docs-acceptance/study_guide.md) | ⬜ 待完成 | `demo_script_template.md`, `final_project_acceptance.md`, `project_readme_template.md` |

### 第 13 周：简历、面试与实习投递（2027.02.22—2027.02.26 · 待开始）

> 目录：[week13-resume-interview-jobs/README.md](./week13-resume-interview-jobs/README.md) ｜ 周复盘：[week_review.md](./week13-resume-interview-jobs/week_review.md)

| 天数 | 日期 | 主题 | 状态 | 核心文件 |
|---|---|---|---|---|
| Day 64 | 2 月 22 日 | [Python、SQL 与后端高频面试刷题](./week13-resume-interview-jobs/day64-python-sql-backend-interview/study_guide.md) | ⬜ 待完成 | `backend_qa_sheet.md`, `coding_drills.py`, `sql_interview_drills.sql` |
| Day 65 | 2 月 23 日 | [LLM 与 Agent 系统设计核心面试问答](./week13-resume-interview-jobs/day65-llm-agent-interview/study_guide.md) | ⬜ 待完成 | `agent_qa_drill.md` |
| Day 66 | 2 月 24 日 | [Research Agent 项目 10 分钟答辩准备](./week13-resume-interview-jobs/day66-project-defense-prep/study_guide.md) | ⬜ 待完成 | `project_pitch_template.md` |
| Day 67 | 2 月 25 日 | [AI Agent / Python 后端实习简历精修](./week13-resume-interview-jobs/day67-resume-crafting/study_guide.md) | ⬜ 待完成 | `resume_template.md` |
| Day 68 | 2 月 26 日 | [模拟面试、首批投递与 3 月求职执行计划](./week13-resume-interview-jobs/day68-mock-interview-job-plan/study_guide.md) | ⬜ 待完成 | `final_acceptance_checklist.md`, `job_tracker_template.csv`, `march_job_plan_template.md`, `mock_interview_scorecard.md` |

---

# 三、Research Agent 最终项目要求

这是整个 13 周计划最重要的项目。不要把它做成简单的 ChatGPT 套壳，而要体现后端、RAG、工具调用、工作流和评估能力。

## 1. 项目功能

用户输入：

> 帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展。

Agent 执行：

1. 分析用户研究需求。
2. Planner 生成研究计划。
3. 调用搜索工具获取相关资料。
4. 使用 RAG 检索本地论文知识库。
5. 对资料进行归纳和对比。
6. 生成带来源引用的研究报告。
7. 保存任务、执行记录和结果。
8. 用户可以查看历史任务和恢复中断任务。

## 2. 技术栈

| 模块 | 技术 |
|---|---|
| 编程语言 | Python |
| 后端 | FastAPI |
| 数据验证 | Pydantic |
| Agent 工作流 | LangGraph |
| 模型 | LLM API |
| 工具调用 | Function Calling |
| 知识库 | Embedding + Vector Search |
| 数据库 | PostgreSQL |
| 缓存 | Redis |
| 外部工具 | MCP |
| 测试 | pytest |
| 部署 | Docker Compose + Linux |
| 评估 | Langfuse + RAG 评估指标 |

## 3. 项目最终验收

- [ ] 能通过 API 创建研究任务。
- [ ] 能自动规划研究步骤。
- [ ] 能调用至少 3 个工具。
- [ ] 能检索本地论文知识库。
- [ ] 回答能够提供来源引用。
- [ ] 能保存任务和执行状态。
- [ ] 能恢复中断任务。
- [ ] 有至少 30 个测试任务。
- [ ] 有基本的执行成本和延迟统计。
- [ ] Docker Compose 可以启动项目。
- [ ] 能部署到 Linux VPS。
- [ ] GitHub 有完整 README 和架构图。

---

# 四、求职时间安排

不要等到第 13 周才开始找岗位。

| 时间 | 应做的事情 |
|---|---|
| 第 3 周 | 完善 GitHub 项目主页，关注 Python 后端实习岗位 |
| 第 4 周 | 开始关注 Python 后端 / FastAPI 实习岗位 |
| 第 7 周 | 关注 LLM、RAG、AI 应用开发岗位 |
| 第 8–9 周 | 开始投递要求较基础的 Agent 实习岗位 |
| 第 10–11 周 | 根据 JD 调整项目和技术栈 |
| 第 12 周 | 完善项目展示、评估报告与 GitHub 文档 |
| 第 13 周 | 精修简历、集中投递与模拟面试 |
| 3 月开始 | 持续投递、面试和争取实习机会 |

建议每周投递 5–10 个匹配岗位，不要只盯着少数大厂。可以关注北京、上海、杭州、深圳的互联网公司、AI 创业公司和企业 AI 团队。

优先搜索这些岗位关键词：

- AI Agent 开发实习生
- LLM 应用开发实习生
- 大模型应用开发实习生
- Python 后端开发实习生
- RAG 开发实习生
- AI 平台开发实习生

---

# 五、建议使用的学习工具

| 工具 | 用途 |
|---|---|
| Visual Studio Code | Python 开发 |
| Miniconda / venv | Python 环境管理 |
| Git + GitHub | 代码版本管理 |
| PyCharm（可选） | Python 项目开发 |
| PostgreSQL | 数据库 |
| Docker Desktop | 本地容器运行 |
| Postman / Apifox | API 调试 |
| Jupyter Notebook | 实验和数据分析 |
| Debian VPS | 远程部署 |
| ChatGPT | 辅助理解、代码审查和排错 |

不建议在这个阶段花大量时间折腾本地大模型。调用 API 足够完成整个项目。你的 RTX 5060 Ti 可以留给后续小模型实验和本地开发，但不是完成这套计划的前提。

---

# 六、暂时不要学习的内容

为了保证 2027 年 3 月前具备实习竞争力，以下内容暂时不作为主线：

- C++ 深入学习
- CUDA / Triton
- Kubernetes
- 大模型预训练
- RLHF、PPO、GRPO
- 复杂 Multi-Agent 框架
- 同时学习 LangChain、CrewAI、AutoGen 等多个框架
- 大型本地模型部署与微调

这些并不是不重要，而是当前阶段投入产出比不高。先把 Python、后端、LLM 应用和 Agent 工程能力做扎实。

---

# 七、每周进度记录模板

每周五收尾复盘时填写：

| 项目 | 记录 |
|---|---|
| 本周完成内容 | |
| 本周 GitHub 提交次数 | |
| 完成的练习数量 | |
| 本周项目进度 | |
| 仍然不理解的知识点 | |
| 遇到的主要 Bug | |
| 是否达到本周验收标准 | |
| 下周需要补充的内容 | |

## 最终执行原则

1. **先独立写，再使用 AI 辅助。** AI 可以帮你解释、排错和审查，但你必须能解释最终代码。
2. **以项目为中心学习。** 不要无限刷课程，每周都要留下可运行的代码。
3. **不要追求技术栈数量。** 熟练掌握一套 Python + FastAPI + LangGraph 技术栈，比浅尝十个 Agent 框架更有价值。
4. **优先保证基础能力。** 如果连 Python、HTTP、SQL 和异步编程都不熟悉，直接堆 Agent 框架很容易只会调用 API。
5. **第 7 周开始关注岗位，第 9 周开始尝试投递。** 求职和学习应该并行，而不是等到全部学完才开始。

**最终目标不是在 13 周内成为资深 Agent 工程师，而是达到能够独立开发一个基础 LLM Agent 应用、理解其工程架构，并能在实习面试中清楚解释自己项目的水平。**