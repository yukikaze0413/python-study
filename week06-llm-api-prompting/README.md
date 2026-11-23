# 第 6 周：LLM API 与 Prompt Engineering

> **阶段**：第三阶段 — LLM 应用开发  
> **日期**：2026.12.28 — 2027.01.03  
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

| 天数 | 日期 | 主题 | 核心产出 | 目录链接 |
|---|---|---|---|---|
| Day 36 | 2026.12.28（周一） | LLM 基础原理 | Token/上下文实验 + 首次 API 对话 | [day36-llm-fundamentals](./day36-llm-fundamentals/study_guide.md) |
| Day 37 | 2026.12.29（周二） | LLM API 调用 | 独立可复用的 `LLMClient` 封装 | [day37-llm-api-client](./day37-llm-api-client/study_guide.md) |
| Day 38 | 2026.12.30（周三） | Prompt Engineering | 论文摘要 Prompt 模板 + A/B 对比实验 | [day38-prompt-engineering](./day38-prompt-engineering/study_guide.md) |
| Day 39 | 2026.12.31（周四） | 结构化输出 | Pydantic 论文信息抽取 + JSON 校验/修复 | [day39-structured-output](./day39-structured-output/study_guide.md) |
| Day 40 | 2027.01.01（周五） | 流式输出与错误处理 | SSE 流式接口 + 超时/重试/限流处理 | [day40-streaming-error-handling](./day40-streaming-error-handling/study_guide.md) |
| Day 41 | 2027.01.02（周六） | LLM 应用综合练习 | FastAPI 论文摘要服务（结构化 + 流式） | [day41-llm-service-integration](./day41-llm-service-integration/study_guide.md) |
| Day 42 | 2027.01.03（周日） | 第六周验收 | 验收清单核查 + 自动化冒烟测试 + 周复盘 | [day42-week6-review](./day42-week6-review/study_guide.md) |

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

## 周末复盘入口

完成 Day 42 验收后，请填写 [week_review.md](./week_review.md) 完成本周进度记录与反思。
