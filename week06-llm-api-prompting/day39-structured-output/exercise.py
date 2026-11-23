"""Day 39 动手练习：基于 Pydantic 的论文信息结构化抽取与 JSON 校验/修复。

运行方式：
    python exercise.py
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError, field_validator

load_dotenv()


class PaperInfo(BaseModel):
    """论文结构化信息抽取 Schema。"""

    # TODO: 补充完整的字段定义与 Field(..., description="...") 描述：
    # - title: str（非空）
    # - authors: list[str] = Field(default_factory=list)
    # - publication_year: int | None = Field(default=None, ge=1950, le=2030)
    # - research_problem: str（非空）
    # - methodology: str（非空）
    # - datasets: list[str] = Field(default_factory=list)
    # - key_metrics: list[str] = Field(default_factory=list)
    # - limitations: list[str] = Field(default_factory=list)
    # - keywords: list[str]（至少 1 个关键词，min_length=1）
    title: str = Field(..., min_length=1, description="论文标题")
    authors: list[str] = Field(default_factory=list, description="作者列表，原文未提及则为空列表")
    publication_year: int | None = Field(
        default=None,
        ge=1950,
        le=2030,
        description="发表年份（整数），原文未提及则为 null",
    )
    research_problem: str = Field(..., min_length=1, description="研究问题中文概述")
    methodology: str = Field(..., min_length=1, description="核心方法中文概述")
    datasets: list[str] = Field(default_factory=list, description="论文使用的数据集/基准列表")
    key_metrics: list[str] = Field(default_factory=list, description="原文明确给出的定量指标列表")
    limitations: list[str] = Field(default_factory=list, description="原文提及的局限性列表")
    keywords: list[str] = Field(..., min_length=1, description="3~5 个技术关键词")

    @field_validator("title", "research_problem", "methodology")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        """去除字符串首尾空白，并防止纯空白字符串通过校验。"""
        # TODO: 去除首尾空白；若结果为空字符串，抛出 ValueError("字段不能为空白")。
        raise NotImplementedError("请实现 PaperInfo.strip_non_empty()")


def extract_json_text(raw_text: str) -> str:
    """从模型原始输出中清洗并提取 JSON 对象文本。

    需要兼容的情况：
    1. 本身就是干净的 JSON 字符串
    2. 被 ```json ... ``` 或 ``` ... ``` 代码块包裹
    3. JSON 前后包含多余的自然语言说明文字

    Raises:
        ValueError: 无法定位有效 JSON 对象边界时抛出。
    """
    # TODO:
    # 1. 优先用正则匹配 ```(?:json)?\s*(\{.*?\})\s*```（注意 re.DOTALL）。
    # 2. 若未命中代码块，查找第一个 '{' 和最后一个 '}'，截取该子串。
    # 3. 若找不到 '{' 或 '}' 或位置非法，抛出 ValueError。
    _ = re.DOTALL
    raise NotImplementedError("请实现 extract_json_text()")


def parse_and_validate_paper(raw_text: str) -> PaperInfo:
    """将模型原始字符串解析并校验为 PaperInfo 对象。

    Raises:
        ValueError: 提取失败或文本不是合法 JSON
        json.JSONDecodeError: JSON 语法错误
        ValidationError: 字段缺失或类型/约束不满足 PaperInfo Schema
    """
    # TODO:
    # 1. 调用 extract_json_text(raw_text) 得到 json_str。
    # 2. 调用 json.loads(json_str) 解析为 Python 对象（确保结果是 dict）。
    # 3. 调用 PaperInfo.model_validate(data) 并返回 PaperInfo 实例。
    _ = json.loads
    raise NotImplementedError("请实现 parse_and_validate_paper()")


def build_extraction_messages(paper_text: str) -> list[dict[str, str]]:
    """构造带 JSON Schema 约束的论文信息抽取消息列表。"""
    # TODO:
    # 1. 使用 json.dumps(PaperInfo.model_json_schema(), ensure_ascii=False, indent=2) 生成 Schema 文本。
    # 2. 构造 system prompt：要求严格输出符合该 JSON Schema 的单个 JSON 对象，
    #    不得编造原文没有的数据（未提及的列表返回 []，未知年份返回 null），不要输出多余解释。
    # 3. 构造 user prompt：用 <paper>...</paper> 包裹 paper_text。
    raise NotImplementedError("请实现 build_extraction_messages()")


def extract_paper_info(
    paper_text: str,
    *,
    max_repair_attempts: int = 2,
    use_json_mode: bool = True,
) -> PaperInfo:
    """调用 LLM 抽取论文结构化信息，并在校验失败时触发自动修复循环。

    Args:
        paper_text: 论文标题、摘要或正文片段。
        max_repair_attempts: 校验失败后的最大修复重试次数。
        use_json_mode: 是否传递 response_format={"type": "json_object"}。

    Returns:
        通过 Pydantic 严格校验的 PaperInfo 实例。
    """
    # TODO:
    # 1. 初始化 OpenAI 客户端（从环境变量读取 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL）。
    # 2. 调用 build_extraction_messages(paper_text) 获取初始 messages。
    # 3. 进入最多 (1 + max_repair_attempts) 次循环：
    #    - 调用 client.chat.completions.create(...)（temperature=0.0，可选 response_format）
    #    - 检查 finish_reason == "length"（若截断应给出明确错误）
    #    - 尝试调用 parse_and_validate_paper(raw_content)，成功则立即返回
    #    - 捕获 (ValueError, json.JSONDecodeError, ValidationError) as err：
    #      把模型的错误输出追加为 assistant 消息，再追加一条 user 修复指令，
    #      把具体错误原因告诉模型要求只输出修正后的合法 JSON。
    # 4. 超出修复次数仍失败时抛出 RuntimeError 并附上最后一次异常原因。
    _ = (OpenAI, os.getenv, ValidationError)
    raise NotImplementedError("请实现 extract_paper_info()")


def run_invalid_json_tests() -> None:
    """离线测试：验证清洗与校验函数面对 4 类典型坏输入时的表现。"""
    # 用例 1：带 Markdown 围栏和多余废话的合法 JSON（应当解析成功）
    wrapped_valid = (
        "好的，这是提取结果：\n```json\n"
        + json.dumps(
            {
                "title": "NeuroBridge: EEG-to-Text Decoding",
                "authors": ["Alice Chen", "Bob Li"],
                "publication_year": 2025,
                "research_problem": "解决非侵入式脑电信号开放词表解码准确率低的问题。",
                "methodology": "提出轻量级对齐适配器连接 EEG 编码器与冻结大语言模型。",
                "datasets": ["ZuCo 2.0"],
                "key_metrics": ["BLEU-1: 42.8%", "ROUGE-1 F1: 34.6%"],
                "limitations": ["跨被试泛化能力下降"],
                "keywords": ["EEG", "LLM", "Semantic Decoding"],
            },
            ensure_ascii=False,
        )
        + "\n```\n希望有帮助！"
    )

    # 用例 2：被截断的非法 JSON
    truncated_json = '{"title": "Broken Paper", "keywords": ["AI"'

    # 用例 3：缺少必填字段（缺少 research_problem / methodology / keywords）
    missing_fields_json = '{"title": "Only Title Paper"}'

    # 用例 4：字段类型与数值范围错误（year=1800，datasets 不是列表）
    invalid_types_json = json.dumps(
        {
            "title": "Bad Types Paper",
            "publication_year": 1800,
            "research_problem": "测试问题",
            "methodology": "测试方法",
            "datasets": "ZuCo 2.0",
            "keywords": ["Test"],
        },
        ensure_ascii=False,
    )

    # TODO: 对以上 4 个用例依次调用 parse_and_validate_paper() 并用 assert 验证：
    # - 用例 1 成功返回 PaperInfo，且 paper.title == "NeuroBridge: EEG-to-Text Decoding"
    # - 用例 2 抛出 (ValueError, json.JSONDecodeError)
    # - 用例 3 抛出 ValidationError
    # - 用例 4 抛出 ValidationError
    _ = (wrapped_valid, truncated_json, missing_fields_json, invalid_types_json)
    raise NotImplementedError("请实现 run_invalid_json_tests()")


if __name__ == "__main__":
    print("=== 1. 离线非法 JSON 与缺失字段防御测试 ===")
    try:
        run_invalid_json_tests()
        print("所有离线坏输入防御测试通过！")
    except NotImplementedError as exc:
        print(f"[待实现] {exc}")

    print("\n=== 2. 在线论文结构化抽取测试 ===")
    sample_paper = (
        "Title: GraphRAG-Lite: Cost-Efficient Retrieval-Augmented Generation for Technical Docs (2025).\n"
        "Authors: Wei Zhang, Mei Lin.\n"
        "Abstract: Standard vector RAG struggles with multi-hop reasoning across interconnected "
        "API documents. We introduce GraphRAG-Lite, which extracts lightweight entity-relation "
        "triples using a 7B model and combines local graph traversal with dense retrieval. "
        "Evaluated on MultiHop-TechQA and HotpotQA-Dev, GraphRAG-Lite increases exact match by "
        "11.4% while reducing indexing token cost by 63% compared to full community summarization. "
        "Our current prototype assumes static documents and does not yet support incremental graph updates."
    )
    if not os.getenv("LLM_API_KEY"):
        print("未检测到 LLM_API_KEY，跳过在线抽取测试。")
    else:
        try:
            paper = extract_paper_info(sample_paper)
            print("抽取结果（合法 JSON）:\n", paper.model_dump_json(indent=2))
        except NotImplementedError as exc:
            print(f"[待实现] {exc}")
