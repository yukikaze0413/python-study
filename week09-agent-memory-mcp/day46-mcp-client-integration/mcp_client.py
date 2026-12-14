r"""Day 46（第 9 周）动手练习：MCP Client 连接、动态工具发现与 Agent 集成。

================================================================================
一、学习目标与业务背景
================================================================================
在 Day 45 我们实现了对外提供论文检索、详情查询与笔记保存能力的 MCP Server。
今天站在 **Agent 运行时（Host / Client）** 视角，打通跨进程工具集成闭环：
  1. 通过 stdio 子进程启动并连接 Day 45 的 `mcp_server.py`，完成 MCP `initialize` 协议握手；
  2. 运行时动态调用 `list_tools()` 发现外部工具，并将其转换为 OpenAI 兼容的 Function Calling Schema；
  3. 统一封装 `call_tool()`（含未知工具保护与错误归一化）与 `read_resource()`；
  4. 在 `SimpleMCPResearchAgent` 中组合“发现工具 -> 读取目录资源 -> 检索论文 -> 查详情 -> 存笔记”的端到端流程。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install mcp

2. 前置条件：
   确保已完成 Day 45 的 `../day45-mcp-server-basics/mcp_server.py` 并通过：
   python ../day45-mcp-server-basics/mcp_server.py --self-test

3. 终端运行（Windows PowerShell）：
   cd "d:\python study\week09-agent-memory-mcp\day46-mcp-client-integration"
   python mcp_client.py

4. 预期现象：
   自动拉起 Day 45 MCP Server 子进程，发现 >= 3 个工具并转为 OpenAI Schema，跑完调研流程、
   校验调用不存在工具时不崩溃，最后打印“Day 46 MCP Client & Agent 集成验证全部通过！”。

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `convert_mcp_tools_to_openai_schema(tools)` —— 转换为 OpenAI `tools` JSON Schema。
- [ ] 任务 2：实现 `ResearchMCPClient.connect()` 与 `close()` —— 用 `AsyncExitStack` 管理 `stdio_client` 与 `ClientSession`。
- [ ] 任务 3：实现 `ResearchMCPClient.discover_tools()` —— 调用 `list_tools()` 并缓存 `DiscoveredTool`。
- [ ] 任务 4：实现 `ResearchMCPClient.call_tool()` 与 `read_resource()` —— 标准化提取内容块与错误状态。
- [ ] 任务 5：实现 `SimpleMCPResearchAgent.run(user_query)` —— 端到端串联动态发现、资源读取与工具链调用。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. mcp.StdioServerParameters
   - 构造签名：`StdioServerParameters(command: str, args: list[str] = [], env: dict[str, str] | None = None)`
   - 参数说明：
     * `command`：可执行文件路径，**强烈推荐使用 `sys.executable`**，确保子进程与当前脚本处于同一虚拟环境；
     * `args`：传给解释器的参数列表（如 `[str(self.server_script)]`）；
     * `env`：可选环境变量覆盖字典，`None` 表示继承默认安全环境。

2. mcp.client.stdio.stdio_client
   - 签名：`stdio_client(server: StdioServerParameters)`（异步上下文管理器）
   - 进入结果：`read_stream, write_stream = await stack.enter_async_context(stdio_client(params))`
   - 作用：启动子进程并通过管道建立 JSON-RPC 读写流；退出上下文时自动终止/清理子进程管道。

3. mcp.ClientSession
   - 构造签名：`ClientSession(read_stream, write_stream)`（异步上下文管理器）
   - 核心异步方法：
     * `await session.initialize() -> InitializeResult`：执行协议版本与能力握手（**必须先调用，否则后续请求失败**）。
     * `await session.list_tools() -> ListToolsResult`：返回对象含 `.tools: list[Tool]`，
       每个工具对象常见属性为 `.name: str`、`.description: str | None`、`.inputSchema: dict[str, Any]`。
     * `await session.call_tool(name: str, arguments: dict[str, Any] | None = None) -> CallToolResult`：
       返回对象含 `.content: list[ContentBlock]`（常用 `getattr(block, "text", str(block))` 提取文本）
       与 `.isError: bool`（工具内部抛业务异常时为 `True`）。
     * `await session.read_resource(uri: str | AnyUrl) -> ReadResourceResult`：
       返回对象含 `.contents: list[TextResourceContents | BlobResourceContents]`，提取 `.text` 拼接。
   - 常见坑点：若 Server 脚本意外调用了 `print()` 向 `stdout` 输出非 JSON 文本，握手或调用会卡死或抛出 JSON 解析异常！

4. contextlib.AsyncExitStack
   - 作用：当我们需要把 `connect()` 和 `close()` 拆分成两个方法（而非写死在单个 `async with` 块中）时，
     用 `AsyncExitStack` 动态托管多个嵌套的异步上下文管理器。
   - 常用方法：
     * `await stack.enter_async_context(cm)`：进入异步上下文并登记清理回调；
     * `await stack.aclose()`：按后进先出（LIFO）顺序安全退出全部已进入的上下文，避免子进程句柄泄漏。

5. asyncio.run & 异步上下文协议（`__aenter__` / `__aexit__`）
   - `asyncio.run(coro)`：在同步入口创建事件循环并运行顶层协程直至结束。
   - `async with ResearchMCPClient(...) as client:`：进入时自动 `await self.connect()`，退出（哪怕异常）时自动 `await self.close()`。

6. json.loads & FastMCP 列表返回值解析注意事项
   - `json.loads(s: str) -> Any`：解析工具返回的 JSON 文本；解析失败时抛 `json.JSONDecodeError`。
   - **重要提示**：不同版本 FastMCP 对返回 `list[dict]` 的工具序列化略有差异：
     有时整个列表序列化为 1 个 JSON 数组字符串 `"[...]"`，有时拆成多个 `TextContent` 块（按行拼接后每行是一个 JSON 对象 `"{...}"`）。
     在 `SimpleMCPResearchAgent.run()` 解析检索结果时建议同时兼容这两种格式！
"""

from __future__ import annotations

import asyncio
import json
import sys
from contextlib import AsyncExitStack
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError as import_err:  # pragma: no cover
    ClientSession = None  # type: ignore[assignment]
    StdioServerParameters = None  # type: ignore[assignment]
    stdio_client = None  # type: ignore[assignment]
    _MCP_IMPORT_ERROR: Exception | None = import_err
else:
    _MCP_IMPORT_ERROR = None


DEFAULT_SERVER_SCRIPT = (
    Path(__file__).resolve().parent.parent
    / "day45-mcp-server-basics"
    / "mcp_server.py"
)


@dataclass
class DiscoveredTool:
    """标准化的 MCP 工具元信息。"""

    name: str
    description: str
    input_schema: dict[str, Any]


def convert_mcp_tools_to_openai_schema(tools: list[DiscoveredTool]) -> list[dict[str, Any]]:
    """将 MCP 发现的工具列表转换为 OpenAI 兼容 Function Calling Schema 列表。

    Args:
        tools (list[DiscoveredTool]): 通过 ``discover_tools()`` 获取的标准化 MCP 工具元信息列表。

    Returns:
        list[dict[str, Any]]: OpenAI Chat Completions ``tools`` 参数兼容的字典列表，每项结构为::

            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema,
                },
            }

    Raises:
        无；输入空列表时返回 ``[]``。

    实现步骤与边界条件:
        1. 遍历 ``tools``，按上述固定结构映射每个 ``DiscoveredTool``。
        2. 边界保护：若某工具 ``tool.input_schema`` 为空字典/``None``，可兜底为
           ``{"type": "object", "properties": {}}``；``tool.description`` 为空时使用 ``""``。
    """
    # TODO: 实现 MCP Tool -> OpenAI Function Calling Schema 转换
    raise NotImplementedError("TODO: 实现 convert_mcp_tools_to_openai_schema")


class ResearchMCPClient:
    """异步 MCP Client 封装：负责连接管理、工具发现、工具调用与资源读取。"""

    def __init__(self, server_script: Path = DEFAULT_SERVER_SCRIPT) -> None:
        self.server_script = Path(server_script).resolve()
        self._exit_stack: AsyncExitStack | None = None
        self._session: Any = None
        self._cached_tools: dict[str, DiscoveredTool] = {}

    async def __aenter__(self) -> ResearchMCPClient:
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.close()

    async def connect(self) -> None:
        """通过 stdio 启动并连接目标 MCP Server，完成 ``initialize`` 协议握手。

        Args:
            无参数（读取 ``self.server_script``）。

        Returns:
            None（成功后 ``self._exit_stack`` 与 ``self._session`` 就绪）。

        Raises:
            RuntimeError: 当未安装 ``mcp`` 依赖包时抛出。
            FileNotFoundError: 当 ``self.server_script`` 文件不存在时抛出。

        实现步骤与边界条件:
            1. 依赖与脚本路径检查已在上方完成。
            2. 构造 ``params = StdioServerParameters(command=sys.executable, args=[str(self.server_script)])``。
            3. 创建 ``self._exit_stack = AsyncExitStack()``，依次通过 ``enter_async_context`` 进入：
               - ``read_stream, write_stream = await self._exit_stack.enter_async_context(stdio_client(params))``
               - ``self._session = await self._exit_stack.enter_async_context(ClientSession(read_stream, write_stream))``
            4. 调用 ``await self._session.initialize()`` 完成握手；若握手途中发生异常，建议在 ``except`` 中先
               ``await self.close()`` 释放半打开资源后再重新抛出异常。
        """
        if _MCP_IMPORT_ERROR is not None:
            raise RuntimeError("缺少 mcp 依赖，请先运行: pip install mcp") from _MCP_IMPORT_ERROR
        if not self.server_script.exists():
            raise FileNotFoundError(f"未找到 MCP Server 脚本：{self.server_script}")

        # TODO: 实现 stdio 连接与 ClientSession 初始化握手
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.connect")

    async def close(self) -> None:
        """优雅关闭 MCP 会话与子进程，释放所有异步上下文资源。

        Args:
            无参数。

        Returns:
            None

        Raises:
            无（应保证重复调用 ``close()`` 具备幂等性）。

        实现步骤与边界条件:
            1. 若 ``self._exit_stack is not None``，执行 ``await self._exit_stack.aclose()``。
            2. 在 ``finally`` 块中将 ``self._exit_stack = None``、``self._session = None``、
               ``self._cached_tools.clear()``，防止悬挂引用。
        """
        # TODO: 若 self._exit_stack 不为 None，调用 await self._exit_stack.aclose() 并重置内部字段
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.close")

    async def discover_tools(self) -> list[DiscoveredTool]:
        """从已连接的 MCP Server 动态拉取所有可用工具并写入本地缓存。

        Args:
            无参数。

        Returns:
            list[DiscoveredTool]: 从 Server 发现的工具元信息列表。

        Raises:
            RuntimeError: 当 ``self._session is None``（尚未调用 ``connect()``）时抛出提示异常。

        实现步骤与边界条件:
            1. 校验 ``self._session is not None``。
            2. 调用 ``resp = await self._session.list_tools()``。
            3. 遍历 ``resp.tools``，提取 ``tool.name``、``tool.description or ""`` 与
               ``getattr(tool, "inputSchema", None) or {"type": "object", "properties": {}}``
               构造 ``DiscoveredTool``。
            4. 重建并更新 ``self._cached_tools = {t.name: t for t in discovered}``，返回 ``discovered``。
        """
        # TODO: 实现动态工具发现与缓存
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.discover_tools")

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """调用指定 MCP 工具并提取标准化结果字典（不让非法工具名或工具业务错崩掉 Agent）。

        Args:
            tool_name (str): 待调用的 MCP 工具名称（如 ``"search_local_papers"``）。
            arguments (dict[str, Any]): 传递给工具的参数字典（如 ``{"query": "EEG", "max_results": 2}``）。

        Returns:
            dict[str, Any]: 统一结构的结果字典::

                {
                    "ok": True,                       # False 表示工具不存在或 Server 返回 isError=True
                    "tool_name": "search_local_papers",
                    "output": "...",                  # 合并后的文本内容或错误说明
                }

        Raises:
            RuntimeError: 当 ``self._session is None``（尚未连接）时抛出。

        实现步骤与边界条件:
            1. 校验 ``self._session is not None``。
            2. 本地白名单快速拦截：若 ``self._cached_tools`` 非空且 ``tool_name not in self._cached_tools``，
               直接返回 ``{"ok": False, "tool_name": tool_name, "output": f"未知工具: {tool_name}"}``。
            3. 在 ``try...except Exception as exc:`` 中调用
               ``result = await self._session.call_tool(tool_name, arguments=arguments)``（捕获协议级异常亦转为 ``ok=False``）。
            4. 遍历 ``result.content``，用 ``getattr(block, "text", str(block))`` 提取文本并以 ``"\\n"`` 拼接。
            5. 判断 ``is_error = bool(getattr(result, "isError", False))``，返回
               ``{"ok": not is_error, "tool_name": tool_name, "output": output_text}``。
        """
        # TODO: 实现 MCP 工具调用与结果提取
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.call_tool")

    async def read_resource(self, uri: str) -> str:
        """读取 MCP Server 暴露的只读 Resource（如 ``papers://catalog``）。

        Args:
            uri (str): 资源 URI 字符串，例如 ``"papers://catalog"``。

        Returns:
            str: 拼接后的资源纯文本内容。

        Raises:
            RuntimeError: 当 ``self._session is None``（尚未连接）时抛出。

        实现步骤与边界条件:
            1. 校验 ``self._session is not None``。
            2. 调用 ``resp = await self._session.read_resource(uri)``。
            3. 遍历 ``resp.contents``，提取每项的 ``getattr(item, "text", "")``（过滤空值），用 ``"\\n"`` 拼接返回。
        """
        # TODO: 实现只读资源读取
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.read_resource")


class SimpleMCPResearchAgent:
    """演示 Agent 如何通过 MCP Client 动态发现并组合调用外部工具。"""

    def __init__(self, mcp_client: ResearchMCPClient) -> None:
        self.mcp_client = mcp_client

    async def run(self, user_query: str) -> dict[str, Any]:
        """执行一次完整的 MCP 驱动调研任务。

        Args:
            user_query (str): 用户调研检索词，例如 ``"EEG LLM"``。

        Returns:
            dict[str, Any]: 完整调研汇总字典，必须包含以下键::

                {
                    "discovered_tools": list[DiscoveredTool],
                    "openai_schemas": list[dict[str, Any]],
                    "catalog": str,                   # 可选但推荐保留
                    "search_result": dict[str, Any],  # call_tool 返回值
                    "detail_result": dict[str, Any] | None,
                    "note_result": dict[str, Any],    # save_research_note 返回值
                }

        Raises:
            无（工具单步失败时仍应记录结果字典，便于上层断言和排查）。

        实现步骤与边界条件:
            1. 调用 ``tools = await self.mcp_client.discover_tools()`` 动态发现工具，
               并调用 ``schemas = convert_mcp_tools_to_openai_schema(tools)`` 生成 OpenAI Schema。
            2. 调用 ``catalog = await self.mcp_client.read_resource("papers://catalog")`` 了解论文库全貌。
            3. 调用 ``search_result = await self.mcp_client.call_tool("search_local_papers", {"query": user_query, "max_results": 2})``。
            4. 解析 ``search_result["output"]`` 提取第一篇命中论文的 ``paper_id``：
               - **兼容提示**：FastMCP 返回 ``list[dict]`` 时，``output`` 既可能是整个 JSON 数组 ``"[...]"``，
                 也可能是按换行拼接的多个 JSON 对象（每行一个 ``"{...}"``）。建议先 ``json.loads(output)``，
                 若失败则按行解析首个合法 JSON 对象；
               - 若提取到 ``paper_id``，继续调用 ``detail_result = await self.mcp_client.call_tool("get_paper_detail", {"paper_id": paper_id})``；否则 ``detail_result = None``。
            5. 整理简明 Markdown 调研笔记内容，调用
               ``note_result = await self.mcp_client.call_tool("save_research_note", {"topic": ..., "content": ...})``。
            6. 返回包含 ``discovered_tools``、``openai_schemas``、``search_result``、``detail_result``、``note_result`` 的字典。
        """
        # TODO: 实现 Agent 集成 MCP 工具的端到端执行流程
        raise NotImplementedError("TODO: 实现 SimpleMCPResearchAgent.run")


async def _run_demo() -> None:
    async with ResearchMCPClient(DEFAULT_SERVER_SCRIPT) as client:
        agent = SimpleMCPResearchAgent(client)
        report = await agent.run("EEG LLM")

        assert len(report["discovered_tools"]) >= 3, "应至少发现 3 个 MCP 工具"
        assert len(report["openai_schemas"]) == len(report["discovered_tools"])
        assert report["search_result"]["ok"] is True
        assert report["note_result"]["ok"] is True

        # 验证容错：调用不存在的工具不会让 Agent 崩溃
        bad_call = await client.call_tool("non_existent_tool", {})
        assert bad_call["ok"] is False

        print("🎉 Day 46 MCP Client & Agent 集成验证全部通过！")
        print("已发现工具：", [t.name for t in report["discovered_tools"]])
        print("调研结果摘要：", json.dumps(report["note_result"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        asyncio.run(_run_demo())
    except NotImplementedError as exc:
        print(f"尚未完成全部练习：{exc}")
        print("请打开 mcp_client.py，完成所有 `# TODO:` 后再次运行。")
    except Exception as exc:
        print(f"运行失败：{type(exc).__name__}: {exc}")
        print("排查建议：先确认 Day 45 的 `python mcp_server.py --self-test` 能通过，且 server 中没有 print() 污染 stdout。")
