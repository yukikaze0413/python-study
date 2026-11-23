"""Day 62 动手练习：组装 Research Agent V1（Planner + Search + Paper RAG + Synthesizer）。

运行方式：
    python research_agent_v1.py

目标拓扑：
    START -> planner -> route_step --("web_search")--> web_search --┐
                 ▲             \\---("paper_rag")---> paper_rag ----┤
                 │              \\--("synthesizer")--> synthesizer -> END
                 │                                                  │
                 └──────────── (step_index + 1 回到路由) ◄──────────┘
    （注：路由可挂载在独立 dispatcher 节点或由 planner / 工具节点后的条件边完成）
"""

from __future__ import annotations

import operator
import os
import re
from typing import Annotated, Any, Literal, TypedDict

from dotenv import load_dotenv
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

load_dotenv()

MAX_STEPS = 6


class EvidenceItem(TypedDict):
    """Search 与 Paper RAG 共享的统一证据结构。"""

    source_id: str
    source_type: Literal["web", "paper"]
    title: str
    locator: str
    snippet: str
    step_id: int


class ResearchStep(BaseModel):
    """Planner 输出的单步调研任务。"""

    step_id: int = Field(ge=1)
    title: str
    query: str = Field(description="用于搜索或 RAG 检索的精确查询词")
    tool_type: Literal["web_search", "paper_rag"]


class ResearchPlan(BaseModel):
    """Planner 输出的完整研究计划（需同时包含外部搜索与本地论文检索）。"""

    steps: list[ResearchStep] = Field(min_length=2, max_length=5)


class ResearchAgentState(TypedDict, total=False):
    """Research Agent V1 核心状态定义。"""

    topic: str
    plan: list[dict[str, Any]]
    current_step_index: int
    evidences: Annotated[list[EvidenceItem], operator.add]
    step_notes: Annotated[list[str], operator.add]
    final_report: str
    citation_check_passed: bool


# ==============================================================================
# 内置演示语料（可无缝替换为你第 7–8 周实现的真实搜索引擎 & 向量库 RAG！）
# ==============================================================================

MOCK_WEB_CORPUS: list[dict[str, str]] = [
    {
        "source_id": "WEB-01",
        "title": "EEG Semantic Decoding 领域综述：从传统特征到预训练语言模型",
        "locator": "https://example.org/blog/eeg-semantic-decoding-survey",
        "snippet": (
            "早期脑电解码主要局限于少量离散词分类；随着 BART、T5、LLaMA 等预训练语言模型（PLM）引入，"
            "研究者将 EEG 时序表征对齐到语言模型嵌入空间，推动了开放词汇（Open-Vocabulary）EEG-to-Text 解码。"
        ),
    },
    {
        "source_id": "WEB-02",
        "title": "脑机接口自然语言解码的核心挑战与评测争议",
        "locator": "https://example.org/blog/eeg-decoding-challenges",
        "snippet": (
            "当前 EEG Semantic Decoding 面临三大瓶颈：跨受试者泛化能力弱、非侵入式 EEG 信噪比低，"
            "以及部分评测中 Teacher Forcing 导致的指标虚高问题（Jo et al., 2024 对此提出重要反思）。"
        ),
    },
    {
        "source_id": "WEB-03",
        "title": "LangGraph 与生产级 AI Agent 工作流工程实践",
        "locator": "https://docs.langchain.com/oss/python/langgraph/overview",
        "snippet": (
            "LangGraph 通过显式状态图管理 Agent 的循环、条件路由、持久化检查点与人工审批，"
            "比线性 Chain 更适合构建多步骤研究助手与长周期任务编排系统。"
        ),
    },
    {
        "source_id": "WEB-04",
        "title": "混合检索（BM25 + Dense Vector）与 Rerank 在企业级 RAG 中的应用",
        "locator": "https://example.org/blog/hybrid-rag-rerank",
        "snippet": (
            "结合稀疏检索 BM25 与稠密向量检索可兼顾专有名词精确匹配与语义召回，再配合 Cross-Encoder Reranker"
            " 往往可显著提升 Top-K 上下文召回率与问答忠实度。"
        ),
    },
]

LOCAL_PAPER_CORPUS: list[dict[str, str]] = [
    {
        "source_id": "PAPER-01",
        "title": "Open Vocabulary Electroencephalography-to-Text Decoding and Zero-Shot Sentiment Classification (AAAI 2022)",
        "locator": "papers/wang_2022_eeg_to_text.pdf#chunk-04",
        "snippet": (
            "Wang & Ji (2022) 提出首个基于预训练 BART 的开放词汇 EEG-to-Text 框架，在 ZuCo 数据集上利用词级眼动对齐的"
            " EEG 特征通过多层 Transformer 编码器映射到 BART 词嵌入空间，在 BLEU-1 上取得约 40.1% 的报告分数。"
        ),
    },
    {
        "source_id": "PAPER-02",
        "title": "DeWave: Discrete Encoding of EEG Waves for EEG to Text Translation (NeurIPS 2023)",
        "locator": "papers/duan_2023_dewave.pdf#chunk-07",
        "snippet": (
            "Duan 等人 (NeurIPS 2023) 提出 DeWave，引入离散编码本（Discrete Codification）与对比学习对齐波形特征和"
            " 语言嵌入，首次摆脱了对眼动注视标记（Eye-tracking fixation）的强依赖，可直接从原始 EEG 片段解码文本。"
        ),
    },
    {
        "source_id": "PAPER-03",
        "title": "Are EEG-to-Text Models Working? A Critical Evaluation of Teacher Forcing (2024)",
        "locator": "papers/jo_2024_eeg_eval.pdf#chunk-02",
        "snippet": (
            "该研究指出，当移除解码阶段的 Teacher Forcing 或将输入替换为随机噪声时，部分早期 EEG-to-Text 模型仍能"
            " 依赖预训练语言模型自身的强先验输出流利句子，呼吁社区采用更严格的跨受试者与无泄漏评测协议。"
        ),
    },
    {
        "source_id": "PAPER-04",
        "title": "RAGAS: Automated Evaluation of Retrieval Augmented Generation (EACL 2024)",
        "locator": "papers/es_2024_ragas.pdf#chunk-03",
        "snippet": (
            "RAGAS 提出无需人工标注参考答案的评估框架，围绕 Faithfulness（忠实度）、Answer Relevance（答案相关性）"
            " 与 Context Precision/Recall（上下文精确度/召回率）量化 RAG 系统质量。"
        ),
    },
]


def _score_text_relevance(query: str, text: str) -> int:
    """简单的中英文关键词重叠打分函数，供本地检索演示使用。"""
    tokens = [tok.lower() for tok in re.split(r"[\s,，。；;、:：/\-()（）]+", query) if len(tok) >= 2]
    target = text.lower()
    score = 0
    for tok in tokens:
        if tok in target:
            score += 2
        else:
            # 对中文短语做 2-gram 粗匹配，提升中文查询召回
            if any("\u4e00" <= ch <= "\u9fff" for ch in tok) and len(tok) >= 3:
                for i in range(len(tok) - 1):
                    if tok[i : i + 2] in target:
                        score += 1
                        break
    return score


def web_search_retrieve(query: str, step_id: int, top_k: int = 2) -> list[EvidenceItem]:
    """外部搜索工具：从 MOCK_WEB_CORPUS（或你的真实搜索 API）检索 Top-K 证据。"""
    # TODO:
    #   1. 对 MOCK_WEB_CORPUS 每条记录用 _score_text_relevance(query, title + snippet) 打分
    #   2. 过滤 score > 0 的记录，按得分降序取前 top_k 条
    #   3. 转换为 EvidenceItem 列表（source_type="web", step_id=step_id）返回
    raise NotImplementedError("请完成 web_search_retrieve 的实现")


def paper_rag_retrieve(query: str, step_id: int, top_k: int = 2) -> list[EvidenceItem]:
    """本地论文 RAG 检索器：从 LOCAL_PAPER_CORPUS（或你的向量数据库）检索 Top-K 论文切片。"""
    # TODO:
    #   1. 对 LOCAL_PAPER_CORPUS 每条记录用 _score_text_relevance(query, title + snippet) 打分
    #   2. 过滤 score > 0 的记录，按得分降序取前 top_k 条
    #   3. 转换为 EvidenceItem 列表（source_type="paper", step_id=step_id）返回
    raise NotImplementedError("请完成 paper_rag_retrieve 的实现")


def validate_citations(report: str, evidences: list[EvidenceItem]) -> bool:
    """校验报告中的行内引用编号（如 [WEB-01], [PAPER-02]）是否全部真实存在于 evidences 中。"""
    valid_ids = {item["source_id"] for item in evidences}
    cited_ids = set(re.findall(r"\[((?:WEB|PAPER)-\d+)\]", report))
    if not valid_ids:
        return len(cited_ids) == 0
    # 要求：1) 至少引用了一个有效来源；2) 不能出现不存在的伪造引用
    return len(cited_ids) > 0 and cited_ids.issubset(valid_ids)


def planner_node(state: ResearchAgentState) -> dict[str, Any]:
    """Planner 节点：将研究主题拆解为 3 步以上、兼顾 web_search 与 paper_rag 的计划。"""
    # TODO:
    #   1. 若配置了 OPENAI_API_KEY，可用 ChatOpenAI(...).with_structured_output(ResearchPlan) 生成计划；
    #      否则构造至少 3 步的默认计划（例如：Step 1 背景与综述用 web_search，Step 2 核心论文与方法用 paper_rag，
    #      Step 3 挑战与评测争议用 paper_rag 或 web_search）
    #   2. 将计划序列化为 list[dict] 存入 plan，current_step_index 设为 0
    #   3. 追加一条 step_notes 记录计划步骤数
    raise NotImplementedError("请完成 planner_node 的实现")


def dispatcher_node(state: ResearchAgentState) -> dict[str, Any]:
    """调度中转节点（轻量透传），配合条件边决定下一跳是 web_search、paper_rag 还是 synthesizer。"""
    return {}


def route_next_step(state: ResearchAgentState) -> Literal["web_search", "paper_rag", "synthesizer"]:
    """条件路由：检查当前步骤进度并分发到对应工具节点，全部完成后进入 synthesizer。"""
    # TODO:
    #   1. 读取 idx = state.get("current_step_index", 0) 和 plan = state.get("plan", [])
    #   2. 若 idx >= len(plan) 或 idx >= MAX_STEPS，返回 "synthesizer"
    #   3. 取出当前步骤 tool_type，返回 "web_search" 或 "paper_rag"
    raise NotImplementedError("请完成 route_next_step 的实现")


def web_search_node(state: ResearchAgentState) -> dict[str, Any]:
    """外部搜索执行节点：执行当前步骤的 web_search_retrieve 并推进步骤索引。"""
    # TODO:
    #   1. 取出当前 step = state["plan"][state["current_step_index"]]
    #   2. 调用 web_search_retrieve(step["query"], step["step_id"])
    #   3. 返回 {"evidences": items, "step_notes": [...], "current_step_index": idx + 1}
    raise NotImplementedError("请完成 web_search_node 的实现")


def paper_rag_node(state: ResearchAgentState) -> dict[str, Any]:
    """论文 RAG 执行节点：执行当前步骤的 paper_rag_retrieve 并推进步骤索引。"""
    # TODO:
    #   1. 取出当前 step = state["plan"][state["current_step_index"]]
    #   2. 调用 paper_rag_retrieve(step["query"], step["step_id"])
    #   3. 返回 {"evidences": items, "step_notes": [...], "current_step_index": idx + 1}
    raise NotImplementedError("请完成 paper_rag_node 的实现")


def synthesizer_node(state: ResearchAgentState) -> dict[str, Any]:
    """汇总节点：对证据去重，生成带行内 [source_id] 引用与参考文献列表的研究报告，并校验引用一致性。"""
    # TODO:
    #   1. 对 state.get("evidences", []) 按 source_id 保序去重
    #   2. 若配置 OPENAI_API_KEY，可调用 LLM 基于去重后的证据撰写 Markdown 调研报告
    #      （强提示：仅能引用给定 source_id，不得编造来源；若证据为空则明确声明证据不足）
    #      若未配置 API Key，使用结构化 Markdown 模板按章节整合各条证据并标注 [source_id]
    #   3. 在文末附加 "## 参考来源" 列表，列出每条证据的 [source_id]、title 与 locator
    #   4. 调用 passed = validate_citations(report, unique_evidences)
    #   5. 返回 {"final_report": report, "citation_check_passed": passed}
    raise NotImplementedError("请完成 synthesizer_node 的实现")


def build_research_agent_v1():
    """构建并编译 Research Agent V1 主工作流。"""
    # TODO:
    #   1. StateGraph(ResearchAgentState)
    #   2. 注册节点: planner, dispatcher, web_search, paper_rag, synthesizer
    #   3. 连接 START -> planner -> dispatcher
    #   4. 条件边: dispatcher --(route_next_step)--> {"web_search": ..., "paper_rag": ..., "synthesizer": ...}
    #   5. 回边: web_search -> dispatcher, paper_rag -> dispatcher
    #   6. 终边: synthesizer -> END
    #   7. 编译并返回（可挂载 MemorySaver() 为后续持久化/HITL 做好准备）
    raise NotImplementedError("请完成 build_research_agent_v1 的实现")


def run_demo() -> None:
    """运行主计划标杆研究主题测试。"""
    app = build_research_agent_v1()

    print("=== Research Agent V1 Mermaid 架构图 ===")
    print(app.get_graph().draw_mermaid())

    topic = "帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展。"
    config = {"configurable": {"thread_id": "research-v1-eeg-001"}, "recursion_limit": 25}

    print(f"\n=== 开始执行调研任务：{topic} ===")
    result = app.invoke(
        {"topic": topic, "evidences": [], "step_notes": []},
        config=config,
    )

    print("\n--- 执行轨迹日志 ---")
    for note in result.get("step_notes", []):
        print(" -", note)

    print(f"\n收集到证据条数: {len(result.get('evidences', []))}")
    print(f"引用一致性校验: {result.get('citation_check_passed')}")
    print("\n================ 最终研究报告 ================\n")
    print(result["final_report"])

    assert len(result.get("plan", [])) >= 2, "Planner 应至少生成 2 个步骤"
    assert len(result.get("evidences", [])) >= 2, "应通过 Search 与 Paper RAG 收集到多条证据"
    assert result.get("citation_check_passed") is True, "报告引用校验未通过，请检查是否存在遗漏或伪造引用"
    print("\nResearch Agent V1 端到端验收通过！")


if __name__ == "__main__":
    run_demo()
