"""Day 87 练习：Research Agent 引用溯源与幻觉引用校验器脚手架。

目标：
    对 Synthesizer 生成的带引用研究报告执行自动化后置核验，识别：
    1. 幻觉引用（引用了上下文不存在的编号，如 [S9]）；
    2. 无依据关键结论（尤其是含数据指标但无引用的句子）；
    3. 数值张冠李戴（句子中的指标数值未出现在所引用来源的原文中）；
    4. 规范化生成文末 References 区块。

运行方式：
    python citation_verifier.py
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

    要求：
    - 同时兼容 `[S1][S2]` 和 `[S1, S2]` 两种常见写法。
    - 保留首次出现顺序，且结果不包含重复 ID。
    """
    # TODO: 使用 CITATION_BLOCK_RE 和 SINGLE_ID_RE 提取并按顺序去重
    raise NotImplementedError("请实现 extract_citation_ids")


def split_claim_sentences(report_markdown: str) -> list[str]:
    """从 Markdown 报告正文中提取需要核验的陈述句。

    过滤规则：
    1. 遇到 `## 参考文献` 或 `## References`（不区分大小写）时停止解析后续内容。
    2. 忽略空行、以 `#` 开头的标题行、以 `---` 开头的分隔线。
    3. 去除无序/有序列表前缀（如 `- `、`* `、`1. `）。
    4. 按中英文句末标点（。！？；.!?）切分句子，保留去除空白后长度 >= 15 的句子。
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

    校验逻辑：
    1. 收集所有有效 source_id 映射到 EvidenceSource。
    2. 对全文正文（不含参考文献区）提取所有引用的 ID，区分：
       - used_valid_ids（合法存在）
       - hallucinated_ids（不存在于 sources 中）
    3. 调用 split_claim_sentences() 获取所有陈述句，逐句检查：
       - 提取该句引用的 ID 列表；
       - 若该句包含至少 1 个合法引用 ID，则 cited_claim_sentences += 1；
       - 否则（无引用，或全为幻觉引用），若该句包含数字/指标或长度 >= 25，则记入 unsupported_claims；
       - 数值溯源检查：若该句通过 METRIC_NUMBER_RE 提取出具体数值指标（如 '40.1%'、'0.78'），
         且该句有合法引用 ID，则检查每个提取出的数值是否至少出现在所引用源的 content 中；
         若有数值未在任何被引用源中出现，则将该句记入 mismatched_claims（疑似张冠李戴）。
    4. 计算 citation_coverage = cited_claim_sentences / total_claim_sentences（若分母为 0 则为 0.0）。
    5. is_trustworthy 为 True 当且仅当：
       - total_claim_sentences > 0
       - len(hallucinated_ids) == 0
       - len(mismatched_claims) == 0
       - citation_coverage >= min_coverage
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

    格式示例：
        ## 参考文献（References）
        - **[S1]** Open Vocabulary EEG-to-Text Decoding (`local_rag` | AAAI 2022, p.4)
          > 原文摘录：We propose a framework...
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
