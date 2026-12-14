r"""Day 44（第 9 周）动手练习（下）：LangGraph SQLite Checkpoint 与进程重启后状态恢复。

================================================================================
一、学习目标与业务背景
================================================================================
第 8 周使用的 `MemorySaver()` 仅将状态保存在进程内存中——只要后端服务重启或容器扩缩容，所有
正在等待人工审批（HITL）的长周期任务都会彻底丢失。

本练习通过 CLI 子命令（`start` -> 进程退出 -> `status` -> `resume`）真实模拟“跨进程重启恢复”：
  1. 将 LangGraph Checkpointer 升级为磁盘级 `SqliteSaver`，把每一步超步快照持久化到 `checkpoints.db`；
  2. 验证跨进程读取 `get_state()` 与 `get_state_history()` 审计完整执行历史；
  3. 通过 `plan_runs` 计数器实证：从 `human_review` 中断点恢复后，前序 `plan_node` **绝不会被重跑**！

目标拓扑：
    START -> plan -> human_review (interrupt) -> execute -> END

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph langgraph-checkpoint-sqlite

2. 建议验证流程（Windows PowerShell，分 3 个独立命令模拟真实进程重启）：
   cd "d:\python study\week09-agent-memory-mcp\day44-memory-and-checkpoints"

   # 步骤 1：启动任务并在人工审核处中断（随后进程退出）
   python checkpoint_lab.py start --thread-id task-001 --topic "EEG Semantic Decoding"

   # 步骤 2：新进程查询持久化状态与历史 Checkpoint 快照列表
   python checkpoint_lab.py status --thread-id task-001

   # 步骤 3：新进程从中断点恢复执行直至结束（可尝试 approve 或 reject）
   python checkpoint_lab.py resume --thread-id task-001 --decision approve

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `plan_node(state)` —— 生成 3 步调研计划并使 `plan_runs` 计数 +1。
- [ ] 任务 2：实现 `human_review_node(state)` —— 调用 `interrupt()` 暂停并解析 `"approve"` / 拒绝决定。
- [ ] 任务 3：实现 `execute_node(state)` —— 按 `approved` 分支输出执行报告或取消报告。
- [ ] 任务 4：实现 `build_persistent_graph(db_path)` —— 连接 SQLite、初始化 `SqliteSaver` 并编译图。
- [ ] 任务 5：实现 `start_task`、`inspect_task`、`resume_task` 三个 CLI 业务入口（注意 `finally` 关闭连接）。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. sqlite3.connect & Connection.close
   - 签名：`sqlite3.connect(database: str, *, check_same_thread: bool = True, timeout: float = 5.0) -> sqlite3.Connection`
   - 参数说明：
     * `database`：SQLite 文件路径字符串（传 `str(db_path)`）；
     * **`check_same_thread=False`**：LangGraph 内部执行器可能跨线程访问检查点连接，**必须显式设为 `False`**，
       否则极易抛出 `sqlite3.ProgrammingError: SQLite objects created in a thread can only be used in that same thread`！
   - 资源管理：每次 `build_persistent_graph()` 打开的 `conn` 必须在 `try...finally: conn.close()` 中释放，
     避免 Windows 下数据库文件句柄泄漏导致无法删除 `.db` 文件。

2. langgraph.checkpoint.sqlite.SqliteSaver
   - 构造签名：`SqliteSaver(conn: sqlite3.Connection)`
   - 常用方法：
     * `checkpointer.setup() -> None`：幂等创建检查点所需的 SQLite 表与索引（推荐在构建时显式调用一次）。
     * 传给 `builder.compile(checkpointer=checkpointer)` 启用磁盘持久化。
   - 序列化约束：State 中只能放 JSON/Msgpack 可序列化纯数据（`str`/`int`/`bool`/`list`/`dict`），
     严禁将数据库连接、HTTP Client 或函数对象塞进 State！

3. langgraph.types.interrupt & langgraph.types.Command
   - `interrupt(value: Any) -> Any`：在节点内触发暂停并将 `value` 存入当前 Checkpoint；恢复时从该节点首行重放并返回 `resume` 值。
   - `Command(resume=decision)`：作为 `graph.invoke(Command(resume=decision), config=config)` 的入参恢复中断线程。
   - 注意事项：切勿将 `interrupt()` 放进 `try...except Exception` 中，也不要在 `interrupt()` 之前放有副作用的操作。

4. CompiledStateGraph 状态审计方法
   - `graph.get_state(config: dict[str, Any]) -> StateSnapshot`：读取指定 `thread_id` 最新持久化快照。
     * `snap.next: tuple[str, ...]`：等待执行的下一节点名元组（暂停时为 `("human_review",)`，完成时为 `()`）；
     * `snap.config["configurable"].get("checkpoint_id")`：当前快照唯一 ID；
     * `snap.values: dict[str, Any]`：最新合并状态；
     * `snap.tasks`：待处理任务元组，每个任务上的 `task.interrupts` 记录中断载荷。
   - `graph.get_state_history(config: dict[str, Any]) -> Iterator[StateSnapshot]`：
     * 按时间倒序（最新 -> 最早）迭代该线程全部历史 Checkpoint，适合展示审计轨迹与时间旅行回滚。

5. argparse.ArgumentParser（已搭建 CLI 框架）
   - `subparsers = parser.add_subparsers(dest="command", required=True)`：
     支持 `start` / `status` / `resume` 三个子命令；`type=Path` 自动将 `--db` 转为 `pathlib.Path`。
"""

from __future__ import annotations

import argparse
import operator
import sqlite3
from pathlib import Path
from typing import Annotated, Any, TypedDict

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt
except ImportError as import_err:  # pragma: no cover - 允许在未安装依赖时先完成语法检查
    SqliteSaver = None  # type: ignore[assignment]
    END = "__end__"
    START = "__start__"
    StateGraph = None  # type: ignore[assignment]
    Command = None  # type: ignore[assignment]
    interrupt = None  # type: ignore[assignment]
    _IMPORT_ERROR: Exception | None = import_err
else:
    _IMPORT_ERROR = None


DEFAULT_DB_PATH = Path(__file__).parent / "checkpoints.db"


class ResearchCheckpointState(TypedDict, total=False):
    """可持久化的研究任务状态（仅存放可序列化纯数据）。"""

    topic: str
    plan: list[str]
    plan_runs: int  # 用于验证恢复后 plan_node 不会被重复执行
    approved: bool
    human_feedback: str
    results: Annotated[list[str], operator.add]
    final_report: str


def plan_node(state: ResearchCheckpointState) -> dict[str, Any]:
    """节点 1：根据 ``topic`` 生成 3 步研究计划，并将 ``plan_runs`` 计数 +1。

    Args:
        state (ResearchCheckpointState): 当前持久化状态。
            - ``state["topic"]``: 研究主题字符串。
            - ``state.get("plan_runs", 0)``: 已运行次数（首次为 ``0``）。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "plan": ["1. 检索综述...", "2. 对比核心数据集...", "3. 总结挑战与趋势..."],
                "plan_runs": 1,
            }

    Raises:
        KeyError: 若调用方未提供 ``topic``（建议使用 ``state.get("topic", "未指定主题")`` 做兜底）。

    实现步骤与边界条件:
        1. 读取 ``topic = state["topic"]``。
        2. 构造 3 条结构清晰的研究步骤列表 ``plan``。
        3. 计算 ``runs = state.get("plan_runs", 0) + 1``，打印一行提示日志
           ``f"[plan_node] 已为 {topic} 生成计划 (第 {runs} 次)"`` 以便直观观察恢复时是否重跑。
        4. 返回 ``{"plan": plan, "plan_runs": runs}``。
    """
    # TODO: 实现研究计划生成节点
    raise NotImplementedError("TODO: 实现 plan_node")


def human_review_node(state: ResearchCheckpointState) -> dict[str, Any]:
    """节点 2：触发人工审核中断，等待外部通过 ``Command(resume=...)`` 传入审核结果。

    Args:
        state (ResearchCheckpointState): ``plan_node`` 执行后的共享状态，读取 ``topic`` 与 ``plan``。

    Returns:
        dict[str, Any]: 恢复执行后返回的局部状态更新字典::

            {
                "approved": True,          # decision 忽略大小写与首尾空白后等于 "approve" 时为 True
                "human_feedback": "approve",
            }

    Raises:
        无主动业务异常（首次执行时 ``interrupt()`` 由 LangGraph 内部中断机制接管并落盘）。

    实现步骤与边界条件:
        1. 调用 ``decision = interrupt({"message": "请审核以下研究计划（回复 approve 批准或 reject 拒绝）", "topic": state.get("topic", ""), "plan": state.get("plan", [])})``。
           **铁律**：绝不要把 ``interrupt()`` 放进 ``try...except Exception`` 中，也不要在它前面执行有副作用的写操作！
        2. 解析恢复值：``feedback = str(decision).strip()``，判定 ``approved = feedback.lower() == "approve"``。
        3. 返回 ``{"approved": approved, "human_feedback": feedback}``。
    """
    # TODO: 使用 langgraph.types.interrupt 实现人工审核节点
    raise NotImplementedError("TODO: 实现 human_review_node")


def execute_node(state: ResearchCheckpointState) -> dict[str, Any]:
    """节点 3：根据 ``approved`` 审核结论执行计划并生成报告，或记录人工取消结果。

    Args:
        state (ResearchCheckpointState): ``human_review_node`` 恢复后的共享状态。
            - ``state.get("approved", False)``: 人工是否批准。
            - ``state.get("human_feedback", "")``: 审核意见原文。
            - ``state.get("topic", "")``: 研究主题。
            - ``state.get("plan", [])``: 研究计划步骤列表。

    Returns:
        dict[str, Any]: 局部状态增量更新字典，包含增量 ``results`` 列表与 ``final_report`` 字符串。

    Raises:
        无。

    实现步骤与边界条件:
        1. 若 ``not state.get("approved", False)``：
           - 构造取消说明写入 ``final_report``（包含 ``topic`` 与 ``human_feedback``）；
           - 返回 ``{"results": [f"任务被人工取消: {feedback}"], "final_report": ...}``。
        2. 若 ``approved`` 为 ``True``：
           - 遍历 ``state.get("plan", [])``，为每步生成模拟调研结果字符串列表 ``step_results``；
           - 汇总生成结构化 ``final_report``（含标题、审核状态、各步结论）；
           - 返回 ``{"results": step_results, "final_report": final_report}``（注意 ``results`` 绑定了 ``operator.add``）。
    """
    # TODO: 实现执行与汇总节点
    raise NotImplementedError("TODO: 实现 execute_node")


def build_persistent_graph(db_path: Path = DEFAULT_DB_PATH) -> tuple[Any, sqlite3.Connection]:
    """构建并编译挂载 SQLite Checkpointer 的 ``StateGraph``。

    目标拓扑::

        START -> plan -> human_review -> execute -> END

    Args:
        db_path (Path, optional): SQLite 数据库文件路径，默认 ``DEFAULT_DB_PATH``（同目录 ``checkpoints.db``）。

    Returns:
        tuple[CompiledStateGraph, sqlite3.Connection]: 二元组 ``(compiled_graph, sqlite_conn)``；
        **调用方必须负责在 ``finally`` 中关闭 ``sqlite_conn``**。

    Raises:
        RuntimeError: 当缺少 ``langgraph`` 或 ``langgraph-checkpoint-sqlite`` 依赖时抛出清晰安装提示。

    实现步骤与边界条件:
        1. 已检查 ``_IMPORT_ERROR``；确保父目录存在（``Path(db_path).parent.mkdir(parents=True, exist_ok=True)``）。
        2. 创建 ``builder = StateGraph(ResearchCheckpointState)``，注册节点 ``"plan"``、``"human_review"``、``"execute"``。
        3. 连接有向边：``START -> "plan" -> "human_review" -> "execute" -> END``。
        4. 建立连接 ``conn = sqlite3.connect(str(db_path), check_same_thread=False)``，
           初始化 ``checkpointer = SqliteSaver(conn)`` 并调用 ``checkpointer.setup()`` 建表。
        5. 调用 ``graph = builder.compile(checkpointer=checkpointer)``，返回 ``(graph, conn)``。
    """
    if _IMPORT_ERROR is not None:
        raise RuntimeError(
            "缺少依赖，请先运行: pip install langgraph langgraph-checkpoint-sqlite"
        ) from _IMPORT_ERROR

    # TODO: 构建 StateGraph 并挂载 SqliteSaver
    raise NotImplementedError("TODO: 实现 build_persistent_graph")


def start_task(thread_id: str, topic: str, db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    """启动新任务并持久化运行，直到在 ``human_review`` 处触发中断返回。

    Args:
        thread_id (str): 唯一会话/任务线程 ID，后续 ``status`` 与 ``resume`` 必须传相同 ID。
        topic (str): 研究主题字符串。
        db_path (Path, optional): SQLite 检查点数据库路径，默认为 ``DEFAULT_DB_PATH``。

    Returns:
        dict[str, Any]: ``graph.invoke(...)`` 返回的暂停态字典（包含 ``"__interrupt__"``、``"plan"``、``"plan_runs"`` 等）。

    Raises:
        RuntimeError: 缺少 LangGraph 依赖时由 ``build_persistent_graph`` 抛出。

    实现步骤与边界条件:
        1. 调用 ``graph, conn = build_persistent_graph(db_path)``。
        2. 在 ``try...finally: conn.close()`` 保护下：
           - 构造 ``config = {"configurable": {"thread_id": thread_id}}``；
           - 调用并返回 ``graph.invoke({"topic": topic, "results": []}, config=config)``。
    """
    # TODO: 构建图，准备 config={"configurable": {"thread_id": thread_id}}，
    #       调用 graph.invoke({"topic": topic, "results": []}, config=config)，
    #       记得在 finally 中关闭 sqlite 连接。
    raise NotImplementedError("TODO: 实现 start_task")


def inspect_task(thread_id: str, db_path: Path = DEFAULT_DB_PATH) -> None:
    """查看指定 ``thread_id`` 当前持久化状态及完整历史 Checkpoint 列表。

    Args:
        thread_id (str): 要检查的任务线程 ID。
        db_path (Path, optional): SQLite 检查点数据库路径，默认为 ``DEFAULT_DB_PATH``。

    Returns:
        None（直接在终端格式化打印状态摘要与历史快照轨迹）。

    Raises:
        RuntimeError: 缺少 LangGraph 依赖时抛出。

    实现步骤与边界条件:
        1. 调用 ``graph, conn = build_persistent_graph(db_path)``，用 ``try...finally: conn.close()`` 确保释放连接。
        2. 构造 ``config = {"configurable": {"thread_id": thread_id}}``。
        3. 调用 ``snapshot = graph.get_state(config)``：
           - 打印最新快照的 ``snapshot.next``、``snapshot.config["configurable"].get("checkpoint_id")``、
             ``snapshot.values``，以及是否存在中断任务（检查 ``any(getattr(t, "interrupts", None) for t in snapshot.tasks)``）。
        4. 调用 ``history = list(graph.get_state_history(config))``：
           - 打印历史快照总数，并逐条输出每步的 ``checkpoint_id`` 与 ``next``。
        5. 边界情况：若该 ``thread_id`` 不存在（``not snapshot.values`` 且 ``history`` 为空），打印友好提示而非崩溃。
    """
    # TODO: 调用 graph.get_state(config) 和 graph.get_state_history(config) 并格式化打印
    raise NotImplementedError("TODO: 实现 inspect_task")


def resume_task(thread_id: str, decision: str, db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    """在进程重启后，根据 ``thread_id`` 使用 ``Command(resume=decision)`` 恢复中断任务。

    Args:
        thread_id (str): 之前暂停任务的线程 ID。
        decision (str): 人工审核决定（如 ``"approve"`` 或 ``"reject"``）。
        db_path (Path, optional): SQLite 检查点数据库路径，默认为 ``DEFAULT_DB_PATH``。

    Returns:
        dict[str, Any]: 恢复并执行至 ``END`` 后的最终状态字典（含 ``approved``、``final_report``、``plan_runs``）。

    Raises:
        AssertionError: 若执行完成后 ``plan_runs != 1``，说明意外重跑了 ``plan_node``（应校验断言）。

    实现步骤与边界条件:
        1. 调用 ``graph, conn = build_persistent_graph(db_path)``，置于 ``try...finally: conn.close()`` 中。
        2. 构造 ``config = {"configurable": {"thread_id": thread_id}}``。
        3. 调用 ``result = graph.invoke(Command(resume=decision), config=config)``。
        4. 校验 ``assert result.get("plan_runs") == 1, f"预期 plan_runs == 1，实际 {result.get('plan_runs')}"``，
           实证检查点恢复不会重复执行前置规划节点，然后返回 ``result``。
    """
    # TODO: 使用 Command(resume=decision) 调用 graph.invoke(...) 恢复执行，
    #       并验证执行完成后 plan_runs 仍然为 1（plan_node 没有重跑）。
    raise NotImplementedError("TODO: 实现 resume_task")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Day 44: LangGraph Checkpoint 持久化与恢复实验")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_start = subparsers.add_parser("start", help="启动任务（将在人工审核处中断）")
    p_start.add_argument("--thread-id", required=True, help="会话/任务线程 ID")
    p_start.add_argument("--topic", required=True, help="研究主题")
    p_start.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="SQLite 数据库路径")

    p_status = subparsers.add_parser("status", help="查看当前持久化的 Checkpoint 状态与历史")
    p_status.add_argument("--thread-id", required=True, help="会话/任务线程 ID")
    p_status.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="SQLite 数据库路径")

    p_resume = subparsers.add_parser("resume", help="从中断点恢复任务执行")
    p_resume.add_argument("--thread-id", required=True, help="会话/任务线程 ID")
    p_resume.add_argument("--decision", default="approve", help="审核决定，如 approve 或 reject")
    p_resume.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help="SQLite 数据库路径")

    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    try:
        if args.command == "start":
            output = start_task(args.thread_id, args.topic, db_path=args.db)
            print("任务已启动（预期在审核节点暂停），输出：")
            print(output)
        elif args.command == "status":
            inspect_task(args.thread_id, db_path=args.db)
        elif args.command == "resume":
            output = resume_task(args.thread_id, args.decision, db_path=args.db)
            print("任务已恢复并完成，最终输出：")
            print(output)
    except NotImplementedError as exc:
        print(f"尚未完成练习：{exc}")
        print("请打开 checkpoint_lab.py，完成所有 `# TODO:` 后重试。")


if __name__ == "__main__":
    main()
