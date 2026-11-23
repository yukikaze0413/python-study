"""Day 67 练习脚手架：MCP Client 连接、工具发现与 Agent 集成

前置条件：
    1. pip install mcp
    2. 已完成 Day 66 的 `../day66-mcp-server-basics/mcp_server.py` 并通过 `--self-test`

运行方式：
    python mcp_client.py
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
    / "day66-mcp-server-basics"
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

    目标格式（每项）：
    {
        "type": "function",
        "function": {
            "name": tool.name,
            "description": tool.description,
            "parameters": tool.input_schema,
        },
    }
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
        """通过 stdio 启动并连接目标 MCP Server，完成 initialize 握手。

        提示：
        1. 检查 `_MCP_IMPORT_ERROR` 以及 `self.server_script.exists()`。
        2. 使用 `StdioServerParameters(command=sys.executable, args=[str(self.server_script)])`。
        3. 创建 `self._exit_stack = AsyncExitStack()`，依次进入：
           - `read_stream, write_stream = await self._exit_stack.enter_async_context(stdio_client(params))`
           - `self._session = await self._exit_stack.enter_async_context(ClientSession(read_stream, write_stream))`
        4. 调用 `await self._session.initialize()` 完成协议握手。
        """
        if _MCP_IMPORT_ERROR is not None:
            raise RuntimeError("缺少 mcp 依赖，请先运行: pip install mcp") from _MCP_IMPORT_ERROR
        if not self.server_script.exists():
            raise FileNotFoundError(f"未找到 MCP Server 脚本：{self.server_script}")

        # TODO: 实现 stdio 连接与 ClientSession 初始化握手
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.connect")

    async def close(self) -> None:
        """优雅关闭 MCP 会话与子进程，释放资源。"""
        # TODO: 若 self._exit_stack 不为 None，调用 await self._exit_stack.aclose() 并重置内部字段
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.close")

    async def discover_tools(self) -> list[DiscoveredTool]:
        """从已连接的 MCP Server 动态拉取所有工具并缓存。

        提示：
        - 调用 `resp = await self._session.list_tools()`。
        - 遍历 `resp.tools`，将每个工具构造成 `DiscoveredTool(name=..., description=..., input_schema=...)`。
        - 更新 `self._cached_tools`，并返回工具列表。
        """
        # TODO: 实现动态工具发现与缓存
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.discover_tools")

    async def call_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """调用指定 MCP 工具并提取标准化文本输出。

        返回值约定：
            {"ok": bool, "tool_name": str, "output": str}

        提示：
        - 如果 `self._cached_tools` 非空且 `tool_name` 不在其中，可以直接返回
          `{"ok": False, "tool_name": tool_name, "output": f"未知工具: {tool_name}"}`。
        - 调用 `result = await self._session.call_tool(tool_name, arguments=arguments)`。
        - 遍历 `result.content`，提取每个内容块的文本（如 `getattr(block, "text", str(block))`）并用换行拼接。
        - 判断 `is_error = bool(getattr(result, "isError", False))`，返回 `ok = not is_error`。
        """
        # TODO: 实现 MCP 工具调用与结果提取
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.call_tool")

    async def read_resource(self, uri: str) -> str:
        """读取 MCP Server 暴露的只读 Resource（如 `papers://catalog`）。

        提示：
        - 调用 `resp = await self._session.read_resource(uri)`。
        - 从 `resp.contents` 中提取 `text` 字段拼接返回。
        """
        # TODO: 实现只读资源读取
        raise NotImplementedError("TODO: 实现 ResearchMCPClient.read_resource")


class SimpleMCPResearchAgent:
    """演示 Agent 如何通过 MCP Client 动态发现并组合调用外部工具。"""

    def __init__(self, mcp_client: ResearchMCPClient) -> None:
        self.mcp_client = mcp_client

    async def run(self, user_query: str) -> dict[str, Any]:
        """执行一次完整的 MCP 驱动调研任务。

        要求步骤：
        1. 调用 `tools = await self.mcp_client.discover_tools()` 动态发现工具，
           并调用 `convert_mcp_tools_to_openai_schema(tools)` 生成 LLM 可识别的工具 Schema。
        2. 读取资源 `papers://catalog`，了解当前论文库全貌。
        3. 调用工具 `search_local_papers`，参数 `{"query": user_query, "max_results": 2}`。
        4. 解析检索结果（提示：MCP 文本内容可能是 JSON 字符串），
           若有命中论文，取第一篇的 `paper_id` 调用 `get_paper_detail` 获取详情。
        5. 调用 `save_research_note` 将整理好的简要调研结果保存下来。
        6. 返回包含 `discovered_tools`、`openai_schemas`、`search_result`、`detail_result`、`note_result` 的汇总字典。

        可选进阶：
        - 如果你已配置 LLM API Key，可以把步骤 3~5 改为由真实 LLM Function Calling 循环决策！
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

        print("🎉 Day 67 MCP Client & Agent 集成验证全部通过！")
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
        print("排查建议：先确认 Day 66 的 `python mcp_server.py --self-test` 能通过，且 server 中没有 print() 污染 stdout。")
