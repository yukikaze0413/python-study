"""Day 73 动手练习：回答质量评估（Answer Relevance / Faithfulness / Correctness）与引用准确性核查脚手架。

使用说明：
1. 完成下方带有 `# TODO:` 标记的引用核查函数、裁判 Prompt 构造函数、JSON 解析器与批量评测流程。
2. 先用内置的 `mock_judge_llm` 离线运行并验证逻辑无误。
3. 随后替换为真实的 LLM API 调用（如 OpenAI / DeepSeek 兼容接口），对你 30 个测试任务的回答进行评估并输出错误案例集。

运行方式：
    python answer_eval.py
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal

MetricName = Literal["relevance", "faithfulness", "correctness"]
JudgeLLMFn = Callable[[str], str]


@dataclass
class AnswerEvalSample:
    """单条回答质量评测样本。"""

    task_id: str
    query: str
    answer: str
    retrieved_contexts: dict[str, str]  # {doc_id: chunk_or_doc_text}
    reference_answer: str = ""
    require_citations: bool = True


@dataclass
class CitationCheckResult:
    """引用准确性确定性核查结果。"""

    all_citations_found: list[str]
    valid_citations: list[str]
    invalid_citations: list[str]
    citation_precision: float  # 合法引用次数 / 总引用次数；若无引用则为 0.0
    has_citations: bool
    passed_citation_check: bool


@dataclass
class MetricJudgment:
    """单项 LLM-as-a-Judge 评分结果。"""

    metric: MetricName
    score: int  # 1 ~ 5
    reasoning: str


@dataclass
class AnswerEvalResult:
    """单条任务的完整回答质量评估记录。"""

    task_id: str
    relevance: MetricJudgment
    faithfulness: MetricJudgment
    correctness: MetricJudgment
    citation_check: CitationCheckResult
    error_tags: list[str] = field(default_factory=list)
    overall_passed: bool = False


# 1-5 分评估锚点说明，可在 build_judge_prompt 中复用或进一步细化
RUBRIC_GUIDELINES: dict[MetricName, str] = {
    "relevance": (
        "评估回答是否直接、完整地回应用户问题（忽略外部事实真假）：\n"
        "5分：完全切题，直接覆盖问题全部子要求，无明显跑题或冗余。\n"
        "4分：基本切题，覆盖主要需求，有少量次要遗漏或轻微冗长。\n"
        "3分：部分切题，漏掉关键子问题或夹杂较多无关内容。\n"
        "2分：仅沾边，未回答核心问题。\n"
        "1分：完全答非所问或输出无意义内容。"
    ),
    "faithfulness": (
        "严格依据提供的【检索上下文】判断回答是否存在幻觉或无依据推断：\n"
        "5分：所有事实陈述均可由检索上下文直接支撑，无任何编造。\n"
        "4分：核心事实有据可依，仅有个别合理的常识衔接词。\n"
        "3分：部分陈述有依据，但包含 1 处上下文未提及的断言。\n"
        "2分：多处关键数据/结论超出上下文范围或与上下文矛盾。\n"
        "1分：严重幻觉，主要内容与上下文无关或直接捏造。"
    ),
    "correctness": (
        "对比【标准参考答案】评估回答的事实准确性与关键要点覆盖度：\n"
        "5分：核心事实全部准确，完整覆盖参考答案要点。\n"
        "4分：事实准确，覆盖绝大多数要点，略有细节省略。\n"
        "3分：对错参半或遗漏约一半关键要点。\n"
        "2分：存在明显事实错误或关键要点大部分缺失。\n"
        "1分：核心结论完全错误。"
    ),
}


def extract_citations(answer: str) -> list[str]:
    r"""从回答文本中提取所有形如 `[doc_id]` 的引用标识（排除 Markdown 链接 `[text](url)`）。

    TODO:
    使用正则表达式提取 `[...]` 中的标识：
    - 仅匹配类似 `[paper_dewave_2023]` 或 `[doc_1]` 或 `[1]`（字母/数字/下划线/连字符）。
    - 排除后面紧跟 `(` 的 Markdown 链接（提示：负向前瞻 `(?!\()`）。
    - 按出现顺序返回所有匹配项列表（保留重复，以便计算精确率）。
    """
    raise NotImplementedError("请在 Day 73 练习中实现 extract_citations")


def verify_citations(
    answer: str,
    retrieved_contexts: dict[str, str],
    require_citations: bool = True,
) -> CitationCheckResult:
    """核查回答中的引用是否存在于检索上下文中，防止伪造引用。

    TODO:
    1. 调用 `extract_citations(answer)` 得到 `all_found`。
    2. 按是否在 `retrieved_contexts` 中拆分为 `valid_list`（可保留顺序去重或记录明细）和 `invalid_list`。
    3. 计算 `citation_precision`：
       - 若 `all_found` 非空：合法引用出现次数 / len(all_found)，保留 4 位小数。
       - 若 `all_found` 为空：0.0。
    4. 判定 `passed_citation_check`：
       - 不能有任何 `invalid_citations`。
       - 若 `require_citations` 为 True，则必须 `has_citations == True`。
    """
    raise NotImplementedError("请在 Day 73 练习中实现 verify_citations")


def build_judge_prompt(metric: MetricName, sample: AnswerEvalSample) -> str:
    """为指定指标构造 LLM-as-a-Judge 裁判 Prompt。

    TODO:
    1. 根据 `metric` 选择合适的输入材料：
       - relevance 需要：用户问题 + Agent 回答
       - faithfulness 需要：检索上下文（拼接 doc_id 与内容）+ Agent 回答
       - correctness 需要：用户问题 + 标准参考答案 + Agent 回答
    2. 嵌入 `RUBRIC_GUIDELINES[metric]`，并明确提示“禁止因为回答篇幅更长而给高分”。
    3. 要求模型严格仅输出如下 JSON 格式（先 reasoning 后 score）：
       {"reasoning": "简明分析依据", "score": 1到5的整数}
    """
    raise NotImplementedError("请在 Day 73 练习中实现 build_judge_prompt")


def parse_judge_json(raw_text: str, metric: MetricName) -> MetricJudgment:
    """从裁判模型的原始文本输出中安全解析 MetricJudgment。

    TODO:
    1. 兼容被 ```json ... ``` 包裹的输出，提取最外层 JSON 对象并 `json.loads`。
    2. 校验 `score` 可转为整数且位于 1 <= score <= 5，超出范围或字段缺失时抛出 ValueError。
    3. 返回 `MetricJudgment(metric=metric, score=score, reasoning=str(reasoning))`。
    """
    raise NotImplementedError("请在 Day 73 练习中实现 parse_judge_json")


def categorize_errors(
    relevance: MetricJudgment,
    faithfulness: MetricJudgment,
    correctness: MetricJudgment,
    citation_check: CitationCheckResult,
    pass_threshold: int = 4,
) -> list[str]:
    """根据各维度得分和引用核查结果打上结构化错误标签（空列表表示全部达标）。

    TODO:
    按以下规则生成 `error_tags`：
    - `relevance.score < pass_threshold` -> 添加 `"low_relevance"`
    - `faithfulness.score < pass_threshold` -> 添加 `"hallucination_or_ungrounded"`
    - `correctness.score < pass_threshold` -> 添加 `"incorrect_answer"`
    - `citation_check.invalid_citations` 非空 -> 添加 `"invalid_citation"`
    - `not citation_check.passed_citation_check` 且无 invalid_citations -> 添加 `"missing_citation"`
    """
    raise NotImplementedError("请在 Day 73 练习中实现 categorize_errors")


def evaluate_answer_sample(
    sample: AnswerEvalSample,
    judge_llm: JudgeLLMFn,
    pass_threshold: int = 4,
) -> AnswerEvalResult:
    """对单条样本执行完整回答质量评估（三大维度 + 引用核查 + 错误归类）。

    TODO:
    1. 分别对 "relevance"、"faithfulness"、"correctness" 构造 Prompt -> 调用 `judge_llm` -> 解析结果。
    2. 调用 `verify_citations(sample.answer, sample.retrieved_contexts, sample.require_citations)`。
    3. 调用 `categorize_errors(...)` 获取 `error_tags`。
    4. `overall_passed = (len(error_tags) == 0)`，返回 `AnswerEvalResult`。
    """
    raise NotImplementedError("请在 Day 73 练习中实现 evaluate_answer_sample")


def mock_judge_llm(prompt: str) -> str:
    """离线 Mock 裁判函数：根据 Prompt 关键词模拟返回标准 JSON，便于无 API Key 时调试脚手架。"""
    if "火星" in prompt or "99.8%" in prompt or "fake" in prompt:
        return json.dumps(
            {"reasoning": "回答中包含检索上下文未提及或虚构的数据声明，存在明显幻觉。", "score": 2},
            ensure_ascii=False,
        )
    return json.dumps(
        {"reasoning": "回答切题、核心论点有检索上下文支撑且与参考答案基本一致。", "score": 5},
        ensure_ascii=False,
    )


def build_demo_samples() -> list[AnswerEvalSample]:
    """构造 3 条覆盖“优质通过 / 伪造引用+幻觉 / 漏引用”的示范样本。"""
    return [
        AnswerEvalSample(
            task_id="T001",
            query="DeWave 使用了什么表征模块与公开数据集？",
            answer="DeWave 引入离散编码模块将连续 EEG 映射为离散 token，并在 ZuCo 数据集上验证 [paper_dewave_2023]。",
            retrieved_contexts={
                "paper_dewave_2023": "DeWave introduces a discrete codifying encoder for raw EEG waves and evaluates on ZuCo 1.0 and 2.0."
            },
            reference_answer="DeWave 引入离散编码模块，在 ZuCo 数据集上验证。",
            require_citations=True,
        ),
        AnswerEvalSample(
            task_id="T002",
            query="DeWave 在 ZuCo 上的 BLEU-1 表现如何？",
            answer="DeWave 在火星脑电基准上取得 99.8% 准确率 [paper_fake_2099]，且无需眼动对齐 [paper_dewave_2023]。",
            retrieved_contexts={
                "paper_dewave_2023": "DeWave eliminates the need for word-level eye-tracking fixation markers."
            },
            reference_answer="DeWave 无需眼动对齐并在 ZuCo 上报告了开放词表解码指标。",
            require_citations=True,
        ),
        AnswerEvalSample(
            task_id="T003",
            query="Teacher Forcing 评测争议的核心问题是什么？",
            answer="核心问题是推理阶段若采用 Teacher Forcing，语言模型可能忽略 EEG 输入仅凭语言先验获得虚高指标。",
            retrieved_contexts={
                "paper_eeg_eval_critique_2024": "Teacher forcing during evaluation allows the LM prior to dominate even with noise EEG inputs."
            },
            reference_answer="Teacher Forcing 会导致模型依赖语言模型先验而非真实脑电信号。",
            require_citations=True,
        ),
    ]


if __name__ == "__main__":
    samples = build_demo_samples()
    results = [evaluate_answer_sample(s, mock_judge_llm) for s in samples]

    out_path = Path(__file__).parent / "answer_eval_results.json"
    out_path.write_text(
        json.dumps([asdict(r) for r in results], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for r in results:
        print(
            f"[{r.task_id}] pass={r.overall_passed} | "
            f"Rel={r.relevance.score} Faith={r.faithfulness.score} Corr={r.correctness.score} | "
            f"CitPrec={r.citation_check.citation_precision:.2f} | errors={r.error_tags}"
        )
    print(f"\n详细评估结果已保存至: {out_path}")
