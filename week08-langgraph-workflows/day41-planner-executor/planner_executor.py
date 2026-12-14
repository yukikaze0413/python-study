r"""Day 41（第 8 周）动手练习：实现 Plan-and-Execute 研究工作流（Research Planner + Executor + Synthesizer）。

================================================================================
一、学习目标与业务背景
================================================================================
ReAct 模式适合 2~3 步的即兴工具调用，但面对“调研一个完整学术方向并撰写综述报告”这类复杂任务，
模型边想边做容易跑偏或遗漏关键子问题。工业界更常用 **Plan-and-Execute（先规划、再逐步执行、最后汇总）**
架构：
  1. Planner：先用 Pydantic 结构化输出，将研究主题拆解为 2~5 个有序可执行子步骤；
  2. Executor：维护 `current_step_index` 指针，每次只专注执行 1 个步骤，并将结果通过 Reducer 累加到 `step_results`；
  3. Conditional Loop：判断索引是否走完（并受 `MAX_PLAN_STEPS` 上限保护），未完成则自环回到 `executor`，否则进入 `synthesizer`；
  4. Synthesizer：汇聚全部步骤证据并去重参考来源，生成结构化 Markdown 研究报告。

目标拓扑：
    START -> planner -> executor --(current_step_index < len(plan))--> executor
                           \--(all done / MAX_PLAN_STEPS)--> synthesizer -> END

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph pydantic python-dotenv
   # 可选：若需用真实 LLM 生成研究计划或润色报告
   pip install langchain-openai

2. 环境变量（可选）：
   - `OPENAI_API_KEY`：配置后 `planner_node` 可调用 `ChatOpenAI(...).with_structured_output(ResearchPlan)`；
     未配置时回退到内置 `mock_generate_plan(topic)`，离线亦可完整跑通流程。
   - `LLM_MODEL`：默认 `"gpt-4o-mini"`

3. 终端运行（Windows PowerShell）：
   cd "d:\python study\week08-langgraph-workflows\day41-planner-executor"
   python planner_executor.py

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `planner_node(state)` —— 生成 `ResearchPlan`，将每个步骤转为普通 `dict` 并初始化 `current_step_index = 0`。
- [ ] 任务 2：实现 `executor_node(state)` —— 取出当前步骤执行，返回增量 `step_results` 与 `current_step_index + 1`。
- [ ] 任务 3：实现 `route_after_execute(state)` —— 判定继续自环 `"executor"` 还是进入 `"synthesizer"`。
- [ ] 任务 4：实现 `synthesizer_node(state)` —— 聚合计划与发现，保序去重来源，生成完整 Markdown 报告。
- [ ] 任务 5：实现 `build_planner_executor_graph()` —— 注册 3 个节点、自环条件边并编译图。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. pydantic.BaseModel & pydantic.Field
   - 签名：`Field(default=..., *, ge=None, le=None, min_length=None, max_length=None, description: str | None = None)`
   - 参数说明：
     * `ge=1`：数值校验，要求 `step_id >= 1`；
     * `min_length=2, max_length=5`：列表长度约束，保证 Planner 计划不会为空或无限膨胀；
     * `description`：会被自动写入给 LLM 的 JSON Schema，直接影响结构化输出质量。
   - `model.model_dump(mode: str = "python", exclude_none: bool = False) -> dict[str, Any]`：
     * 将 Pydantic 实例（如 `PlanStep`）转换为纯 Python `dict`，便于存入 LangGraph State 与后续序列化持久化。
   - 常见异常：`pydantic.ValidationError`（字段缺失、类型错误或超出范围约束时抛出）。

2. ChatOpenAI.with_structured_output
   - 签名：`llm.with_structured_output(schema: type[BaseModel], *, method: str = "function_calling", include_raw: bool = False) -> Runnable`
   - 参数说明：
     * `schema`：目标 Pydantic 模型类（如 `ResearchPlan`）；
     * `include_raw=False`：直接返回校验通过的 `ResearchPlan` 实例；为 `True` 时返回含 `raw`/`parsed`/`parsing_error` 的字典。
   - 返回值：支持 `.invoke(prompt_or_messages) -> ResearchPlan` 的 Runnable。
   - 注意事项：调用外部 API 可能因网络/限流失败或解析失败，工程上常在异常时做好日志或回退。

3. typing.Annotated + operator.add（累加 Reducer）
   - 签名：`step_results: Annotated[list[dict[str, Any]], operator.add]`
   - 注意事项：`executor_node` 每次只返回单元素增量列表 `{"step_results": [step_result], ...}`；
     切勿返回 `state["step_results"] + [step_result]`，否则旧步骤结果会被重复叠加。

4. StateGraph 自环条件边（Self-Loop）
   - 签名：`builder.add_conditional_edges("executor", route_after_execute, {"executor": "executor", "synthesizer": "synthesizer"})`
   - 参数说明：源节点 `"executor"` 可通过条件边指向自身 `"executor"` 实现显式循环，
     每次循环必须推进游标 `current_step_index` 并叠加 `MAX_PLAN_STEPS` 上限与 `config={"recursion_limit": 20}` 防止无限自环。

5. dict.fromkeys（参考来源保序去重）
   - 用法：`unique_sources = list(dict.fromkeys(all_sources))`
   - 说明：在汇总所有 `step_results` 的 `sources` 列表时，按首次出现顺序去重，避免报告参考文献重复。
"""

from __future__ import annotations

import operator
import os
from typing import Annotated, Any, Literal, TypedDict

from dotenv import load_dotenv
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

load_dotenv()

MAX_PLAN_STEPS = 8


class PlanStep(BaseModel):
    """单个研究子步骤的结构化定义。"""

    step_id: int = Field(ge=1, description="步骤编号，从 1 开始递增")
    title: str = Field(description="步骤简短标题")
    objective: str = Field(description="该步骤具体需要调研或解决的问题")
    tool_hint: Literal["search", "rag", "analysis"] = Field(
        description="建议工具类型：search(外部检索) / rag(本地论文库) / analysis(归纳对比)"
    )


class ResearchPlan(BaseModel):
    """Research Planner 输出的完整研究计划。"""

    topic: str = Field(description="规范化后的研究主题")
    steps: list[PlanStep] = Field(
        min_length=2,
        max_length=5,
        description="按逻辑先后排列的 3~5 个可执行研究步骤",
    )


class PlanExecuteState(TypedDict, total=False):
    """Plan-and-Execute 工作流共享状态。"""

    topic: str
    plan: list[dict[str, Any]]
    current_step_index: int
    step_results: Annotated[list[dict[str, Any]], operator.add]
    final_report: str


def mock_generate_plan(topic: str) -> ResearchPlan:
    """无 API Key 时的本地 Fallback 规划器，保证离线也能验证多步执行流程。"""
    return ResearchPlan(
        topic=topic,
        steps=[
            PlanStep(
                step_id=1,
                title="背景与核心问题界定",
                objective=f"明确「{topic}」的研究动机、任务定义与核心挑战",
                tool_hint="search",
            ),
            PlanStep(
                step_id=2,
                title="代表论文与关键方法检索",
                objective=f"检索「{topic}」领域代表性论文、模型架构与常用数据集",
                tool_hint="rag",
            ),
            PlanStep(
                step_id=3,
                title="方法对比与趋势分析",
                objective=f"对比不同技术路线的优缺点，总结「{topic}」的开放问题",
                tool_hint="analysis",
            ),
        ],
    )


def mock_execute_step(topic: str, step: dict[str, Any], previous_results: list[dict[str, Any]]) -> dict[str, Any]:
    """根据步骤类型模拟执行工具并返回结构化发现（含来源标记）。

    你也可以在完成基础版后，替换为真实 LLM + 搜索/RAG 调用！
    """
    tool_hint = step.get("tool_hint", "search")
    step_id = step["step_id"]
    title = step["title"]

    if tool_hint == "search":
        return {
            "step_id": step_id,
            "title": title,
            "tool_used": "web_search",
            "findings": f"针对「{topic}」完成外部调研：梳理了问题定义、工业/学术界关注焦点与最新动态。",
            "sources": [f"WEB-{step_id:02d}: 综述与公开技术博客 ({topic})"],
        }
    if tool_hint == "rag":
        return {
            "step_id": step_id,
            "title": title,
            "tool_used": "paper_rag",
            "findings": f"从本地论文库检索到与「{topic}」强相关的 2 篇核心论文，提取了核心架构与评测基准。",
            "sources": [f"PAPER-{step_id:02d}: 代表性会议论文节选 ({topic})"],
        }
    return {
        "step_id": step_id,
        "title": title,
        "tool_used": "analysis",
        "findings": f"综合前 {len(previous_results)} 步收集的证据，对比了不同方案在精度、泛化性与工程成本上的权衡。",
        "sources": ["INTERNAL-ANALYSIS: 基于前述步骤证据归纳"],
    }


def planner_node(state: PlanExecuteState) -> dict[str, Any]:
    """规划节点：将用户研究主题拆解为 2~5 个结构化研究步骤。

    Args:
        state (PlanExecuteState): 初始共享状态，需包含 ``state["topic"]``（研究主题字符串）。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "plan": [
                    {
                        "step_id": 1,
                        "title": "背景与核心问题界定",
                        "objective": "...",
                        "tool_hint": "search",
                    },
                    ...
                ],
                "current_step_index": 0,
            }

    Raises:
        KeyError: 若初始输入缺失 ``topic``（建议使用 ``state.get("topic", "").strip()`` 做容错）。

    实现步骤与边界条件:
        1. 读取 ``topic = state["topic"]``。
        2. 检查 ``os.getenv("OPENAI_API_KEY")``：
           - 若已配置，构造 ``ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"), temperature=0)``，
             调用 ``llm.with_structured_output(ResearchPlan).invoke(...)`` 生成 ``ResearchPlan`` 实例；
           - 若未配置（或本地离线调试），调用 ``mock_generate_plan(topic)`` 得到 ``ResearchPlan``。
        3. 将 ``plan_obj.steps`` 中的每个 ``PlanStep`` 调用 ``step.model_dump()`` 转为纯字典列表，
           确保 State 中仅存放可序列化数据结构。
        4. 返回 ``{"plan": [...], "current_step_index": 0}``（注意将游标明确重置为 ``0``）。
    """
    # TODO: 实现 Planner 节点逻辑
    # 提示：
    #   api_key = os.getenv("OPENAI_API_KEY")
    #   if api_key:
    #       from langchain_openai import ChatOpenAI
    #       llm = ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"), temperature=0)
    #       structured_llm = llm.with_structured_output(ResearchPlan)
    #       plan_obj = structured_llm.invoke(...)
    #   else:
    #       plan_obj = mock_generate_plan(topic)
    raise NotImplementedError("请完成 planner_node 的实现")


def executor_node(state: PlanExecuteState) -> dict[str, Any]:
    """执行节点：按 ``current_step_index`` 取出当前计划步骤并执行，然后推进索引。

    Args:
        state (PlanExecuteState): 当前共享状态。
            - ``state.get("topic", "")``: 研究主题。
            - ``state.get("plan", [])``: 规划步骤字典列表。
            - ``state.get("current_step_index", 0)``: 当前待执行步骤下标（从 0 开始）。
            - ``state.get("step_results", [])``: 之前已完成步骤的结果列表（供分析类步骤参考）。

    Returns:
        dict[str, Any]: 局部状态增量更新字典，结构示例::

            {
                "step_results": [
                    {
                        "step_id": 1,
                        "title": "背景与核心问题界定",
                        "tool_used": "web_search",
                        "findings": "...",
                        "sources": ["WEB-01: ..."],
                    }
                ],
                "current_step_index": 1,
            }

    Raises:
        IndexError: 若在未检查边界时 ``idx >= len(plan)``（路由函数应保证不会越界进入本节点，
        但也可加防守性判断）。

    实现步骤与边界条件:
        1. 读取 ``idx = state.get("current_step_index", 0)``、``plan = state.get("plan", [])`` 与
           ``prev_results = state.get("step_results", [])``。
        2. 取出当前步骤 ``step = plan[idx]``，调用 ``mock_execute_step(state["topic"], step, prev_results)``
           （或接入真实工具）获得单个结果字典 ``step_result``。
        3. **注意 Reducer 语义**：``step_results`` 绑定了 ``operator.add``，因此返回 ``[step_result]``
           单元素增量列表即可，并将 ``current_step_index`` 更新为 ``idx + 1``。
        4. 确认返回的 ``step_result`` 包含 ``step_id``、``title``、``tool_used``、``findings``、``sources``，
           以兼容 ``run_demo()`` 中的日志打印逻辑。
    """
    # TODO: 实现 Executor 单步执行逻辑
    raise NotImplementedError("请完成 executor_node 的实现")


def route_after_execute(state: PlanExecuteState) -> Literal["executor", "synthesizer"]:
    """条件路由函数：判断是否还有未执行的计划步骤。

    Args:
        state (PlanExecuteState): ``executor_node`` 执行完毕后的共享状态。

    Returns:
        Literal["executor", "synthesizer"]:
            - 仍有待执行步骤且未达到 ``MAX_PLAN_STEPS`` 上限时返回 ``"executor"``；
            - 全部步骤执行完毕或触达步数上限时返回 ``"synthesizer"``。

    Raises:
        无。

    实现步骤与边界条件:
        1. 安全读取 ``idx = state.get("current_step_index", 0)`` 与 ``plan = state.get("plan", [])``。
        2. 当 ``idx < len(plan) and idx < MAX_PLAN_STEPS`` 时返回 ``"executor"``，否则返回 ``"synthesizer"``。
        3. 边界用例：若 ``plan`` 为空列表，``0 < 0`` 为 ``False``，直接跳转 ``"synthesizer"`` 避免索引越界。
    """
    # TODO: 实现循环推进与终止条件判断
    raise NotImplementedError("请完成 route_after_execute 的实现")


def synthesizer_node(state: PlanExecuteState) -> dict[str, Any]:
    """汇总节点：整合全部 ``step_results``，生成带去重参考来源的 Markdown 研究报告。

    Args:
        state (PlanExecuteState): 全部执行步骤完成后的共享状态。
            - ``state.get("topic", "")``: 研究主题。
            - ``state.get("plan", [])``: 原始研究计划列表。
            - ``state.get("step_results", [])``: 累加后的全量步骤发现列表。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "final_report": "# 基于预训练语言模型的 EEG Semantic Decoding 研究进展\\n\\n## 执行计划概览\\n..."
            }

    Raises:
        无；若 ``step_results`` 为空，应生成说明“暂无可执行发现”的兜底报告而非报错。

    实现步骤与边界条件:
        1. 提取 ``topic``、``plan`` 与 ``step_results``。
        2. 收集所有步骤中的 ``sources`` 列表，使用 ``list(dict.fromkeys(...))`` 保序去重。
        3. 按清晰 Markdown 结构拼接 ``report_markdown``（长度需 > 50 字符以通过自检断言），至少包含：
           - 一级标题：``# {topic}``
           - ``## 执行计划概览``（列出已完成步骤的编号与标题）
           - ``## 分步骤核心发现``（列出每步使用的工具、结论与发现）
           - ``## 参考来源``（去重后的来源清单，无来源时显示 ``- 暂无外部参考来源``）
        4. 返回 ``{"final_report": report_markdown}``。
    """
    # TODO: 实现结果汇总与报告生成逻辑（可先用模板拼接，或再交给 LLM 润色）
    raise NotImplementedError("请完成 synthesizer_node 的实现")


def build_planner_executor_graph():
    """构建并编译 Plan-and-Execute ``StateGraph`` 工作流。

    目标拓扑::

        START -> planner -> executor --(route_after_execute)--> executor (自环)
                                 \\---------------------------> synthesizer -> END

    Args:
        无参数。

    Returns:
        CompiledStateGraph: 编译完成的 Plan-and-Execute 工作流应用。

    Raises:
        ValueError: 若节点未注册或边名称不匹配，``compile()`` 会抛出校验错误。

    实现步骤与边界条件:
        1. 初始化 ``builder = StateGraph(PlanExecuteState)``。
        2. 注册 3 个节点：``"planner"``、``"executor"``、``"synthesizer"``。
        3. 添加固定边：``START -> "planner"``、``"planner" -> "executor"``。
        4. 添加自环条件边：
           ``builder.add_conditional_edges("executor", route_after_execute, {"executor": "executor", "synthesizer": "synthesizer"})``。
        5. 添加终边：``"synthesizer" -> END``。
        6. 返回 ``builder.compile()``。
    """
    # TODO:
    #   1. StateGraph(PlanExecuteState)
    #   2. 注册节点 "planner", "executor", "synthesizer"
    #   3. START -> "planner" -> "executor"
    #   4. add_conditional_edges("executor", route_after_execute, {"executor": "executor", "synthesizer": "synthesizer"})
    #   5. "synthesizer" -> END
    #   6. 返回 builder.compile()
    raise NotImplementedError("请完成 build_planner_executor_graph 的实现")


def run_demo() -> None:
    """测试多步骤研究任务的拆解、循环执行与汇总。"""
    app = build_planner_executor_graph()

    print("=== Plan-and-Execute Mermaid 图 ===")
    print(app.get_graph().draw_mermaid())

    topics = [
        "基于预训练语言模型的 EEG Semantic Decoding 研究进展",
        "企业级 RAG 系统的混合检索与 Rerank 评估方法",
    ]

    for idx, topic in enumerate(topics, start=1):
        print(f"\n================ 测试主题 {idx}: {topic} ================")
        final_state: dict[str, Any] = {}
        for chunk in app.stream(
            {"topic": topic, "step_results": []},
            stream_mode="updates",
            config={"recursion_limit": 20},
        ):
            for node_name, update in chunk.items():
                print(f"[Node: {node_name}] 更新键: {list(update.keys())}")
                if node_name == "planner":
                    print(f"  生成计划步骤数: {len(update.get('plan', []))}")
                elif node_name == "executor":
                    step_res = update["step_results"][0]
                    print(f"  完成 Step {step_res['step_id']} ({step_res['tool_used']}): {step_res['title']}")
                final_state.update(update)

        assert "final_report" in final_state and len(final_state["final_report"]) > 50
        print("\n--- 生成的研究报告 ---")
        print(final_state["final_report"])


if __name__ == "__main__":
    run_demo()
