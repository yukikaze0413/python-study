"""Day 38 动手练习：论文摘要 Prompt A/B 质量对比实验。

运行方式：
    python exercise.py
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
    """对论文摘要输出执行启发式规则检查。

    检查维度：
    - section_hit_count: 命中 REQUIRED_SECTIONS 中多少个标题
    - all_sections_present: 是否全部 5 个标题都存在
    - has_missing_notice: 输出中是否包含“原文未提及”（用于检验样本 2 的防幻觉表现）
    - char_length: 输出总字符数
    """
    # TODO: 统计 REQUIRED_SECTIONS 在 output 中的出现数量，并检查“原文未提及”与字符长度。
    raise NotImplementedError("请实现 evaluate_summary()")


def run_ab_comparison(
    templates: list[PromptTemplate],
    papers: dict[str, str],
) -> list[EvalResult]:
    """用固定模型与低温度（temperature=0.1）对所有 Prompt 版本执行 A/B 对比。"""
    # TODO:
    # 1. 从环境变量初始化 OpenAI 客户端（或直接导入你在 Day 37 完成的 LLMClient！）。
    # 2. 对 papers 中的每篇论文、templates 中的每个模板：
    #    - 调用 template.render(paper_text=paper_text) 生成 messages
    #    - 发送请求（保持 model 和 temperature=0.1 一致，确保公平对比）
    #    - 调用 evaluate_summary() 评分并组装 EvalResult
    # 3. 返回全部 EvalResult 列表。
    _ = (OpenAI, os.getenv, time.perf_counter)
    raise NotImplementedError("请实现 run_ab_comparison()")


def print_comparison_table(results: list[EvalResult]) -> None:
    """以整齐的表格形式打印 A/B 对比结果。"""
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
