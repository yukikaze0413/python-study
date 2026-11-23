"""Day 60 动手练习：实现 Plan-and-Execute 研究工作流（Research Planner + Executor + Synthesizer）。

运行方式：
    python planner_executor.py

目标拓扑：
    START -> planner -> executor --(current_step_index < len(plan))--> executor
                           \\--(all done)--> synthesizer -> END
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
    """规划节点：将用户研究主题拆解为 3~5 个结构化步骤。

    要求：
    - 读取 state["topic"]。
    - 若配置了 OPENAI_API_KEY，使用 ChatOpenAI(...).with_structured_output(ResearchPlan) 生成计划；
      若未配置 API Key（或想先快速离线调试），调用 mock_generate_plan(topic)。
    - 将每个 PlanStep 转为普通 dict（step.model_dump()），存入 plan。
    - 将 current_step_index 设为 0。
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
    """执行节点：按 current_step_index 取出当前步骤并执行，推进索引。

    要求：
    - 读取 idx = state.get("current_step_index", 0) 与 plan = state.get("plan", [])。
    - 取出当前步骤 step = plan[idx]。
    - 执行该步骤（可调用 mock_execute_step，或接入真实 LLM/工具），得到 step_result 字典。
    - 返回增量更新：
        {
            "step_results": [step_result],
            "current_step_index": idx + 1,
        }
    """
    # TODO: 实现 Executor 单步执行逻辑
    raise NotImplementedError("请完成 executor_node 的实现")


def route_after_execute(state: PlanExecuteState) -> Literal["executor", "synthesizer"]:
    """条件边：判断是否还有未执行的计划步骤。

    要求：
    - 若 current_step_index < len(plan) 且 current_step_index < MAX_PLAN_STEPS，返回 "executor"。
    - 否则返回 "synthesizer"。
    """
    # TODO: 实现循环推进与终止条件判断
    raise NotImplementedError("请完成 route_after_execute 的实现")


def synthesizer_node(state: PlanExecuteState) -> dict[str, Any]:
    """汇总节点：整合全部 step_results，生成带参考来源的 Markdown 研究报告。

    要求：
    - 报告至少包含：
        1. 一级标题：研究主题
        2. 执行计划概览（列出已完成的步骤标题）
        3. 分步骤核心发现
        4. 去重后的参考来源列表
    - 返回 {"final_report": report_markdown}
    """
    # TODO: 实现结果汇总与报告生成逻辑（可先用模板拼接，或再交给 LLM 润色）
    raise NotImplementedError("请完成 synthesizer_node 的实现")


def build_planner_executor_graph():
    """构建并编译 Plan-and-Execute StateGraph。"""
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
