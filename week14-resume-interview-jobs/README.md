# Week 14：简历、面试与实习投递

> **阶段**：阶段五（项目收尾、工程部署与求职冲刺）  
> **日期**：2027.02.22 — 2027.02.28  
> **本周目标**：把前 13 周积累的技术与项目能力转化为高质量求职材料，完成系统化的技术面试复习与模拟面试，启动集中实习投递，并做好 14 周最终验收与 3 月求职计划。

---

## 本周每日学习导航

| 天数 | 日期 | 主题 | 学习指南 | 实操模板 / 练习文件 | 每日复盘 |
|---|---|---|---|---|---|
| Day 92 | 2月22日 | Python 面试复习 | [study_guide.md](./day92-python-interview-prep/study_guide.md) | [coding_drills.py](./day92-python-interview-prep/coding_drills.py) | [notes.md](./day92-python-interview-prep/notes.md) |
| Day 93 | 2月23日 | SQL 与后端面试复习 | [study_guide.md](./day93-sql-backend-interview/study_guide.md) | [sql_interview_drills.sql](./day93-sql-backend-interview/sql_interview_drills.sql) / [backend_qa_sheet.md](./day93-sql-backend-interview/backend_qa_sheet.md) | [notes.md](./day93-sql-backend-interview/notes.md) |
| Day 94 | 2月24日 | LLM 与 Agent 面试复习 | [study_guide.md](./day94-llm-agent-interview/study_guide.md) | [agent_qa_drill.md](./day94-llm-agent-interview/agent_qa_drill.md) | [notes.md](./day94-llm-agent-interview/notes.md) |
| Day 95 | 2月25日 | 项目面试准备 | [study_guide.md](./day95-project-defense-prep/study_guide.md) | [project_pitch_template.md](./day95-project-defense-prep/project_pitch_template.md) | [notes.md](./day95-project-defense-prep/notes.md) |
| Day 96 | 2月26日 | 简历制作 | [study_guide.md](./day96-resume-crafting/study_guide.md) | [resume_template.md](./day96-resume-crafting/resume_template.md) | [notes.md](./day96-resume-crafting/notes.md) |
| Day 97 | 2月27日 | 模拟面试与开始投递 | [study_guide.md](./day97-mock-interview-apply/study_guide.md) | [mock_interview_scorecard.md](./day97-mock-interview-apply/mock_interview_scorecard.md) / [job_tracker_template.csv](./day97-mock-interview-apply/job_tracker_template.csv) | [notes.md](./day97-mock-interview-apply/notes.md) |
| Day 98 | 2月28日 | 最终验收与求职计划 | [study_guide.md](./day98-final-review-plan/study_guide.md) | [final_acceptance_checklist.md](./day98-final-review-plan/final_acceptance_checklist.md) / [march_job_plan_template.md](./day98-final-review-plan/march_job_plan_template.md) | [notes.md](./day98-final-review-plan/notes.md) |

---

## 目标岗位与投递策略（对齐总计划第四部分）

- **优先搜索岗位关键词**：
  - `AI Agent 开发实习生`
  - `LLM 应用开发实习生`
  - `大模型应用开发实习生`
  - `Python 后端开发实习生`
  - `RAG 开发实习生`
  - `AI 平台开发实习生`
- **投递节奏建议**：
  - 每周投递 **5–10 个匹配岗位**，不要只盯着少数大厂。
  - 重点关注 **北京、上海、杭州、深圳** 的互联网公司、AI 创业公司和企业 AI 团队。
  - 根据不同岗位的 JD 微调简历亮点和项目讲解侧重点（如偏后端则突出 FastAPI / PostgreSQL / Redis / 异步与 Docker，偏 AI 应用则突出 LangGraph / RAG 评估 / Function Calling / MCP）。

---

## 推荐参考资料

- **Python 官方文档（数据模型、asyncio、itertools）**：<https://docs.python.org/zh-cn/3/reference/datamodel.html>
- **PostgreSQL 官方文档（索引与事务隔离）**：<https://www.postgresql.org/docs/current/mvcc.html>
- **FastAPI 官方文档（并发与依赖注入）**：<https://fastapi.tiangolo.com/zh/async/>
- **LangGraph 官方文档（状态图与 Checkpointer）**：<https://langchain-ai.github.io/langgraph/>
- **Model Context Protocol (MCP) 官方文档**：<https://modelcontextprotocol.io/introduction>
- **OpenAI Function Calling & Prompt Engineering 指南**：<https://platform.openai.com/docs/guides/function-calling>
- **Anthropic Building Effective Agents**：<https://www.anthropic.com/research/building-effective-agents>

---

## 本周及 14 周最终验收标准

- [ ] **Python 基础**：能独立编写基础 Python 程序，清晰解释数据类型、可变性、装饰器、生成器、OOP 与异步编程。
- [ ] **后端 API**：能使用 FastAPI + Pydantic 开发后端 API，清晰讲解 HTTP、REST 与后端请求链路。
- [ ] **数据存储**：能使用 PostgreSQL 和 Redis，能手写常见 JOIN / 分组 / 窗口查询并理解索引与事务。
- [ ] **LLM 与工具调用**：能调用 LLM API，能实现 Function Calling，清晰区分 Prompt、Function Calling、RAG、MCP 的边界。
- [ ] **RAG 系统**：能开发 RAG 系统并理解分块、检索、重排、引用溯源与基础评估指标。
- [ ] **Agent 编排**：能使用 LangGraph 构建带状态持久化和断点恢复的 Agent 工作流。
- [ ] **MCP 集成**：理解 MCP 的 Client-Host-Server 架构与基本使用场景。
- [ ] **工程质量**：能完成 pytest 测试、结构化日志、可观测性统计和 Docker Compose 部署。
- [ ] **可演示项目**：有一个完整、可演示的 GitHub Research Agent 项目（含清晰 README 与架构图），并能在 10 分钟内流畅讲解。
- [ ] **求职就绪**：有一份针对 Python / LLM / AI Agent 实习岗位的真实、具体中文简历，完成至少一次全流程模拟面试、投递第一批岗位并制定 3 月求职计划。

> 周日复盘请填写：[week_review.md](./week_review.md)
