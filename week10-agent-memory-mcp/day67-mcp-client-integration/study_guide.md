# Day 67｜1 月 28 日：MCP Client 与 Agent 集成

> **所属周次**：第 10 周 — Agent Memory 与 MCP  
> **学习日期**：2027.01.28（周四）  
> **当天应掌握**：
> - 理解 MCP Client 的连接握手、**动态工具发现（Tool Discovery）** 与 **工具调用（Tool Invocation）** 完整链路。
> - 能编写异步 MCP Client 连接 Day 66 的 MCP Server，获取工具列表并调用外部工具。
> - 能将 MCP 工具 Schema 适配转换为 Agent（LLM Function Calling / LangGraph）可用的工具定义。
> - **核心面试题**：能清晰解释 **MCP 与普通 Function Calling 的区别与协同关系**。

---

## 一、今日时间安排

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 MCP Client 生命周期、工具发现流程、Schema 适配，以及 MCP vs Function Calling 深度对比 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 独立完成 `mcp_client.py`：连接 Day 66 的 `mcp_server.py`，实现 `list_tools()`、`read_resource()` 与 `call_tool()` |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 完成 `mcp_tool_to_openai_schema()` 适配层和轻量 Agent 工具路由循环，让 Agent 真正调用外部 MCP 工具 |
| **14:45–15:15** | 30 分钟 | 端到端测试工具发现、正常调用与异常工具名/参数处理；填写 `notes.md` 并 Git Commit |

---

## 二、核心知识精讲

### 1. 面试必考：MCP 与普通 Function Calling 到底有什么区别？

这是 2025–2027 年 AI Agent 面试中最常被追问的问题之一。很多同学误以为“有了 MCP 就不需要 Function Calling 了”——**这是完全错误的！**

两者的关系不是替代，而是**分层协同**：
- **Function Calling（Tool Use）** 位于 **LLM ↔ Agent Host（应用层）** 之间：告诉大模型“你现在能调哪些函数、参数长什么样”，并让大模型输出结构化的“我决定调哪个函数、传什么参数”。
- **MCP（Model Context Protocol）** 位于 **Agent Host（Client） ↔ 外部工具服务（Server）** 之间：定义 Agent 如何跨进程/跨网络**动态发现、认证、执行**外部工具并拿回标准化结果。

| 对比维度 | 普通 Function Calling（本地硬编码工具） | MCP（Model Context Protocol） |
|---|---|---|
| **所处层级** | 模型交互层（LLM API 协议） | 工具集成与传输层（Client-Server 协议） |
| **耦合程度** | 工具代码直接写在 Agent 进程内，强耦合 | 工具作为独立 MCP Server 运行，跨语言、跨进程解耦 |
| **工具发现** | 静态硬编码：新增工具要改 Agent 代码并重启发版 | **动态发现**：Client 启动时调 `list_tools()` 自动拉取最新工具与 JSON Schema |
| **复用性** | 只能给当前这一个 Agent 用 | 写一次 MCP Server，Claude Desktop / Cursor / 自研 Agent 都能直接插拔使用 |
| **能力范围** | 仅限“函数调用” | 除了 Tools，还标准化了 **Resources（只读上下文）** 和 **Prompts（模板）** |
| **安全与隔离** | 工具与主进程共享环境变量和文件系统 | 每个 MCP Server 独立进程/容器，可按最小权限隔离密钥与目录 |

> 一句话答面试官：**Function Calling 决定“模型怎么选工具”，MCP 决定“Agent 怎么标准化地接工具和跑工具”。两者配合工作：MCP Client 先动态发现工具 Schema 交给 LLM 做 Function Calling，拿到模型的 tool call 决策后再通过 MCP Client 转发给 MCP Server 执行。**

---

### 2. MCP Client 的完整执行时序

```text
Agent Host (你的 Python 应用)        MCP Client              MCP Server (Day 66)
          |                              |                           |
          |--- 1. 启动/连接 Server ------>|==== stdio 子进程拉起 =====>|
          |                              |--- 2. initialize() ------>|
          |                              |<-- capabilities 握手 -----|
          |--- 3. 请求可用工具 ---------->|--- tools/list ----------->|
          |                              |<-- [Tool(name, schema)] --|
          |<-- 4. 转换为 LLM Tool Schema -|                           |
          |                              |                           |
   [调用 LLM Function Calling]           |                           |
   LLM 决定调用 search_local_papers       |                           |
          |                              |                           |
          |--- 5. 执行指定工具 ---------->|--- tools/call ----------->|
          |                              |<-- CallToolResult --------|
          |<-- 6. 解析文本结果喂回 LLM ---|                           |
```

---

### 3. 官方 Python SDK 客户端核心写法（异步 `async with`）

MCP Python SDK 的客户端基于 `asyncio` 和 `anyio` 构建，使用 `AsyncExitStack` 可以在封装类里优雅管理嵌套的 `stdio_client` 和 `ClientSession` 生命周期：

```python
# 概念示例：通过 stdio 连接本地 MCP Server 并拉取工具列表
import asyncio
import sys
from contextlib import AsyncExitStack
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def demo_connect(server_script: str) -> None:
    server_params = StdioServerParameters(
        command=sys.executable,  # 保证使用当前虚拟环境的 Python 解释器！
        args=[server_script],
    )
    async with AsyncExitStack() as stack:
        read_stream, write_stream = await stack.enter_async_context(
            stdio_client(server_params)
        )
        session = await stack.enter_async_context(
            ClientSession(read_stream, write_stream)
        )
        await session.initialize()

        tools_resp = await session.list_tools()
        for tool in tools_resp.tools:
            print(f"发现工具: {tool.name} | 描述: {tool.description}")
```

> 💡 **工程细节**：务必使用 `sys.executable` 而不是写死 `"python"`！在 Windows + Conda/venv 环境下，写死 `"python"` 很容易拉起系统全局 Python，导致子进程报 `ModuleNotFoundError: No module named 'mcp'`。

---

### 4. 将 MCP Tool 转换为 LLM Function Calling 格式

MCP 返回的每个 `tool` 对象通常包含：
- `tool.name`：工具名（如 `"search_local_papers"`）
- `tool.description`：工具描述（来自 Server 函数的 Docstring）
- `tool.inputSchema`：标准 JSON Schema 字典（含 `type`, `properties`, `required`）

将其转换成 OpenAI 兼容 Function Calling 格式非常直接：

```python
{
    "type": "function",
    "function": {
        "name": tool.name,
        "description": tool.description or "",
        "parameters": tool.inputSchema or {"type": "object", "properties": {}},
    },
}
```

而在调用 `result = await session.call_tool(name, arguments)` 后，返回值 `result` 包含：
- `result.content`：内容块列表（常见 `TextContent`，通过 `block.text` 提取文本）；
- `result.isError`：布尔值，表示工具执行是否发生业务/参数错误（注意：工具逻辑报错时 MCP 通常返回 `isError=True` 而不是直接断开连接，这样 Agent 可以把错误信息反馈给 LLM 自我修正！）。

---

## 三、动手练习说明

请打开本目录脚手架文件：[mcp_client.py](./mcp_client.py)，完成其中的所有 `# TODO:`。

### 前置条件
请确保你已完成 **Day 66** 的 [mcp_server.py](../day66-mcp-server-basics/mcp_server.py) 并通过 `python mcp_server.py --self-test`。

### 练习目标
实现一个可复用于 Day 69（Research Agent V2）的 `ResearchMCPClient` 封装类与简单 Agent 集成演示：
1. **连接与资源管理 (`connect` / `close` 或异步上下文管理器)**：
   - 使用 `AsyncExitStack` + `StdioServerParameters(command=sys.executable, args=[str(server_script)])` 启动并连接 Day 66 的 MCP Server；
   - 执行 `await session.initialize()` 完成握手。
2. **动态发现 (`discover_tools`)**：
   - 调用 `session.list_tools()`，返回标准化的工具元信息列表，同时缓存工具名集合以便快速校验。
3. **Schema 适配 (`to_openai_tools`)**：
   - 将发现的 MCP 工具列表转换为 OpenAI Function Calling 格式的 `list[dict]`。
4. **工具调用与资源读取 (`call_tool` / `read_resource`)**：
   - 封装 `call_tool(tool_name, arguments)`：处理 `result.content` 文本提取与 `result.isError` 检查，统一返回清晰的字典 `{"ok": bool, "output": str}`；
   - 封装 `read_resource(uri)`：读取 Day 66 注册的 `papers://catalog` 只读目录。
5. **Agent 集成 (`SimpleMCPResearchAgent.run`)**：
   - 展示完整闭环：发现 MCP 工具 → 根据用户问题决定调用 `search_local_papers`（支持离线规则路由或接入真实 LLM API）→ 调用 `get_paper_detail` → 调用 `save_research_note` → 返回最终研究摘要。

### 运行与验证
```bash
python mcp_client.py
```

---

## 四、常见坑与排错指南

1. **坑 1：子进程报 `ModuleNotFoundError: No module named 'mcp'`**
   - **原因**：`StdioServerParameters(command="python", ...)` 找到了系统全局 Python，而不是你安装了 `mcp` 的虚拟环境。
   - **解决**：始终使用 `command=sys.executable`。

2. **坑 2：连接卡死（一直挂在 `session.initialize()` 不返回）**
   - **原因**：90% 是因为 Server 端代码某处写了 `print(...)` 污染了 `stdout`，或者 Server 进程启动时抛了未捕获异常但日志没输出。
   - **解决**：先单独在终端执行 `python ../day66-mcp-server-basics/mcp_server.py --self-test` 确认 Server 能正常导入和初始化；确保 Server 中零 `print()`。

3. **坑 3：忘记正确关闭 `AsyncExitStack` 导致 Windows 下报 `Event loop is closed` 或僵尸子进程**
   - **原因**：只调用了 `enter_async_context` 却没在 `finally` / `__aexit__` 里调用 `await stack.aclose()`。
   - **解决**：让 `ResearchMCPClient` 实现 `__aenter__` / `__aexit__`，外层统一用 `async with ResearchMCPClient(...) as client:` 管理生命周期。

4. **坑 4：工具参数错误时整个 Agent 崩溃而不是反馈给模型**
   - **原因**：未处理 `result.isError == True` 或把底层异常直接抛出了 Agent 主循环。
   - **解决**：在 Client 封装层把工具错误包装成可读的错误文本（例如 `{"ok": False, "output": "Error: ..."}`），交给 LLM 观察并决定是否修正参数重试。

---

## 五、自测问答（不看资料能讲出来才算过）

1. **核心面试题**：MCP 和 OpenAI Function Calling 是什么关系？能互相替代吗？请描述一次“用户提问 → Agent 调用 MCP 工具 → 返回回答”的完整数据流。
2. 为什么 MCP Client 需要 `list_tools()` 这一步，而不是直接在代码里写死工具名和参数？这在工程上带来了什么好处？
3. 当 MCP Server 的工具执行返回 `isError=True` 时，Agent 应该直接崩溃退出还是把错误信息作为 Tool Result 返回给模型？为什么？
4. 在 LangGraph 节点中集成异步 MCP Client 时，应该每次调用工具都重启一个子进程连接，还是在应用/任务生命周期内复用长连接？各有什么利弊？

---

## 六、延伸阅读

- MCP Client 开发官方教程：https://modelcontextprotocol.io/quickstart/client
- MCP Python SDK Client 文档：https://github.com/modelcontextprotocol/python-sdk
- LangChain MCP Adapters（了解社区如何把 MCP 自动转成 LangGraph Tool）：https://github.com/langchain-ai/langchain-mcp-adapters
- Python `contextlib.AsyncExitStack` 官方文档：https://docs.python.org/3/library/contextlib.html#contextlib.AsyncExitStack
