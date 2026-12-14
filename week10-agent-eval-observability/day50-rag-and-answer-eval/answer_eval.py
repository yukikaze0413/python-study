r"""Day 50（第 10 周）动手练习：回答质量评估（Answer Relevance / Faithfulness / Correctness）与引用准确性核查脚手架。

学习目标 / 业务背景：
    即使 RAG 成功召回了正确论文，LLM 仍可能答非所问、产生事实幻觉（编造上下文没有的数据）或
    伪造论文引用编号。本练习采用“确定性规则核查 + LLM-as-a-Judge 结构化打分”双轨方案：
    用正则和集合精确拦截伪造引用与漏引用，用带 1–5 分锚点（Rubric）的裁判 Prompt 评估回答的
    相关性、忠实度与正确性，并自动给失败样本打上结构化错误标签。

前置依赖与运行方式：
    - 依赖：离线调试仅需 Python 标准库（Python 3.10+）；接入真实裁判模型时按需安装 `openai`（`pip install openai`）。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week10-agent-eval-observability\day50-rag-and-answer-eval"
      python answer_eval.py
      ```

任务清单（按推荐实现顺序）：
    1. `extract_citations(answer)`：用正则提取 `[doc_id]` 引用标识，同时排除 Markdown 链接 `[text](url)`。
    2. `verify_citations(answer, retrieved_contexts, require_citations=True)`：核查引用是否均出自检索上下文并计算精确率。
    3. `build_judge_prompt(metric, sample)`：针对三大维度组装含 Rubric 锚点与反冗长偏见指令的裁判 Prompt。
    4. `parse_judge_json(raw_text, metric)`：兼容 Markdown 代码块包裹，安全解析并校验 1–5 分整数结果。
    5. `categorize_errors(relevance, faithfulness, correctness, citation_check, pass_threshold=4)`：输出结构化错误标签列表。
    6. `evaluate_answer_sample(sample, judge_llm, pass_threshold=4)`：串联三维度打分、引用核查与总通过判定。

核心工具与函数参数速查（API Reference）：
    1. `re.findall(pattern: str, string: str, flags: int = 0) -> list[Any]`
       - 参数：`pattern` 正则表达式（必须使用原始字符串 `r"..."`）；`string` 待扫描回答文本。
       - 返回：当正则含 1 个捕获组 `(...)` 时，直接返回所有匹配到的捕获组字符串列表（保持出现顺序与重复次数）。
       - 关键语法：字符集 `[A-Za-z0-9_-]+` 匹配文档 ID；负向前瞻 `(?!\()` 排除紧跟左括号的 Markdown 链接 `[text](url)`。
    2. `re.search(pattern: str, string: str, flags: int = 0) -> re.Match[str] | None`
       - 参数：`flags=re.DOTALL` 允许 `.` 匹配换行符，适合从多行文本或 ```` ```json ... ``` ```` 中提取最外层 `{...}`。
       - 返回：`Match` 对象（用 `match.group(0)` 或 `match.group(1)` 取内容）或 `None`。
    3. `json.loads(s: str) -> Any`
       - 参数：`s` 为纯 JSON 对象字符串。
       - 返回：解析后的 `dict`（预期含 `"reasoning"` 和 `"score"` 键）。
       - 异常：若模型输出包含多余前后缀或非法 JSON（如单引号、尾逗号），会抛出 `json.JSONDecodeError`。
    4. `isinstance(obj: Any, class_or_tuple: type | tuple[type, ...]) -> bool`
       - 注意 Python 陷阱：`bool` 是 `int` 的子类（`isinstance(True, int)` 为 `True`）！
         校验 `score` 时若需排除布尔值，务必先判断 `isinstance(score_raw, bool)` 或先检查非 `bool` 再转 `int`。
    5. `round(number: float, ndigits: int = 4) -> float`
       - 用途：将 `citation_precision` 保留 4 位小数。
    6. `dataclasses.asdict(obj: Any) -> dict[str, Any]`
       - 用途：将嵌套 dataclass（`AnswerEvalResult` 内部含 `MetricJudgment` 和 `CitationCheckResult`）递归转为纯字典落盘 JSON。
    7. `typing.Literal["relevance", "faithfulness", "correctness"]` & `typing.Callable[[str], str]`
       - 用途：限定指标名合法字面量集合，以及抽象可替换的裁判模型函数签名（`mock_judge_llm` / 真实 LLM 包装函数）。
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
    r"""从回答文本中提取所有形如 `[doc_id]` 的引用标识，排除 Markdown 链接 `[text](url)`。

    Args:
        answer (str): Agent 生成的原始回答文本。

    Returns:
        list[str]: 按出现顺序返回所有匹配到的引用 ID（不含外层方括号 `[]`），保留重复出现，
            以便后续按出现次数计算 `citation_precision`。例如：
            `"见 [paper_dewave_2023] 与 [1]，详见 [论文主页](https://example.com)"`
            -> 返回 `["paper_dewave_2023", "1"]`。

    Raises:
        无。

    实现步骤与边界条件:
        1. 使用 `re.findall(r"\[([A-Za-z0-9_-]+)\](?!\()", answer)` 提取引用内容。
        2. 仅匹配字母、数字、下划线或连字符组成的标识，自动忽略中文注释方括号（如 `[注：...]`）。
        3. 负向前瞻 `(?!\()` 确保 `[doc_1](https://...)` 这类 Markdown 超链接不会被误当成论文引用。
        4. 边界：回答为空或不包含任何引用时返回 `[]`。
    """
    # TODO: 使用正则 re.findall 提取合法引用 ID 并排除 Markdown 链接
    raise NotImplementedError("请在 Day 50 练习中实现 extract_citations")


def verify_citations(
    answer: str,
    retrieved_contexts: dict[str, str],
    require_citations: bool = True,
) -> CitationCheckResult:
    """核查回答中的引用是否存在于检索上下文中，防止伪造引用与漏引用。

    Args:
        answer (str): Agent 生成的回答文本。
        retrieved_contexts (dict[str, str]): 本次实际检索到的文档上下文映射 `{doc_id: text}`。
        require_citations (bool, optional): 当前任务是否强制要求回答包含来源引用，默认 `True`。

    Returns:
        CitationCheckResult: 结构化引用核查结果，包含：
            - `all_citations_found`: 提取到的全部引用 ID 列表（含重复）。
            - `valid_citations`: 存在于 `retrieved_contexts` 中的引用 ID 列表。
            - `invalid_citations`: 不存在于 `retrieved_contexts` 中的伪造/越界引用 ID 列表。
            - `citation_precision`: 合法引用次数 / 总引用次数（保留 4 位小数；无引用时为 `0.0`）。
            - `has_citations`: `len(all_citations_found) > 0`。
            - `passed_citation_check`: 是否通过引用核查。

    Raises:
        无。

    实现步骤与边界条件:
        1. 调用 `all_found = extract_citations(answer)`。
        2. 遍历 `all_found`，根据 `cid in retrieved_contexts` 分别归入 `valid_citations` 与 `invalid_citations`。
        3. 计算 `citation_precision = round(len(valid_citations) / len(all_found), 4)`（若 `all_found` 为空则为 `0.0`）。
        4. `has_citations = bool(all_found)`。
        5. `passed_citation_check` 判定：
           - 若存在任何 `invalid_citations`，必为 `False`（即使 `require_citations=False`，也不允许伪造引用！）；
           - 否则，若 `require_citations` 为 `True` 则要求 `has_citations` 为 `True`；若 `require_citations` 为 `False` 则为 `True`。
    """
    # TODO: 实现引用存在性校验、精确率计算与通过判定
    raise NotImplementedError("请在 Day 50 练习中实现 verify_citations")


def build_judge_prompt(metric: MetricName, sample: AnswerEvalSample) -> str:
    """为指定评估维度构造标准化的 LLM-as-a-Judge 裁判 Prompt。

    Args:
        metric (MetricName): 待评维度，仅允许 `"relevance"`、`"faithfulness"`、`"correctness"`。
        sample (AnswerEvalSample): 包含用户问题、Agent 回答、检索上下文与标准参考答案的样本对象。

    Returns:
        str: 可直接发送给裁判 LLM 的完整 Prompt 字符串。

    Raises:
        ValueError: 若传入不在 `RUBRIC_GUIDELINES` 中的非法 `metric`，建议抛出 `ValueError`。

    实现步骤与边界条件:
        1. 校验 `metric in RUBRIC_GUIDELINES`。
        2. 按评估维度精准裁剪输入材料，避免无关信息干扰裁判：
           - `"relevance"`：提供【用户问题】+【Agent 回答】；
           - `"faithfulness"`：提供【检索上下文】（将 `sample.retrieved_contexts` 按 `[doc_id]: content` 拼接，为空时显式写“无检索上下文”）+【Agent 回答】；
           - `"correctness"`：提供【用户问题】+【标准参考答案】+【Agent 回答】。
        3. 嵌入 `RUBRIC_GUIDELINES[metric]`，并显式强调反偏见原则（如“禁止仅因为回答篇幅更长或语气自信而给高分”）。
        4. 要求模型严格仅输出合法 JSON（先 `reasoning` 后 `score`，鼓励先分析再打分）：
           `{"reasoning": "简明分析依据", "score": 1到5的整数}`。
    """
    # TODO: 按维度构造包含 Rubric 锚点、反冗长提示与严格 JSON 输出要求的裁判 Prompt
    raise NotImplementedError("请在 Day 50 练习中实现 build_judge_prompt")


def parse_judge_json(raw_text: str, metric: MetricName) -> MetricJudgment:
    r"""从裁判模型的原始文本输出中安全解析并校验 MetricJudgment。

    Args:
        raw_text (str): 裁判 LLM 返回的原始文本（可能被 ```` ```json ... ``` ```` 代码块包裹，或前后带少量说明文字）。
        metric (MetricName): 当前解析对应的评估维度名称。

    Returns:
        MetricJudgment: 校验后的评分结果对象（`score` 为 `1 <= score <= 5` 的 `int`，`reasoning` 为 `str`）。

    Raises:
        ValueError: 当无法提取合法 JSON 对象、缺少 `"score"` / `"reasoning"` 字段、`score` 不是有效整数（或为 bool）
            或超出 `1 ~ 5` 范围时抛出。

    实现步骤与边界条件:
        1. 清理首尾空白；若包含代码块或额外文本，可用正则 `re.search(r"\{.*\}", raw_text, flags=re.DOTALL)`
           提取最外层 JSON 对象字符串，未找到则抛出 `ValueError`。
        2. 用 `json.loads(...)` 解析为字典（捕获 `json.JSONDecodeError` 并转为带上下文提示的 `ValueError`），并确认结果是 `dict`。
        3. 校验 `"score"` 与 `"reasoning"` 字段存在；注意排除 `isinstance(raw_score, bool)`，再将 `raw_score` 转为 `int`
           并检查 `1 <= score <= 5`（注意不要静默截断如 `4.8` 或 `6`，应确保为合法整数分）。
        4. 返回 `MetricJudgment(metric=metric, score=score, reasoning=str(data["reasoning"]).strip())`。
    """
    # TODO: 实现兼容 Markdown 代码块的 JSON 提取、反序列化与 1-5 分合法性校验
    raise NotImplementedError("请在 Day 50 练习中实现 parse_judge_json")


def categorize_errors(
    relevance: MetricJudgment,
    faithfulness: MetricJudgment,
    correctness: MetricJudgment,
    citation_check: CitationCheckResult,
    pass_threshold: int = 4,
) -> list[str]:
    """根据三维度得分与引用核查结果，生成结构化错误标签列表。

    Args:
        relevance (MetricJudgment): 相关性评分结果。
        faithfulness (MetricJudgment): 忠实度评分结果。
        correctness (MetricJudgment): 正确性评分结果。
        citation_check (CitationCheckResult): 引用准确性核查结果。
        pass_threshold (int, optional): 单维度达标最低分（含），默认 `4` 分（即 `< 4` 视为不达标）。

    Returns:
        list[str]: 结构化错误标签列表（空列表 `[]` 表示所有维度及引用核查全部达标）。
            可能包含的标签：
            - `"low_relevance"`
            - `"hallucination_or_ungrounded"`
            - `"incorrect_answer"`
            - `"invalid_citation"`
            - `"missing_citation"`

    Raises:
        无。

    实现步骤与边界条件:
        1. 依次检查三项得分是否严格小于 `pass_threshold` 并追加对应标签。
        2. 若 `citation_check.invalid_citations` 非空，追加 `"invalid_citation"`。
        3. 若 `not citation_check.passed_citation_check` 且 `citation_check.invalid_citations` 为空，
           追加 `"missing_citation"`（避免同时存在伪造引用时重复误标为缺失引用）。
    """
    # TODO: 根据各维度得分与引用核查结果生成结构化 error_tags 列表
    raise NotImplementedError("请在 Day 50 练习中实现 categorize_errors")


def evaluate_answer_sample(
    sample: AnswerEvalSample,
    judge_llm: JudgeLLMFn,
    pass_threshold: int = 4,
) -> AnswerEvalResult:
    """对单条样本执行完整回答质量评估（三大维度 + 引用核查 + 错误归类）。

    Args:
        sample (AnswerEvalSample): 待评估的回答样本。
        judge_llm (JudgeLLMFn): 裁判模型调用函数，签名为 `(prompt: str) -> str`（离线可传 `mock_judge_llm`）。
        pass_threshold (int, optional): 各评分维度的合格分数线，默认 `4`。

    Returns:
        AnswerEvalResult: 包含 `relevance`、`faithfulness`、`correctness`、`citation_check`、
            `error_tags` 以及 `overall_passed`（`len(error_tags) == 0`）的完整评估记录。

    Raises:
        ValueError: 若裁判模型返回无法解析的非法 JSON 或越界分数，由 `parse_judge_json` 向上抛出。

    实现步骤与边界条件:
        1. 分别针对 `"relevance"`、`"faithfulness"`、`"correctness"` 执行：
           `prompt = build_judge_prompt(metric, sample)` -> `raw = judge_llm(prompt)` -> `parse_judge_json(raw, metric)`。
        2. 调用 `verify_citations(sample.answer, sample.retrieved_contexts, sample.require_citations)`。
        3. 调用 `categorize_errors(..., pass_threshold=pass_threshold)` 生成 `error_tags`。
        4. 计算 `overall_passed = (len(error_tags) == 0)` 并组装返回 `AnswerEvalResult`。
    """
    # TODO: 串联三大维度 LLM-as-a-Judge 评分、引用核查与错误归类
    raise NotImplementedError("请在 Day 50 练习中实现 evaluate_answer_sample")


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
