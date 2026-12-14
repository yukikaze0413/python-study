r"""Day 60（第 12 周）动手练习：Research Agent 引用溯源与幻觉引用校验器脚手架。

学习目标 / 业务背景：
    即使在 Prompt 中反复强调“必须如实引用”，LLM 在撰写长篇研究综述时仍常出现三类致命可信度问题：
    1. 幻觉引用（Hallucinated Citations）：编造上下文中根本不存在的来源编号（如 `[S9]`）；
    2. 无依据关键结论（Unsupported Claims）：给出强断言或具体指标数字却不附带任何有效来源；
    3. 数值张冠李戴（Metric Attribution Mismatch）：将来源 S2 的指标 `41.35%` 错误标成 `[S1]`。
    本练习构建一套确定性、零额外 LLM 成本的后置引用核验器（Verifier）与规范化 References 生成器，
    作为 Research Agent 输出前的最后一道质量闸门。

前置依赖与运行方式：
    1. 依赖：仅使用 Python 3.10+ 标准库（`re`、`dataclasses`），无需安装第三方包。
    2. 在 Windows PowerShell 中运行自测：
       python .\week12-research-agent-capstone\day60-workflow-citations-polish\citation_verifier.py
       # 或进入本文件所在目录后运行：
       python .\citation_verifier.py

任务清单（按顺序完成 4 处 TODO）：
    1. extract_citation_ids     —— 提取并按首次出现顺序去重所有引用编号（兼容 [S1][S2] 与 [S1, S2]）
    2. split_claim_sentences    —— 截断参考文献区、清洗 Markdown 结构并准确分句（不误切小数点！）
    3. verify_report_citations  —— 执行三级引用溯源校验（幻觉 ID / 无依据断言 / 数值张冠李戴）
    4. format_reference_section —— 按引用顺序生成规范化的 `## 参考文献（References）` Markdown 区块

核心工具与函数参数速查（API Reference）：
    1. re.compile(pattern: str, flags: int = 0) -> re.Pattern
       - 本文件已预编译的 3 个核心正则详解:
         * `CITATION_BLOCK_RE = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*)\]")`
           匹配方括号引用块 `[S1]` 或 `[S1, S2]`；外层 `(...)` 是捕获组，内层 `(?:...)` 是非捕获组，
           因此 `findall()` 会直接返回括号里的内容（如 `"S1"` 或 `"S1, S2"`）。
         * `SINGLE_ID_RE = re.compile(r"S\d+")`
           从捕获出的引用块字符串中提取单个 ID（如 `["S1", "S2"]`）。
         * `METRIC_NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?%|\b\d+\.\d+\b")`
           提取句子中的关键数值指标：匹配百分数（如 `"40.1%"`、`"92%"`）或小数（如 `"0.78"`、`"41.35"`），
           避免误把普通年份或序号当成指标。

    2. Pattern.findall(string: str) -> list[str]
       - 作用: 返回字符串中所有非重叠匹配组成的列表（按从左到右出现顺序）。
       - 注意事项: 当正则包含 1 个捕获组时返回该捕获组字符串列表；无捕获组时返回完整匹配字符串列表。

    3. re.sub(pattern: str, repl: str, string: str, count: int = 0, flags: int = 0) -> str
       - 作用: 将正则匹配到的子串替换为 `repl`。
       - 典型用法: 去除行首无序/有序 Markdown 列表前缀：
         `re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", line)`。

    4. re.split(pattern: str, string: str, maxsplit: int = 0, flags: int = 0) -> list[str]
       - 作用: 按正则分隔符切分字符串。
       - 关键防踩坑提示（小数点保护）:
         如果直接写 `re.split(r"[。！？；.!?]+", text)`，会把 `"40.1%"`、`41.35%` 中的英文小数点 `.` 切开！
         推荐使用环视断言区分英文句号与小数点：
         `re.split(r"[。！？；!?]+|(?<!\d)\.(?!\d)", text)`
         （`(?<!\d)` 表示前面不是数字，`(?!\d)` 表示后面不是数字，从而完美保护 `40.1%`、`0.78`）。

    5. dict.fromkeys(iterable) -> dict
       - 作用: Python 3.7+ 中字典保持插入顺序，`list(dict.fromkeys(seq))` 是最简洁的保序去重写法。

    6. str.splitlines(keepends: bool = False) -> list[str]
       - 作用: 跨平台按行切分字符串（自动兼容 Windows `\r\n` 与 Unix `\n`）。

    7. dataclasses.dataclass(frozen=True)
       - 作用: 将 `EvidenceSource` 声明为不可变值对象，防止校验过程中误修改原始检索证据。
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re


@dataclass(frozen=True)
class EvidenceSource:
    """单条可供引用的检索证据（来自本地论文 RAG 或外部工具）。"""

    source_id: str  # 如 "S1", "S2"
    title: str
    content: str
    origin: str  # 如 "local_rag" / "arxiv" / "web"
    location: str = ""  # 如 "AAAI 2022, p.4" 或 URL


@dataclass
class CitationVerificationReport:
    """引用核验报告数据结构。"""

    used_valid_ids: list[str]
    hallucinated_ids: list[str]
    unsupported_claims: list[str]
    mismatched_claims: list[str]
    total_claim_sentences: int
    cited_claim_sentences: int
    citation_coverage: float
    is_trustworthy: bool
    warnings: list[str] = field(default_factory=list)


# 提示：可使用以下正则辅助匹配 [S1] 或 [S1, S2] 以及百分数/小数指标
CITATION_BLOCK_RE = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*)\]")
SINGLE_ID_RE = re.compile(r"S\d+")
METRIC_NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?%|\b\d+\.\d+\b")


def extract_citation_ids(text: str) -> list[str]:
    """按首次出现顺序提取文本中所有去重后的引用 ID（如 ['S1', 'S2']）。

    Args:
        text (str): 任意报告正文、段落或单个陈述句字符串。

    Returns:
        list[str]: 按首次出现顺序去重后的引用 ID 列表（如 `["S1", "S2"]`）；
            若文本中不包含合法格式的引用标记，返回空列表 `[]`。

    Raises:
        无。

    实现步骤与边界条件:
        1. 使用 `CITATION_BLOCK_RE.findall(text)` 依次找出所有引用块内部字符串
           （例如 `"[S1][S2, S1]"` 会匹配出 `["S1", "S2, S1"]`）。
        2. 对每个引用块调用 `SINGLE_ID_RE.findall(block)` 拆出单个编号（如 `"S1"`, `"S2"`, `"S1"`）。
        3. 使用 `seen: set[str]` 或 `list(dict.fromkeys(...))` 按首次出现顺序去重并返回。
        4. 边界用例：需同时兼容 `[S1][S2]`、`[S1, S2]`、`[S1,  S2]`；不应误提取不带方括号的普通文本 `S1`
           或 `[Figure 1]` 等非 `S+数字` 标注。
    """
    # TODO: 使用 CITATION_BLOCK_RE 和 SINGLE_ID_RE 提取并按顺序去重
    raise NotImplementedError("请实现 extract_citation_ids")


def split_claim_sentences(report_markdown: str) -> list[str]:
    r"""从 Markdown 报告正文中提取需要核验的陈述句。

    Args:
        report_markdown (str): Synthesizer 生成的完整 Markdown 格式研究报告。

    Returns:
        list[str]: 经过标题/分隔线/参考文献区过滤与列表前缀清洗后，长度 `>= 15` 的陈述句列表。

    Raises:
        无。

    实现步骤与边界条件:
        1. 按行遍历 `report_markdown.splitlines()`，先做 `line = raw_line.strip()`：
           - 若遇到参考文献二级标题（如 `line.lower().startswith("## references")` 或
             `line.startswith("## 参考文献")`，也可兼容任意大小写与全角括号后缀），立刻 `break` 停止解析后续内容。
           - 忽略空行、以 `#` 开头的标题行、以 `---` 开头的分隔线。
           - 使用 `re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", line)` 剥离无序/有序列表前缀。
        2. 对清洗后的正文行按中英文句末标点切分：
           - **重要防踩坑**：切勿直接把 `40.1%`、`41.35%` 中的小数点当成英文句号切碎！
             推荐使用 `re.split(r"[。！？；!?]+|(?<!\d)\.(?!\d)", cleaned_line)`。
        3. 对每个切分片段执行 `.strip()`，仅保留 `len(sent) >= 15` 的句子并按原文顺序返回。
    """
    # TODO: 实现 Markdown 正文清洗与分句逻辑
    raise NotImplementedError("请实现 split_claim_sentences")


def verify_report_citations(
    report_markdown: str,
    sources: list[EvidenceSource],
    *,
    min_coverage: float = 0.75,
) -> CitationVerificationReport:
    """对研究报告执行三级引用溯源校验。

    Args:
        report_markdown (str): 待核验的 Markdown 格式研究报告。
        sources (list[EvidenceSource]): 本次检索阶段提供给 LLM 的全部有效证据源列表。
        min_coverage (float, optional): 可信报告要求的最低引用覆盖率阈值（范围 `[0.0, 1.0]`），默认 `0.75`。

    Returns:
        CitationVerificationReport: 结构化核验报告，包含：
            - `used_valid_ids`: 正文中实际引用到且存在于 `sources` 的合法 ID（保序去重）；
            - `hallucinated_ids`: 正文中引用到但不存在于 `sources` 的幻觉 ID（保序去重）；
            - `unsupported_claims`: 缺少合法引用的关键陈述句列表；
            - `mismatched_claims`: 含数值指标但未出现在其引用源原文中的疑似张冠李戴句子列表；
            - `total_claim_sentences` / `cited_claim_sentences` / `citation_coverage`;
            - `is_trustworthy`: 综合可信度布尔判定；
            - `warnings`: 面向日志/前端展示的告警说明列表。

    Raises:
        无。

    实现步骤与边界条件:
        1. 构建有效证据映射 `source_map = {s.source_id: s for s in sources}`。
        2. 提取正文部分（先截断 `## 参考文献` / `## References` 之后的区段，避免把参考文献列表本身算作正文引用），
           调用 `extract_citation_ids(body_text)`，拆分出 `used_valid_ids` 与 `hallucinated_ids`。
        3. 调用 `claims = split_claim_sentences(report_markdown)` 获取全部待核验陈述句，逐句检查：
           - 提取该句所有引用 `sent_ids = extract_citation_ids(sent)`，筛选合法引用
             `valid_sent_ids = [cid for cid in sent_ids if cid in source_map]`。
           - 若 `valid_sent_ids` 非空：`cited_claim_sentences += 1`。
             随后提取该句数值指标 `metrics = METRIC_NUMBER_RE.findall(sent)`；若 `metrics` 非空，
             检查是否每个 `m` 至少出现在 `[source_map[cid].content for cid in valid_sent_ids]` 的某一条原文中；
             若存在任何未命中的数值，则将该句加入 `mismatched_claims`。
           - 若 `valid_sent_ids` 为空（无引用或全为幻觉引用）：
             若该句包含数字/指标（`bool(METRIC_NUMBER_RE.search(sent))` 或 `any(ch.isdigit() for ch in sent)`）
             或长度 `>= 25`，则记入 `unsupported_claims`。
        4. 计算 `citation_coverage = cited_claim_sentences / total_claim_sentences`（分母为 `0` 时置为 `0.0`，避免除零异常）。
        5. 汇总 `warnings`（如存在幻觉 ID、张冠李戴、无依据结论或覆盖率低于阈值时分别添加说明）。
        6. `is_trustworthy` 为 `True` 当且仅当同时满足 4 项条件：
           `total_claim_sentences > 0`、`len(hallucinated_ids) == 0`、
           `len(mismatched_claims) == 0`、`citation_coverage >= min_coverage`。
    """
    # TODO: 实现完整的三级引用校验逻辑并返回 CitationVerificationReport
    raise NotImplementedError("请实现 verify_report_citations")


def format_reference_section(
    used_valid_ids: list[str],
    sources: list[EvidenceSource],
    *,
    snippet_max_chars: int = 120,
) -> str:
    """按引用顺序格式化文末 `## 参考文献（References）` Markdown 区块。

    Args:
        used_valid_ids (list[str]): 报告正文实际使用且合法的引用 ID 列表（决定输出顺序）。
        sources (list[EvidenceSource]): 全部候选证据源列表，用于按 `source_id` 查找标题、出处与原文。
        snippet_max_chars (int, optional): 每条参考文献原文摘录的最大字符数，默认 `120`。

    Returns:
        str: 格式化好的 Markdown 文本，示例：
            ## 参考文献（References）
            - **[S1]** Open Vocabulary EEG-to-Text Decoding (`local_rag` | AAAI 2022, p.4)
              > 原文摘录：We propose a framework...

    Raises:
        无。

    实现步骤与边界条件:
        1. 构建 `source_map = {s.source_id: s for s in sources}`，按 `used_valid_ids` 顺序过滤出有效条目。
        2. 边界条件：若 `used_valid_ids` 为空或没有任何 ID 命中 `source_map`，返回包含
           `"## 参考文献（References）"` 标题及友好提示文案（如 `"暂无有效可追溯引用来源。"`）的字符串。
        3. 格式化每条来源：
           - 来源标注：若 `src.location` 非空则格式化为 `` (`{src.origin}` | {src.location}) ``，
             若 `src.location` 为空则仅展示 `` (`{src.origin}`) ``，避免出现多余竖线。
           - 原文摘录：先用 `" ".join(src.content.split())` 压缩内部换行与多余空格；
             若长度超过 `snippet_max_chars`，截断至 `snippet_max_chars` 并拼接 `"..."`。
        4. 将标题与所有条目按换行拼接并返回。
    """
    # TODO: 根据 used_valid_ids 顺序查找对应 EvidenceSource，拼接 Markdown 文本
    # 提示: 若 content 超过 snippet_max_chars，则截断并加上 "..."；若无有效引用则返回提示文案
    raise NotImplementedError("请实现 format_reference_section")


if __name__ == "__main__":
    sample_sources = [
        EvidenceSource(
            source_id="S1",
            title="Open Vocabulary EEG-to-Text Decoding and Zero-Shot Sentiment Classification",
            content="We feed word-level EEG features into a pretrained BART model and reach 40.1% BLEU-1 on the ZuCo dataset.",
            origin="local_rag",
            location="AAAI 2022, p.4",
        ),
        EvidenceSource(
            source_id="S2",
            title="DeWave: Discrete EEG Waves Encoding for Brain Dynamics to Text Translation",
            content="DeWave introduces discrete codex encoding to decode raw EEG without eye-tracking markers, achieving 41.35% BLEU-1 on ZuCo.",
            origin="arxiv",
            location="NeurIPS 2023, p.6",
        ),
    ]

    # 案例 1：高质量、可追溯报告
    good_report = """# 基于预训练语言模型的 EEG Semantic Decoding 研究进展

## 核心方法对比
- 早期代表工作将词级 EEG 特征映射到预训练 BART 语言模型，在 ZuCo 数据集上实现了 40.1% BLEU-1 [S1]。
- 后续的 DeWave 引入离散编码本（Discrete Codex），在无需眼动对齐的条件下解码原始脑电波，BLEU-1 提升至 41.35% [S2]。
- 综合两类方法，预训练语言模型显著提升了开放词表下的脑电语义生成流畅度 [S1, S2]。
"""
    good_res = verify_report_citations(good_report, sample_sources)
    assert good_res.is_trustworthy is True, f"高质量报告应通过校验: {good_res}"
    assert good_res.used_valid_ids == ["S1", "S2"]
    assert good_res.hallucinated_ids == []
    print("[PASS] 高质量报告校验通过，覆盖率:", f"{good_res.citation_coverage:.0%}")

    # 案例 2：包含幻觉引用 [S9] + 数值张冠李戴（把 41.35% 标给 [S1]）+ 无依据断言
    bad_report = """# 有缺陷的研究报告
- 某未验证方法声称把 EEG 解码准确率提升到了 92.5%，彻底解决了跨被试泛化难题。
- 文献指出早期 BART 架构在 ZuCo 上实现了 41.35% 的 BLEU-1 指标 [S1]。
- 最新未公开工作提出了端到端脑电大模型 [S9]。
"""
    bad_res = verify_report_citations(bad_report, sample_sources)
    assert bad_res.is_trustworthy is False
    assert "S9" in bad_res.hallucinated_ids, "应检测到幻觉引用 S9"
    assert len(bad_res.unsupported_claims) >= 1, "应检测到无依据的 92.5% 断言"
    assert len(bad_res.mismatched_claims) >= 1, "应检测到将 41.35% 错误归因给 S1"
    print("[PASS] 幻觉引用与张冠李戴对抗测试通过")

    # 案例 3：参考文献格式化
    ref_md = format_reference_section(good_res.used_valid_ids, sample_sources)
    assert "## 参考文献" in ref_md and "[S1]" in ref_md and "[S2]" in ref_md
    print("[PASS] 参考文献区块格式化通过\n")
    print(ref_md)
