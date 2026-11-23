# 第 13 周：Research Agent 项目完善（Capstone 整合周）

> **阶段**：第五阶段：项目完善与求职准备  
> **日期**：2027.02.15 — 2027.02.21（Day 85 — Day 91）  
> **项目名称建议**：**Research Agent — An LLM-powered Research Assistant**  
> **项目定位**：输入一个研究主题（例如：*“帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展”*），Agent 自动规划研究任务、调用外部工具搜索资料、通过 RAG 检索本地论文知识库、交叉验证证据并生成带可追溯引用的结构化研究报告，同时支持任务持久化、执行追踪与断点恢复。

---

## 本周核心目标

把前面 12 周零散掌握的 **Python、FastAPI、PostgreSQL、Redis、RAG、Function Calling、LangGraph、MCP、Langfuse 评估、Docker Compose 与 Linux 部署** 整合成一个**结构清晰、可稳定运行、可测试、可展示**的完整工程项目，为第 14 周的简历投递与技术面试打造核心代表作。

> **关键原则**：不要把最终项目做成简单的 ChatGPT 套壳！面试官看重的是你的**分层架构意识、工作流稳定性、引用可追溯性、任务持久化与断点恢复、自动化测试、可观测性与工程文档能力**。

---

## 推荐学习与参考资源

- **FastAPI 官方文档（项目结构与依赖注入）**：[Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- **Pydantic Settings 官方文档**：[Settings Management](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- **LangGraph 官方文档（Persistence & Checkpointing）**：[LangGraph Persistence](https://langchain-ai.github.io/langgraph/concepts/persistence/)
- **pytest 官方文档（Fixtures & Monkeypatch）**：[pytest Documentation](https://docs.pytest.org/en/stable/)
- **Langfuse 官方文档（Tracing & Evaluation）**：[Langfuse Docs](https://langfuse.com/docs)
- **项目规范参考**：[12-Factor App（配置与日志最佳实践）](https://12factor.net/)

---

## 每日学习导航

| 天数 | 日期 | 主题 | 核心产出 | 目录入口 |
|---|---|---|---|---|
| **Day 85** | 2 月 15 日 | 项目架构整理 | 统一 `Settings` 配置 + 系统架构与模块职责文档 | [day85-architecture-cleanup](./day85-architecture-cleanup/study_guide.md) |
| **Day 86** | 2 月 16 日 | 完善 Agent 工作流 | Planner/Executor 稳定性优化、工具重试与降级策略 | [day86-workflow-refinement](./day86-workflow-refinement/study_guide.md) |
| **Day 87** | 2 月 17 日 | 完善 RAG 和引用 | 论文切分优化、引用溯源与“幻觉引用”校验器 | [day87-rag-citations-polish](./day87-rag-citations-polish/study_guide.md) |
| **Day 88** | 2 月 18 日 | 数据库与任务管理 | 任务/状态/报告持久化数据模型与断点恢复查询 | [day88-db-task-management](./day88-db-task-management/study_guide.md) |
| **Day 89** | 2 月 19 日 | 测试与代码质量 | API + Agent 工作流 + 异常场景 pytest 自动化测试套件 | [day89-testing-code-quality](./day89-testing-code-quality/study_guide.md) |
| **Day 90** | 2 月 20 日 | 项目展示与文档 | 工业级 GitHub README、架构图与 5 分钟演示脚本 | [day90-demo-documentation](./day90-demo-documentation/study_guide.md) |
| **Day 91** | 2 月 21 日 | 第十三周验收 | 全链路端到端验收 + 项目最终验收清单（12 项） | [day91-week13-review](./day91-week13-review/study_guide.md) |

---

## 本周验收标准（对应计划表要求）

- [ ] **有完整项目架构**：FastAPI、Agent、RAG、数据库、配置模块职责清晰，无循环依赖，能口述模块交互关系。
- [ ] **有可运行的 Research Agent**：输入复杂研究主题（如 EEG Semantic Decoding），能多步规划并稳定跑完端到端流程。
- [ ] **有 RAG 和工具调用**：结合本地论文向量检索与至少 3 个外部工具（如论文检索、网页搜索、证据摘要/MCP 工具），且引用可追溯。
- [ ] **有任务持久化**：任务信息、Agent 每步执行状态和最终报告落库 PostgreSQL，支持历史查询和中断任务恢复。
- [ ] **有自动化测试**：覆盖核心 API、Agent 主流程与异常失败场景，`pytest` 一键通过。
- [ ] **有评估报告**：包含至少 30 个测试任务的评估结果、RAG 引用指标以及基本的 Token 成本与延迟统计。
- [ ] **有 GitHub README 和演示流程**：含架构图、启动步骤、API 示例、运行截图与完整 Demo 演示脚本。

---

## 周末复盘入口

完成 Day 91 验收后，请填写本周复盘文档：[week_review.md](./week_review.md)。
