"""Day 53 练习脚手架：端到端 RAG 检索增强生成流水线（带来源引用与防幻觉拒答）。

运行方式：
    python rag_pipeline.py

完成所有 TODO 后，本脚本将：
1. 复用 Day 51 Embedder 与 Day 52 持久化 PaperVectorStore；
2. 实现带编号的上下文组装（Context Assembly）与长度预算控制；
3. 调用 Chat LLM 生成带 [1]/[2] 行内引用的结构化回答；
4. 对事实题、方法题与知识库外陷阱题进行端到端测试。
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from dotenv import load_dotenv

WEEK_DIR = Path(__file__).resolve().parent.parent
for sub in ("day51-embeddings-similarity", "day52-vector-databases"):
    p = str(WEEK_DIR / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from embeddings_lab import BaseEmbedder, build_embedder_from_env  # noqa: E402
from vector_store import PaperVectorStore, RetrievedChunk  # noqa: E402


@dataclass
class Citation:
    """可追溯的引用条目，对应回答中的 [ref_id]。"""

    ref_id: int
    chunk_id: str
    source: str
    section: str
    score: float
    excerpt: str


@dataclass
class RAGResponse:
    """结构化 RAG 回答结果。"""

    question: str
    answer: str
    citations: list[Citation] = field(default_factory=list)
    used_ref_ids: list[int] = field(default_factory=list)
    retrieved_chunks: list[RetrievedChunk] = field(default_factory=list)
    is_grounded: bool = True


class ChatClient(Protocol):
    """LLM 对话客户端协议，便于测试时替换 Mock 实现。"""

    def complete(self, messages: list[dict[str, str]], temperature: float = 0.1) -> str:
        ...


class OpenAIChatClient:
    """OpenAI 兼容接口的 Chat LLM 客户端封装。"""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("LLM_API_KEY 不能为空，请检查 .env 配置")
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        # TODO: 初始化 OpenAI 客户端：self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.client: Any = None

    def complete(self, messages: list[dict[str, str]], temperature: float = 0.1) -> str:
        """调用 Chat Completions 接口并返回助手文本内容。"""
        # TODO: 调用 self.client.chat.completions.create(model=self.model, messages=messages, temperature=temperature)
        # 提示：返回 (resp.choices[0].message.content or "").strip()
        raise NotImplementedError("请在 OpenAIChatClient.complete 中实现 LLM 调用")


def assemble_context(
    retrieved_chunks: list[RetrievedChunk],
    max_context_chars: int = 4000,
) -> tuple[str, list[Citation]]:
    """将 Top-K 检索结果组装为带引用编号的上下文文本与 Citation 列表。

    Args:
        retrieved_chunks: 向量库返回的候选切片（已按相关度降序排列）。
        max_context_chars: 上下文字符上限，超出后不再继续追加切片。

    Returns:
        (context_text, citations) 元组。
    """
    # TODO: 实现上下文组装与长度预算控制
    # 提示：
    # 1. 遍历 retrieved_chunks，从 ref_id = 1 开始编号
    # 2. 每条建议格式：
    #    f"[{ref_id}] Source: {source} | Section: {section} | Chunk: {chunk.chunk_id}\n{chunk.text}"
    # 3. 累计长度：若已有内容且加上当前块超过 max_context_chars，则 break
    # 4. 构造对应的 Citation 对象（excerpt 可取前 160 字符并清理换行）
    # 5. 用 "\n\n---\n\n" 连接所有块返回
    raise NotImplementedError("请在 assemble_context 中实现上下文组装")


def build_rag_messages(question: str, context_text: str) -> list[dict[str, str]]:
    """构建带防幻觉与引用约束的 System + User Prompt 消息列表。"""
    # TODO: 编写高质量的 System Prompt 与 User Prompt
    # 提示：System Prompt 务必包含以下 4 点约束：
    # 1. 仅依据 <context> 提供的资料作答，严禁编造外部数据或未提及的结论；
    # 2. 每个关键事实/数据后必须用 [1]、[2] 标注引用编号；
    # 3. 如果资料不足以回答问题，明确回答“根据当前知识库检索到的资料，无法回答该问题。”；
    # 4. 使用与用户提问相同的语言作答，专有名词可保留英文。
    raise NotImplementedError("请在 build_rag_messages 中构造 RAG Prompt")


def extract_cited_ref_ids(answer: str, max_ref_id: int) -> list[int]:
    """从模型回答中提取合法的引用编号（如 [1], [2]），去重并按出现顺序返回。

    Args:
        answer: 模型生成的回答文本。
        max_ref_id: 本次提供的最大有效引用编号（超出范围的属于幻觉引用，应过滤）。

    Returns:
        合法的引用编号列表，例如 [1, 3]。
    """
    # TODO: 使用正则 r"\[(\d+)\]" 提取编号并过滤 1 <= num <= max_ref_id
    raise NotImplementedError("请在 extract_cited_ref_ids 中实现引用编号解析")


class RAGPipeline:
    """端到端论文知识库 RAG 流水线。"""

    def __init__(
        self,
        embedder: BaseEmbedder,
        vector_store: PaperVectorStore,
        chat_client: ChatClient,
    ) -> None:
        self.embedder = embedder
        self.vector_store = vector_store
        self.chat_client = chat_client

    def answer(
        self,
        question: str,
        top_k: int = 4,
        min_score: float | None = None,
        where: dict[str, Any] | None = None,
        max_context_chars: int = 4000,
    ) -> RAGResponse:
        """执行完整 RAG 流程：检索 -> 过滤 -> 组装上下文 -> 生成带引用回答。"""
        # TODO: 串联端到端 RAG 逻辑
        # 提示：
        # 1. query_vec = self.embedder.embed_query(question)
        # 2. retrieved = self.vector_store.query(query_vec, top_k=top_k, where=where)
        # 3. 若 min_score is not None，过滤出 score >= min_score 的切片
        # 4. 若过滤后列表为空，直接返回拒答 RAGResponse(is_grounded=False)
        # 5. 调用 assemble_context 得到 context_text 和 citations
        # 6. 调用 build_rag_messages 和 self.chat_client.complete(..., temperature=0.1)
        # 7. 调用 extract_cited_ref_ids(answer_text, len(citations))
        # 8. 返回完整的 RAGResponse
        raise NotImplementedError("请在 RAGPipeline.answer 中实现端到端流程")


def build_chat_client_from_env() -> OpenAIChatClient:
    """从环境变量读取 Chat LLM 配置。"""
    load_dotenv()
    api_key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
    base_url = os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")
    return OpenAIChatClient(api_key=api_key, model=model, base_url=base_url)


def print_rag_response(resp: RAGResponse) -> None:
    """格式化打印 RAG 回答与引用来源（已提供，无需修改）。"""
    print("\n" + "=" * 72)
    print(f"Q: {resp.question}")
    print("-" * 72)
    print(f"A:\n{resp.answer}")
    print("-" * 72)
    print(f"Grounded: {resp.is_grounded} | Used citations: {resp.used_ref_ids}")
    for c in resp.citations:
        mark = "*" if c.ref_id in resp.used_ref_ids else " "
        print(
            f"  {mark} [{c.ref_id}] score={c.score:.4f} | {c.source} | {c.section} ({c.chunk_id})"
        )


def _run_demo() -> None:
    """测试 3 类代表性问题（事实题、方法题、库外陷阱题）。"""
    # 基础单元测试：验证引用编号解析逻辑
    assert extract_cited_ref_ids("结果如 [1] 和 [3] 所示，重复引用 [1] 以及越界 [9]。", 3) == [1, 3]

    embedder = build_embedder_from_env()
    safe_model = embedder.model_name.replace("/", "_").replace("-", "_")
    persist_dir = WEEK_DIR / "day52-vector-databases" / "chroma_db"
    store = PaperVectorStore(persist_dir=persist_dir, collection_name=f"eeg_papers_{safe_model}")

    if store.count() == 0:
        print("向量库为空！请先完成并运行 Day 52 的 vector_store.py 完成入库。")
        return

    chat_client = build_chat_client_from_env()
    pipeline = RAGPipeline(embedder=embedder, vector_store=store, chat_client=chat_client)

    demo_questions = [
        "NeuroBridge-LM 在 ZuCo 2.0 上严格关闭 teacher forcing 后的 BLEU-1 和 ROUGE-1 F1 分别是多少？",
        "NeuroBridge-LM 是如何防止 VQ-VAE 中出现 codebook collapse（码本坍塌）的？",
        "NeuroBridge-LM 在 Clinical-EEG-Stroke-2026 数据集上的分类准确率是多少？",
    ]

    for q in demo_questions:
        resp = pipeline.answer(q, top_k=4)
        print_rag_response(resp)


if __name__ == "__main__":
    _run_demo()
