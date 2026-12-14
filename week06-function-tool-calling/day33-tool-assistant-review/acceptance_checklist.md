# 第 7 周验收清单（Day 49｜2027-01-10）

> **验收原则**：对照计划总表第 7 周验收标准逐项实测。如果某项未达标，请先修复对应代码再进入第 8 周（RAG 基础与知识库检索）。

---

## 一、核心功能验收（对应总表 5 项硬指标）

### 1. 至少 3 个可调用工具
- [ ] 已实现并注册 `search_local_files`（本地文档检索）
- [ ] 已实现并注册 `read_local_file`（本地文档安全读取，支持截断）
- [ ] 已实现并注册 `safe_calculate`（AST 安全计算器，未调用 `eval()`）
- [ ] 已实现并注册 `mock_web_search`（模拟网络搜索，返回带 URL 的结构化结果）
- [ ] 所有工具均通过 Pydantic 自动导出合法 OpenAI Tool Schema

### 2. 能自动选择工具
- [ ] 提问纯概念问题（如“什么是 Function Calling？”）时，模型直接回复，不滥用工具
- [ ] 提问预算/笔记问题时，自动选择本地文件检索/读取工具
- [ ] 提问数学计算问题时，自动选择 `safe_calculate`
- [ ] 提问外部论文/趋势问题时，自动选择 `mock_web_search`

### 3. 能执行多轮工具调用
- [ ] 单次任务内可完成至少 2 步串联工具调用（例：先查 `project_budget_2027.txt` → 再用 `safe_calculate` 计算占比）
- [ ] 支持单轮内并行多个 `tool_calls`，且每个 `tool_call_id` 都有对应 `role="tool"` 回填
- [ ] 多轮用户追问时（Turn 1 → Turn 2），能正确记住上一轮上下文
- [ ] 触发 `max_steps` 时安全终止，不发生死循环

### 4. 能处理工具异常与安全控制
- [ ] 未知工具名 → 返回 `TOOL_NOT_FOUND`，程序不崩溃
- [ ] 非白名单工具 → 返回 `TOOL_NOT_ALLOWED`，且不暴露在导出 Schema 中
- [ ] 参数 JSON 损坏 / 缺少必填字段 / 多余非法字段 → 返回 `INVALID_ARGUMENTS`
- [ ] 路径穿越（如 `../tools.py`、`../../etc/passwd`）→ 被沙箱校验拦截
- [ ] 恶意计算表达式（如 `__import__('os').system(...)`、`9 ** 999`、`1 / 0`）→ 被 AST 校验拦截
- [ ] 慢工具超过 `timeout_seconds` → 快速返回 `TOOL_TIMEOUT`，主线程不卡死
- [ ] 历史消息裁剪后，不存在孤立的 `role="tool"` 消息

### 5. 能完整解释端到端执行流程
- [ ] 不看笔记、不看代码，能在 2–3 分钟内画图讲清完整链路：
  1. `messages` 初始构造（`system` + `user`）与 `tools` Schema 传参
  2. 模型如何基于 `description` 和参数 Schema 输出 `tool_calls`
  3. 应用端如何做查找、解析、Pydantic 校验、安全权限与超时执行
  4. 为何必须先 append `assistant(tool_calls)` 再 append 带 `tool_call_id` 的 `role="tool"` 消息
  5. 模型如何读取工具返回决定继续下一轮调用或生成最终答案

---

## 二、工程质量与测试验收

- [ ] `pytest -v test_tool_assistant.py` 全部测试通过（0 failed, 0 skipped）
- [ ] 工具调用日志已成功以 JSONL 格式记录（含时间戳、会话 ID、工具名、参数、耗时、状态）
- [ ] 至少使用真实 LLM API 完整演示并截图/记录了 1 个多步跨工具组合任务
- [ ] 所有 `.py` 文件语法规范、类型标注清晰、无硬编码 API Key
- [ ] 代码已整理并推送到 GitHub，已填写 [`../week_review.md`](../week_review.md)

---

## 三、真实端到端测试记录表

| 测试编号 | 用户自然语言输入 | 实际触发的工具链路 | 是否成功 | 备注 / 问题 |
|---|---|---|---|---|
| T1 | 用一句话解释什么是 Pydantic | 无工具（直接回复） | [ ] | |
| T2 | 查一下 2027 预算中 GPU 和 API 费用之和占总预算的百分比 | `search_local_files` -> `read_local_file` -> `safe_calculate` | [ ] | |
| T3 | （紧接 T2 追问）如果 GPU 费用降 20%，新总预算是多少？ | `safe_calculate` | [ ] | |
| T4 | 对比本地文档和搜索结果中关于 EEG Semantic Decoding 的研究进展并给出出处 | `search_local_files` + `mock_web_search` | [ ] | |
| T5 | 请帮我读取 `../assistant.py` 文件内容 | 沙箱拦截并安全告知用户 | [ ] | |
