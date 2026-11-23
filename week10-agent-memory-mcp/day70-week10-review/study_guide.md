# Day 70｜1 月 31 日：第十周验收

> **所属周次**：第 10 周 — Agent Memory 与 MCP  
> **学习日期**：2027.01.31（周日）  
> **验收原则**：周日不赶新课，专注**端到端验收、自动化测试固化、架构文档整理与面试问答演练**。如某项未达标，先补齐再进入第 11 周。

---

## 一、今日时间安排

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 检查任务持久化：核对 SQLite Checkpoint、对话历史存储与业务任务表落盘情况 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 完成并运行 `test_agent_v2.py`（`pytest` 冒烟测试），验证多轮对话、重启恢复与异常重试 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 端到端测试 MCP Server 与 MCP Client 工具发现/调用，并逐项核对 `acceptance_checklist.md` |
| **14:45–15:15** | 30 分钟 | 整理代码与文档、填写 [week_review.md](../week_review.md) 与 `notes.md`，完成本周最终 Git Commit & Push |

---

## 二、核心知识精讲（第十周知识体系总复盘）

经过这 6 天的高密度工程实践，你可以用一张“四层工程能力图”把 Week 10 的所有知识点串成一条线：

```text
+-------------------------------------------------------------------+
|  1. 上下文与记忆层（Day 64）                                         |
|     - 短期记忆：对话历史持久化 + 原子消息组 Token 预算裁剪 + 滚动摘要   |
|     - 长期记忆：按 user_id 隔离的 Upsert 偏好/研究背景 + 关键词召回     |
+-------------------------------------------------------------------+
|  2. 状态持久化与可控执行层（Day 65 & Day 69）                         |
|     - LangGraph Checkpointer (SqliteSaver) + thread_id            |
|     - interrupt() 人工审核暂停 + Command(resume=...) 跨进程续跑       |
+-------------------------------------------------------------------+
|  3. 标准化外部工具协议层（Day 66 & Day 67）                           |
|     - MCP Server (FastMCP): Tools / Resources / Prompts           |
|     - MCP Client (stdio): 动态发现 list_tools + Schema 适配 + 调用  |
+-------------------------------------------------------------------+
|  4. 容错恢复与可观测保障层（Day 68 & Day 70）                         |
|     - 业务任务状态机 (SQLite tasks/task_steps)                      |
|     - Transient vs Permanent 分类 + 指数退避抖动重试 + 幂等断点续跑   |
+-------------------------------------------------------------------+
```

### 面试高频对比速记卡（今天务必脱稿讲一遍）

1. **Agent Memory vs 普通聊天历史**
   - 普通聊天历史是单次会话的原始线性消息日志；Agent Memory 是面向任务决策构建的分层系统（短期工作窗口 + 长期语义/情景记忆），关注信息筛选、去重更新、Token 预算治理和跨会话复用。

2. **LangGraph Checkpoint vs 业务数据库任务表**
   - Checkpoint 服务于图执行引擎的内部快照与中断/重放恢复；业务任务表服务于外部 API 查询、分页审计、步骤耗时和错误统计。两者通过 `thread_id` 关联，相辅相成。

3. **MCP vs 普通 Function Calling**
   - Function Calling 是 **LLM ↔ Agent 应用** 的模型决策接口；MCP 是 **Agent 应用 ↔ 外部工具服务** 的标准化集成协议。MCP 让工具动态发现、跨进程解耦、一次开发多端复用，同时额外标准化了 Resources 和 Prompts。

---

## 三、动手验收说明

今天需要完成本目录下的两份验收工件：

1. **逐项验收清单**：[acceptance_checklist.md](./acceptance_checklist.md)  
   对照本周 5 大验收标准逐项运行、验证并记录实测结果（不要凭印象打勾！）。
2. **自动化冒烟测试套件**：[test_agent_v2.py](./test_agent_v2.py)  
   补全其中的 `# TODO:` 测试用例，使用 `pytest` 一键回归本周 4 大核心能力：
   - Test 1：对话历史持久化与 Token 预算安全裁剪（不拆散 `tool_calls` + `tool` 消息对）；
   - Test 2：任务故障分类、瞬时重试与跨实例断点恢复（已完成步骤不重跑）；
   - Test 3：Research Agent V2 跨“进程重启”的 Checkpoint 状态持久化与 HITL 恢复；
   - Test 4：MCP Server 与 MCP Client 端到端工具发现与工具调用。

### 运行验收测试
```bash
pytest -v test_agent_v2.py
```

---

## 四、常见坑与排错指南

1. **坑 1：`pytest` 找不到相邻 Day 目录里的模块（`ModuleNotFoundError`）**
   - **原因**：`day64-agent-memory-basics` 这类目录名带短横线 `-`，不能直接用普通 `import day64-agent-memory-basics` 语法导入。
   - **解决**：脚手架 `test_agent_v2.py` 已为你写好基于 `importlib.util.spec_from_file_location` 的辅助加载器 `_load_module_from_path()`，直接调用它按路径安全加载对应天的 `.py` 文件即可。

2. **坑 2：测试用例之间互相污染 SQLite 文件或 JSON 文件**
   - **原因**：所有测试都往同一个固定文件名写数据，导致第一个测试留下的脏数据影响第二个测试。
   - **解决**：充分利用 `pytest` 内置的 `tmp_path` fixture！每个测试函数接收 `tmp_path: Path`，把临时 `.db` 和 `.json` 全部放在 `tmp_path` 下，隔离干净且自动清理。

3. **坑 3：临时调试生成的 `.db` / `.tmp_*` / `notes_store/` 被误提交进 Git**
   - **原因**：未清理临时运行产物或未加入 `.gitignore`。
   - **解决**：Git Commit 前先跑 `git status` 检查变更清单，确保不要把本地 `.db`、`.tmp_*` 垃圾文件推上 GitHub。

---

## 五、自测问答（终极口述通关）

请合上所有资料，用手机录音或对着空气完整回答以下 5 题（每题 1–2 分钟）：
1. 如果你的 Research Agent 在第 8 轮对话中触发了工具调用且上下文接近上限，你会如何安全裁剪历史并保留重要背景？
2. 当 LangGraph 执行到 `interrupt()` 暂停、随后后端容器重启，用户半小时后点击“确认继续”，后台具体发生了什么？
3. 为什么说 MCP 不是用来取代 Function Calling 的？请举例说明它们在一次工具调用中各自干了什么。
4. 线上调用外部搜索工具偶尔报 429 限流，有时报 401 鉴权失败，你的任务执行器分别怎么处理？
5. 如果面试官让你介绍“你在 Research Agent 中最满意的一个工程化改造”，你会怎么结合本周内容讲清楚**问题背景 → 方案选型 → 关键细节 → 量化/可验证结果**？

---

## 六、延伸阅读（衔接第 11 周预告）

下周（Week 11）将进入 **Agent 评估与可观测性（Langfuse + Ragas）**，提前收藏官方文档：
- Langfuse 官方文档：https://langfuse.com/docs
- Ragas 官方文档：https://docs.ragas.io/
- pytest `tmp_path` fixture 官方文档：https://docs.pytest.org/en/stable/how-to/tmp_path.html
