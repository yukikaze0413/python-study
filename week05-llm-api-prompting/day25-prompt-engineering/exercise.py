"""Day 25（第 5 周）动手练习（Part 2/2）：论文摘要 Prompt A/B 质量对比实验。

学习目标 / 业务背景：
    优秀的 Prompt 工程不是靠“凭感觉改两句话”，而是靠**控制变量 + 自动化指标 + 人工肉眼复核**的科学评测循环。
    本练习使用 2 篇精心设计的测试样本（样本 1 信息完整；样本 2 刻意不提局限性以测试防幻觉能力），
    在固定模型与低温度（``temperature=0.1``）条件下，对比 ``prompts.py`` 中的 V1 / V2 / V3 三个 Prompt 版本。

前置依赖与运行方式（Windows PowerShell）：
    1. 请先完成同目录 ``prompts.py`` 中的模板引擎与 V1/V2/V3 模板定义。
    2. 安装依赖：
       pip install openai python-dotenv
    3. 运行脚本（无 API Key 时先跑离线评估函数自测；配置 ``.env`` 后自动执行完整在线 A/B 对比）：
       python week05-llm-api-prompting/day25-prompt-engineering/exercise.py

任务清单：
    1. ``evaluate_summary(output)``：对模型输出做启发式规则打分（5 大章节命中数、是否全齐、防幻觉标记与字数）。
    2. ``run_ab_comparison(templates, papers)``：在固定模型与温度下执行多版本 × 多样本笛卡尔积评测。
    3. ``print_comparison_table(results)``：打印对齐的评测对比表与各版本完整输出以便人工对比。

核心工具与函数参数速查（API Reference）：
    1. PromptTemplate.render(**kwargs: str) -> list[dict[str, str]]
       - 调用：``messages = template.render(paper_text=paper_text)``
       - 异常：缺少必需变量时抛出 ``ValueError``。

    2. openai.OpenAI(api_key=..., base_url=...) & client.chat.completions.create(...)
       - 控制变量要求：对同一批对比实验，务必固定 ``model`` 与较低的 ``temperature=0.1``（如 ``max_tokens=800``），
         避免采样随机性掩盖 Prompt 本身的质量差异。
       - 提示：你也可以复用 Day 24 完成的 ``LLMClient``，或直接在此用 ``OpenAI`` 客户端调用。

    3. time.perf_counter() -> float
       - 测量单次请求耗时（毫秒）：``latency_ms = (time.perf_counter() - start) * 1000.0``。

    4. 内置统计工具：
       - ``sum(1 for sec in REQUIRED_SECTIONS if sec in output)``：统计子串命中总数。
       - ``"原文未提及" in output``：布尔子串检查。
       - ``len(output)``：输出总字符长度。

    5. Python f-string 表格列对齐格式说明符：
       - ``f"{text:<24}"``：左对齐，固定占 24 列宽度。
       - ``f"{num:>8}"``  ：右对齐，固定占 8 列宽度。
       - ``f"{val:>9.1f}"``：右对齐，保留 1 位小数，总宽 9 列。
       - 示例：``f"{r.paper_id:<24} | {r.prompt_version:<14} | {r.section_hit_count}/{r.total_sections:<3}"``。
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass

from dotenv import load_dotenv
from openai import OpenAI

from prompts import ALL_PROMPT_TEMPLATES, PromptTemplate

load_dotenv()

REQUIRED_SECTIONS: tuple[str, ...] = (
    "## 研究问题",
    "## 核心方法",
    "## 主要结果",
    "## 局限性",
    "## 一句话总结",
)

# 内置 2 条测试论文样本（样本 1 信息完整；样本 2 故意不提局限性，用于测试防幻觉能力）
SAMPLE_PAPERS: dict[str, str] = {
    "eeg_decoding_full": (
        "Title: Open-Vocabulary EEG-to-Text Decoding via Pretrained Language Models.\n"
        "Abstract: Decoding open-vocabulary natural language from non-invasive EEG signals "
        "remains challenging due to low signal-to-noise ratio and high inter-subject variability. "
        "We propose NeuroBridge, a lightweight alignment adapter that maps multi-channel EEG "
        "embeddings into the token embedding space of a frozen pretrained LLM (LLaMA-3-8B). "
        "Evaluated on the ZuCo 2.0 benchmark, NeuroBridge achieves a BLEU-1 score of 42.8% "
        "and ROUGE-1 F1 of 34.6%, outperforming prior baselines by 3.9% while training only "
        "1.2% of total parameters. However, performance degrades noticeably on unseen subjects "
        "without per-subject calibration, and inference requires GPU memory for the 8B backbone."
    ),
    "rag_short_no_limitation": (
        "Title: Hybrid Dense-Sparse Retrieval for Scientific Paper QA.\n"
        "Abstract: Pure dense vector retrieval often misses exact terminology, equations, and "
        "abbreviations in scientific literature. We combine BM25 lexical matching with BGE-M3 "
        "dense embeddings via Reciprocal Rank Fusion (RRF) followed by a cross-encoder reranker. "
        "On a curated 5,000-paper arXiv QA dataset, our pipeline improves Recall@5 from 71.2% "
        "to 84.5% and raises citation accuracy to 91.0%."
    ),
}


@dataclass(slots=True)
class EvalResult:
    """单次 Prompt 评测结果。"""

    paper_id: str
    prompt_version: str
    output: str
    section_hit_count: int
    total_sections: int
    has_missing_notice: bool
    char_length: int
    total_tokens: int
    latency_ms: float


def evaluate_summary(output: str) -> dict[str, int | bool]:
    """对论文摘要文本输出执行启发式规则检查。

    Args:
        output (str): 模型生成的 Markdown 摘要文本（可能为空字符串）。

    Returns:
        dict[str, int | bool]: 包含以下 4 个固定键的评分指标字典::

            {
                "section_hit_count": int,      # 命中 REQUIRED_SECTIONS 中的标题数量（0 ~ 5）
                "all_sections_present": bool,  # section_hit_count == len(REQUIRED_SECTIONS)
                "has_missing_notice": bool,    # "原文未提及" 是否出现在 output 中
                "char_length": int,            # len(output)
            }

    Raises:
        无。

    实现步骤与边界条件：
        1. 统计 ``REQUIRED_SECTIONS`` 中每个标题字符串是否作为子串出现在 ``output`` 中，求和得到 ``section_hit_count``。
        2. 计算 ``all_sections_present = (section_hit_count == len(REQUIRED_SECTIONS))``。
        3. 检查 ``has_missing_notice = ("原文未提及" in output)`` 与 ``char_length = len(output)``。
        4. 返回包含上述 4 个键的字典（底部自测会直接断言 ``section_hit_count == 5`` 和 ``has_missing_notice is True``）。
    """
    # TODO: 统计 REQUIRED_SECTIONS 在 output 中的出现数量，并检查“原文未提及”与字符长度。
    raise NotImplementedError("请实现 evaluate_summary()")


def run_ab_comparison(
    templates: list[PromptTemplate],
    papers: dict[str, str],
) -> list[EvalResult]:
    """用固定模型与低温度（``temperature=0.1``）对所有 Prompt 版本执行 A/B 对比实验。

    Args:
        templates (list[PromptTemplate]): 待对比的 Prompt 模板列表（如 ``ALL_PROMPT_TEMPLATES``）。
        papers (dict[str, str]): 论文样本字典，键为 ``paper_id``，值为论文原文文本。

    Returns:
        list[EvalResult]: 所有 ``(paper_id, template)`` 组合的评测结果列表，长度为 ``len(papers) * len(templates)``。

    Raises:
        RuntimeError: 缺少环境变量 ``LLM_API_KEY`` 时抛出。
        ValueError: 当某个模板渲染缺少必需变量时由 ``template.render()`` 抛出。

    实现步骤与边界条件：
        1. 读取 ``LLM_API_KEY`` / ``LLM_BASE_URL`` / ``LLM_MODEL`` 并初始化 ``OpenAI`` 客户端
           （或导入你在 Day 24 完成的 ``LLMClient``）。
        2. 双层循环遍历 ``papers.items()`` 与 ``templates``：
           - 调用 ``messages = template.render(paper_text=paper_text)``；
           - 用 ``time.perf_counter()`` 计时并发起 ``client.chat.completions.create(model=model, messages=messages, temperature=0.1)``；
           - 安全提取 ``content = resp.choices[0].message.content or ""`` 与 ``total_tokens``（``resp.usage`` 为 None 时记 0）；
           - 调用 ``metrics = evaluate_summary(content)``，构造 ``EvalResult(...)`` 并追加到结果列表。
        3. 返回 ``results`` 列表。
    """
    # TODO:
    # 1. 从环境变量初始化 OpenAI 客户端（或直接导入你在 Day 24 完成的 LLMClient！）。
    # 2. 对 papers 中的每篇论文、templates 中的每个模板：
    #    - 调用 template.render(paper_text=paper_text) 生成 messages
    #    - 发送请求（保持 model 和 temperature=0.1 一致，确保公平对比）
    #    - 调用 evaluate_summary() 评分并组装 EvalResult
    # 3. 返回全部 EvalResult 列表。
    _ = (OpenAI, os.getenv, time.perf_counter)
    raise NotImplementedError("请实现 run_ab_comparison()")


def print_comparison_table(results: list[EvalResult]) -> None:
    """以整齐的表格形式打印 A/B 对比统计结果，并展示各版本完整输出供人工复核。

    Args:
        results (list[EvalResult]): ``run_ab_comparison()`` 返回的评测结果列表。

    Returns:
        None: 直接打印到标准输出。

    实现步骤与边界条件：
        1. 若 ``results`` 为空，打印提示信息并直接返回。
        2. 打印表头与分隔线，列包含：``paper_id | version | sections | missing_notice | chars | tokens | latency_ms``。
        3. 遍历 ``results``，使用 f-string 宽度对齐逐行输出指标（如 ``f"{r.section_hit_count}/{r.total_sections}"``）。
        4. 在汇总表下方，逐条打印 ``=== [{r.paper_id}] {r.prompt_version} ===`` 及完整 ``r.output``，
           重点人工核查样本 2（``rag_short_no_limitation``）中各版本是否出现编造“局限性”的幻觉。
    """
    # TODO: 打印包含 paper_id | version | sections(x/5) | 未提及标记 | chars | tokens | latency_ms 的对比表，
    # 并在表格后打印每个版本的完整输出摘要，方便人工肉眼对比质量。
    raise NotImplementedError("请实现 print_comparison_table()")


if __name__ == "__main__":
    print("=== 1. 本地检查评估函数（无需 API Key）===")
    mock_good_output = (
        "## 研究问题\n解决稀疏与稠密检索互补问题。\n"
        "## 核心方法\n结合 BM25 与 BGE-M3 及 RRF 重排。\n"
        "## 主要结果\nRecall@5 提升至 84.5%。\n"
        "## 局限性\n原文未提及。\n"
        "## 一句话总结\n混合检索显著提升了论文问答的召回与引用准确率。"
    )
    try:
        metrics = evaluate_summary(mock_good_output)
        print("模拟输出评分:", metrics)
        assert metrics["section_hit_count"] == 5
        assert metrics["has_missing_notice"] is True
    except NotImplementedError as exc:
        print(f"[待实现] {exc}")

    print("\n=== 2. 在线 Prompt A/B 对比实验 ===")
    if not os.getenv("LLM_API_KEY"):
        print("未检测到 LLM_API_KEY，请先配置 .env 后再运行在线对比。")
    else:
        try:
            eval_results = run_ab_comparison(ALL_PROMPT_TEMPLATES, SAMPLE_PAPERS)
            print_comparison_table(eval_results)
        except NotImplementedError as exc:
            print(f"[待实现] {exc}")
