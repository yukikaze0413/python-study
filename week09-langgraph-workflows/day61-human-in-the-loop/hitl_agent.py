"""Day 61 动手练习：为 Research Agent 添加 Human-in-the-loop（中断审核与恢复）。

运行方式：
    python hitl_agent.py

目标拓扑：
    START -> planner -> human_review --(approved/edited)--> executor -> synthesizer -> END
                             \\--(rejected)--> cancel -> END

重点：
    1. 编译图时必须挂载 MemorySaver() Checkpointer。
    2. 每次 invoke/get_state 必须携带相同的 thread_id。
    3. interrupt() 放在独立的 human_review 节点，避免恢复时重复调用 Planner。
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

ApprovalStatus = Literal["pending", "approved", "edited", "rejected"]


class HITLResearchState(TypedDict, total=False):
    """支持人工审核中断与恢复的 Research Agent 状态。"""

    topic: str
    plan: list[str]
    approval_status: ApprovalStatus
    reviewer_note: str
    execution_logs: Annotated[list[str], operator.add]
    final_output: str


def planner_node(state: HITLResearchState) -> dict[str, Any]:
    """规划节点：根据 topic 生成初始研究计划（独立于 interrupt，防止恢复重跑）。"""
    topic = state["topic"]
    initial_plan = [
        f"1. 搜索「{topic}」的背景定义与核心挑战",
        f"2. 在本地论文库检索「{topic}」的代表论文与数据集",
        f"3. 对比主要方法并总结带来源引用的研究报告",
    ]
    return {
        "plan": initial_plan,
        "approval_status": "pending",
        "execution_logs": [f"[planner] 已为「{topic}」生成 {len(initial_plan)} 步初始计划"],
    }


def human_review_node(state: HITLResearchState) -> dict[str, Any]:
    """人工审核节点：触发 interrupt() 暂停执行，等待外部 Command(resume=...) 恢复。

    预期外部 resume 传入字典格式：
    - 批准：{"action": "approve", "note": "可选备注"}
    - 修改：{"action": "edit", "updated_plan": ["新步骤1", "新步骤2"], "note": "可选备注"}
    - 拒绝：{"action": "reject", "note": "拒绝原因"}

    注意：切勿把 interrupt() 放进宽泛的 try...except Exception 中！
    """
    # TODO:
    #   1. 调用 decision = interrupt({
    #          "prompt": "请审核研究计划，并回复 approve / edit / reject",
    #          "topic": state["topic"],
    #          "plan": state["plan"],
    #      })
    #   2. 读取 action = decision.get("action") 和 note = decision.get("note", "")
    #   3. 分支处理：
    #      - action == "approve" -> approval_status="approved"
    #      - action == "edit"    -> 用 decision.get("updated_plan") 更新 plan，approval_status="edited"
    #      - 其他 / "reject"     -> approval_status="rejected"
    #   4. 返回更新字段（含 approval_status, reviewer_note, execution_logs 增量，以及修改时的 plan）
    raise NotImplementedError("请完成 human_review_node 的实现")


def route_after_review(state: HITLResearchState) -> Literal["executor", "cancel"]:
    """根据人工审核状态决定继续执行或取消任务。"""
    # TODO:
    #   若 state.get("approval_status") in ("approved", "edited") 返回 "executor"，否则返回 "cancel"
    raise NotImplementedError("请完成 route_after_review 的实现")


def executor_node(state: HITLResearchState) -> dict[str, Any]:
    """执行节点：遍历审核通过（或人工修改后）的 plan 模拟执行每一步。"""
    # TODO:
    #   遍历 state["plan"]，为每一步生成一条执行日志，返回 {"execution_logs": logs}
    raise NotImplementedError("请完成 executor_node 的实现")


def synthesizer_node(state: HITLResearchState) -> dict[str, Any]:
    """汇总节点：基于执行结果生成最终报告。"""
    # TODO:
    #   汇总 topic、approval_status、reviewer_note、plan 与 execution_logs，写入 final_output
    raise NotImplementedError("请完成 synthesizer_node 的实现")


def cancel_node(state: HITLResearchState) -> dict[str, Any]:
    """取消节点：当人工拒绝计划时安全终止并记录原因。"""
    # TODO:
    #   返回包含取消原因的 final_output 与一条 execution_logs 增量
    raise NotImplementedError("请完成 cancel_node 的实现")


def build_hitl_graph():
    """构建并编译挂载 MemorySaver Checkpointer 的 HITL 工作流。"""
    # TODO:
    #   1. StateGraph(HITLResearchState)
    #   2. 注册节点: planner, human_review, executor, synthesizer, cancel
    #   3. 连接 START -> planner -> human_review
    #   4. 条件边: human_review --(route_after_review)--> {"executor": "executor", "cancel": "cancel"}
    #   5. 连接 executor -> synthesizer -> END 以及 cancel -> END
    #   6. checkpointer = MemorySaver()
    #   7. 返回 builder.compile(checkpointer=checkpointer)
    raise NotImplementedError("请完成 build_hitl_graph 的实现")


def run_tests() -> None:
    """自动化测试 approve / edit / reject 三种中断与恢复场景。"""
    app = build_hitl_graph()

    print("=== HITL Mermaid 图 ===")
    print(app.get_graph().draw_mermaid())

    # 场景 1：人工批准（approve）
    print("\n================ 场景 1：Approve（批准执行） ================")
    cfg_approve = {"configurable": {"thread_id": "hitl-case-approve"}}
    paused = app.invoke({"topic": "EEG Semantic Decoding", "execution_logs": []}, config=cfg_approve)
    assert "__interrupt__" in paused, "预期在 human_review 节点触发中断！"
    print("中断载荷:", paused["__interrupt__"][0].value)
    print("暂停时下一个节点:", app.get_state(cfg_approve).next)

    res_approve = app.invoke(Command(resume={"action": "approve", "note": "计划合理，开始执行"}), config=cfg_approve)
    assert res_approve["approval_status"] == "approved"
    assert "final_output" in res_approve
    print("最终输出:\n", res_approve["final_output"])

    # 场景 2：人工修改计划（edit）
    print("\n================ 场景 2：Edit（修改计划后执行） ================")
    cfg_edit = {"configurable": {"thread_id": "hitl-case-edit"}}
    paused_edit = app.invoke({"topic": "RAG 评估指标", "execution_logs": []}, config=cfg_edit)
    assert "__interrupt__" in paused_edit

    custom_plan = [
        "1. 重点梳理 RAGAS 的 Faithfulness 与 Context Recall 公式",
        "2. 结合 Langfuse 给出离线评测落地步骤",
    ]
    res_edit = app.invoke(
        Command(resume={"action": "edit", "updated_plan": custom_plan, "note": "聚焦 RAGAS 与 Langfuse"}),
        config=cfg_edit,
    )
    assert res_edit["approval_status"] == "edited"
    assert res_edit["plan"] == custom_plan
    assert any("RAGAS" in log for log in res_edit["execution_logs"]), "应按修改后的新计划执行！"
    print("最终输出:\n", res_edit["final_output"])

    # 场景 3：人工拒绝（reject）
    print("\n================ 场景 3：Reject（拒绝并安全取消） ================")
    cfg_reject = {"configurable": {"thread_id": "hitl-case-reject"}}
    paused_reject = app.invoke({"topic": "全宇宙知识大调研", "execution_logs": []}, config=cfg_reject)
    assert "__interrupt__" in paused_reject

    res_reject = app.invoke(
        Command(resume={"action": "reject", "note": "主题过于宽泛，请先收敛范围"}),
        config=cfg_reject,
    )
    assert res_reject["approval_status"] == "rejected"
    assert "final_output" in res_reject
    print("最终输出:\n", res_reject["final_output"])

    print("\n全部 3 种 Human-in-the-loop 中断与恢复场景测试通过！")


if __name__ == "__main__":
    run_tests()
