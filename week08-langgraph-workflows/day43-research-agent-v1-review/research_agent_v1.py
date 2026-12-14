r"""Day 43（第 8 周）动手练习：组装 Research Agent V1（Planner + Search + Paper RAG + Synthesizer）。

================================================================================
一、学习目标与业务背景
================================================================================
作为第 8 周（LangGraph 工作流）的综合里程碑项目，本练习把前四天的核心能力组装成一个
端到端可验收的 **Research Agent V1**：
  1. Planner：将宽泛研究主题拆解为多个明确的子查询步骤，并分配工具类型（`web_search` / `paper_rag`）；
  2. Dispatcher + 条件路由循环：按步骤索引依次调度外部搜索节点与本地论文 RAG 节点；
  3. 统一证据 Schema（`EvidenceItem`）：屏蔽不同数据源差异，统一携带 `source_id` / `locator` / `snippet`；
  4. Synthesizer + 引用一致性校验（`validate_citations`）：基于去重证据生成带行内 `[WEB-01]`/`[PAPER-01]`
     引用与参考文献清单的 Markdown 调研报告，自动拦截“零引用”或“伪造幻觉引用”。

目标拓扑：
    START -> planner -> dispatcher --("web_search")--> web_search --┐
                            ▲      \---("paper_rag")---> paper_rag --┤
                            │       \--("synthesizer")--> synthesizer -> END
                            └──────────── (current_step_index + 1) ◄─┘

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph pydantic python-dotenv
   # 可选：若需调用真实 OpenAI / 兼容模型进行规划与报告撰写
   pip install langchain-openai

2. 环境变量（可选）：
   - `OPENAI_API_KEY`：配置后 `planner_node` 与 `synthesizer_node` 可接入真实 LLM；
     未配置时完全支持离线模板运行与自动验收测试！
   - `LLM_MODEL`：默认 `"gpt-4o-mini"`

3. 终端运行（Windows PowerShell）：
   cd "d:\python study\week08-langgraph-workflows\day43-research-agent-v1-review"
   python research_agent_v1.py

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `web_search_retrieve(query, step_id, top_k=2)` —— 检索 `MOCK_WEB_CORPUS` 并返回 `EvidenceItem` 列表。
- [ ] 任务 2：实现 `paper_rag_retrieve(query, step_id, top_k=2)` —— 检索 `LOCAL_PAPER_CORPUS` 并返回 `EvidenceItem` 列表。
- [ ] 任务 3：实现 `planner_node(state)` —— 生成至少 3 步、同时包含 `web_search` 与 `paper_rag` 的研究计划。
- [ ] 任务 4：实现 `route_next_step(state)` —— 按索引与 `MAX_STEPS` 分发到对应工具节点或 `"synthesizer"`。
- [ ] 任务 5：实现 `web_search_node(state)` 与 `paper_rag_node(state)` —— 执行检索、写入增量证据/日志并推进索引。
- [ ] 任务 6：实现 `synthesizer_node(state)` —— 证据保序去重、生成带引用 Markdown 报告并执行 `validate_citations`。
- [ ] 任务 7：实现 `build_research_agent_v1()` —— 注册 5 个节点、调度循环与 `MemorySaver()` 并编译。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. typing.TypedDict（必填 vs 可选状态契约）
   - `class EvidenceItem(TypedDict): ...`（默认 `total=True`）：要求所有 6 个证据字段齐全，保障下游汇总不缺键；
   - `class ResearchAgentState(TypedDict, total=False): ...`：工作流状态允许部分字段由后续节点逐步写入。
   - `evidences: Annotated[list[EvidenceItem], operator.add]` 与 `step_notes: Annotated[list[str], operator.add]`：
     均采用累加 Reducer，节点只需返回本步骤新增列表！

2. pydantic.BaseModel & Field & model_dump
   - `ResearchStep(step_id=1, title=..., query=..., tool_type="web_search")`
   - `ResearchPlan(steps=[...])`：通过 `Field(min_length=2, max_length=5)` 约束步骤数；
   - `step.model_dump() -> dict[str, Any]`：将模型转为普通字典存入 `state["plan"]`。

3. sorted（Python 内置排序）
   - 签名：`sorted(iterable, *, key: Callable[[T], Any] | None = None, reverse: bool = False) -> list[T]`
   - 用法：对 `(score, doc)` 列表按 `key=lambda pair: pair[0], reverse=True` 降序排序后截取 `[:top_k]`，
     注意仅保留 `score > 0` 的命中记录（避免返回无关噪声证据）。

4. re.findall & set.issubset（本文件 `validate_citations` 已封装）
   - `re.findall(r"\[((?:WEB|PAPER)-\d+)\]", report) -> list[str]`：
     * 提取报告中所有形如 `[WEB-01]` 或 `[PAPER-02]` 的行内引用编号（返回捕获组字符串列表，如 `["WEB-01", "PAPER-02"]`）。
   - `cited_ids.issubset(valid_ids) -> bool`：
     * 校验报告引用的每一个 ID 都真实存在于收集到的 `evidences` 中，防止 LLM 伪造 `[PAPER-99]` 等幻觉编号！

5. langgraph.checkpoint.memory.MemorySaver & StateGraph
   - `builder = StateGraph(ResearchAgentState)`
   - `builder.add_conditional_edges("dispatcher", route_next_step, {"web_search": "web_search", "paper_rag": "paper_rag", "synthesizer": "synthesizer"})`
   - `builder.compile(checkpointer=MemorySaver())`：
     * 挂载 `MemorySaver()` 后，`app.invoke(..., config={"configurable": {"thread_id": "..."}, "recursion_limit": 25})`
       即可按 `thread_id` 保存运行快照，为后续接入 HITL 审核做好准备。

6. langchain_openai.ChatOpenAI（可选真实 LLM 增强）
   - `llm = ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4o-mini"), temperature=0)`
   - `llm.with_structured_output(ResearchPlan).invoke(...) -> ResearchPlan`（用于 Planner）；
   - `llm.invoke(prompt).content -> str`（用于 Synthesizer 撰写报告；注意若使用 LLM 撰写，务必在 Prompt 中强制仅引用给定 `source_id`）。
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
# 内置演示语料（可无缝替换为你第 6–7 周实现的真实搜索引擎 & 向量库 RAG！）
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
    """外部搜索工具：从 ``MOCK_WEB_CORPUS``（或你的真实搜索 API）检索 Top-K 证据。

    Args:
        query (str): 检索查询词，例如 ``"EEG Semantic Decoding 预训练语言模型 综述"``。
        step_id (int): 发起本次检索的研究计划步骤编号（从 1 开始），用于证据溯源。
        top_k (int, optional): 最多返回的证据条数，默认为 ``2``。

    Returns:
        list[EvidenceItem]: 按相关性得分降序排列的证据列表（长度 ``<= top_k``）；无命中时返回 ``[]``。
        每条记录包含 ``source_id``、``source_type="web"``、``title``、``locator``、``snippet``、``step_id``。

    Raises:
        无主动业务异常；空 ``query`` 或 ``top_k <= 0`` 应安全返回 ``[]``。

    实现步骤与边界条件:
        1. 遍历 ``MOCK_WEB_CORPUS``，对每条文档调用
           ``score = _score_text_relevance(query, f"{doc['title']} {doc['snippet']}")`` 计算相关性得分。
        2. 过滤掉 ``score <= 0`` 的无关文档，使用 ``sorted(..., key=..., reverse=True)`` 按得分降序取前 ``top_k`` 条。
        3. 将命中文档转换为标准 ``EvidenceItem`` 字典，设置 ``source_type="web"`` 与 ``step_id=step_id`` 后返回。
    """
    # TODO:
    #   1. 对 MOCK_WEB_CORPUS 每条记录用 _score_text_relevance(query, title + snippet) 打分
    #   2. 过滤 score > 0 的记录，按得分降序取前 top_k 条
    #   3. 转换为 EvidenceItem 列表（source_type="web", step_id=step_id）返回
    raise NotImplementedError("请完成 web_search_retrieve 的实现")


def paper_rag_retrieve(query: str, step_id: int, top_k: int = 2) -> list[EvidenceItem]:
    """本地论文 RAG 检索器：从 ``LOCAL_PAPER_CORPUS``（或你的向量数据库）检索 Top-K 论文切片。

    Args:
        query (str): 针对本地论文库的查询词，例如 ``"BART DeWave ZuCo EEG-to-Text"``。
        step_id (int): 发起本次检索的研究步骤编号（从 1 开始）。
        top_k (int, optional): 最多返回的论文证据切片条数，默认为 ``2``。

    Returns:
        list[EvidenceItem]: 按相关性得分降序排列的论文证据列表（``source_type="paper"``）；无命中返回 ``[]``。

    Raises:
        无主动业务异常；空 ``query`` 或 ``top_k <= 0`` 应安全返回 ``[]``。

    实现步骤与边界条件:
        1. 遍历 ``LOCAL_PAPER_CORPUS``，调用
           ``_score_text_relevance(query, f"{doc['title']} {doc['snippet']}")`` 打分。
        2. 过滤 ``score > 0`` 的论文切片，按得分降序截取前 ``top_k`` 条。
        3. 构造并返回 ``EvidenceItem`` 列表（注意 ``source_type="paper"``、``step_id=step_id``）。
    """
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
    """Planner 节点：将研究主题拆解为至少 3 步、兼顾 ``web_search`` 与 ``paper_rag`` 的调研计划。

    Args:
        state (ResearchAgentState): 初始共享状态，需包含 ``state["topic"]``。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "plan": [
                    {"step_id": 1, "title": "领域背景与综述调研", "query": "...", "tool_type": "web_search"},
                    {"step_id": 2, "title": "代表论文与核心方法检索", "query": "...", "tool_type": "paper_rag"},
                    {"step_id": 3, "title": "评测争议与核心挑战检索", "query": "...", "tool_type": "paper_rag"},
                ],
                "current_step_index": 0,
                "step_notes": ["[planner] 已生成 3 步研究计划"],
            }

    Raises:
        无；若调用真实 LLM 失败建议考虑异常提示或回退默认计划。

    实现步骤与边界条件:
        1. 读取 ``topic = state.get("topic", "").strip()``。
        2. 若配置了 ``OPENAI_API_KEY``，可使用 ``ChatOpenAI(...).with_structured_output(ResearchPlan)``
           引导模型生成同时覆盖 ``web_search`` 和 ``paper_rag`` 的 2~5 步计划；
           未配置 API Key 时，构造包含 3 步的 ``ResearchPlan`` 默认计划（确保查询词能有效匹配语料关键词）。
        3. 将每个 ``ResearchStep`` 通过 ``step.model_dump()`` 转为字典存入 ``plan``，设置 ``current_step_index = 0``。
        4. 返回增量 ``step_notes`` 日志列表（如 ``[f"[planner] 已为「{topic}」生成 {len(plan)} 步计划"]``）。
    """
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
    """条件路由函数：检查当前步骤进度并分发到对应工具节点，全部完成后进入 ``synthesizer``。

    Args:
        state (ResearchAgentState): 当前共享状态，读取 ``current_step_index`` 与 ``plan``。

    Returns:
        Literal["web_search", "paper_rag", "synthesizer"]: 下一跳目标节点名。

    Raises:
        无；遇到未知的 ``tool_type`` 时应安全回退（如默认 ``"web_search"`` 或结束进入 ``"synthesizer"``）。

    实现步骤与边界条件:
        1. 安全读取 ``idx = state.get("current_step_index", 0)`` 和 ``plan = state.get("plan", [])``。
        2. 终止护栏：若 ``idx >= len(plan)`` 或 ``idx >= MAX_STEPS``，立即返回 ``"synthesizer"``。
        3. 读取 ``tool_type = plan[idx].get("tool_type")``：为 ``"paper_rag"`` 返回 ``"paper_rag"``，
           否则返回 ``"web_search"``。
    """
    # TODO:
    #   1. 读取 idx = state.get("current_step_index", 0) 和 plan = state.get("plan", [])
    #   2. 若 idx >= len(plan) 或 idx >= MAX_STEPS，返回 "synthesizer"
    #   3. 取出当前步骤 tool_type，返回 "web_search" 或 "paper_rag"
    raise NotImplementedError("请完成 route_next_step 的实现")


def web_search_node(state: ResearchAgentState) -> dict[str, Any]:
    """外部搜索执行节点：执行当前步骤的 ``web_search_retrieve`` 并推进步骤索引。

    Args:
        state (ResearchAgentState): 当前共享状态，依赖 ``plan`` 与 ``current_step_index``。

    Returns:
        dict[str, Any]: 局部状态增量更新字典::

            {
                "evidences": items,            # 增量证据列表（由 operator.add 自动累加）
                "step_notes": [note_str],      # 单条执行日志（由 operator.add 自动累加）
                "current_step_index": idx + 1, # 推进步骤指针
            }

    Raises:
        IndexError: 若未通过 ``route_next_step`` 护栏而直接越界调用。

    实现步骤与边界条件:
        1. 读取 ``idx = state.get("current_step_index", 0)`` 与 ``step = state["plan"][idx]``。
        2. 调用 ``items = web_search_retrieve(step["query"], step["step_id"])``。
        3. 构造可读轨迹日志（记录 step_id、标题、查询词及命中条数），推进 ``current_step_index = idx + 1`` 并返回。
    """
    # TODO:
    #   1. 取出当前 step = state["plan"][state["current_step_index"]]
    #   2. 调用 web_search_retrieve(step["query"], step["step_id"])
    #   3. 返回 {"evidences": items, "step_notes": [...], "current_step_index": idx + 1}
    raise NotImplementedError("请完成 web_search_node 的实现")


def paper_rag_node(state: ResearchAgentState) -> dict[str, Any]:
    """论文 RAG 执行节点：执行当前步骤的 ``paper_rag_retrieve`` 并推进步骤索引。

    Args:
        state (ResearchAgentState): 当前共享状态，依赖 ``plan`` 与 ``current_step_index``。

    Returns:
        dict[str, Any]: 局部状态增量更新字典，包含增量 ``evidences``、``step_notes`` 与 ``current_step_index + 1``。

    Raises:
        IndexError: 若未经过调度边界检查而越界访问 ``plan[idx]``。

    实现步骤与边界条件:
        1. 读取 ``idx = state.get("current_step_index", 0)`` 与 ``step = state["plan"][idx]``。
        2. 调用 ``items = paper_rag_retrieve(step["query"], step["step_id"])``。
        3. 记录本步检索命中数量到 ``step_notes``，将 ``current_step_index`` 加 1 并返回增量字典。
    """
    # TODO:
    #   1. 取出当前 step = state["plan"][state["current_step_index"]]
    #   2. 调用 paper_rag_retrieve(step["query"], step["step_id"])
    #   3. 返回 {"evidences": items, "step_notes": [...], "current_step_index": idx + 1}
    raise NotImplementedError("请完成 paper_rag_node 的实现")


def synthesizer_node(state: ResearchAgentState) -> dict[str, Any]:
    """汇总节点：对证据去重，生成带行内 ``[source_id]`` 引用与参考文献列表的研究报告，并校验引用一致性。

    Args:
        state (ResearchAgentState): 所有检索步骤执行完成后的共享状态。
            - ``state.get("topic", "")``: 研究主题。
            - ``state.get("plan", [])``: 研究计划列表。
            - ``state.get("evidences", [])``: 全量收集的证据列表（可能存在跨步骤重复的 ``source_id``）。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "final_report": "# 研究报告...\\n- 关键发现 [WEB-01]...\\n## 参考来源\\n- [WEB-01] ...",
                "citation_check_passed": True,
            }

    Raises:
        无；当 ``evidences`` 为空时，不得伪造任何 ``[WEB-XX]``/``[PAPER-XX]`` 编号，应如实声明证据不足。

    实现步骤与边界条件:
        1. 对 ``state.get("evidences", [])`` 按 ``item["source_id"]`` 保序去重，得到 ``unique_evidences``。
        2. 报告正文生成（两种模式）：
           - 若未配置 ``OPENAI_API_KEY``（推荐先跑通离线版）：用结构化 Markdown 模板按章节（如“外部调研发现”与
             “本地论文证据”）整合 ``unique_evidences``，每条发现显式附带 ``[{item['source_id']}]`` 行内引用；
           - 若配置了 ``OPENAI_API_KEY``：可将去重后的证据列表喂给 LLM 生成综述，并在 Prompt 中严格约束
             “只能使用给定 ``[source_id]``，严禁编造编号”。
        3. 在报告末尾拼接 ``## 参考来源`` 章节，逐条列出 ``- [{source_id}] {title} ({locator})``。
        4. 调用 ``passed = validate_citations(report, unique_evidences)`` 自动验收引用完整性与无幻觉性。
        5. 返回 ``{"final_report": report, "citation_check_passed": passed}``。
    """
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
    """构建并编译 Research Agent V1 主工作流（挂载 ``MemorySaver``）。

    目标拓扑::

        START -> planner -> dispatcher --(route_next_step)--> web_search -> dispatcher
                                   \\------------------------> paper_rag  -> dispatcher
                                    \\-----------------------> synthesizer -> END

    Args:
        无参数。

    Returns:
        CompiledStateGraph: 编译完成的 Research Agent V1 图应用，支持带 ``thread_id`` 的 ``invoke()`` 调用。

    Raises:
        ValueError: 若节点或条件边映射名称不一致，``compile()`` 会抛出校验异常。

    实现步骤与边界条件:
        1. 创建 ``builder = StateGraph(ResearchAgentState)``。
        2. 注册 5 个节点：``"planner"``、``"dispatcher"``、``"web_search"``、``"paper_rag"``、``"synthesizer"``。
        3. 添加边：``START -> "planner" -> "dispatcher"``。
        4. 添加条件边：
           ``builder.add_conditional_edges("dispatcher", route_next_step, {"web_search": "web_search", "paper_rag": "paper_rag", "synthesizer": "synthesizer"})``。
        5. 添加回边：``"web_search" -> "dispatcher"`` 与 ``"paper_rag" -> "dispatcher"``。
        6. 添加终边：``"synthesizer" -> END``。
        7. 使用 ``builder.compile(checkpointer=MemorySaver())`` 编译返回，兼容 ``run_demo()`` 中的 ``thread_id`` 配置。
    """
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
