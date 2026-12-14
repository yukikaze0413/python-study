# 第 10 周验收清单（Day 70｜2027.01.31）

> 使用说明：请逐项在终端实际执行并验证，全部打勾后再填写 [week_review.md](../week_review.md) 并进入第 11 周。

---

## 一、核心功能验收（对应 `readme.md` 第 10 周验收标准）

### 1. 能保存对话历史（Day 64）
- [ ] `python ../day44-memory-and-checkpoints/memory_manager.py` 全部自检通过。
- [ ] 对话历史可持久化写入磁盘并在重新实例化后完整加载。
- [ ] 超过 `max_tokens` 时按原子消息组裁剪，**未拆散** `assistant(tool_calls)` 与 `tool` 消息对。
- [ ] 长期记忆支持按 `user_id` 隔离、相同 `key` 自动 Upsert 更新与关键词召回。

### 2. 能持久化 Agent 状态（Day 65）
- [ ] `python ../day44-memory-and-checkpoints/checkpoint_lab.py start --thread-id acc-01 --topic "EEG Decoding"` 正常在人工审核节点暂停并退出。
- [ ] 新进程运行 `status --thread-id acc-01` 能读取 SQLite 中的最新状态与历史 Checkpoint 列表。
- [ ] State 中不包含任何不可序列化的连接或客户端对象。

### 3. 能恢复中断任务（Day 65 & Day 68 & Day 69）
- [ ] 新进程运行 `checkpoint_lab.py resume --thread-id acc-01 --decision approve` 成功续跑至完成，且 `plan_node` **未重复执行**（`plan_runs == 1`）。
- [ ] `python ../day47-task-recovery-retries/task_recovery.py` 4 大场景全部通过：
  - [ ] 瞬时错误（`TransientTaskError`）经指数退避重试后自愈；
  - [ ] 永久错误（`PermanentTaskError`）立即 Fail Fast（`retries == 0`）；
  - [ ] 重试耗尽失败后，新进程实例可从失败步骤续跑，跳过已完成步骤；
  - [ ] 已完成任务再次恢复满足幂等性。

### 4. 能创建并调用 MCP 工具（Day 66 & Day 67 & Day 69）
- [ ] `python ../day45-mcp-server-basics/mcp_server.py --self-test` 通过。
- [ ] Server 中无 `print()` 污染 `stdout`（所有调试日志均输出到 `stderr`）。
- [ ] `python ../day46-mcp-client-integration/mcp_client.py` 成功通过 stdio 连接 Server、动态发现 >= 3 个工具、读取 `papers://catalog` 资源并完成工具调用。
- [ ] `python ../day48-research-agent-v2-review/research_agent_v2.py`（及可选 `--use-mcp`）端到端运行通过。

### 5. 自动化回归测试（Day 70）
- [ ] `pytest -v test_agent_v2.py` 全部用例绿灯通过。

---

## 二、概念与面试口述验收

请在**不看文档**的前提下，确保自己能清晰讲出以下 5 个问题：

- [ ] **Agent Memory vs 普通聊天历史**的区别，以及短期记忆/长期记忆的典型实现。
- [ ] **LangGraph Checkpoint**（`thread_id` / `checkpoint_id` / `interrupt` 重放机制）的工作原理。
- [ ] **MCP 与普通 Function Calling 的区别与互补关系**（层级、耦合度、动态发现、复用性、安全边界）。
- [ ] **业务任务表 vs Checkpoint** 的职责边界，以及瞬时错误 vs 永久错误的重试策略。
- [ ] **Research Agent V2 架构讲解**：能用 2 分钟流畅讲清 V1 → V2 演进与每个模块的输入输出。

---

## 三、仓库与工程整洁度检查

- [ ] 本周所有练习脚本均可通过 `python -m compileall` 语法检查。
- [ ] 清理临时测试数据库与临时目录（`.tmp_*`、`*.db` 等不要误提交进 Git）。
- [ ] 已更新架构文档 / 每日 `notes.md` 与周日 `week_review.md`。
- [ ] 已完成本周最终 `git commit` 与 `git push`。
