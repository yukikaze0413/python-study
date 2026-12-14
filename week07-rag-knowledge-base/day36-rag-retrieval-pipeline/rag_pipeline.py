"""Day 36（第 7 周）动手练习：端到端 RAG 检索增强生成流水线（带来源引用与防幻觉拒答）。

================================================================================
一、学习目标与业务背景
================================================================================
仅把检索到的文本片段拼给大模型并不等于生产可用的 RAG 系统。若不控制上下文长度预算、
不在 Prompt 中强约束“仅凭资料作答+行内标注 [1]/[2]”、不校验模型是否编造越界引用编号
（如只提供了 3 条资料却引用了 `[9]`），模型极易产生“看似专业实则瞎编”的幻觉。
本练习将 Day 34 的 Embedder、Day 35 的持久化 `PaperVectorStore` 与 Chat LLM 完整串联，
构建具备长度预算控制、可追溯引用校验与库外问题诚实拒答能力的端到端 `RAGPipeline`。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 前置任务：请先依次完成并运行：
   - Day 34 `../day34-rag-chunking-embeddings/chunker.py` 与 `embeddings_lab.py`
   - Day 35 `../day35-vector-databases/vector_store.py`（确保 `chroma_db/` 已入库！）
2. 依赖安装：
       pip install openai chromadb numpy python-dotenv
3. 环境变量（支持 `.env` 或 Windows PowerShell）：
       $env:LLM_API_KEY = "sk-..."                       # 或复用 OPENAI_API_KEY
       $env:LLM_BASE_URL = "https://api.openai.com/v1"   # 可选，兼容国内/私有部署端点
       $env:LLM_MODEL = "gpt-4o-mini"                    # 默认 gpt-4o-mini
       # 若 Day 35 入库时使用了真实 Embedding API，此处需保持相同的 EMBEDDING_* 配置！
4. 运行命令（在当前目录执行）：
       python rag_pipeline.py

================================================================================
三、任务清单
================================================================================
1. 补全 `OpenAIChatClient.__init__()` 与 `complete()`：封装低温度 Chat Completions 调用。
2. 实现 `assemble_context()`：按 `ref_id=1..K` 组装带来源元数据的上下文，并严格控制字符预算。
3. 实现 `build_rag_messages()`：编写包含 4 条核心防幻觉与行内引用约束的 System + User Prompt。
4. 实现 `extract_cited_ref_ids()`：用正则解析回答中的 `[n]` 引用，过滤越界幻觉引用并保序去重。
5. 实现 `RAGPipeline.answer()`：串联向量检索、阈值过滤、拒答兜底、上下文组装、生成与引用校验。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `openai.OpenAI(api_key: str, base_url: str | None = None)` 与 `client.chat.completions.create(...)`
   - 签名：`client.chat.completions.create(*, model: str, messages: list[dict[str, str]], temperature: float = 0.1) -> ChatCompletion`
   - 参数说明：
     * `model` (`str`): 对话模型名，如 `"gpt-4o-mini"`、`"deepseek-chat"`。
     * `messages` (`list[dict[str, str]]`): 标准消息列表 `[{"role": "system", "content": ...}, {"role": "user", "content": ...}]`。
     * `temperature` (`float`, 范围 `0.0~2.0`): RAG 事实问答强烈建议设为 `0.0 ~ 0.2`（本练习默认 `0.1`），
       降低随机采样发散，提升忠实度与引用格式稳定性。
   - 返回值：`(resp.choices[0].message.content or "").strip()`。
   - 常见异常：`AuthenticationError`、`RateLimitError`、`APIConnectionError`。

2. `re.findall(pattern: str, string: str, flags: int = 0) -> list[str]`
   - 典型用法：`re.findall(r"\\[(\\d+)\\]", answer)` 提取文本中所有形如 `[1]`、`[12]` 的捕获组数字字符串。
   - 注意事项：
     * 提取出的元素是 `str`，必须转 `int` 后校验 `1 <= num <= max_ref_id`（剔除 `[0]` 与超范围幻觉编号！）。
     * 需使用 `seen: set[int]` 实现**保序去重**（勿直接用 `list(set(...))`，那样会打乱出现顺序）。

3. `typing.Protocol`（`ChatClient` 协议）
   - 作用：通过结构化协议解耦 `RAGPipeline` 与真实 OpenAI SDK，方便在单元测试或离线评估中无缝注入
     自定义 Mock ChatClient。

4. `dataclasses.dataclass` 与 `dataclasses.field(default_factory=list)`
   - 用于 `Citation` 和 `RAGResponse` 数据结构定义，避免可变列表默认参数共享状态。

5. `dotenv.load_dotenv()` 与 `os.getenv(key, default=None)`
   - 自动读取 `.env` 文件；`build_chat_client_from_env()` 优先读取 `LLM_*` 并平滑回退到 `OPENAI_*`。

6. `enumerate(iterable, start=1)`
   - 典型用法：`for ref_id, chunk in enumerate(retrieved_chunks, start=1):` 生成直观的 1-based 引用编号 `[1]`, `[2]`, ...。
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
for sub in ("day34-rag-chunking-embeddings", "day35-vector-databases"):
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
        """初始化 OpenAI 兼容 Chat LLM 客户端。

        Args:
            api_key (str): LLM API 密钥，不能为空。
            model (str, optional): 对话模型名称，默认 `"gpt-4o-mini"`。
            base_url (str | None, optional): 自定义兼容端点 URL，默认 `None`。

        Raises:
            ValueError: 当 `api_key` 为空时抛出。
        """
        if not api_key:
            raise ValueError("LLM_API_KEY 不能为空，请检查 .env 配置")
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        # TODO: 初始化 OpenAI 客户端：self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.client: Any = None

    def complete(self, messages: list[dict[str, str]], temperature: float = 0.1) -> str:
        """调用 Chat Completions 接口并返回去除首尾空白的助手文本内容。

        Args:
            messages (list[dict[str, str]]): 对话消息列表（通常包含 1 条 `system` 与 1 条 `user`）。
            temperature (float, optional): 采样温度，默认 `0.1`（低温度以减少事实幻觉）。

        Returns:
            str: 模型生成的文本内容（若 `content` 为 `None` 则返回 `""`）。

        Raises:
            RuntimeError: 当 `self.client` 未初始化时抛出。
            openai.OpenAIError: API 鉴权、限流或网络异常时由 SDK 抛出。

        实现步骤与边界条件：
            1. 调用 `resp = self.client.chat.completions.create(model=self.model, messages=messages, temperature=temperature)`。
            2. 提取并返回 `(resp.choices[0].message.content or "").strip()`。
        """
        # TODO: 调用 self.client.chat.completions.create(model=self.model, messages=messages, temperature=temperature)
        # 提示：返回 (resp.choices[0].message.content or "").strip()
        raise NotImplementedError("请在 OpenAIChatClient.complete 中实现 LLM 调用")


def assemble_context(
    retrieved_chunks: list[RetrievedChunk],
    max_context_chars: int = 4000,
) -> tuple[str, list[Citation]]:
    """将 Top-K 检索结果组装为带引用编号的上下文文本与一一对应的 Citation 列表。

    Args:
        retrieved_chunks (list[RetrievedChunk]): 向量库返回的候选切片列表（已按相似度降序排列）。
        max_context_chars (int, optional): 上下文字符预算上限，默认 `4000`。

    Returns:
        tuple[str, list[Citation]]: `(context_text, citations)` 二元组：
            - `context_text` (`str`): 以 `"\\n\\n---\\n\\n"` 分隔的多段带编号参考资料；输入为空时返回 `""`。
            - `citations` (`list[Citation]`): 与上下文编号 `[1]..[m]` 严格对应的 `Citation` 列表。

    实现步骤与边界条件：
        1. 若 `not retrieved_chunks`：返回 `("", [])`。
        2. 依次遍历切片（`ref_id` 从 1 递增），提取 `source = str(chunk.metadata.get("source", "unknown"))`、
           `section = str(chunk.metadata.get("section", "unknown"))`，格式化单段块：
           `f"[{ref_id}] Source: {source} | Section: {section} | Chunk: {chunk.chunk_id}\\n{chunk.text}"`。
        3. **字符预算边界**：检查若 `blocks` 已有内容且加入新块（含分隔符）后总字符数超过 `max_context_chars`，
           则 `break` 停止追加（注意：保证至少保留第 1 条最相关切片，若第 1 条本身超长可按 `max_context_chars` 适度截断）。
        4. 为实际入选的每一块构造 `Citation(ref_id=..., chunk_id=..., source=..., section=..., score=chunk.score, excerpt=...)`
           （`excerpt` 取 `chunk.text.replace("\\n", " ")[:160]` 便于展示）。
        5. 用 `"\\n\\n---\\n\\n".join(blocks)` 返回 `(context_text, citations)`。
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
    """构建带防幻觉规则与行内引用约束的 System + User Prompt 消息列表。

    Args:
        question (str): 用户自然语言提问。
        context_text (str): 由 `assemble_context()` 生成的带 `[1]`/`[2]` 编号的参考资料文本。

    Returns:
        list[dict[str, str]]: 包含 2 条字典消息的列表：
            `[{"role": "system", "content": ...}, {"role": "user", "content": ...}]`。

    实现步骤与边界条件：
        1. `system` 消息必须清晰写入 4 条铁律：
           - 仅依据 `<context>` 中提供的参考资料作答，严禁依赖外部预训练记忆编造数值、数据集或结论；
           - 每个关键事实/数据后必须用 `[1]`、`[2]` 标注来源编号，禁止引用未提供的编号；
           - 当参考资料不足以回答问题（如库外陷阱题）时，明确拒答：“根据当前知识库检索到的资料，无法回答该问题。”；
           - 使用与用户提问相同的语言回答，关键学术专有名词可保留英文原文。
        2. `user` 消息用 `<context>...</context>` 包裹 `context_text`（形成清晰的数据/指令边界，降低注入风险），
           并附上用户问题 `question`。
    """
    # TODO: 编写高质量的 System Prompt 与 User Prompt
    # 提示：System Prompt 务必包含以下 4 点约束：
    # 1. 仅依据 <context> 提供的资料作答，严禁编造外部数据或未提及的结论；
    # 2. 每个关键事实/数据后必须用 [1]、[2] 标注引用编号；
    # 3. 如果资料不足以回答问题，明确回答“根据当前知识库检索到的资料，无法回答该问题。”；
    # 4. 使用与用户提问相同的语言作答，专有名词可保留英文。
    raise NotImplementedError("请在 build_rag_messages 中构造 RAG Prompt")


def extract_cited_ref_ids(answer: str, max_ref_id: int) -> list[int]:
    """从模型回答中提取合法的行内引用编号（如 [1]、[2]），过滤越界幻觉引用并保序去重。

    Args:
        answer (str): 模型生成的自然语言回答文本。
        max_ref_id (int): 本次送入上下文的最大有效引用编号（即 `len(citations)`）。

    Returns:
        list[int]: 去重且保持首次出现顺序的合法引用编号列表，例如 `[1, 3]`；
            若无合法引用或 `max_ref_id <= 0`，返回 `[]`。

    实现步骤与边界条件：
        1. 若 `max_ref_id <= 0` 或 `not answer`，直接返回 `[]`。
        2. 用 `re.findall(r"\\[(\\d+)\\]", answer)` 提取全部数字字符串。
        3. 遍历转为 `num = int(m)`：仅当 `1 <= num <= max_ref_id` 且 `num not in seen` 时加入结果列表与 `seen` 集合。
        4. 返回结果列表（确保 `[0]`、`[9]`（当 `max_ref_id=3`）与重复出现的 `[1]` 均被正确处理）。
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
        """执行完整 RAG 流水线：向量检索 -> 相似度阈值过滤 -> 上下文组装 -> LLM 生成 -> 引用解析。

        Args:
            question (str): 用户自然语言问题。
            top_k (int, optional): 初始召回切片数量，默认 `4`。
            min_score (float | None, optional): 最低余弦相似度阈值（如 `0.35`）；低于该阈值的切片将被丢弃，
                默认 `None` 表示不过滤。
            where (dict[str, Any] | None, optional): 透传给 ChromaDB 的元数据过滤字典（如按章节过滤），默认 `None`。
            max_context_chars (int, optional): 送入 Prompt 的最大上下文字符数预算，默认 `4000`。

        Returns:
            RAGResponse: 包含 `question`、`answer`、`citations`、`used_ref_ids`、`retrieved_chunks`、
                `is_grounded` 的结构化响应对象。
                当无有效切片通过检索/过滤时，不调用 LLM 直接拒答且 `is_grounded=False`。

        实现步骤与边界条件：
            1. 向量化问题：`query_vec = self.embedder.embed_query(question)`。
            2. 向量检索：`retrieved = self.vector_store.query(query_vec, top_k=top_k, where=where)`。
            3. 阈值过滤：若 `min_score is not None`，保留 `[c for c in retrieved if c.score >= min_score]`。
            4. 拒答短路：若过滤后列表为空，直接返回
               `RAGResponse(question=question, answer="根据当前知识库检索到的资料，无法回答该问题。", retrieved_chunks=[], is_grounded=False)`
               （节省一次无意义的 LLM 调用并彻底杜绝裸答幻觉）。
            5. 组装上下文与消息：`context_text, citations = assemble_context(filtered, max_context_chars=max_context_chars)`，
               `messages = build_rag_messages(question, context_text)`。
            6. 生成并解析引用：`answer_text = self.chat_client.complete(messages, temperature=0.1)`，
               `used_ref_ids = extract_cited_ref_ids(answer_text, len(citations))`。
            7. 返回完整的 `RAGResponse`（`is_grounded=bool(used_ref_ids)` 或结合拒答标志合理赋值）。
        """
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
    persist_dir = WEEK_DIR / "day35-vector-databases" / "chroma_db"
    store = PaperVectorStore(persist_dir=persist_dir, collection_name=f"eeg_papers_{safe_model}")

    if store.count() == 0:
        print("向量库为空！请先完成并运行 Day 35 的 vector_store.py 完成入库。")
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
