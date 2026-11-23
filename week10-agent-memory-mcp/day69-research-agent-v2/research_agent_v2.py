"""Day 69 练习脚手架：Research Agent V2（Memory + Checkpoint + MCP + HITL 完整集成）

依赖安装：
    pip install langgraph langgraph-checkpoint-sqlite mcp

运行方式：
    1. 离线快速集成验证（使用本地模拟工具执行器，专注验证图流转、Memory、Checkpoint 与 HITL）：
       python research_agent_v2.py
    2. 真实 MCP 端到端集成验证（连接 Day 66 的 mcp_server.py）：
       python research_agent_v2.py --use-mcp
"""

from __future__ import annotations

import argparse
import json
import operator
import sqlite3
import time
from pathlib import Path
from typing import Annotated, Any, Literal, Protocol, TypedDict

try:
    from langgraph.checkpoint.sqlite import SqliteSaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import Command, interrupt
except ImportError as import_err:  # pragma: no cover
    SqliteSaver = None  # type: ignore[assignment]
    END = "__end__"
    START = "__start__"
    StateGraph = None  # type: ignore[assignment]
    Command = None  # type: ignore[assignment]
    interrupt = None  # type: ignore[assignment]
    _LANGGRAPH_IMPORT_ERROR: Exception | None = import_err
else:
    _LANGGRAPH_IMPORT_ERROR = None


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "research_agent_v2.db"
DEFAULT_MEMORY_PATH = Path(__file__).resolve().parent / "long_term_memory.json"
DAY66_SERVER_PATH = (
    Path(__file__).resolve().parent.parent
    / "day66-mcp-server-basics"
    / "mcp_server.py"
)


# ---------------------------------------------------------------------------
# 1. State 定义（严格只存可序列化纯数据！）
# ---------------------------------------------------------------------------

class ResearchAgentV2State(TypedDict, total=False):
    """Research Agent V2 的可持久化图状态。"""

    user_id: str
    topic: str
    messages: Annotated[list[dict[str, str]], operator.add]
    recalled_memories: list[str]
    available_tools: list[str]
    plan: list[str]
    approval_status: Literal["pending", "approved", "edited", "rejected"]
    human_feedback: str
    tool_outputs: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    final_report: str
    errors: list[str]


# ---------------------------------------------------------------------------
# 2. 依赖注入接口：ToolExecutor 与轻量长期记忆
# ---------------------------------------------------------------------------

class ToolExecutorProtocol(Protocol):
    """工具执行抽象协议：可由本地 Mock 或真实 MCP Client 适配实现。"""

    def list_tool_names(self) -> list[str]: ...

    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]: ...


class SimpleUserMemoryStore:
    """轻量跨会话用户长期记忆（可替换为 Day 64 的 LongTermMemory）。"""

    def __init__(self, file_path: Path = DEFAULT_MEMORY_PATH) -> None:
        self.file_path = Path(file_path)

    def recall_for_user(self, user_id: str, topic: str) -> list[str]:
        """读取指定用户的长期记忆列表（若文件不存在返回空列表）。"""
        # TODO: 从 self.file_path 加载 JSON，返回该 user_id 下的相关记忆字符串列表
        raise NotImplementedError("TODO: 实现 SimpleUserMemoryStore.recall_for_user")

    def save_fact(self, user_id: str, fact: str) -> None:
        """为指定用户追加一条去重后的长期记忆并持久化到磁盘。"""
        # TODO: 读取已有 JSON，按 user_id 去重追加 fact，UTF-8 写回 self.file_path
        raise NotImplementedError("TODO: 实现 SimpleUserMemoryStore.save_fact")


class LocalMockToolExecutor:
    """离线本地工具执行器（用于快速测试 V2 工作流与瞬时重试逻辑）。"""

    def __init__(self, fail_first_search: bool = False) -> None:
        self._fail_first_search = fail_first_search
        self._search_calls = 0

    def list_tool_names(self) -> list[str]:
        return ["search_local_papers", "get_paper_detail", "save_research_note"]

    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if tool_name == "search_local_papers":
            self._search_calls += 1
            if self._fail_first_search and self._search_calls == 1:
                raise TimeoutError("模拟外部检索瞬时超时")
            papers = [
                {
                    "paper_id": "eeg-2024-llm-align",
                    "title": "Cross-Subject EEG Semantic Decoding via Contrastive Alignment with Pretrained LLMs",
                    "year": 2024,
                    "summary": "利用跨被试对比学习将 EEG 特征对齐至预训练语言模型语义空间。",
                },
                {
                    "paper_id": "eeg-2025-survey",
                    "title": "A Survey on Brain-to-Text Decoding with Large Language Models",
                    "year": 2025,
                    "summary": "系统综述基于 LLM 的脑电语义解码进展与评估幻觉挑战。",
                },
            ]
            return {"ok": True, "tool_name": tool_name, "output": json.dumps(papers, ensure_ascii=False)}

        if tool_name == "get_paper_detail":
            paper_id = arguments.get("paper_id", "unknown")
            detail = {
                "paper_id": paper_id,
                "title": f"Detailed View of {paper_id}",
                "year": 2025,
                "summary": "补充实验数据与评估协议分析。",
            }
            return {"ok": True, "tool_name": tool_name, "output": json.dumps(detail, ensure_ascii=False)}

        if tool_name == "save_research_note":
            return {
                "ok": True,
                "tool_name": tool_name,
                "output": json.dumps({"status": "saved", "topic": arguments.get("topic")}, ensure_ascii=False),
            }

        return {"ok": False, "tool_name": tool_name, "output": f"未知工具: {tool_name}"}


class MCPToolExecutorAdapter:
    """将 Day 67 的异步 ResearchMCPClient 适配为同步 ToolExecutorProtocol（进阶集成）。"""

    def __init__(self, server_script: Path = DAY66_SERVER_PATH) -> None:
        self.server_script = Path(server_script).resolve()

    def list_tool_names(self) -> list[str]:
        """连接 Day 66 MCP Server 并返回发现的工具名称列表。

        提示：
        - 可通过 `asyncio.run(...)` 调用 Day 67 的 `ResearchMCPClient.discover_tools()`
          （注意：若集成到 FastAPI 异步路由中，应改为全异步节点 + `ainvoke`）。
        """
        # TODO: 连接 MCP Server 动态发现工具名称列表
        raise NotImplementedError("TODO: 实现 MCPToolExecutorAdapter.list_tool_names")

    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """通过 MCP Client 调用指定工具并返回 `{"ok": bool, "tool_name": str, "output": str}`。"""
        # TODO: 连接 MCP Server 并转发 call_tool 调用
        raise NotImplementedError("TODO: 实现 MCPToolExecutorAdapter.call_tool")


def call_tool_with_retry(
    executor: ToolExecutorProtocol,
    tool_name: str,
    arguments: dict[str, Any],
    *,
    max_retries: int = 2,
    base_delay: float = 0.05,
) -> dict[str, Any]:
    """带有限次指数退避重试的工具调用包装器（仅对 TimeoutError / ConnectionError 重试）。"""
    # TODO: 实现瞬时异常重试；非瞬时异常或超出重试上限时返回 {"ok": False, "tool_name": ..., "output": ...}
    raise NotImplementedError("TODO: 实现 call_tool_with_retry")


# ---------------------------------------------------------------------------
# 3. Research Agent V2 主应用封装
# ---------------------------------------------------------------------------

class ResearchAgentV2App:
    """整合 Memory、SQLite Checkpoint、MCP Tools 与 HITL 的 Research Agent V2。"""

    def __init__(
        self,
        tool_executor: ToolExecutorProtocol,
        memory_store: SimpleUserMemoryStore,
        db_path: Path = DEFAULT_DB_PATH,
    ) -> None:
        if _LANGGRAPH_IMPORT_ERROR is not None:
            raise RuntimeError(
                "缺少依赖，请先安装: pip install langgraph langgraph-checkpoint-sqlite"
            ) from _LANGGRAPH_IMPORT_ERROR

        self.tool_executor = tool_executor
        self.memory_store = memory_store
        self.db_path = Path(db_path)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.graph = self._build_graph()

    def close(self) -> None:
        self._conn.close()

    def _build_graph(self) -> Any:
        """构建并编译带有 SqliteSaver 的 Research Agent V2 StateGraph。

        节点拓扑建议：
            START
              -> load_memory
              -> planner
              -> human_approval
              --(条件边 route_after_approval)-->
                  * "execute_tools" -> synthesize -> END
                  * "handle_rejection" -> END

        提示：
        - 每个节点函数作为嵌套闭包定义在 `_build_graph` 内（或绑定为私有方法），
          这样可以直接访问 `self.tool_executor` 和 `self.memory_store`，
          而不需要把它们放进 `ResearchAgentV2State`！
        - `human_approval` 节点调用 `interrupt({"topic": ..., "plan": ..., "available_tools": ...})`：
          支持恢复载荷为字典：
          * `{"action": "approve"}`
          * `{"action": "edit", "plan": [...]}`
          * `{"action": "reject", "reason": "..."}`
        - `execute_tools` 节点调用 `call_tool_with_retry` 执行 `search_local_papers` 与 `get_paper_detail`，
          收集结构化 `citations`。
        - `synthesize` 节点汇总带来源引用的 Markdown 报告，调用 `save_research_note`，
          并调用 `self.memory_store.save_fact(...)` 沉淀本次研究记录，同时追加一条 assistant 消息到 `messages`。
        """
        # TODO: 实现 6 个节点、条件路由函数，并用 SqliteSaver(self._conn) 编译返回
        raise NotImplementedError("TODO: 实现 ResearchAgentV2App._build_graph")

    def start_research(self, thread_id: str, user_id: str, topic: str) -> dict[str, Any]:
        """发起一次研究任务（预期在 human_approval 节点处中断等待人工确认）。"""
        # TODO: 构造 config={"configurable": {"thread_id": thread_id}}，
        #       调用 self.graph.invoke(...) 并重置本轮临时字段（approval_status="pending", errors=[] 等）
        raise NotImplementedError("TODO: 实现 ResearchAgentV2App.start_research")

    def resume_research(self, thread_id: str, decision: dict[str, Any]) -> dict[str, Any]:
        """根据人工审核决定（approve / edit / reject）恢复中断的研究任务。"""
        # TODO: 使用 Command(resume=decision) 恢复图执行并返回最终状态
        raise NotImplementedError("TODO: 实现 ResearchAgentV2App.resume_research")

    def get_status(self, thread_id: str) -> dict[str, Any]:
        """查询当前 thread_id 的持久化快照摘要（next 节点、计划、报告与消息轮数）。"""
        # TODO: 调用 self.graph.get_state(config)，整理返回易读的状态摘要字典
        raise NotImplementedError("TODO: 实现 ResearchAgentV2App.get_status")


def _run_integration_demo(use_mcp: bool = False) -> None:
    db_path = Path(__file__).resolve().parent / ".tmp_v2_demo.db"
    mem_path = Path(__file__).resolve().parent / ".tmp_v2_memory.json"
    if db_path.exists():
        db_path.unlink()
    if mem_path.exists():
        mem_path.unlink()

    memory_store = SimpleUserMemoryStore(mem_path)
    memory_store.save_fact("alice", "偏好输出中文 Markdown 对比表格，并附带论文年份引用。")

    executor: ToolExecutorProtocol = (
        MCPToolExecutorAdapter(DAY66_SERVER_PATH)
        if use_mcp
        else LocalMockToolExecutor(fail_first_search=True)
    )

    app = ResearchAgentV2App(tool_executor=executor, memory_store=memory_store, db_path=db_path)
    try:
        thread_id = "v2-demo-thread-01"
        # 第 1 阶段：启动任务并在人工确认点暂停
        app.start_research(thread_id=thread_id, user_id="alice", topic="EEG Semantic Decoding with LLMs")
        mid_status = app.get_status(thread_id)
        print("⏸️ 人工审核中断状态：", json.dumps(mid_status, ensure_ascii=False, indent=2))
        assert mid_status["next"], "任务应在审核节点暂停，next 不应为空"

        # 模拟进程重启：关闭当前 app，重新打开同一数据库文件
        app.close()
        app = ResearchAgentV2App(tool_executor=executor, memory_store=memory_store, db_path=db_path)

        # 第 2 阶段：人工修改并放行计划
        final_state = app.resume_research(
            thread_id=thread_id,
            decision={
                "action": "edit",
                "plan": [
                    "检索 EEG Semantic Decoding 与 LLM 相关论文",
                    "抽取核心方法并输出带引用的中文调研报告",
                ],
            },
        )
        assert final_state.get("final_report"), "恢复执行后应生成最终研究报告"
        assert len(final_state.get("citations", [])) >= 1, "研究报告必须包含来源引用"
        print("🎉 Day 69 Research Agent V2 端到端集成测试通过！")
        print("\n--- 最终研究报告预览 ---\n")
        print(final_state["final_report"])
    finally:
        app.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Day 69: Research Agent V2 集成运行")
    parser.add_argument("--use-mcp", action="store_true", help="使用 Day 66 真实 MCP Server")
    cli_args = parser.parse_args()
    try:
        _run_integration_demo(use_mcp=cli_args.use_mcp)
    except NotImplementedError as exc:
        print(f"尚未完成全部练习：{exc}")
        print("请打开 research_agent_v2.py，完成所有 `# TODO:` 后再次运行。")
