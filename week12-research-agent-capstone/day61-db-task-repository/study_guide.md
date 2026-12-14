# Day 61｜2 月 17 日：数据库任务仓库与执行状态持久化

> **日期**：2027.02.18  
> **所属阶段**：第 13 周 — Research Agent 项目完善  
> **当天应掌握**：设计并实现研究任务、Agent 执行状态与最终报告的数据库持久化方案，支持历史任务查询与中断任务断点恢复。

---

## 一、时间安排

| 时间段 | 核心任务 | 产出检查 |
|---|---|---|
| **09:00–10:00** | 审查数据库表结构（`research_tasks`、`task_step_logs`、`research_reports`）与外键/索引设计 | 确认字段能覆盖状态机流转、Token/耗时统计与恢复所需上下文 |
| **10:15–12:15** | 实现用户任务保存、Agent 每步执行状态落库与最终报告持久化（Repository 模式 + 事务保证） | 完成 `task_repository.py` 并同步到项目 `app/db/repository.py` |
| **14:00–14:45** | 测试历史任务分页查询、单任务追踪详情以及**模拟进程中断后的断点恢复（Resume）** | 亲手中断一个跑了一半的任务，验证恢复后跳过已完成步骤继续完成 |
| **14:45–15:15** | 整理最终 ER 数据模型图并更新项目数据库迁移脚本（SQL / Alembic） | 提交清晰 Commit 并在 `notes.md` 记录状态机规则 |

---

## 二、核心知识精讲

### 1. 为什么 Research Agent 必须把任务和状态持久化？

一个完整的研究任务（规划 -> 检索论文 -> 调 3 个外部工具 -> 合成报告 -> 引用校验）通常需要 **30 秒 ~ 3 分钟**。如果把状态全放在内存字典 `tasks = {}` 里，会面临 3 个致命问题：
1. **服务重启即全丢**：FastAPI 重启或 Docker 容器重建，用户正在跑的任务和历史报告瞬间清零。
2. **无法断点续跑（Resume）**：假设任务在第 4 步时遇到 LLM API 临时限流或网络断连，没有持久化检查点就只能从第 1 步重跑，白白浪费前 3 步的 Token 和时间。
3. **缺少审计与成本统计**：最终验收要求“有基本的执行成本和延迟统计”，必须把每步耗时、Token 用量与工具调用结果结构化落库。

### 2. 三张核心业务表设计（PostgreSQL 生产结构）

推荐将业务数据拆成**职责单一的 3 张表**（配合 LangGraph Checkpointer 表一起存于 PostgreSQL）：

1. **`research_tasks`（主任务表）**：
   - `task_id`（PK，UUID 字符串）、`user_id`、`topic`、`status`（`pending` / `planning` / `running` / `interrupted` / `completed` / `failed`）
   - `plan_json`（Planner 生成的子任务计划 JSONB）
   - `current_step_index`（当前推进到第几步，断点恢复核心字段）
   - `total_tokens`、`estimated_cost_usd`、`total_latency_ms`
   - `error_message`、`created_at`、`updated_at`
2. **`task_steps`（Agent 步骤执行日志表）**：
   - `id`（PK）、`task_id`（FK -> `research_tasks.task_id`）、`step_index`（唯一约束 `(task_id, step_index)` 支持幂等更新）
   - `sub_question`、`tool_name`、`status`（`success` / `failed` / `skipped`）
   - `evidence_json`（该步收集到的结构化证据片段）、`retries`、`latency_ms`、`error_message`、`executed_at`
3. **`research_reports`（最终研究报告表）**：
   - `report_id`（PK）、`task_id`（UNIQUE FK -> `research_tasks.task_id`）
   - `report_markdown`（带内联引用和参考文献表的完整报告）
   - `citations_json`（结构化引用元数据列表）、`citation_coverage`、`is_trustworthy`、`created_at`

> **PostgreSQL 进阶建议**：生产环境下将 `plan_json`、`evidence_json`、`citations_json` 字段设为 `JSONB` 类型，并在 `research_tasks(user_id, created_at DESC)` 与 `research_tasks(status)` 上建立联合索引，列表查询毫秒级返回。

### 3. 严谨的任务状态机（State Machine）

为避免非法状态覆盖（例如把已经 `completed` 的任务又误改成 `running`），Repository 层应显式定义允许的状态转移：

```python
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"running", "failed"},
    "running": {"interrupted", "completed", "failed"},
    "interrupted": {"running", "failed"},  # 断点恢复时从 interrupted -> running
    "failed": {"running"},                 # 允许手动重试恢复
    "completed": set(),                    # 终态，不允许再流转
}
```

### 4. 中断任务恢复（Resume）的核心原理

一次完整的断点恢复链路包含 4 步：
1. 用户调用 `POST /api/v1/research/{task_id}/resume`。
2. 服务端先检查任务状态必须为 `interrupted` 或 `failed`（若是 `completed` 或 `running` 则返回 `409 Conflict`）。
3. 从数据库加载：
   - 原始 `plan_json`（不再重复调用 Planner，省钱且保证计划一致）；
   - `task_steps` 表中所有 `status == 'success'` 的历史步骤及其 `evidence_json`；
   - 计算待执行的剩余步骤（`remaining_steps = [s for s in plan if s.step_index not in succeeded_indices]`）。
4. 将任务状态原子更新为 `running`，仅执行 `remaining_steps`，并把新旧证据合并后送入 Synthesizer 生成最终报告。

下面是一段事务保存报告并更新任务状态的概念示例：

```python
import sqlite3


def demo_complete_task_atomically(conn: sqlite3.Connection, task_id: str, report_md: str) -> None:
    """概念示例：在同一个数据库事务中写入报告并更新任务状态，防止出现“有报告但状态仍是 running”的脏数据。"""
    with conn:  # 自动 BEGIN / COMMIT，异常时自动 ROLLBACK
        conn.execute(
            "INSERT OR REPLACE INTO research_reports (task_id, report_markdown) VALUES (?, ?)",
            (task_id, report_md),
        )
        conn.execute(
            "UPDATE research_tasks SET status = 'completed' WHERE task_id = ?",
            (task_id,),
        )
```

---

## 三、动手练习说明

请完成同目录下的 [task_repository.py](./task_repository.py)（使用标准库 `sqlite3` 实现真实可运行的 SQL Repository，接口和表结构与 PostgreSQL 保持一一对应，方便零依赖自测）：

### 核心要求
1. **`init_schema()`**：创建 `research_tasks`、`task_steps`（带 `UNIQUE(task_id, step_index)`）、`research_reports` 三张表以及必要索引。
2. **`create_task(user_id, topic, plan_steps)`**：创建新任务（初始状态 `pending`），序列化保存 `plan_json`，返回 `TaskRecord`。
3. **`transition_status(task_id, new_status, error_message=None)`**：校验 `ALLOWED_TRANSITIONS`，非法转移必须抛出 `InvalidStateTransitionError`。
4. **`record_step_result(...)`**：使用 `INSERT ... ON CONFLICT(task_id, step_index) DO UPDATE`（Upsert）幂等写入单步执行结果，并同步更新主表的 `current_step_index`、`total_latency_ms` 和 `updated_at`。
5. **`get_resume_context(task_id)`**：为断点恢复提供核心上下文 `ResumeContext`：
   - 仅允许 `interrupted` 或 `failed` 状态任务恢复（否则抛出 `InvalidStateTransitionError`）；
   - 返回原始计划、已完成步骤索引集合、已收集证据列表以及剩余待执行步骤列表。
6. **`save_final_report(...)`**：在**单个事务**中写入 `research_reports` 并将 `research_tasks.status` 置为 `completed`（同时更新 `total_tokens` 与 `estimated_cost_usd`）。
7. **`list_user_tasks(user_id, status=None, limit=20, offset=0)`**：支持按状态过滤和分页查询用户历史任务（按 `created_at DESC` 排序）。

### 边界情况检查
- 对同一 `(task_id, step_index)` 重复调用 `record_step_result`（例如重试成功覆盖上次失败记录）不能报唯一键冲突，必须正确覆盖更新。
- 对已 `completed` 的任务尝试 `transition_status(..., "running")` 或 `get_resume_context(...)` 必须抛出 `InvalidStateTransitionError`。
- 模拟任务跑完 2 步后变为 `interrupted`，调用 `get_resume_context` 应准确返回前 2 步的已有证据，且 `remaining_steps` 仅包含第 3 步。

---

## 四、常见坑与排错指南

1. **坑 1：写报告和改状态拆成两个事务，中间进程崩溃导致数据不一致**
   - **症状**：`research_reports` 里已经有报告，但 `research_tasks.status` 永远卡在 `running`。
   - **解决**：把“写报告 + 更新主任务状态与成本字段”放进同一个数据库事务（SQLAlchemy `async with session.begin():` 或 `with conn:`）。
2. **坑 2：恢复任务时重复执行已经成功的步骤，导致证据重复或重复扣费**
   - **解决**：每步落库建立 `(task_id, step_index)` 唯一约束，恢复时严格以 `status == 'success'` 的步骤集合过滤出 `remaining_steps`。
3. **坑 3：把整篇 PDF 原文塞进 `task_steps.evidence_json` 导致单行记录膨胀几十 MB**
   - **解决**：`evidence_json` 只存命中的精炼 chunk 摘要和来源引用元数据（每条几百字节），原始 PDF 文件存对象存储或本地磁盘路径。
4. **坑 4：并发恢复同一个任务（用户连续双击“恢复”按钮）**
   - **解决**：在 Redis 中对 `lock:task:{task_id}` 加分布式锁（`SET NX EX`），或在 PostgreSQL 中使用 `SELECT ... FOR UPDATE` 行级锁检查并原子切换状态为 `running`。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 在你的 Research Agent 数据库中，为什么要把“任务主表”、“步骤执行表”和“报告表”拆开，而不是全部塞进一张大宽表？
2. 当一个运行到第 3/5 步的调研任务因网络异常中断后，用户点击“恢复任务”，你的后端是如何保证不重跑前 2 步、且最终报告仍包含前 2 步证据的？
3. 为什么在写入 `task_steps` 时需要 `UNIQUE(task_id, step_index)` + Upsert（`ON CONFLICT DO UPDATE`）？它和“幂等性（Idempotency）”有什么关系？
4. 如果两个请求同时触发恢复同一个 `task_id`，如何避免两个 Agent 实例同时跑同一个任务？

---

## 六、延伸阅读

- [SQLAlchemy 2.0 Documentation — Working with Transactions](https://docs.sqlalchemy.org/en/20/tutorial/dbapi_transactions.html)
- [PostgreSQL Official Docs — JSONB Types & Indexing](https://www.postgresql.org/docs/current/datatype-json.html)
- [LangGraph — PostgresSaver Checkpointer Guide](https://langchain-ai.github.io/langgraph/concepts/persistence/)
