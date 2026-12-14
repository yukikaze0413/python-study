# Day 47｜1 月 28 日：Agent 任务持久化恢复与异常重试

> **所属周次**：第 10 周 — Agent Memory 与 MCP  
> **学习日期**：2027.01.29（周五）  
> **当天应掌握**：
> - 能够设计生产级 Agent 的**任务状态机**与**步骤级持久化记录**（区分业务任务表与 LangGraph Checkpoint）。
> - 能正确区分**瞬时可重试异常（Transient）**与**永久不可重试异常（Permanent）**，实现带指数退避和抖动的重试策略。
> - 能实现失败任务或中断任务的**断点恢复**，跳过已成功步骤、只从失败步骤继续执行，并保证幂等性。

---

## 一、今日时间安排

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Agent 任务状态机设计、故障分类、指数退避重试与幂等性原则 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 独立完成 `task_recovery.py`：SQLite 持久化任务记录、步骤状态更新、错误分类与重试恢复器 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 将故障恢复与重试策略套用到 Research Agent 调研步骤执行流程中 |
| **14:45–15:15** | 30 分钟 | 构造网络超时、瞬时限流、永久参数错误与中途崩溃 4 类测试场景验证恢复能力；填写 `notes.md` 并 Git Commit |

---

## 二、核心知识精讲

### 1. 已经有 LangGraph Checkpoint 了，为什么还要设计“业务任务状态表”？

这是一个典型的**后端工程视角**问题，也是面试官区分“只会调框架”和“真正懂后端工程”的试金石：

- **LangGraph Checkpoint** 保存的是**图执行引擎内部的二进制/JSON 状态快照**（偏向执行器内部恢复，不适合做复杂业务查询，例如“列出用户近 7 天所有失败的研究任务并按状态筛选分页”）。
- **业务任务表（Task Store，如 SQLite / PostgreSQL）** 面向 API 和前端展示，清晰记录：
  - `task_id` / `thread_id` / `user_id`
  - 任务级状态：`PENDING` → `PLANNING` → `WAITING_APPROVAL` → `RUNNING` → `COMPLETED` / `FAILED` / `CANCELLED`
  - 步骤级记录（Step Records）：每一步的状态、重试次数、输入输出摘要、耗时、错误码与堆栈信息。

> 最佳实践：**业务任务表负责“外部可观测、可检索、可审计的任务生命周期”，LangGraph Checkpoint 负责“图内部节点状态与中断恢复”，两者通过 `thread_id` 一一关联！**

---

### 2. 任务状态机设计（有限状态机 FSM）

合法的状态流转应该被显式约束，防止出现“已完成任务又被改回运行中”或“已取消任务被误恢复”的脏状态：

```text
                +------------------+
                |     PENDING      |
                +--------+---------+
                         | start()
                         v
                +------------------+
         +----->|     RUNNING      |<-----+
         |      +---+----------+---+      |
         |          |          |          | resume()
         |   pause()|          | fail()   |
         |          v          v          |
  +------+-------------+  +----+----------+---+
  |  WAITING_APPROVAL  |  |      FAILED       |
  +------+-------------+  +-------------------+
         | reject()
         v
  +------------------+    (所有步骤成功)
  |    CANCELLED     |    RUNNING -------------> COMPLETED
  +------------------+
```

---

### 3. 错误分类：并不是所有报错都应该重试！

盲目写 `for _ in range(3): try ... except Exception:` 是线上事故的常见根源。Agent 执行外部工具或 LLM API 时，必须区分两类错误：

| 异常类型 | 典型例子 | 正确处理策略 |
|---|---|---|
| **瞬时错误（Transient / Retryable）** | 网络超时（`TimeoutError`）、HTTP 429 限流、502/503/504 网关抖动、临时连接断开 | **指数退避 + 随机抖动（Exponential Backoff with Jitter）**，限定最大重试次数（如 3 次） |
| **永久错误（Permanent / Non-retryable）** | HTTP 400 参数格式非法、401/403 API Key 无效、工具名不存在、余额耗尽、`ValueError` 校验失败 | **立即失败（Fail Fast）**，记录清晰错误原因，必要时交由 LLM 修正参数或转人工处理，不要浪费钱重复重试！ |

```python
# 概念示例：指数退避 + 随机抖动计算公式
import random


def compute_backoff_delay(
    attempt: int,
    base_delay: float = 0.5,
    max_delay: float = 10.0,
    jitter_ratio: float = 0.2,
) -> float:
    """计算第 attempt 次失败后的等待秒数（attempt 从 1 开始）。"""
    raw = min(max_delay, base_delay * (2 ** (attempt - 1)))
    jitter = raw * jitter_ratio * random.uniform(-1.0, 1.0)
    return max(0.0, raw + jitter)
```

> 为什么一定要加 **Jitter（随机抖动）**？如果 100 个并发任务在同一秒撞上 API 限流，不加抖动的话它们会在第 1s、2s、4s 再次齐刷刷撞在一起，引发**惊群效应（Thundering Herd）**。

---

### 4. 步骤级断点续跑与幂等性（Idempotency）

假设一个 Research 任务包含 4 个步骤：
1. `step_1_plan`（✅ 已完成，结果已存盘）
2. `step_2_search`（✅ 已完成，结果已存盘）
3. `step_3_rag`（❌ 第 2 次尝试后因外部服务宕机失败，任务状态置为 `FAILED`）
4. `step_4_synthesize`（⏳ 尚未执行）

当外部服务恢复、调用 `resume_task(task_id)` 时：
1. 从 SQLite 加载该任务的所有步骤记录；
2. 凡是状态为 `COMPLETED` 的步骤**直接跳过**，并把其持久化的 `output` 注入上下文；
3. 从 `step_3_rag` 开始继续执行，成功后接着执行 `step_4_synthesize`；
4. 所有步骤完成后将整个任务状态更新为 `COMPLETED`。

**幂等性提醒**：如果 `step_3_rag` 或保存笔记步骤在写完外部系统后瞬间断电、没来得及更新本地状态，恢复时会重新执行该步骤。因此有写操作副作用的步骤（如 `save_research_note`）应尽量设计成**幂等**（例如按固定文件名覆盖写入，或使用 `idempotency_key` 去重）。

---

## 三、动手练习说明

请打开本目录脚手架文件：[task_recovery.py](./task_recovery.py)，完成其中的所有 `# TODO:`。

### 练习目标
实现一个基于 **Python 内置 `sqlite3`**（零额外第三方依赖）的持久化任务执行与恢复引擎：
1. **异常分类体系**：使用已定义的 `TransientTaskError`（可重试）和 `PermanentTaskError`（不可重试）。
2. **持久化存储 (`SQLiteTaskStore`)**：
   - 自动建表 `tasks` 和 `task_steps`；
   - 实现任务创建 (`create_task`)、任务状态更新 (`update_task_status`)、步骤状态/输出/错误/重试次数更新 (`update_step`)、完整任务读取 (`get_task`)。
3. **带指数退避的恢复执行器 (`RecoverableTaskRunner`)**：
   - `compute_backoff_delay(attempt, base_delay, max_delay)`：计算指数退避等待时长（测试时可将 `base_delay` 设为 `0.01` 秒避免等待过久）；
   - `run_or_resume(task_id, step_handlers, max_retries=3)`：
     * 校验任务是否存在，若已 `COMPLETED` 则直接返回（幂等）；
     * 将任务状态设为 `RUNNING`，按 `step_index` 顺序遍历步骤；
     * **跳过已 `COMPLETED` 的步骤**，将其保存的 `output` 加载到 `context[step_name]` 供后续步骤读取；
     * 执行当前步骤时捕获异常：
       - 若为 `TransientTaskError` 且未超过 `max_retries`：记录 `retries`、退避等待后重试；
       - 若超过 `max_retries` 或捕获到 `PermanentTaskError`（或其他未预期异常）：立即将当前步骤与整个任务标记为 `FAILED` 并持久化错误信息；
     * 所有步骤成功后，将任务状态更新为 `COMPLETED` 并返回完整结果。

### 运行与验证
```bash
python task_recovery.py
```
内置自检将模拟以下 4 个真实生产场景：
1. **瞬时抖动自愈**：第 2 步前两次抛 `TransientTaskError`，第 3 次成功，最终任务一次性成功。
2. **中断/失败后跨实例恢复**：第 3 步因连续故障导致任务失败退出 → 创建全新的 `SQLiteTaskStore` & `RecoverableTaskRunner` 实例模拟重启 → 恢复执行时验证第 1、2 步**完全没有重跑**，从第 3 步顺利跑到第 4 步完成。
3. **永久错误快速失败**：遇到 `PermanentTaskError` 时**重试次数为 0**，立即失败不空转。
4. **重复恢复已完成任务的幂等性**：对已 `COMPLETED` 任务再次调用 `run_or_resume` 不再执行任何步骤。

---

## 四、常见坑与排错指南

1. **坑 1：把所有 `Exception` 都当成瞬时错误盲目重试**
   - **现象**：API Key 过期（401）或参数缺字段（400），系统傻等退避重试 5 次白白卡住用户 30 秒。
   - **修复**：只对明确白名单内的瞬时错误（超时、429、5xx、网络断连）执行重试，业务/鉴权/参数错误一律 Fail Fast。

2. **坑 2：恢复执行时没有把前序已完成步骤的 `output` 填回上下文**
   - **现象**：跳过了第 1、2 步，结果跑第 3 步时 `KeyError: 'search_results'`。
   - **修复**：跳过 `COMPLETED` 步骤时，必须反序列化该步骤持久化在数据库中的 `output_json` 并还原到 `context[step.name]`。

3. **坑 3：忘记 `conn.commit()` 导致进程崩溃时步骤状态丢失**
   - **现象**：代码里执行了 `UPDATE task_steps`，但进程异常退出后数据库里还是旧状态。
   - **修复**：每完成一步（或每次状态转换）立刻通过 `with self.conn:` 自动提交事务，确保落盘原子性。

4. **坑 4：重试次数无限增长或缺少总超时控制**
   - **现象**：下游服务持续宕机，Agent 在后台无限死循环重试占满工作线程。
   - **修复**：同时限制 `max_retries`（步骤级重试上限）和单步超时时间，超限后持久化为 `FAILED` 并上报错误，交由人工或定时任务决定是否重跑。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 在基于 LangGraph 的系统中，为什么通常既需要 LangGraph Checkpointer，又需要业务数据库里的 `tasks` / `task_steps` 表？两者如何关联？
2. 遇到以下报错时，哪些应该重试、哪些应该立刻失败：`429 Too Many Requests`、`401 Unauthorized`、`503 Service Unavailable`、`400 Invalid JSON Schema`、`ReadTimeout`？
3. 解释一下什么是“指数退避 + 随机抖动（Exponential Backoff with Jitter）”，为什么高并发场景下不能省掉 Jitter？
4. 如果步骤 3 在写入数据库或外部 API 后进程突然被杀掉，恢复重跑步骤 3 时如何避免产生重复数据？（谈谈幂等性设计）

---

## 六、延伸阅读

- AWS Builders' Library — Timeouts, retries, and backoff with jitter（经典工程文章）：https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/
- Python `sqlite3` 事务管理文档：https://docs.python.org/3/library/sqlite3.html
- Tenacity（Python 生产级重试库文档，了解成熟封装思路）：https://tenacity.readthedocs.io/
- LangGraph RetryPolicy 文档：https://docs.langchain.com/oss/python/langgraph/use-graph-api#add-retry-policies
