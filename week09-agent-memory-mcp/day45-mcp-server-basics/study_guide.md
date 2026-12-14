# Day 45｜1 月 26 日：MCP 协议基础与 MCP Server 开发

> **所属周次**：第 10 周 — Agent Memory 与 MCP  
> **学习日期**：2027.01.27（周三）  
> **当天应掌握**：
> - 能清楚解释 **MCP（Model Context Protocol）** 的设计目的与基本架构（Host / Client / Server）。
> - 能区分 MCP 的三大核心原语：**Tools**、**Resources**、**Prompts**。
> - 能使用官方 Python SDK（`FastMCP`）独立编写一个可运行的 MCP Server 并完成工具调用测试。

---

## 一、今日时间安排

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 MCP 设计目的、Host/Client/Server 架构、JSON-RPC 2.0 通信与 Tools/Resources/Prompts 三大原语 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 学习 `FastMCP` Server 基础、工具注册、参数类型校验与请求/响应生命周期 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 独立完成 `mcp_server.py`：为 Research Agent 提供论文检索、笔记保存等 MCP Tools/Resources/Prompts |
| **14:45–15:15** | 30 分钟 | 测试工具调用（本地自测或 MCP Inspector）；填写 `notes.md` 并 Git Commit |

---

## 二、核心知识精讲

### 1. 为什么需要 MCP？解决“M × N”工具集成灾难

在没有 MCP 之前，如果有 $M$ 个 AI 应用（Claude Desktop、Cursor、你自研的 Research Agent、公司内部客服 Bot）想要接入 $N$ 个外部数据源或工具（GitHub、PostgreSQL、Notion、本地论文库、Slack），就需要维护 **$M \times N$** 套各不相同的胶水代码。

**MCP（Model Context Protocol）** 由 Anthropic 发起并开源，目标就是成为 **AI 应用连接外部工具与上下文的“USB-C 标准接口”**：
- 工具提供方只需按 MCP 协议写 **1 份 MCP Server**；
- AI 应用只需实现 **1 套 MCP Client**；
- 生态复杂度从 $M \times N$ 降为 **$M + N$**！

---

### 2. MCP 的三层核心架构：Host、Client、Server

```text
+--------------------------------------------------------+
|                     MCP Host                           |
|  （如：Research Agent / IDE / Claude Desktop）          |
|                                                        |
|   +------------------+       +------------------+      |
|   |   MCP Client A   |       |   MCP Client B   |      |
|   +--------+---------+       +--------+---------+      |
+------------|--------------------------|----------------+
             | JSON-RPC 2.0             | JSON-RPC 2.0
             | (stdio / Streamable HTTP)|
             v                          v
   +-------------------+      +-------------------+
   |  MCP Server A     |      |  MCP Server B     |
   | （论文检索服务）    |      | （数据库查询服务）  |
   +-------------------+      +-------------------+
```

- **Host（宿主应用）**：面向用户的主程序（例如你的 Research Agent 后端、Cursor、Claude Desktop），负责管理 LLM 对话、权限审批以及生命周期。
- **Client（客户端）**：运行在 Host 内部的协议连接器，与某个 MCP Server 保持 **1 对 1** 的有状态会话，负责发送初始化握手、发现工具、转发调用请求。
- **Server（服务端）**：轻量、独立的进程或远程服务，将本地文件、数据库、外部 API 包装为标准化的 Tools、Resources 和 Prompts 暴露出来。

---

### 3. 三大原语：Tools、Resources、Prompts

| 原语 | 谁主导触发 | 类比 Web/REST | 典型用途 |
|---|---|---|---|
| **Tools（工具）** | **模型控制**（Model-controlled） | `POST` 动作 / RPC 函数 | 执行有计算或副作用的操作：搜索论文、查数据库、写入研究笔记 |
| **Resources（资源）** | **应用控制**（Application-controlled） | `GET` 只读数据（URI 寻址） | 向模型提供只读上下文：`papers://catalog`、`file:///report.md` |
| **Prompts（提示词模板）** | **用户控制**（User-controlled） | 预定义工作流模板 | 标准化可复用指令，如 `literature_review_prompt(topic)` |

---

### 4. MCP 的通信协议与传输层（Transport）

- **消息格式**：基于 **JSON-RPC 2.0**（包含 `jsonrpc: "2.0"`, `id`, `method`, `params` / `result` / `error`）。
  - 典型交互顺序：`initialize` 握手 → `notifications/initialized` → `tools/list` 发现工具 → `tools/call` 执行工具。
- **两种主流传输方式**：
  1. **`stdio`（标准输入/输出）**：Host 直接把 Server 作为子进程拉起，通过 `stdin/stdout` 交换 JSON-RPC 行消息。**本地开发最简单、零端口冲突、权限边界清晰**。
  2. **`Streamable HTTP`（远程 HTTP/SSE）**：Server 作为独立 HTTP 服务部署在内网或云端，适合团队共享或多节点微服务架构。

> 🚨 **stdio 模式头号铁律**：在 `stdio` 传输下，`stdout` 被 JSON-RPC 协议帧独占！**绝对禁止在 Server 代码里使用 `print()` 输出调试日志**，否则会直接破坏 JSON 帧导致 Client 解析崩溃！调试日志一律输出到 `sys.stderr` 或 Python `logging`（配置指向 `stderr`）。

```python
# 概念示例：使用官方 FastMCP 快速定义一个 MCP Server
import logging
import sys
from mcp.server.fastmcp import FastMCP

# 必须把日志定向到 stderr，不能污染 stdout！
logging.basicConfig(stream=sys.stderr, level=logging.INFO)
logger = logging.getLogger("demo-mcp")

mcp = FastMCP("demo-research-tools")


@mcp.tool()
def word_count(text: str) -> dict[str, int]:
    """统计给定文本的字符数与词数。"""
    logger.info("word_count invoked, length=%d", len(text))
    return {"chars": len(text), "words": len(text.split())}


@mcp.resource("info://server-status")
def server_status() -> str:
    """返回服务只读状态说明。"""
    return "demo-research-tools MCP Server is running."


@mcp.prompt()
def summarize_paper(title: str) -> str:
    """生成论文精读提示词模板。"""
    return f"请从研究问题、核心方法、实验数据集和局限性四个维度总结论文《{title}》。"
```

---

## 三、动手练习说明

请打开本目录脚手架文件：[mcp_server.py](./mcp_server.py)，完成其中的所有 `# TODO:`。

### 依赖安装
```bash
pip install mcp
```

### 练习目标
为 Research Agent 打造一个独立的 **Research Tools MCP Server**（采用 `FastMCP`），注册以下能力：
1. **Tools（3 个核心工具）**：
   - `search_local_papers(query: str, max_results: int = 3) -> list[dict]`：在内置模拟论文库（可扩展为本地 JSON/RAG）中按关键词检索论文，返回标题、年份、作者、摘要与唯一 `paper_id`。
   - `get_paper_detail(paper_id: str) -> dict`：按 `paper_id` 返回论文完整信息；若 ID 不存在，返回清晰的错误结构或抛出明确异常。
   - `save_research_note(topic: str, content: str) -> dict`：将研究笔记持久化写入本地 `notes_store/` 目录（做好文件名清洗防止路径穿越），返回保存路径与字节数。
2. **Resource（1 个只读资源）**：
   - `@mcp.resource("papers://catalog")`：返回当前论文库中所有论文的目录清单（Markdown 或 JSON 文本）。
3. **Prompt（1 个提示词模板）**：
   - `@mcp.prompt()` `literature_comparison_prompt(topic: str, paper_ids: str)`：返回结构化的多论文横向对比提示词模板。

### 测试方式
1. **本地逻辑冒烟测试**（先测纯函数逻辑，不走 stdio 阻塞）：
   ```bash
   python mcp_server.py --self-test
   ```
2. **使用 MCP Inspector 交互调试**（如果你本地安装了 Node.js / `npx`）：
   ```bash
   mcp dev mcp_server.py
   ```
3. **作为 stdio MCP Server 启动**（供 Day 67 的 MCP Client 拉起连接）：
   ```bash
   python mcp_server.py
   ```

---

## 四、常见坑与排错指南

1. **坑 1：在 stdio MCP Server 中写了 `print("debug...")`**
   - **现象**：MCP Client 连接时立即报错 `Invalid JSON`、`EOF` 或 `parse error`。
   - **排查与修复**：全局搜索 `print(`，全部替换为 `logger.info(...)` 且确保 `logging` 的 `stream=sys.stderr`。

2. **坑 2：工具函数缺少类型注解或 Docstring**
   - **现象**：LLM 不知道什么时候该调这个工具，或者传参类型混乱（把 `int` 传成 `str`）。
   - **排查与修复**：`FastMCP` 会自动读取函数签名里的 **Type Hints** 生成 JSON Schema，读取 **Docstring** 作为给 LLM 看的工具描述。每个 Tool 必须写清楚类型注解、参数含义与返回值说明。

3. **坑 3：相对路径陷阱（Client 从不同目录拉起 Server）**
   - **现象**：直接运行 `python mcp_server.py` 正常，但被 Day 67 的 `mcp_client.py` 从另一个工作目录拉起时，找不到数据文件或笔记写到了奇怪的位置。
   - **排查与修复**：永远基于 `Path(__file__).resolve().parent` 计算 Server 的本地数据目录，不要依赖进程当前工作目录（`Path.cwd()`）。

4. **坑 4：工具直接接收用户输入拼接文件路径，存在路径穿越漏洞**
   - **现象**：`topic` 传入 `"../../etc/passwd"` 导致文件写到预期目录外。
   - **排查与修复**：对文件名做白名单清洗（仅保留字母、数字、中文、下划线与短横线），并校验解析后的路径仍在 `NOTES_DIR` 内。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 请用自己的话画出 MCP 的 **Host → Client → Server** 架构关系，并说明为什么一个 Host 里往往会有多个 MCP Client？
2. MCP 的 **Tools、Resources、Prompts** 三者分别由谁控制触发？请结合 Research Agent 各举一个具体例子。
3. 为什么 `stdio` 模式下的 MCP Server 严禁向 `stdout` 打印普通日志？应该输出到哪里？
4. `FastMCP` 是如何自动把一个普通的 Python 函数转换成符合 MCP 协议的 Tool Schema 的？

---

## 六、延伸阅读

- MCP 官方架构文档：https://modelcontextprotocol.io/docs/concepts/architecture
- MCP Tools / Resources / Prompts 规范：https://modelcontextprotocol.io/docs/concepts/tools
- MCP Python SDK（FastMCP 示例）：https://github.com/modelcontextprotocol/python-sdk
- JSON-RPC 2.0 协议规范：https://www.jsonrpc.org/specification
