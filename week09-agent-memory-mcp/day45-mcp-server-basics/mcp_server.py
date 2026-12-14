r"""Day 45（第 9 周）动手练习：基于 FastMCP 的 Research Tools MCP Server。

================================================================================
一、学习目标与业务背景
================================================================================
在企业级 Agent 系统中，如果把搜索、论文库查询、写笔记等工具硬编码在单个 Agent 进程里，
其他 Agent（或 Claude Desktop / Cursor / IDE 插件）就无法复用它们。
**MCP（Model Context Protocol）** 通过标准化 JSON-RPC 协议将“工具能力提供方（Server）”与
“Agent 运行时（Client）”彻底解耦，并定义了三大标准原语：
  1. Tools（可调用动作）：如检索论文、查看详情、保存 Markdown 笔记；
  2. Resources（只读上下文资源）：如通过 URI `papers://catalog` 暴露论文目录；
  3. Prompts（可复用提示词模板）：如生成多篇论文对比分析 Prompt。

本练习采用“纯 Python 业务实现 (`*_impl`) + FastMCP 协议注册层”分离架构，既方便离线单元测试，
又可直接作为标准 stdio MCP Server 被 Day 46 的 `mcp_client.py` 跨进程连接调用！

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install mcp

2. 终端运行（Windows PowerShell）：
   cd "d:\python study\week09-agent-memory-mcp\day45-mcp-server-basics"

   # 模式 1：先跑本地逻辑自检（不阻塞 stdin，推荐开发期反复执行）
   python mcp_server.py --self-test

   # 模式 2：作为标准 stdio MCP Server 运行（供 Day 46 Client 或 MCP Inspector 连接）
   python mcp_server.py

   # 模式 3（可选）：使用官方调试器可视化调试 Tools / Resources / Prompts
   mcp dev mcp_server.py

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `search_local_papers_impl(query, max_results=3)` —— 关键词检索与 `(score, year)` 降序排序。
- [ ] 任务 2：实现 `get_paper_detail_impl(paper_id)` —— 精确查找论文副本，不存在时抛出 `ValueError`。
- [ ] 任务 3：实现 `save_research_note_impl(topic, content)` —— 清洗文件名、防路径穿越校验并 UTF-8 落盘。
- [ ] 任务 4：实现 `get_papers_catalog_impl()` —— 输出只读 Markdown 论文目录字符串。
- [ ] 任务 5：实现 `build_comparison_prompt_impl(topic, paper_ids)` —— 构造四维度论文对比 Prompt。
- [ ] 任务 6：实现 `create_mcp_server()` —— 用 `@mcp.tool()` / `@mcp.resource()` / `@mcp.prompt()` 完成注册。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. mcp.server.fastmcp.FastMCP
   - 构造签名：`FastMCP(name: str, instructions: str | None = None)`
     * `name`：MCP Server 标识名称（本练习为 `"research-tools-server"`）。
   - `@mcp.tool(name: str | None = None, description: str | None = None)`：
     * 装饰普通函数或 `async def` 函数，自动提取**函数名、类型注解与 docstring** 生成 MCP Tool JSON Schema；
     * 工具返回值（`dict`/`list`/`str`）会自动序列化为 `TextContent` 返回；
     * 若工具函数抛出异常（如 `ValueError`），FastMCP 会将其封装为规范的 MCP 错误响应（`isError=True`）而非杀掉 Server 进程。
   - `@mcp.resource(uri: str, *, name: str | None = None, mime_type: str | None = None)`：
     * 注册只读上下文资源（本练习 URI 为 `"papers://catalog"`），被装饰函数返回 `str` 或 `bytes`。
   - `@mcp.prompt(name: str | None = None, description: str | None = None)`：
     * 注册可复用 Prompt 模板（本练习函数名 `literature_comparison_prompt(topic: str, paper_ids: str) -> str`）。
   - `server.run(transport: Literal["stdio", "sse", "streamable-http"] = "stdio") -> None`：
     * 以 `stdio` 模式启动阻塞事件循环，从 `stdin` 读 JSON-RPC 请求、向 `stdout` 写 JSON-RPC 响应。

2. logging（stdio MCP 协议铁律！）
   - 配置：`logging.basicConfig(stream=sys.stderr, level=logging.INFO, ...)`
   - **致命踩坑**：在 stdio 模式下，`stdout` 专用于 JSON-RPC 协议帧通信！**严禁在 Server 启动路径或任何
     Tool/Resource/Prompt 中调用 `print(...)`**，所有调试信息必须通过 `logger.info(...)` / `logger.error(...)`
     输出到 `stderr`，否则 Day 46 的 MCP Client 握手会立即解析失败卡死或报错！

3. pathlib.Path 安全路径校验（防止目录穿越攻击）
   - `Path.resolve() -> Path`：解析符号链接与 `..`，返回规范化绝对路径；
   - `Path.parent`：获取父目录；校验 `target_path.resolve().parent == NOTES_DIR.resolve()`，
     可彻底阻断诸如 `../../evil.md` 的路径穿越写入；
   - `Path.mkdir(parents=True, exist_ok=True)`：幂等创建目录；
   - `Path.write_text(data: str, encoding="utf-8")`：UTF-8 写入；
   - 字节数统计：`len(content.encode("utf-8"))` 或 `target_path.stat().st_size`。

4. dict.copy() & sorted()
   - `paper.copy()`：返回浅拷贝（或 `dict(paper)`），防止调用方意外篡改模块级常量 `SAMPLE_PAPERS`；
   - `sorted(scored_items, key=lambda item: (item["score"], item["year"]), reverse=True)`：
     实现“先按匹配分降序，同分按出版年份降序”的稳定排序。
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path
from typing import Any

# 严格遵守 stdio MCP 规范：所有日志必须输出到 stderr，绝不污染 stdout！
logging.basicConfig(
    stream=sys.stderr,
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("research-mcp-server")

try:
    from mcp.server.fastmcp import FastMCP
except ImportError as import_err:  # pragma: no cover
    FastMCP = None  # type: ignore[assignment]
    _MCP_IMPORT_ERROR: Exception | None = import_err
else:
    _MCP_IMPORT_ERROR = None


BASE_DIR = Path(__file__).resolve().parent
NOTES_DIR = BASE_DIR / "notes_store"


# 模拟本地学术论文知识库（后续可替换为你的 Week 7 RAG 检索接口）
SAMPLE_PAPERS: list[dict[str, Any]] = [
    {
        "paper_id": "eeg-2023-zuco",
        "title": "DeWave: Discrete Encoding of EEG Waves for EEG to Text Translation",
        "year": 2023,
        "authors": ["Yiqun Duan", "Jin Zhou", "Zhen Wang"],
        "keywords": ["eeg", "semantic decoding", "discrete encoding", "llm", "zuco"],
        "summary": "提出离散编码器将原始 EEG 波形映射到类似文本 token 的表示，并与预训练语言模型对齐以实现开放词汇脑电转文本。",
    },
    {
        "paper_id": "eeg-2024-llm-align",
        "title": "Cross-Subject EEG Semantic Decoding via Contrastive Alignment with Pretrained LLMs",
        "year": 2024,
        "authors": ["Lin Chen", "Wei Zhang"],
        "keywords": ["eeg", "cross-subject", "contrastive learning", "pretrained llm", "decoding"],
        "summary": "通过跨被试对比学习将脑电特征空间对齐到预训练大模型语义空间，显著提升零样本新被试泛化能力。",
    },
    {
        "paper_id": "eeg-2025-survey",
        "title": "A Survey on Brain-to-Text Decoding with Large Language Models",
        "year": 2025,
        "authors": ["S. Wang", "M. Li", "K. Patel"],
        "keywords": ["eeg", "brain-to-text", "survey", "llm", "evaluation", "hallucination"],
        "summary": "系统综述了基于大语言模型的脑电语义解码进展，重点指出评估中存在语言模型先验幻觉与指标失真风险。",
    },
    {
        "paper_id": "agent-2025-mcp",
        "title": "Standardizing Tool Use in Production LLM Agents with Model Context Protocol",
        "year": 2025,
        "authors": ["A. Rivera", "H. Kim"],
        "keywords": ["agent", "mcp", "tool use", "protocol", "architecture"],
        "summary": "分析了基于 MCP 将外部工具与 Agent 运行时解耦的工程模式、权限隔离与可观测性实践。",
    },
]


def _sanitize_filename(name: str) -> str:
    """将任意主题字符串清洗为安全文件名，防止路径穿越。"""
    cleaned = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", name.strip())
    return cleaned.strip("_")[:60] or "untitled_note"


# ---------------------------------------------------------------------------
# 核心业务函数（先实现纯 Python 逻辑，再由下方 MCP 装饰器注册暴露）
# ---------------------------------------------------------------------------

def search_local_papers_impl(query: str, max_results: int = 3) -> list[dict[str, Any]]:
    """按关键词在 ``SAMPLE_PAPERS`` 中检索论文，返回按相关度与年份排序的结果列表。

    Args:
        query (str): 检索关键词字符串（大小写不敏感，多词按空格拆分），例如 ``"EEG LLM"``。
        max_results (int, optional): 最多返回论文条数，默认为 ``3``；若传入 ``< 1``，按 ``max(1, max_results)`` 兜底。

    Returns:
        list[dict[str, Any]]: 命中的论文列表，按 ``(score, year)`` 降序排列；无命中或 ``query`` 为空时返回 ``[]``。
        每项包含字段：``paper_id``、``title``、``year``、``authors``、``summary``、``score``。

    Raises:
        无。

    实现步骤与边界条件:
        1. 对 ``query.strip().lower().split()`` 拆分词项列表 ``terms``；若 ``terms`` 为空直接返回 ``[]``。
        2. 遍历 ``SAMPLE_PAPERS``，将每篇论文的 ``title``、``summary`` 与 ``" ".join(keywords)`` 拼成小写文本，
           统计词项命中次数（可对 ``keywords`` / ``title`` 命中额外加权或直接计数）得到 ``score``。
        3. 仅保留 ``score > 0`` 的论文，构造包含指定 6 个字段的结果字典（不要直接修改原 ``SAMPLE_PAPERS``）。
        4. 按 ``key=lambda r: (r["score"], r["year"]), reverse=True`` 排序，截取 ``[:max(1, max_results)]`` 返回。
    """
    # TODO: 实现本地论文关键词检索与排序逻辑
    raise NotImplementedError("TODO: 实现 search_local_papers_impl")


def get_paper_detail_impl(paper_id: str) -> dict[str, Any]:
    """根据 ``paper_id`` 精确查询论文完整详情。

    Args:
        paper_id (str): 论文唯一标识符，例如 ``"eeg-2025-survey"``。

    Returns:
        dict[str, Any]: 匹配论文的完整字典副本（含 ``paper_id``、``title``、``year``、``authors``、``keywords``、``summary``）。

    Raises:
        ValueError: 当 ``paper_id`` 在 ``SAMPLE_PAPERS`` 中不存在时，必须抛出
            ``ValueError(f"未找到论文 ID: {paper_id}")``（FastMCP 会将其规范返回为 ``isError=True`` 工具错误）。

    实现步骤与边界条件:
        1. 去除 ``paper_id`` 首尾空白（可选），遍历 ``SAMPLE_PAPERS`` 精确比对 ``paper["paper_id"] == paper_id``。
        2. 命中时返回 ``dict(paper)``（或 ``paper.copy()``）副本，防止外部修改污染全局语料。
        3. 遍历完未找到时显式 ``raise ValueError(f"未找到论文 ID: {paper_id}")``。
    """
    # TODO: 实现按 paper_id 精确查询
    raise NotImplementedError("TODO: 实现 get_paper_detail_impl")


def save_research_note_impl(topic: str, content: str) -> dict[str, Any]:
    """将研究笔记安全保存为 Markdown 文件到 ``NOTES_DIR`` 目录（防路径穿越）。

    Args:
        topic (str): 研究笔记主题名称，可能包含斜杠、``..`` 或中英文标点（如 ``"EEG 调研/测试..笔记"``）。
        content (str): 要写入的 Markdown 正文内容。

    Returns:
        dict[str, Any]: 写入结果元信息字典，结构示例::

            {
                "status": "saved",
                "file_name": "EEG_调研_测试_笔记.md",
                "path": "d:\\...\\notes_store\\EEG_调研_测试_笔记.md",
                "bytes": 46,
            }

    Raises:
        ValueError: 当解析后的目标路径不在 ``NOTES_DIR`` 直接目录下（疑似路径穿越）时抛出。

    实现步骤与边界条件:
        1. 确保目录存在：``NOTES_DIR.mkdir(parents=True, exist_ok=True)``。
        2. 清洗文件名：``file_name = f"{_sanitize_filename(topic)}.md"``，构造 ``target_path = (NOTES_DIR / file_name).resolve()``。
        3. 安全边界校验：断言/判断 ``target_path.parent == NOTES_DIR.resolve()``，不满足则抛出 ``ValueError("非法保存路径")``。
        4. 以 UTF-8 写入：``target_path.write_text(content, encoding="utf-8")``，
           计算 UTF-8 字节数 ``len(content.encode("utf-8"))``（或 ``target_path.stat().st_size``），返回约定字典。
    """
    # TODO: 实现安全写入研究笔记逻辑
    raise NotImplementedError("TODO: 实现 save_research_note_impl")


def get_papers_catalog_impl() -> str:
    """生成论文库只读目录（供 MCP Resource ``papers://catalog`` 返回）。

    Args:
        无参数。

    Returns:
        str: 格式化后的 Markdown 论文目录字符串，每条包含 ``[paper_id] Title (Year)``。

    Raises:
        无。

    实现步骤与边界条件:
        1. 遍历 ``SAMPLE_PAPERS``，将每篇论文格式化为 ``f"- [{p['paper_id']}] {p['title']} ({p['year']})"``。
        2. 可在顶部加一行标题（如 ``"# 本地论文知识库目录"``），用 ``"\\n".join(...)`` 拼接返回。
        3. 确保返回结果中包含每篇论文的 ``paper_id``（满足自检断言 ``"eeg-2025-survey" in catalog``）。
    """
    # TODO: 实现论文目录格式化
    raise NotImplementedError("TODO: 实现 get_papers_catalog_impl")


def build_comparison_prompt_impl(topic: str, paper_ids: str) -> str:
    """构造多论文对比分析 Prompt（供 MCP Prompt 返回）。

    Args:
        topic (str): 研究主题，例如 ``"EEG Semantic Decoding"``。
        paper_ids (str): 逗号分隔的待对比论文 ID 列表字符串，例如 ``"eeg-2023-zuco, eeg-2024-llm-align"``。

    Returns:
        str: 结构化的多论文文献对比提示词文本，必须包含 ``topic`` 与 ``paper_ids``。

    Raises:
        无。

    实现步骤与边界条件:
        1. 构造清晰的 Prompt 模板，明确要求 LLM 围绕 ``topic`` 针对 ``paper_ids`` 指定的论文，
           从“核心方法、实验数据集、优势、局限性”四个维度输出 Markdown 对比表格。
        2. 要求每个论点附带对应 ``paper_id`` 来源引用，避免无据臆断。
    """
    # TODO: 实现文献对比提示词模板
    raise NotImplementedError("TODO: 实现 build_comparison_prompt_impl")


# ---------------------------------------------------------------------------
# MCP Server 定义与注册
# ---------------------------------------------------------------------------

def create_mcp_server() -> Any:
    """创建并配置 ``FastMCP`` Server，注册 3 个 Tools、1 个 Resource 与 1 个 Prompt。

    Args:
        无参数。

    Returns:
        FastMCP: 已完成全部原语注册的 ``FastMCP`` 实例（后续可调用 ``server.run(transport="stdio")``）。

    Raises:
        RuntimeError: 当本地未安装 ``mcp`` 依赖包时抛出清晰安装提示。

    实现步骤与边界条件:
        1. 已实例化 ``mcp = FastMCP("research-tools-server")``。
        2. 使用 ``@mcp.tool()`` 注册 3 个工具函数（函数名必须精确匹配下方约定，供 Day 46 Client 发现调用）：
           - ``search_local_papers(query: str, max_results: int = 3) -> list[dict[str, Any]]``
           - ``get_paper_detail(paper_id: str) -> dict[str, Any]``
           - ``save_research_note(topic: str, content: str) -> dict[str, Any]``
           每个工具内部应写清晰 docstring、用 ``logger.info(...)`` 记录调用日志（**严禁使用 ``print()``**），
           并委托给对应的 ``*_impl`` 函数。
        3. 使用 ``@mcp.resource("papers://catalog")`` 注册只读目录资源函数，返回 ``get_papers_catalog_impl()``。
        4. 使用 ``@mcp.prompt()`` 注册 ``literature_comparison_prompt(topic: str, paper_ids: str) -> str``，
           返回 ``build_comparison_prompt_impl(topic, paper_ids)``。
        5. 最后返回 ``mcp`` 实例。
    """
    if _MCP_IMPORT_ERROR is not None:
        raise RuntimeError("缺少 mcp 依赖，请先运行: pip install mcp") from _MCP_IMPORT_ERROR

    mcp = FastMCP("research-tools-server")

    # TODO: 使用 @mcp.tool() 注册以下 3 个工具，确保有清晰的类型注解与 docstring：
    #   1. search_local_papers(query: str, max_results: int = 3) -> list[dict[str, Any]]
    #   2. get_paper_detail(paper_id: str) -> dict[str, Any]
    #   3. save_research_note(topic: str, content: str) -> dict[str, Any]
    #   （在工具内部调用上面对应的 *_impl 函数，并用 logger.info 记录调用日志）

    # TODO: 使用 @mcp.resource("papers://catalog") 注册只读论文目录资源，调用 get_papers_catalog_impl()

    # TODO: 使用 @mcp.prompt() 注册 literature_comparison_prompt(topic: str, paper_ids: str) -> str

    raise NotImplementedError("TODO: 在 create_mcp_server 中完成 Tools / Resource / Prompt 注册并返回 mcp")


def _run_self_test() -> None:
    """离线自检：验证业务实现与 MCP Server 注册无误。"""
    hits = search_local_papers_impl("EEG LLM", max_results=2)
    assert len(hits) == 2, f"期望召回 2 篇论文，实际 {len(hits)}"
    assert hits[0]["paper_id"].startswith("eeg-"), "检索结果应匹配 EEG 相关论文"

    detail = get_paper_detail_impl("eeg-2025-survey")
    assert detail["year"] == 2025

    try:
        get_paper_detail_impl("not-exist-id")
        raise AssertionError("查询不存在的 paper_id 应抛出 ValueError")
    except ValueError:
        pass

    saved = save_research_note_impl("EEG 调研/测试..笔记", "# EEG 调研\n核心结论：注意评估幻觉。")
    assert saved["status"] == "saved"
    assert Path(saved["path"]).exists()

    catalog = get_papers_catalog_impl()
    assert "eeg-2025-survey" in catalog

    prompt_text = build_comparison_prompt_impl("EEG Semantic Decoding", "eeg-2023-zuco, eeg-2024-llm-align")
    assert "EEG Semantic Decoding" in prompt_text

    # 验证 MCP Server 实例化（需要安装 mcp 包）
    server = create_mcp_server()
    assert server is not None

    print("🎉 Day 45 MCP Server 自检全部通过！现在可以直接运行 `python mcp_server.py` 启动 stdio 服务。")


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 45: Research Tools MCP Server")
    parser.add_argument("--self-test", action="store_true", help="运行本地自检而不启动 stdio 阻塞循环")
    args = parser.parse_args()

    try:
        if args.self_test:
            _run_self_test()
            return

        logger.info("正在以 stdio 模式启动 research-tools-server...")
        server = create_mcp_server()
        server.run(transport="stdio")
    except NotImplementedError as exc:
        logger.error("尚未完成练习：%s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
