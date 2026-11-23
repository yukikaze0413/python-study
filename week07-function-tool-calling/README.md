# 第 7 周：Function Calling 与 Tool Calling

- **阶段**：第三阶段（LLM API、工具调用与 RAG）
- **日期**：2027.01.04 — 2027.01.10
- **本周目标**：理解 Agent 与普通 LLM Chatbot 的区别，掌握工具调用（Function Calling / Tool Calling）的完整执行流程，能够独立构建一个具备注册、参数校验、多轮循环、安全控制和日志记录能力的 Tool-using Assistant。

---

## 本周学习全景

在第 6 周，你已经能够通过 LLM API 完成对话、Prompt 工程和结构化 JSON 输出。从第 7 周开始，我们正式迈向 **AI Agent 的核心能力——让模型使用外部工具**。

```text
用户输入
  │
  ▼
LLM 推理（结合 System Prompt + 历史消息 + Tool Schemas）
  │
  ├── 直接回答 ──► 输出最终回复给用户
  │
  └── 返回 tool_calls（工具名 + JSON 参数）
        │
        ▼
  Tool Registry 查找工具 ──► Pydantic 参数校验 ──► 权限/白名单/超时安全执行
        │
        ▼
  将执行结果包装为 role="tool" 消息追加到 messages，再次请求 LLM（循环直至结束或达到 max_steps）
```

---

## 每日学习导航

| 天数 | 日期 | 主题 | 核心产出 | 学习入口 |
|---|---|---|---|---|
| Day 43 | 01 月 04 日（周一） | Function Calling 原理 | 工具 Schema 定义与计算器工具调用 | [study_guide.md](./day43-function-calling-basics/study_guide.md) / [exercise.py](./day43-function-calling-basics/exercise.py) / [notes.md](./day43-function-calling-basics/notes.md) |
| Day 44 | 01 月 05 日（周二） | 工具注册与参数解析 | `ToolRegistry` 类与 Pydantic 参数验证 | [study_guide.md](./day44-tool-registry-parsing/study_guide.md) / [tool_registry.py](./day44-tool-registry-parsing/tool_registry.py) / [notes.md](./day44-tool-registry-parsing/notes.md) |
| Day 45 | 01 月 06 日（周三） | 多工具调用循环 | 支持连续多步工具调用的 `AgentLoop` | [study_guide.md](./day45-multi-tool-loop/study_guide.md) / [agent_loop.py](./day45-multi-tool-loop/agent_loop.py) / [notes.md](./day45-multi-tool-loop/notes.md) |
| Day 46 | 01 月 07 日（周四） | 工具异常和安全控制 | 白名单、权限校验、超时控制与错误反馈 | [study_guide.md](./day46-tool-safety-permissions/study_guide.md) / [safe_executor.py](./day46-tool-safety-permissions/safe_executor.py) / [notes.md](./day46-tool-safety-permissions/notes.md) |
| Day 47 | 01 月 08 日（周五） | 搜索与文件工具 | 本地文件检索 + 安全计算器 + 模拟搜索三工具组合 | [study_guide.md](./day47-search-file-tools/study_guide.md) / [tools.py](./day47-search-file-tools/tools.py) / [notes.md](./day47-search-file-tools/notes.md) |
| Day 48 | 01 月 09 日（周六） | Tool-using Assistant | 完整多轮对话工具助手与结构化调用日志 | [study_guide.md](./day48-tool-using-assistant/study_guide.md) / [assistant.py](./day48-tool-using-assistant/assistant.py) / [notes.md](./day48-tool-using-assistant/notes.md) |
| Day 49 | 01 月 10 日（周日） | 第七周验收 | 验收清单与 `pytest` 端到端集成测试 | [study_guide.md](./day49-week7-review/study_guide.md) / [acceptance_checklist.md](./day49-week7-review/acceptance_checklist.md) / [test_tool_assistant.py](./day49-week7-review/test_tool_assistant.py) / [notes.md](./day49-week7-review/notes.md) |

---

## 环境与依赖准备

建议复用第 6 周创建的 Python 3.11+ 虚拟环境，并确认已安装以下常用包：

```bash
pip install openai pydantic pytest python-dotenv
```

> 说明：你可以使用 OpenAI API，也可以使用任意兼容 OpenAI Chat Completions 协议且支持 Tool Calling 的模型服务（如 DeepSeek、Qwen/DashScope、SiliconFlow 等），只需配置环境变量 `OPENAI_API_KEY`、`OPENAI_BASE_URL` 和 `OPENAI_MODEL`。如果当天暂时不想消耗额度，练习脚手架也支持结合 Mock 响应完成离线调试，但**本周验收前必须用真实 LLM API 完整跑通至少一次端到端任务**。

---

## 推荐资料

- **OpenAI Function Calling 官方文档**：<https://platform.openai.com/docs/guides/function-calling>
- **Hugging Face LLM Course（Agents & Tools 章节）**：<https://huggingface.co/learn/llm-course/>
- **JSON Schema 官方指南**：<https://json-schema.org/understanding-json-schema/>
- **Pydantic v2 JSON Schema 文档**：<https://docs.pydantic.dev/latest/concepts/json_schema/>
- **Anthropic Building Effective Agents（工具设计最佳实践）**：<https://www.anthropic.com/research/building-effective-agents>
- **Python `ast` 模块官方文档（安全表达式解析）**：<https://docs.python.org/3/library/ast.html>

---

## 本周验收标准（对应计划总表）

- [ ] 至少 3 个可调用工具（例如本地文件检索、安全计算器、模拟网络搜索）。
- [ ] 能根据自然语言问题自动选择合适工具，或在无需工具时直接回答。
- [ ] 能执行多轮/多步工具调用循环，并将工具执行结果正确回传给模型，且有 `max_steps` 终止保护。
- [ ] 能处理工具异常（参数校验失败、JSON 解析失败、执行异常、超时）与安全控制（白名单、权限检查、路径越界拦截）。
- [ ] 能不看代码、画图讲清楚从用户输入到模型决策、工具执行、结果回填再到最终回答的完整流程。

---

## 周日复盘入口

- 请在 Day 49 完成代码验收后填写：[week_review.md](./week_review.md)
