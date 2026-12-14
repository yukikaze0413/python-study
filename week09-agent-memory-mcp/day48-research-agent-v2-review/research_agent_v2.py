r"""Day 48（第 9 周）动手练习：Research Agent V2（Memory + Checkpoint + MCP + HITL 完整集成）。

================================================================================
一、学习目标与业务背景
================================================================================
作为第 9 周（Agent 记忆与 MCP）的收官里程碑项目，本练习将过去五天的核心工程组件完整融合，
把第 8 周的 Research Agent V1 升级为具备生产级韧性的 **Research Agent V2**：
  1. 跨会话用户长期记忆（`SimpleUserMemoryStore`）：在规划前召回用户偏好，在报告完成后自动沉淀研究事实；
  2. 磁盘级 Checkpoint（`SqliteSaver`）：支撑真实跨进程重启后无损恢复任务；
  3. Human-in-the-loop 人工审批（`interrupt()` + `Command(resume=...)`）：支持 `approve` / `edit` / `reject`；
  4. 工具抽象协议（`ToolExecutorProtocol`）+ 瞬时退避重试（`call_tool_with_retry`）：
     既可离线注入 `LocalMockToolExecutor` 快速跑单测，又能通过 `--use-mcp` 一键对接 Day 45 真实 MCP Server！

建议节点拓扑：
    START -> load_memory -> planner -> human_approval --(approved/edited)--> execute_tools -> synthesize -> END
                                                \--(rejected)-------------> handle_rejection -> END

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph langgraph-checkpoint-sqlite mcp

2. 终端运行（Windows PowerShell）：
   cd "d:\python study\week09-agent-memory-mcp\day48-research-agent-v2-review"

   # 模式 1：离线快速集成验证（使用本地模拟工具执行器，重点验证图流转、Memory、Checkpoint、重试与 HITL）
   python research_agent_v2.py

   # 模式 2：真实 MCP 端到端集成验证（连接 Day 45 的 ../day45-mcp-server-basics/mcp_server.py）
   python research_agent_v2.py --use-mcp

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `SimpleUserMemoryStore.recall_for_user` 与 `save_fact`（UTF-8 JSON 持久化与去重）。
- [ ] 任务 2：实现 `call_tool_with_retry` —— 仅对 `(TimeoutError, ConnectionError)` 有限次指数退避重试。
- [ ] 任务 3：实现 `ResearchAgentV2App._build_graph` —— 闭包装配 6 个节点、条件路由与 `SqliteSaver`。
- [ ] 任务 4：实现 `ResearchAgentV2App.start_research`、`resume_research`、`get_status`。
- [ ] 任务 5（进阶联调）：实现 `MCPToolExecutorAdapter.list_tool_names` 与 `call_tool` 对接 Day 45/46 MCP。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. typing.Protocol（依赖倒置抽象接口）
   - 定义：`class ToolExecutorProtocol(Protocol): ...`
   - 作用：只要类实现了相同的 `list_tool_names()` 与 `call_tool()` 方法签名（结构化子类型 / Duck Typing），
     无需显式继承即可无缝注入 `ResearchAgentV2App`，便于在离线 Mock 与真实 MCP 适配器之间自由切换。

2. langgraph.checkpoint.sqlite.SqliteSaver & sqlite3.connect
   - `conn = sqlite3.connect(str(db_path), check_same_thread=False)`（已在 `__init__` 建立，`close()` 负责释放）。
   - `checkpointer = SqliteSaver(self._conn)`，建议先调用 `checkpointer.setup()` 确保表结构已初始化，
     再传给 `builder.compile(checkpointer=checkpointer)`。
   - **设计铁律**：`self.tool_executor` 与 `self.memory_store` 不可序列化，**绝不能放进 `ResearchAgentV2State`**！
     应通过 `_build_graph()` 中的嵌套闭包函数或私有方法直接引用 `self`。

3. langgraph.types.interrupt & Command
   - `decision = interrupt({"topic": ..., "plan": ..., "available_tools": ...})`：
     * 首次运行至此节点时暂停落盘；恢复后从该节点头部重放，并直接返回 `Command(resume=decision)` 传入的字典。
     * 严禁包裹在 `try...except Exception` 内。
   - `self.graph.invoke(Command(resume=decision), config={"configurable": {"thread_id": thread_id}})`。

4. CompiledStateGraph.get_state
   - `snapshot = self.graph.get_state({"configurable": {"thread_id": thread_id}})`
   - 常用属性：`snapshot.next`（元组，可转为 `list(snapshot.next)` 便于 JSON 打印）、`snapshot.values`（状态字典）。

5. importlib.util.spec_from_file_location & asyncio.run（`MCPToolExecutorAdapter` 进阶桥接）
   - 因为同级目录名含连字符（`day46-mcp-client-integration`），无法用常规 `import` 语法导入，
     可用 `importlib.util.spec_from_file_location` 动态加载 `../day46-mcp-client-integration/mcp_client.py`
     中的 `ResearchMCPClient`；
   - 在同步适配器方法中可用 `asyncio.run(...)` 运行一次性 `async with ResearchMCPClient(self.server_script)` 会话。
   - 注意事项：若未来迁移至 FastAPI 异步路由，应改用全异步节点 + `await graph.ainvoke(...)`，避免嵌套事件循环报错。

6. 瞬时异常白名单重试模式
   - 仅捕获 `(TimeoutError, ConnectionError)` 进行指数退避重试（`time.sleep(base_delay * (2 ** attempt))`）；
   - 其他异常（如 `ValueError`、`KeyError`）应直接 Fail Fast 并返回 `{"ok": False, "tool_name": tool_name, "output": ...}`。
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
# 指向 Day 45 的 MCP Server 脚本（保留常量名 DAY66_SERVER_PATH 以兼容既有引用）
DAY66_SERVER_PATH = (
    Path(__file__).resolve().parent.parent
    / "day45-mcp-server-basics"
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
    """轻量跨会话用户长期记忆（按 user_id 隔离，也可替换为 Day 44 的 LongTermMemory）。"""

    def __init__(self, file_path: Path = DEFAULT_MEMORY_PATH) -> None:
        self.file_path = Path(file_path)

    def recall_for_user(self, user_id: str, topic: str) -> list[str]:
        """读取指定用户的跨会话长期记忆列表（文件不存在或用户无记录时返回空列表）。

        Args:
            user_id (str): 用户唯一标识，例如 ``"alice"``。
            topic (str): 当前研究主题（可用于后续相关性过滤或排序；基础版可直接返回该用户全部记忆，或优先返回与 topic 相关的条目）。

        Returns:
            list[str]: 该用户的记忆事实字符串列表；文件不存在时返回 ``[]``。

        Raises:
            json.JSONDecodeError: 若持久化 JSON 文件损坏时抛出。

        实现步骤与边界条件:
            1. 若 ``not self.file_path.exists()``，返回 ``[]``。
            2. 以 UTF-8 读取 JSON 字典 ``data = json.loads(self.file_path.read_text(encoding="utf-8"))``
               （预期结构为 ``{user_id: [fact1, fact2, ...]}``）。
            3. 返回 ``list(data.get(user_id, []))`` 的副本，避免调用方原地修改内部列表。
        """
        # TODO: 从 self.file_path 加载 JSON，返回该 user_id 下的相关记忆字符串列表
        raise NotImplementedError("TODO: 实现 SimpleUserMemoryStore.recall_for_user")

    def save_fact(self, user_id: str, fact: str) -> None:
        """为指定用户追加一条去重后的长期记忆并持久化到磁盘。

        Args:
            user_id (str): 用户唯一标识。
            fact (str): 要沉淀的偏好或研究事实文本（空白字符串应忽略不写）。

        Returns:
            None

        Raises:
            OSError: 目标路径不可写时可能抛出 I/O 异常。

        实现步骤与边界条件:
            1. 对 ``fact = fact.strip()`` 做空串保护；若为空直接返回。
            2. 若 ``self.file_path.exists()``，先以 UTF-8 加载已有字典 ``data``；否则初始化 ``data = {}``。
            3. 读取 ``facts = data.setdefault(user_id, [])``，仅当 ``fact not in facts`` 时追加，实现去重。
            4. 确保父目录存在（``self.file_path.parent.mkdir(parents=True, exist_ok=True)``），
               使用 ``json.dumps(data, ensure_ascii=False, indent=2)`` 以 ``encoding="utf-8"`` 写回磁盘。
        """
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
    """将 Day 46 的异步 ``ResearchMCPClient`` 适配为同步 ``ToolExecutorProtocol``（进阶联调）。"""

    def __init__(self, server_script: Path = DAY66_SERVER_PATH) -> None:
        self.server_script = Path(server_script).resolve()

    def list_tool_names(self) -> list[str]:
        """连接 Day 45 MCP Server 并返回动态发现的工具名称列表。

        Args:
            无参数（使用 ``self.server_script`` 指向 ``../day45-mcp-server-basics/mcp_server.py``）。

        Returns:
            list[str]: MCP Server 暴露的工具名称列表（如 ``["search_local_papers", "get_paper_detail", "save_research_note"]``）。

        Raises:
            FileNotFoundError: 当 MCP Server 或 Day 46 Client 脚本不存在时抛出。
            RuntimeError: 当未安装 ``mcp`` 依赖包时抛出。

        实现步骤与边界条件:
            1. 可通过 ``importlib.util.spec_from_file_location`` 加载同级目录
               ``../day46-mcp-client-integration/mcp_client.py`` 中的 ``ResearchMCPClient``
               （或直接使用 ``mcp.ClientSession`` + ``stdio_client``）。
            2. 定义异步协程 ``async with ResearchMCPClient(self.server_script) as client: tools = await client.discover_tools()``，
               返回 ``[t.name for t in tools]``，并用 ``asyncio.run(...)`` 驱动执行。
            3. 注意：若未来集成到 FastAPI 等已有事件循环的环境，应改用全异步节点 + ``ainvoke``。
        """
        # TODO: 连接 MCP Server 动态发现工具名称列表
        raise NotImplementedError("TODO: 实现 MCPToolExecutorAdapter.list_tool_names")

    def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """通过 MCP Client 调用指定工具并返回标准化结果字典。

        Args:
            tool_name (str): MCP 工具名称。
            arguments (dict[str, Any]): 传递给工具的参数字典。

        Returns:
            dict[str, Any]: 约定格式 ``{"ok": bool, "tool_name": str, "output": str}``。

        Raises:
            TimeoutError / ConnectionError: 若底层通信瞬时异常可向外抛出交由 ``call_tool_with_retry`` 重试。

        实现步骤与边界条件:
            1. 复用 ``ResearchMCPClient(self.server_script)`` 建立异步上下文，先 ``discover_tools()``（可选）再
               ``return await client.call_tool(tool_name, arguments)``。
            2. 用 ``asyncio.run(...)`` 同步执行并返回结果字典。
        """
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
    """带有限次指数退避重试的工具调用包装器（仅对 ``TimeoutError`` / ``ConnectionError`` 重试）。

    Args:
        executor (ToolExecutorProtocol): 工具执行器实例（本地 Mock 或 MCP 适配器）。
        tool_name (str): 待调用的工具名称。
        arguments (dict[str, Any]): 工具调用参数字典。
        max_retries (int, optional): 遇到瞬时异常时允许的最大重试次数（不含首次尝试），默认 ``2``。
        base_delay (float, optional): 首次退避基础延迟（秒），默认 ``0.05``；后续按 ``base_delay * (2 ** attempt)`` 递增。

    Returns:
        dict[str, Any]: 成功时返回 ``executor.call_tool(...)`` 的原样结果字典；
        若遇到非瞬时异常或重试次数耗尽，返回降级错误字典::

            {
                "ok": False,
                "tool_name": tool_name,
                "output": "工具调用失败 (TimeoutError): ...",
            }

    Raises:
        本函数**不向外抛出**工具调用异常，所有失败均归一化为 ``ok=False`` 的字典，保证 Agent 工作流可优雅记录错误继续流转。

    实现步骤与边界条件:
        1. 循环 ``attempt in range(max_retries + 1)``（总共最多执行 ``1 + max_retries`` 次）：
           - 在 ``try`` 中调用 ``return executor.call_tool(tool_name, arguments)``；
           - 捕获 ``(TimeoutError, ConnectionError) as exc``：
             · 若 ``attempt < max_retries``：休眠 ``time.sleep(base_delay * (2 ** attempt))`` 后重试；
             · 若已用完重试次数：返回 ``{"ok": False, "tool_name": tool_name, "output": f"重试 {max_retries} 次后仍失败: {exc}"}``；
           - 捕获其他 ``Exception as exc``（非瞬时错误）：**立即 Fail Fast 不重试**，
             返回 ``{"ok": False, "tool_name": tool_name, "output": f"{type(exc).__name__}: {exc}"}``。
    """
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
        """构建并编译挂载 ``SqliteSaver`` 的 Research Agent V2 ``StateGraph``。

        目标拓扑::

            START
              -> load_memory
              -> planner
              -> human_approval
              --(条件边 route_after_approval)-->
                  * "execute_tools" -> synthesize -> END
                  * "handle_rejection" -> END

        Args:
            无参数（通过闭包直接访问 ``self.tool_executor``、``self.memory_store`` 与 ``self._conn``）。

        Returns:
            CompiledStateGraph: 已挂载 ``SqliteSaver(self._conn)`` 的可执行 LangGraph 图实例。

        Raises:
            ValueError: 节点名或边映射配置不一致时 ``compile()`` 会抛出异常。

        实现步骤与边界条件:
            1. 在本方法内部定义 6 个闭包节点函数（切勿把 ``self.tool_executor`` 或 ``self.memory_store`` 写入 State）：
               - ``load_memory``：调用 ``self.memory_store.recall_for_user(user_id, topic)`` 与
                 ``self.tool_executor.list_tool_names()``，写入 ``recalled_memories``、``available_tools``，
                 并追加一条 user 消息到 ``messages``；
               - ``planner``：结合 ``topic``、``recalled_memories``、``available_tools`` 生成 2~3 条可执行计划写入 ``plan``；
               - ``human_approval``：调用 ``decision = interrupt({"topic": ..., "plan": ..., "available_tools": ...})``，
                 解析 ``approve`` / ``edit``（支持 ``decision.get("plan")`` 覆盖原计划）/ ``reject``，更新
                 ``approval_status``、``human_feedback``（及修改时的 ``plan``）；
               - ``execute_tools``：通过 ``call_tool_with_retry`` 依次调用 ``search_local_papers``，解析命中论文列表
                 （注意兼容单个 JSON 数组或按行多个 JSON 对象），取首篇论文调用 ``get_paper_detail``，
                 组装 ``tool_outputs``、结构化 ``citations``（至少含 ``paper_id``、``title``、``year``）与 ``errors``；
               - ``synthesize``：融合 ``recalled_memories`` 与 ``citations`` 生成带行内 ``[paper_id]`` 引用的
                 Markdown 报告写入 ``final_report``，调用 ``save_research_note`` 保存笔记，调用
                 ``self.memory_store.save_fact(user_id, ...)`` 沉淀研究记录，并追加 assistant 消息到 ``messages``；
               - ``handle_rejection``：记录拒绝原因写入 ``final_report`` 并追加 assistant 取消说明消息。
            2. 定义条件路由 ``route_after_approval``：``approval_status in ("approved", "edited")`` 返回
               ``"execute_tools"``，否则返回 ``"handle_rejection"``。
            3. 初始化 ``checkpointer = SqliteSaver(self._conn)``，调用 ``checkpointer.setup()``，
               返回 ``builder.compile(checkpointer=checkpointer)``。
        """
        # TODO: 实现 6 个节点、条件路由函数，并用 SqliteSaver(self._conn) 编译返回
        raise NotImplementedError("TODO: 实现 ResearchAgentV2App._build_graph")

    def start_research(self, thread_id: str, user_id: str, topic: str) -> dict[str, Any]:
        """发起一次研究任务（预期运行至 ``human_approval`` 节点处触发中断等待人工确认）。

        Args:
            thread_id (str): 会话/任务线程 ID，用于跨进程恢复检查点。
            user_id (str): 用户标识，用于读取与沉淀跨会话长期记忆。
            topic (str): 研究主题。

        Returns:
            dict[str, Any]: ``self.graph.invoke(...)`` 返回的暂停态状态字典（含 ``"__interrupt__"``）。

        Raises:
            无主动业务异常。

        实现步骤与边界条件:
            1. 构造 ``config = {"configurable": {"thread_id": thread_id}}``。
            2. 构造初始输入字典，显式初始化本轮状态字段（如 ``user_id``、``topic``、``approval_status="pending"``、
               ``human_feedback=""``、``tool_outputs=[]``、``citations=[]``、``final_report=""``、``errors=[]``、
               ``messages=[]``），防止同线程二次启动残留旧轮次字段。
            3. 调用并返回 ``self.graph.invoke(initial_state, config=config)``。
        """
        # TODO: 构造 config={"configurable": {"thread_id": thread_id}}，
        #       调用 self.graph.invoke(...) 并重置本轮临时字段（approval_status="pending", errors=[] 等）
        raise NotImplementedError("TODO: 实现 ResearchAgentV2App.start_research")

    def resume_research(self, thread_id: str, decision: dict[str, Any]) -> dict[str, Any]:
        """根据人工审核决定（``approve`` / ``edit`` / ``reject``）从中断点恢复研究任务。

        Args:
            thread_id (str): 之前暂停任务的线程 ID。
            decision (dict[str, Any]): 人工审批指令字典，例如：
                - ``{"action": "approve"}``
                - ``{"action": "edit", "plan": ["新步骤1", "新步骤2"]}``
                - ``{"action": "reject", "reason": "范围过大"}``

        Returns:
            dict[str, Any]: 图恢复并运行到 ``END`` 后的最终完整状态字典（含 ``final_report``、``citations`` 等）。

        Raises:
            无主动业务异常。

        实现步骤与边界条件:
            1. 构造 ``config = {"configurable": {"thread_id": thread_id}}``。
            2. 调用并返回 ``self.graph.invoke(Command(resume=decision), config=config)``。
        """
        # TODO: 使用 Command(resume=decision) 恢复图执行并返回最终状态
        raise NotImplementedError("TODO: 实现 ResearchAgentV2App.resume_research")

    def get_status(self, thread_id: str) -> dict[str, Any]:
        """查询当前 ``thread_id`` 的持久化快照摘要，供调用方/前端展示审核与执行进度。

        Args:
            thread_id (str): 要查询的任务线程 ID。

        Returns:
            dict[str, Any]: 易读且可直接 ``json.dumps`` 序列化的状态摘要字典，必须包含 ``"next"`` 字段，示例::

                {
                    "thread_id": "v2-demo-thread-01",
                    "next": ["human_approval"],
                    "topic": "EEG Semantic Decoding with LLMs",
                    "approval_status": "pending",
                    "plan": [...],
                    "message_count": 1,
                    "has_final_report": False,
                }

        Raises:
            无；当 ``thread_id`` 尚无记录时返回空列表 ``next: []`` 的安全摘要。

        实现步骤与边界条件:
            1. 调用 ``snapshot = self.graph.get_state({"configurable": {"thread_id": thread_id}})``。
            2. 读取 ``values = snapshot.values or {}``，将 ``snapshot.next`` 转为 ``list(snapshot.next)``
               （确保可直接被 ``json.dumps`` 序列化且满足断言 ``assert mid_status["next"]``）。
            3. 组装并返回包含上述核心字段的摘要字典。
        """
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
        print("🎉 Day 48 Research Agent V2 端到端集成测试通过！")
        print("\n--- 最终研究报告预览 ---\n")
        print(final_state["final_report"])
    finally:
        app.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Day 48: Research Agent V2 集成运行")
    parser.add_argument("--use-mcp", action="store_true", help="使用 Day 45 真实 MCP Server")
    cli_args = parser.parse_args()
    try:
        _run_integration_demo(use_mcp=cli_args.use_mcp)
    except NotImplementedError as exc:
        print(f"尚未完成全部练习：{exc}")
        print("请打开 research_agent_v2.py，完成所有 `# TODO:` 后再次运行。")
