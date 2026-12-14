# 第 5 周：LLM API 与 Prompt Engineering

> **阶段**：第三阶段 — LLM 应用开发  
> **日期**：2026.12.28 — 2027.01.01（Day 24 — Day 28，每周 5 天制）  
> **本周目标**：理解大语言模型应用开发流程，能通过 API 构建可靠的 LLM 服务。

---

## 本周说明与环境准备

本周正式进入 **LLM 应用开发** 阶段。在前五周掌握 Python 基础、面向对象、异步编程、FastAPI、SQL 与 Docker 之后，本周你将把大语言模型作为一项**可编程的后端能力**集成到工程代码中。

> **重要原则（来自总纲）**：  
> 可以使用 OpenAI API，也可以使用**兼容 OpenAI API 格式**的其他模型服务（如 DeepSeek、通义千问 DashScope、硅基流动 SiliconFlow、智谱 GLM、OpenRouter 等）。**不要把时间浪费在本地部署大型模型上。**

建议提前安装本周所需依赖（推荐在虚拟环境中执行）：

```bash
pip install openai pydantic python-dotenv tiktoken httpx fastapi uvicorn pytest
```

---

## 推荐学习资料

- [Hugging Face LLM Course](https://huggingface.co/learn/llm-course/) — 直观理解 Transformer、Tokenization 与大模型工作原理
- [OpenAI API 官方文档](https://platform.openai.com/docs/) — Chat Completions、Structured Outputs、Streaming 与错误码权威参考
- [OpenAI Prompt Engineering Guide](https://platform.openai.com/docs/guides/prompt-engineering) — 工程化提示词设计原则
- [Anthropic Prompt Engineering Overview](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview) — 系统化 Prompt 结构与角色约束最佳实践
- [Pydantic v2 官方文档](https://docs.pydantic.dev/latest/) — 结构化输出 Schema 定义与校验

---

## 每日学习导航

| 天数 | 日期 | 主题 | 学习指南 | 练习脚手架 | 每日笔记 |
|---|---|---|---|---|---|
| Day 24 | 12 月 28 日 | LLM 核心原理与独立 LLMClient 封装 | [study_guide.md](./day24-llm-fundamentals-client/study_guide.md) | [.env.example](./day24-llm-fundamentals-client/.env.example) / [exercise.py](./day24-llm-fundamentals-client/exercise.py) / [llm_client.py](./day24-llm-fundamentals-client/llm_client.py) | [notes.md](./day24-llm-fundamentals-client/notes.md) |
| Day 25 | 12 月 29 日 | Prompt Engineering 与模板化设计 | [study_guide.md](./day25-prompt-engineering/study_guide.md) | [exercise.py](./day25-prompt-engineering/exercise.py) / [prompts.py](./day25-prompt-engineering/prompts.py) | [notes.md](./day25-prompt-engineering/notes.md) |
| Day 26 | 12 月 30 日 | 结构化输出（JSON Schema + Pydantic 校验修复） | [study_guide.md](./day26-structured-output/study_guide.md) | [exercise.py](./day26-structured-output/exercise.py) | [notes.md](./day26-structured-output/notes.md) |
| Day 27 | 12 月 31 日 | 流式输出（SSE）、超时重试与错误处理 | [study_guide.md](./day27-streaming-error-handling/study_guide.md) | [exercise.py](./day27-streaming-error-handling/exercise.py) | [notes.md](./day27-streaming-error-handling/notes.md) |
| Day 28 | 2027 年 1 月 1 日 | FastAPI 论文摘要服务集成与验收测试 | [study_guide.md](./day28-llm-service-testing/study_guide.md) | [acceptance_checklist.md](./day28-llm-service-testing/acceptance_checklist.md) / [app.py](./day28-llm-service-testing/app.py) / [test_llm_service.py](./day28-llm-service-testing/test_llm_service.py) | [notes.md](./day28-llm-service-testing/notes.md) |

---

## 本周验收标准（来自主学习计划）

周末复盘时请逐项核对，确保全部勾选并有代码佐证：

- [ ] 有独立的 `LLMClient`（支持配置切换 `base_url` / `api_key` / `model`，不把 API Key 硬编码在代码中）
- [ ] 支持 Prompt 模板（System/User 分离、变量注入、清晰的任务与格式约束）
- [ ] 支持结构化 JSON 输出（结合 Pydantic 模型完成校验，并能处理非法 JSON 或缺失字段）
- [ ] 支持流式输出（基于生成器 / SSE 实时输出 Token）
- [ ] 有超时、重试（指数退避）和错误处理（区分 429 限流、5xx 服务端错误、4xx 参数/认证错误与超时）
- [ ] 可以通过 FastAPI 调用（具备健康检查、结构化摘要接口与流式摘要接口，并有日志与基础测试）

---

## 周五复盘入口

完成 Day 28 验收后，请填写 [week_review.md](./week_review.md) 完成本周进度记录与反思。
