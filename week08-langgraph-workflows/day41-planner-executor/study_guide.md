# Day 41｜1 月 20 日：Planner 与 Executor 多步任务拆解

> **所属周次**：第 9 周 · LangGraph 与 Agent 工作流  
> **学习目标（当天应掌握）**：
> - 理解 **Plan-and-Execute（规划-执行）** 架构相比纯 ReAct 在复杂长链路任务中的优势。
> - 掌握使用 Pydantic 模型 + 结构化输出（`with_structured_output`）让 Planner 稳定产出可执行步骤列表。
> - 能使用 LangGraph 构建“Planner 拆解 → Executor 逐步执行循环 → Synthesizer 汇总结果”的多步骤工作流。

---

## 今日时间表

| 时间段 | 任务安排 | 产出目标 |
|---|---|---|
| **09:00–10:00** | 对比 ReAct 与 Plan-and-Execute；学习任务分解与结构化计划 Schema | 理解 `Plan -> Execute Loop -> Synthesize` 架构 |
| **10:15–12:15** | 练习用 Pydantic 定义 `ResearchPlan`，设计 `current_step_index` 与 `step_results` 状态流转 | 明确单步执行与汇总节点的数据契约 |
| **14:00–14:45** | 完成 [planner_executor.py](planner_executor.py)，实现 Research Planner 与 Executor 循环 | 支持 3–5 步研究计划自动拆解、逐步执行与汇总 |
| **14:45–15:15** | 测试多步骤复杂研究主题，检查每步输入输出并记录 [notes.md](notes.md) | 验证计划质量、步数推进与结果聚合完整性 |

---

## 核心知识精讲

### 1. 为什么复杂研究任务需要 Planner + Executor？

昨天实现的 **ReAct** 非常适合“边看边想”的短链路问题（2–4 次工具调用）。但面对类似“帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展”这样的复杂研究任务时，纯 ReAct 往往会出现以下问题：
- **缺乏全局视野**：想到哪查到哪，可能遗漏关键维度（如数据集、核心方法对比、局限性）；
- **成本高且慢**：每执行一小步都把全部历史塞给大模型做决策；
- **难以人工介入**：用户无法在动手检索前先审阅和调整“研究大纲”。

**Plan-and-Execute** 模式把“战略规划”与“战术执行”解耦：
1. **Planner（规划器）**：站在全局视角，将复杂主题拆解为 3–5 个清晰、有序、独立的子步骤（每个步骤注明目标与推荐工具类型，如 `web_search` / `paper_rag` / `analysis`）。
2. **Executor（执行器）**：每次只领取当前步骤 `plan[current_step_index]`，专注完成该步并产出一个结构化结果，然后把 `current_step_index + 1`。
3. **Router（条件边）**：判断 `current_step_index < len(plan)`？未完成则循环回 `executor`，全部完成则进入 `synthesizer`。
4. **Synthesizer（汇总器）**：综合所有 `step_results`，生成结构清晰的研究报告。

```
START ─▶ planner ─▶ executor ──(还有未执行步骤)──┐
                       ▲                         │
                       └─────────────────────────┘
                       │
                (全部步骤已完成)
                       ▼
                  synthesizer ─▶ END
```

### 2. 用 Pydantic 约束 Planner 的结构化输出

不要指望靠正则从大段 Markdown 里抠出步骤列表！工程上应使用 Pydantic 定义强类型 Schema，并通过 `llm.with_structured_output(ResearchPlan)` 让模型直接返回结构化对象：

```python
from typing import Literal
from pydantic import BaseModel, Field


class PlanStep(BaseModel):
    step_id: int = Field(description="步骤序号，从 1 开始")
    title: str = Field(description="本步骤简短标题")
    objective: str = Field(description="具体要调研或解决的子问题")
    tool_hint: Literal["search", "rag", "analysis"] = Field(
        description="建议使用的执行手段：search(网络搜索)/rag(论文库检索)/analysis(对比分析)"
    )


class ResearchPlan(BaseModel):
    topic: str = Field(description="规范化后的研究主题")
    steps: list[PlanStep] = Field(
        min_length=2,
        max_length=5,
        description="按逻辑先后排列的研究步骤列表（3~5步最佳）",
    )
```

### 3. 状态设计的关键细节

- **为什么不建议直接 `plan.pop(0)` 修改原计划？**
  - 保留完整的 `plan: list[dict]` 并用 `current_step_index: int` 游标推进，更利于：
    1. 审计和前端展示“已完成步骤 / 当前步骤 / 待执行步骤”（进度条）；
    2. 明天接入 Human-in-the-loop 和检查点恢复时，随时能看到原始计划全貌。
- **使用 Reducer 累加每步结果**：
  - `step_results: Annotated[list[dict[str, Any]], operator.add]`，这样 `executor_node` 每次只返回当前这一步的 `[result_item]` 即可。
- **序列化友好**：
  - 放进 LangGraph `State` 的数据最好转为纯 `dict`（如 `step.model_dump()`），避免后续持久化到 PostgreSQL / Redis Checkpointer 时遇到自定义对象反序列化问题。

---

## 动手练习说明

打开并完成 [planner_executor.py](planner_executor.py)，实现一个完整的 **Research Planner + Executor + Synthesizer** 工作流：

1. **Pydantic 计划模型**：检查并使用脚手架中定义的 `PlanStep` 与 `ResearchPlan`（可按需补充字段描述）。
2. **State 定义 `PlanExecuteState`**：
   - `topic: str`
   - `plan: list[dict[str, Any]]`（序列化后的 `PlanStep` 列表）
   - `current_step_index: int`
   - `step_results: Annotated[list[dict[str, Any]], operator.add]`
   - `final_report: str`
3. **实现 3 个核心节点 + 1 个条件路由**：
   - `planner_node(state)`：
     - 调用 LLM（若配置了 API Key 使用 `llm.with_structured_output(ResearchPlan)`；未配置时可调用脚手架提供的 `mock_generate_plan(topic)`）生成 3–5 步研究计划；
     - 将每步转为 `dict` 存入 `plan`，并将 `current_step_index` 重置为 `0`。
   - `executor_node(state)`：
     - 读取 `step = state["plan"][state["current_step_index"]]`；
     - 根据 `step["tool_hint"]` 执行对应动作（调用模拟检索 / 论文 RAG / 分析函数，或真实 LLM 推理）；
     - 构造包含 `step_id`、`title`、`tool_used`、`findings`、`sources` 的结果字典；
     - 返回 `{"step_results": [result], "current_step_index": state["current_step_index"] + 1}`。
   - `route_after_execute(state)`：
     - 若 `current_step_index < len(plan)`（同时设置安全上限如 `MAX_PLAN_STEPS = 8`），返回 `"executor"`；
     - 否则返回 `"synthesizer"`。
   - `synthesizer_node(state)`：
     - 遍历 `state["step_results"]`，汇总各步骤发现与来源，生成结构化 Markdown 研究报告（包含：研究主题、执行计划回顾、核心发现分节、参考来源列表）写入 `final_report`。
4. **运行多步骤测试**：
   - 至少测试 2 个不同领域的复杂研究主题（如 EEG Semantic Decoding、RAG 评估方法），确认每一步按序执行且最终报告包含全部步骤的成果。

---

## 常见坑与排错指南

1. **忘记递增 `current_step_index`，导致无限重复执行第 0 步**
   - **现象**：日志里一直打印 Step 1，很快触发 `GraphRecursionError`。
   - **排错**：`executor_node` 返回字典中必须同时包含 `"current_step_index": idx + 1`。

2. **`planner` 生成了空计划 `steps=[]`，导致 `executor` 索引越界 `IndexError`**
   - **现象**：模型异常输出空列表，`plan[0]` 直接崩溃。
   - **排错**：在 Pydantic 字段加 `min_length=2`，并在 `planner_node` 后加校验或兜底计划；同时在 `planner -> executor` 之间也可先做空计划判断。

3. **OpenAI 兼容第三方模型不支持 `with_structured_output` 默认的 `json_schema` 模式**
   - **现象**：调用 DeepSeek / 某些兼容接口时报错 `response_format type json_schema is not supported`。
   - **排错**：尝试传 `llm.with_structured_output(ResearchPlan, method="function_calling")` 或 `method="json_mode"`，并在 Prompt 中明确给出 JSON Schema 示例。

4. **把前序步骤的全部原始文本无裁剪拼给后续每一步，导致上下文迅速膨胀**
   - **现象**：第 4、5 步延迟变高、Token 费用飙升。
   - **排错**：每个步骤在 `step_results` 中只保存**精炼摘要 + 结构化来源列表**，避免把整篇网页 HTML 或长 PDF 原文直接塞进 `State`。

---

## 自测问答（不看资料能讲出来才算过）

1. 对比 ReAct 与 Plan-and-Execute，分别适合什么类型的任务？两者能否组合（例如外层 Plan-and-Execute，单个 Executor 内部用 ReAct）？
2. 为什么在 `State` 中推荐使用 `plan + current_step_index` 而不是直接 `plan.pop(0)`？
3. 使用 `with_structured_output` 约束 Planner 输出有什么工程好处？如果目标模型不支持 `json_schema` 怎么兼容？
4. 如果执行到第 2 步时发现初始计划漏掉了一个关键方向，你会如何扩展今天的图支持 **Re-planner（动态重规划）**？

---

## 延伸阅读

- [LangGraph Workflows & Agents：Orchestrator-Worker / Plan-and-Execute](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [LangChain Structured Output 官方指南](https://docs.langchain.com/oss/python/langchain/structured-output)
- [Pydantic v2 `BaseModel` 文档](https://docs.pydantic.dev/latest/concepts/models/)
