# 第 5 周学习复盘（2026.12.28—2027.01.01）

> **复盘日期**：2027 年 1 月 1 日（周五）
> **日期**：2026.12.28 — 2027.01.01（Day 24 — Day 28，每周 5 天制）  
> **阶段**：第三阶段 — LLM 应用开发

---

## 一、每周进度记录表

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

---

## 二、本周验收标准核对

- [ ] 有独立的 LLM Client（`day24-llm-fundamentals-client/llm_client.py` 或整合模块）
- [ ] 支持 Prompt 模板（`day25-prompt-engineering/prompts.py`）
- [ ] 支持结构化 JSON 输出（`day26-structured-output/exercise.py`）
- [ ] 支持流式输出（`day27-streaming-error-handling/exercise.py`）
- [ ] 有超时、重试和错误处理（覆盖超时、429 Rate Limit、5xx 重试、401/400 不重试）
- [ ] 可以通过 FastAPI 调用（`day28-llm-service-testing/app.py` + `day28-llm-service-testing/test_llm_service.py` 通过）

---

## 三、本周核心思考与面试自检

请在不翻阅文档的情况下，用自己的话简短回答以下问题（记录在此）：

1. **为什么工程中要单独封装 `LLMClient`，而不是在每个业务路由里直接调用 `openai.chat.completions.create()`？**
   - 你的回答：

2. **当 LLM 返回的 JSON 带有 Markdown 代码块或缺少必填字段时，你的系统是如何防御和修复的？**
   - 你的回答：

3. **SSE 流式输出对用户体验和后端架构分别带来什么好处？在 FastAPI 中实现时有哪些需要注意的点？**
   - 你的回答：

4. **哪些 API 错误应该重试，哪些错误绝对不应该重试？为什么要加指数退避（Exponential Backoff）和随机抖动（Jitter）？**
   - 你的回答：

5. **本周开发的论文摘要服务，哪些模块可以直接复用到后面的 RAG（第 8 周）与 Research Agent（第 10–13 周）项目中？**
   - 你的回答：

---

## 四、下周衔接准备（第 6 周：Function Calling 与工具系统）

- [ ] 确认本周封装的 `LLMClient` 结构清晰，方便下周扩展 `tools` / `tool_choice` 参数
- [ ] 检查 `.env` 未被提交到 Git（确认 `.gitignore` 包含 `.env`）
- [ ] 将本周代码提交并 Push 到 GitHub
