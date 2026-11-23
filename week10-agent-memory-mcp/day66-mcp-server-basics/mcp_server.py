"""Day 66 练习脚手架：基于 FastMCP 的 Research Tools MCP Server

安装依赖：
    pip install mcp

运行方式：
    1. 先完成所有 `# TODO:` 后跑本地逻辑自检（不阻塞 stdin）：
       python mcp_server.py --self-test
    2. 作为标准 stdio MCP Server 运行（供 Day 67 Client 或 MCP Inspector 连接）：
       python mcp_server.py
    3. （可选）使用官方调试器可视化测试：
       mcp dev mcp_server.py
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


# 模拟本地学术论文知识库（后续可替换为你的 Week 8 RAG 检索接口）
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
    """按关键词在 SAMPLE_PAPERS 中检索论文，返回按相关度排序的结果列表。

    要求：
    - `query` 为空或空白字符串时返回空列表 `[]`。
    - 将 `query` 按空格拆分为小写词项，对每篇论文的 `title`、`summary`、`keywords` 进行匹配打分。
    - 仅保留得分 > 0 的论文，按 `(score, year)` 降序排序，截取前 `max(1, max_results)` 条。
    - 每条结果包含 `paper_id`、`title`、`year`、`authors`、`summary`、`score`。
    """
    # TODO: 实现本地论文关键词检索与排序逻辑
    raise NotImplementedError("TODO: 实现 search_local_papers_impl")


def get_paper_detail_impl(paper_id: str) -> dict[str, Any]:
    """根据 paper_id 查询论文完整详情。

    要求：
    - 找到则返回该论文的完整字典副本。
    - 找不到则抛出 `ValueError(f"未找到论文 ID: {paper_id}")`（MCP 层会将其规范地返回为工具错误）。
    """
    # TODO: 实现按 paper_id 精确查询
    raise NotImplementedError("TODO: 实现 get_paper_detail_impl")


def save_research_note_impl(topic: str, content: str) -> dict[str, Any]:
    """将研究笔记安全保存为 Markdown 文件到 NOTES_DIR 目录。

    要求：
    - 确保 `NOTES_DIR` 存在（`mkdir(parents=True, exist_ok=True)`）。
    - 使用 `_sanitize_filename(topic)` 生成文件名 `<safe_topic>.md`。
    - 校验目标路径 `target_path.resolve().parent == NOTES_DIR.resolve()`，防止路径穿越。
    - 以 UTF-8 写入内容，并返回 `{"status": "saved", "file_name": ..., "path": str(target_path), "bytes": ...}`。
    """
    # TODO: 实现安全写入研究笔记逻辑
    raise NotImplementedError("TODO: 实现 save_research_note_impl")


def get_papers_catalog_impl() -> str:
    """生成论文库只读目录（供 MCP Resource `papers://catalog` 返回）。

    提示：
    - 格式化为易读的 Markdown 列表，每行包含 `[paper_id] Title (Year)`。
    """
    # TODO: 实现论文目录格式化
    raise NotImplementedError("TODO: 实现 get_papers_catalog_impl")


def build_comparison_prompt_impl(topic: str, paper_ids: str) -> str:
    """构造多论文对比分析 Prompt（供 MCP Prompt 返回）。

    提示：
    - 引导 LLM 围绕 `topic` 对 `paper_ids` 指定的论文从“核心方法、实验数据集、优势、局限性”四个维度输出 Markdown 对比表格，并要求附带来源引用。
    """
    # TODO: 实现文献对比提示词模板
    raise NotImplementedError("TODO: 实现 build_comparison_prompt_impl")


# ---------------------------------------------------------------------------
# MCP Server 定义与注册
# ---------------------------------------------------------------------------

def create_mcp_server() -> Any:
    """创建并配置 FastMCP Server，注册 Tools、Resource 与 Prompt。"""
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

    print("🎉 Day 66 MCP Server 自检全部通过！现在可以直接运行 `python mcp_server.py` 启动 stdio 服务。")


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 66: Research Tools MCP Server")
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
