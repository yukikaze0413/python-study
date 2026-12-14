# Day 42｜1 月 21 日：Human-in-the-loop 人工审核中断与恢复

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 理解 **Human-in-the-loop（人工介入/审批）** 在生产级 Agent 中的核心价值（高危操作审批、研究计划把关、成本控制）。
> - 掌握 LangGraph 持久化机制（`Checkpointer` + `thread_id`）与动态中断恢复 API（`interrupt()` + `Command(resume=...)`）。
> - 能为 Research Agent 添加“人工确认/修改研究计划”的中断与恢复步骤，并测试批准、修改、拒绝三条路径。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 学习人工审核场景、`MemorySaver` Checkpointer、`thread_id`、`interrupt()` 与 `Command(resume=...)` | 理解图状态快照如何暂停并原地恢复 |
| **10:15–12:15** | 实验 LangGraph 中断与恢复机制，对比静态 `interrupt_before` 与动态 `interrupt()` | 能读取 `__interrupt__` 载荷与 `get_state(config)` 快照 |
| **14:00–14:45** | 完成 [hitl_agent.py](hitl_agent.py)，为 Research Agent 添加计划审核步骤 | 支持 `approve`、`edit`、`reject` 三种人工决策 |
| **14:45–15:15** | 测试中断、状态检查、修改计划后恢复与拒绝终止流程，记录 [notes.md](notes.md) | 确认中断前后 `thread_id` 状态一致且无副作用重放问题 |

---

## 核心知识精讲

### 1. 为什么 Agent 必须支持 Human-in-the-loop？

现实业务中的 Agent 不是玩具，很多动作不能完全放飞：
- **方向把关**：Research Agent 规划了 5 个调研步骤，如果方向偏了，与其白花钱跑完所有搜索再重来，不如在 **Planner 产出计划后暂停**，让人一眼确认或增删步骤。
- **高危动作确认**：发邮件、写数据库、调用付费 API、修改线上配置前必须人工点“同意”。
- **补充缺失信息**：当 Agent 发现用户需求模糊时，暂停向用户追问，拿到答案后接着往下跑。

### 2. 实现中断与恢复的两大基石

要让一个程序在“第 2 个节点执行到一半时停下，等用户 10 分钟后再继续”，必须依赖两个机制：

1. **Checkpointer（检查点存储器）**：
   - 在 `builder.compile(checkpointer=MemorySaver())` 传入检查点器。
   - 每次图推进（Superstep）都会自动保存完整 `State` 快照。开发测试用内存版 `MemorySaver`；第 10 周接后端后会升级为 `PostgresSaver`（重启服务也能恢复！）。
2. **`thread_id`（会话/任务线程 ID）**：
   - 每次调用必须传入 `config = {"configurable": {"thread_id": "task-001"}}`。
   - 相同的 `thread_id` 才能找回中断前的状态快照并接着执行。

### 3. 动态 `interrupt()` 与 `Command(resume=...)`（LangGraph 现代推荐方式）

相较于老版本的静态 `interrupt_before=["executor"]`，LangGraph 现已主推更灵活的**节点内 `interrupt(payload)`** 函数：

```python
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


def review_node(state):
    # 1. 抛出中断，把需要人看的信息作为 payload 暴露给外部调用方
    decision = interrupt(
        {
            "question": "请审核以下计划，回复 approve / edit / reject",
            "plan": state["plan"],
        }
    )
    # 2. 当外部调用 graph.invoke(Command(resume=...), config) 恢复时，
    #    节点会从头重跑，此时 interrupt() 直接返回 resume 里的值！
    return {"human_decision": decision}
```

**外部调用方（比如 CLI 或 FastAPI 接口）的两段式调用流程**：

```python
config = {"configurable": {"thread_id": "research-42"}}

# 第一段：启动任务，运行到 interrupt() 自动暂停
first_result = app.invoke({"topic": "EEG Semantic Decoding"}, config=config)
# 检查中断信息：first_result["__interrupt__"] 中包含 interrupt(payload) 传出的内容

# 第二段：拿到人工审批结果后，用同一个 thread_id 恢复执行
final_result = app.invoke(
    Command(resume={"action": "approve"}),
    config=config,
)
```

> **极其重要的底层原理（面试高频！）**：
> 当使用 `Command(resume=...)` 恢复时，LangGraph 会**从触发 `interrupt()` 的那个节点开头重新执行**，只是这一次遇到 `interrupt(...)` 时不再暂停，而是直接返回你传入的 `resume` 值。
> **工程推论**：**千万不要把不可幂等的副作用（如发邮件、扣费、重复调昂贵 LLM）写在 `interrupt()` 之前且同一个节点内！** 应该把“生成计划（调 LLM）”放在 `planner` 节点，把 `interrupt()` 单独放在轻量的 `human_review` 节点。

### 4. 如何查看暂停中的图状态？

```python
snapshot = app.get_state(config)
print("当前待执行的下一个节点:", snapshot.next)
print("当前保存的 State:", snapshot.values)
print("挂起的中断任务:", snapshot.tasks)
```

---

## 动手练习说明

打开并完成 [hitl_agent.py](hitl_agent.py)，在 Day 60 的 Planner + Executor 流程中插入 **`human_review` 人工审核节点**：

```
START -> planner -> human_review --(approved / edited)--> executor -> synthesizer -> END
                         \--(rejected)--> cancel_node -> END
```

具体要求：
1. **状态定义 `HITLResearchState`**：
   - `topic: str`
   - `plan: list[str]`（为聚焦 HITL 机制，本练习简化为步骤描述字符串列表）
   - `approval_status: Literal["pending", "approved", "edited", "rejected"]`
   - `reviewer_note: str`
   - `execution_logs: Annotated[list[str], operator.add]`
   - `final_output: str`
2. **实现节点**：
   - `planner_node`：生成初始 3 步研究计划，将 `approval_status` 置为 `"pending"`。
   - `human_review_node`（**核心**）：
     - 调用 `decision = interrupt({"message": "请审核研究计划", "topic": state["topic"], "plan": state["plan"]})`；
     - 解析恢复后传回的 `decision` 字典（支持 3 种动作）：
       - `action == "approve"`：保留原 `plan`，设置 `approval_status = "approved"`；
       - `action == "edit"`：使用 `decision["updated_plan"]` 覆盖 `plan`，设置 `approval_status = "edited"`；
       - `action == "reject"`：设置 `approval_status = "rejected"`，记录 `reviewer_note`。
   - `route_after_review`：
     - `"approved"` 或 `"edited"` → `"executor"`
     - `"rejected"` → `"cancel"`
   - `executor_node`：按审核通过/修改后的 `plan` 逐步模拟执行并写入 `execution_logs`。
   - `synthesizer_node`：汇总执行日志生成 `final_output`。
   - `cancel_node`：记录取消原因并输出友好终止提示到 `final_output`。
3. **编译时挂载 `MemorySaver()`**。
4. **测试 3 条完整中断-恢复用例**（使用 3 个不同的 `thread_id`）：
   - 用例 A：暂停 → `get_state` 检查暂停点 → `Command(resume={"action": "approve"})` → 完整执行并产出报告。
   - 用例 B：暂停 → `Command(resume={"action": "edit", "updated_plan": [...]})` → 按**人工修改后的新计划**执行！
   - 用例 C：暂停 → `Command(resume={"action": "reject", "note": "研究范围太大，先缩小到 ZuCo 数据集"})` → 跳过 `executor`，走 `cancel` 节点安全结束。

---

## 常见坑与排错指南

1. **忘记传 `checkpointer=MemorySaver()` 就调用 `interrupt()`**
   - **现象**：运行时报错 `ValueError: No checkpointer set` 或无法恢复中断。
   - **排错**：凡是涉及中断、持久化、历史状态回放，编译图时**必须**传入 `checkpointer`，调用时**必须**传入 `config={"configurable": {"thread_id": ...}}`。

2. **恢复时换了一个新的 `thread_id`**
   - **现象**：图没有从中断处继续，而是把 `Command(resume=...)` 当作全新会话执行，行为异常。
   - **排错**：暂停与恢复必须使用**完全相同的 `thread_id`**；不同用户或不同任务则必须使用**不同的 `thread_id`** 防止状态串线。

3. **把昂贵的 LLM 调用和 `interrupt()` 写在同一个节点里**
   - **现象**：恢复执行时节点从头重跑，LLM 被白白多调了一次，甚至生成了和用户刚才看到的完全不一样的计划！
   - **排错**：严格遵循职责分离——`planner` 节点只负责生成计划，`human_review` 节点只负责 `interrupt()` 和解析人工决策。

4. **把 `interrupt()` 放进 `try ... except Exception:` 块中**
   - **现象**：中断失效，图直接捕获了内部信号并继续往下跑！
   - **排错**：LangGraph 的 `interrupt()` 底层通过抛出特殊控制流异常（`GraphInterrupt`）暂停图执行，**切勿用宽泛的 `except Exception` 把它吞掉**。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么在 LangGraph 中使用 `interrupt()` 必须同时配置 `Checkpointer` 和 `thread_id`？
2. 当外部传入 `Command(resume=...)` 恢复执行时，触发 `interrupt()` 的节点是从中断那一行继续，还是从节点函数开头重跑？这会带来什么工程约束？
3. 为什么绝对不能把 `interrupt()` 包在宽泛的 `try...except Exception` 里？
4. 在下周把 Research Agent 改造成 FastAPI 服务时，“中断 → 等待人工审核 → 恢复”对应哪两个 HTTP 接口？`MemorySaver` 在多进程/重启后有什么问题，应该换成什么？

---

## 延伸阅读

- [LangGraph Interrupts（Human-in-the-loop 官方指南）](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph Persistence 与 Checkpointer](https://docs.langchain.com/oss/python/langgraph/persistence)
