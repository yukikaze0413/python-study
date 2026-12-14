r"""Day 42（第 8 周）动手练习：为 Research Agent 添加 Human-in-the-loop（中断审核与恢复）。

================================================================================
一、学习目标与业务背景
================================================================================
在生产级科研助手、运维自动化或金融审批 Agent 中，不能让模型“一跑到底”直接执行高成本检索、
写库或发邮件等敏感动作。我们需要在规划完成之后、实际执行之前插入 **Human-in-the-loop（HITL）**
人工审批关卡，让审核者可以在暂停点审查计划并决定：
  - `approve`：批准原计划继续执行；
  - `edit`：修改研究计划后按新计划执行；
  - `reject`：拒绝任务并安全进入取消分支。

本练习重点掌握 LangGraph 的三大 HITL 工程铁律：
  1. 编译图时必须挂载 Checkpointer（本练习使用内存级 `MemorySaver()`，第 9 周升级为 `SqliteSaver`）；
  2. 每次 `invoke` / `get_state` 必须携带相同的 `config={"configurable": {"thread_id": "..."}}` 关联会话状态；
  3. 将 `interrupt()` 放在独立的 `human_review` 节点内（且前面不要放有副作用的调用），避免恢复重放节点时重复调用 Planner！

目标拓扑：
    START -> planner -> human_review --(approved/edited)--> executor -> synthesizer -> END
                             \--(rejected)--> cancel -> END

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph

2. 终端运行（Windows PowerShell）：
   cd "d:\python study\week08-langgraph-workflows\day42-human-in-the-loop"
   python hitl_agent.py

3. 预期现象：
   完成全部 `# TODO:` 后，程序将依次自动化跑通 Approve（批准）、Edit（修改计划后执行）、
   Reject（拒绝并安全取消）3 个完整中断/恢复场景并全部通过断言。

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `human_review_node(state)` —— 调用 `interrupt()` 暂停并解析 approve / edit / reject 恢复指令。
- [ ] 任务 2：实现 `route_after_review(state)` —— 根据 `approval_status` 分流到 `"executor"` 或 `"cancel"`。
- [ ] 任务 3：实现 `executor_node(state)` —— 遍历审核通过或人工修改后的 `plan`，记录每步执行日志。
- [ ] 任务 4：实现 `synthesizer_node(state)` —— 汇总审核信息与执行日志生成 `final_output`。
- [ ] 任务 5：实现 `cancel_node(state)` —— 在任务被拒时安全输出取消原因与日志。
- [ ] 任务 6：实现 `build_hitl_graph()` —— 注册 5 个节点、条件边并挂载 `MemorySaver()` 编译。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. langgraph.types.interrupt
   - 签名：`interrupt(value: Any) -> Any`
   - 参数说明：
     * `value`：暴露给调用方/前端的任意可 JSON 序列化提示载荷（如包含 `prompt`、`topic`、`plan` 的字典），
       暂停后会出现在 `invoke()` 返回字典的 `result["__interrupt__"][0].value` 中。
   - 返回值：
     * **第 1 次运行到此处**：底层抛出内部控制流异常 `GraphInterrupt` 立即暂停图并保存 Checkpoint；
     * **调用方用 `Command(resume=payload)` 恢复后**：LangGraph 从头重放当前节点，本次 `interrupt()` 直接返回 `payload`！
   - 致命踩坑：**绝对不要**把 `interrupt()` 包裹在宽泛的 `try...except Exception:` 中，否则内部中断信号会被吞掉导致无法暂停！

2. langgraph.types.Command
   - 签名：`Command(*, resume: Any = None, update: dict[str, Any] | None = None, goto: str | Sequence[str] | None = None)`
   - 参数说明：
     * `resume`：恢复中断时传回给 `interrupt()` 的返回值（本练习约定为 `{"action": ..., "updated_plan": ..., "note": ...}` 字典）；
     * `update` / `goto`：高级用法，可在节点返回时同时更新状态并动态跳转。
   - 使用方式：`app.invoke(Command(resume={...}), config={"configurable": {"thread_id": "..."}})`。

3. langgraph.checkpoint.memory.MemorySaver
   - 构造签名：`MemorySaver()`（无必填参数，将 Checkpoint 保存在进程内存中）。
   - 使用方式：`builder.compile(checkpointer=MemorySaver())`。
   - 常见异常与限制：
     * 未挂载 Checkpointer 而调用 `interrupt()` 会抛出 `ValueError`；
     * 挂载 Checkpointer 后若调用 `invoke()` 未传 `config={"configurable": {"thread_id": ...}}` 会抛出 `ValueError`；
     * 进程退出后内存快照丢失，跨进程重启持久化需在第 9 周换用 `SqliteSaver` / `PostgresSaver`。

4. CompiledStateGraph.get_state
   - 签名：`app.get_state(config: dict[str, Any]) -> StateSnapshot`
   - 常用属性：
     * `snapshot.next: tuple[str, ...]`：下一步待执行节点名元组（暂停时为 `("human_review",)`，全部结束后为 `()`）；
     * `snapshot.values: dict[str, Any]`：当前持久化状态内容；
     * `snapshot.tasks`：挂起任务与中断详情。

5. typing.Annotated + operator.add
   - 签名：`execution_logs: Annotated[list[str], operator.add]`
   - 说明：各节点只需返回本节点新增日志列表（如 `{"execution_logs": ["[cancel] ..."]}`），切勿拼接旧日志。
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
    """人工审核节点：触发 ``interrupt()`` 暂停执行，等待外部 ``Command(resume=...)`` 传入审批决议。

    Args:
        state (HITLResearchState): ``planner_node`` 执行完毕后的共享状态。
            - ``state["topic"]``: 研究主题。
            - ``state["plan"]``: 初始生成的步骤列表（``list[str]``）。

    Returns:
        dict[str, Any]: 恢复执行后返回的局部状态更新字典：
            - 当 ``action == "approve"``::

                {
                    "approval_status": "approved",
                    "reviewer_note": note,
                    "execution_logs": ["[human_review] 审核通过: ..."],
                }

            - 当 ``action == "edit"``::

                {
                    "plan": updated_plan,
                    "approval_status": "edited",
                    "reviewer_note": note,
                    "execution_logs": ["[human_review] 审核修改计划: ..."],
                }

            - 当 ``action == "reject"`` 或其他未知动作::

                {
                    "approval_status": "rejected",
                    "reviewer_note": note,
                    "execution_logs": ["[human_review] 审核拒绝: ..."],
                }

    Raises:
        无主动业务异常（内部 ``interrupt()`` 会在首次执行时由 LangGraph 引擎接管中断流程）。

    实现步骤与边界条件:
        1. 调用 ``decision = interrupt({"prompt": ..., "topic": state["topic"], "plan": state["plan"]})``。
           **重要**：绝对不要把 ``interrupt()`` 放进 ``try...except Exception`` 中！
        2. 兼容边界：若 ``decision`` 非字典（防止异常调用方传字符串），可安全降级为空字典或 ``reject``；
           读取 ``action = decision.get("action", "reject")`` 与 ``note = decision.get("note", "")``。
        3. 若 ``action == "edit"``，读取 ``updated_plan = decision.get("updated_plan")``：
           当 ``updated_plan`` 为非空列表时用其覆盖 ``plan``，否则保留原 ``state["plan"]``。
        4. 返回更新字典，并附加单条 ``execution_logs`` 增量日志。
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
    """纯路由函数：根据人工审核状态决定继续执行计划或安全取消任务。

    Args:
        state (HITLResearchState): ``human_review_node`` 恢复完毕后的共享状态。

    Returns:
        Literal["executor", "cancel"]:
            - ``approval_status`` 为 ``"approved"`` 或 ``"edited"`` 时返回 ``"executor"``；
            - 其余状态（如 ``"rejected"``、``"pending"`` 或缺失）一律保守返回 ``"cancel"``。

    Raises:
        无。

    实现步骤与边界条件:
        1. 使用 ``state.get("approval_status") in ("approved", "edited")`` 做安全白名单判断。
        2. 遵循“默认拒绝（Fail-Closed）”原则：任何非明确放行的状态都走 ``"cancel"``。
    """
    # TODO:
    #   若 state.get("approval_status") in ("approved", "edited") 返回 "executor"，否则返回 "cancel"
    raise NotImplementedError("请完成 route_after_review 的实现")


def executor_node(state: HITLResearchState) -> dict[str, Any]:
    """执行节点：遍历审核通过（或人工修改后）的 ``plan`` 模拟执行每一步并记录日志。

    Args:
        state (HITLResearchState): 当前共享状态，读取 ``state.get("plan", [])``。

    Returns:
        dict[str, Any]: 增量执行日志字典，结构示例::

            {
                "execution_logs": [
                    "[executor] 已执行步骤: 1. 重点梳理 RAGAS ...",
                    "[executor] 已执行步骤: 2. 结合 Langfuse ...",
                ]
            }

    Raises:
        无。

    实现步骤与边界条件:
        1. 遍历 ``state.get("plan", [])`` 中的每条步骤文案 ``step``。
        2. 为每条步骤生成包含该步骤原文的执行日志（满足自检断言
           ``any("RAGAS" in log for log in res_edit["execution_logs"])``）。
        3. 仅返回本节点新增的日志列表 ``{"execution_logs": logs}``。
    """
    # TODO:
    #   遍历 state["plan"]，为每一步生成一条执行日志，返回 {"execution_logs": logs}
    raise NotImplementedError("请完成 executor_node 的实现")


def synthesizer_node(state: HITLResearchState) -> dict[str, Any]:
    """汇总节点：整合主题、审核结论、最终计划与执行轨迹，生成 ``final_output``。

    Args:
        state (HITLResearchState): ``executor_node`` 完成后的共享状态，读取 ``topic``、
            ``approval_status``、``reviewer_note``、``plan`` 与 ``execution_logs``。

    Returns:
        dict[str, Any]: 局部状态更新字典，包含 ``final_output``（以及可选的 ``execution_logs`` 增量）。

    Raises:
        无。

    实现步骤与边界条件:
        1. 安全读取各字段（使用 ``state.get(..., "")`` 避免缺失键报错）。
        2. 拼接结构化报告文本，清晰展示研究主题、审核状态与备注、执行步骤清单及执行轨迹。
        3. 返回 ``{"final_output": report}``（可选同时追加一条 ``"[synthesizer] 报告汇总完成"`` 日志）。
    """
    # TODO:
    #   汇总 topic、approval_status、reviewer_note、plan 与 execution_logs，写入 final_output
    raise NotImplementedError("请完成 synthesizer_node 的实现")


def cancel_node(state: HITLResearchState) -> dict[str, Any]:
    """取消节点：当人工拒绝计划时安全终止工作流并记录拒绝原因。

    Args:
        state (HITLResearchState): 当前共享状态，读取 ``topic`` 与 ``reviewer_note``。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "final_output": "任务「全宇宙知识大调研」已由人工取消。原因：主题过于宽泛，请先收敛范围",
                "execution_logs": ["[cancel] 任务已取消：主题过于宽泛，请先收敛范围"],
            }

    Raises:
        无。

    实现步骤与边界条件:
        1. 读取 ``topic = state.get("topic", "")`` 与 ``reason = state.get("reviewer_note", "") or "未提供原因"``。
        2. 构造说明取消状态的 ``final_output``，并追加一条 ``execution_logs`` 增量记录。
    """
    # TODO:
    #   返回包含取消原因的 final_output 与一条 execution_logs 增量
    raise NotImplementedError("请完成 cancel_node 的实现")


def build_hitl_graph():
    """构建并编译挂载 ``MemorySaver`` Checkpointer 的 HITL 工作流。

    目标拓扑::

        START -> planner -> human_review --(route_after_review)--> executor -> synthesizer -> END
                                    \\----------------------------> cancel -> END

    Args:
        无参数。

    Returns:
        CompiledStateGraph: 挂载了 ``MemorySaver`` 的可执行图对象（支持 ``interrupt()`` 与 ``Command(resume=...)``）。

    Raises:
        ValueError: 若节点名或边连接不合法，``compile()`` 会抛出校验错误。

    实现步骤与边界条件:
        1. 创建 ``builder = StateGraph(HITLResearchState)``。
        2. 注册 5 个节点：``"planner"``、``"human_review"``、``"executor"``、``"synthesizer"``、``"cancel"``。
        3. 连接 ``START -> "planner" -> "human_review"``。
        4. 添加条件边：
           ``builder.add_conditional_edges("human_review", route_after_review, {"executor": "executor", "cancel": "cancel"})``。
        5. 连接 ``"executor" -> "synthesizer" -> END`` 以及 ``"cancel" -> END``。
        6. 实例化 ``checkpointer = MemorySaver()`` 并返回 ``builder.compile(checkpointer=checkpointer)``。
           **注意**：必须传入 ``checkpointer``，否则调用 ``interrupt()`` 时运行时会报错！
    """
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
