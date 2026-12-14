"""Day 26（第 5 周）动手练习：基于 Pydantic 的论文信息结构化抽取与 JSON 校验/修复。

学习目标 / 业务背景：
    当后端需要把 LLM 输出写入数据库、传给前端卡片或触发下游工具调用时，自由文本远远不够——
    必须把非结构化论文文本稳定抽取为强类型 JSON 对象。然而模型偶尔会套 Markdown 代码块、
    少写必填字段或给错类型（如把列表写成字符串）。本练习构建一套完整的生产级结构化输出防线：
    **JSON Schema 注入 -> JSON Mode -> 清洗剥离 -> Pydantic v2 严格校验 -> 错误反馈自动修复循环**。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install openai "pydantic>=2.0" python-dotenv
    2. 运行脚本（无 API Key 时也能先完成并跑通离线 4 类坏输入防御自测）：
       python week05-llm-api-prompting/day26-structured-output/exercise.py

任务清单：
    1. ``PaperInfo.strip_non_empty(cls, value)``：实现字段验证器，去首尾空白并拦截纯空白字符串。
    2. ``extract_json_text(raw_text)``：从自由文本或 ```json``` 围栏中准确剥离最外层 JSON 对象。
    3. ``parse_and_validate_paper(raw_text)``：串联提取、``json.loads`` 与 ``PaperInfo.model_validate``。
    4. ``build_extraction_messages(paper_text)``：将 Pydantic 生成的 JSON Schema 注入系统提示词。
    5. ``extract_paper_info(paper_text, *, max_repair_attempts=2, use_json_mode=True)``：
       调用 LLM 并在解析/校验失败时把具体错误反馈给模型执行自动修复重试。
    6. ``run_invalid_json_tests()``：补全 4 类离线坏输入断言测试。

核心工具与函数参数速查（API Reference）：
    1. pydantic.BaseModel & pydantic.Field(
           default: Any = PydanticUndefined,
           *,
           default_factory: Callable[[], Any] | None = None,
           min_length: int | None = None,
           max_length: int | None = None,
           ge: int | float | None = None,
           le: int | float | None = None,
           description: str | None = None,
       )
       - 参数：
         * ``...``（Ellipsis）：必填字段占位符；``default_factory=list`` 为可变列表提供独立默认空列表。
         * ``min_length`` / ``max_length``：同时适用于 ``str``（字符数）和 ``list``（元素个数）。
         * ``ge`` / ``le``：数值大于等于 / 小于等于闭区间约束（如 ``ge=1950, le=2030``）。
         * ``description``：会自动写入 ``model_json_schema()``，直接被 LLM 读懂作为抽取指南！
       - 核心方法（Pydantic v2）：
         * ``PaperInfo.model_json_schema() -> dict[str, Any]``：导出标准 JSON Schema 字典。
         * ``PaperInfo.model_validate(data: Any) -> PaperInfo``：校验并实例化模型；失败抛 ``pydantic.ValidationError``。
         * ``paper.model_dump_json(indent=2) -> str``：序列化为格式化 JSON 字符串。

    2. @pydantic.field_validator(*fields: str, mode: Literal["before", "after", "wrap", "plain"] = "after")
       - 写法：必须与 ``@classmethod`` 连用（``@field_validator(...)`` 在上，``@classmethod`` 在下）。
       - 失败方式：校验不通过时抛出 ``ValueError("具体原因")``，Pydantic 会自动将其包装进 ``ValidationError``。

    3. re.search(pattern: str, string: str, flags: int = 0) -> re.Match[str] | None
       - 关键标志：``re.DOTALL``（使 ``.`` 能匹配换行符 ``\n``，跨行匹配代码块必备！）。
       - 捕获组提取：``match.group(1)`` 拿到括号 ``(\\{.*?\\})`` 捕获的 JSON 内容。
       - 补充边界定位：``str.find("{")`` 与 ``str.rfind("}")`` 可兜底截取无代码围栏但前后有废话的 JSON；
         注意未找到时返回 ``-1``，须检查 ``start == -1 or end == -1 or end <= start``。

    4. json.loads(s: str) -> Any & json.dumps(obj: Any, *, ensure_ascii: bool = True, indent: int | None = None) -> str
       - 参数：``ensure_ascii=False`` 保证中文原样输出而非 ``\\uXXXX`` 转义，大幅节省中文 Token 并方便调试。
       - 异常：非法 JSON 语法抛出 ``json.JSONDecodeError``（它是 ``ValueError`` 的子类！）。

    5. client.chat.completions.create(..., temperature=0.0, response_format={"type": "json_object"})
       - 参数注意事项（OpenAI JSON Mode 必踩坑点）：
         * 启用 ``response_format={"type": "json_object"}`` 时，messages 中**必须**出现英文单词 ``"JSON"``，
           否则 OpenAI 接口会直接报 400 ``BadRequestError``！
         * 即使开启 JSON Mode，它只保证输出语法上是合法 JSON，**不保证**满足业务字段名与数值范围，
           且输出超过 ``max_tokens`` 仍会被截断（``finish_reason == "length"``），因此仍需 Pydantic 校验！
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
    """论文结构化信息抽取 Schema（Pydantic v2 模型）。

    字段说明：
        - ``title`` / ``research_problem`` / ``methodology``：必填非空非纯空白字符串。
        - ``authors`` / ``datasets`` / ``key_metrics`` / ``limitations``：字符串列表，原文未提及时默认 ``[]``。
        - ``publication_year``：可选整数年份（1950 ~ 2030），未提及时为 ``None``。
        - ``keywords``：必填字符串列表，至少包含 1 个关键词（``min_length=1``）。
    """

    # 已提供完整字段定义；你也可以根据需要补充额外描述或校验规则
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
        """去除字符串首尾空白，并防止纯空白字符串（如 ``"   "``）绕过 ``min_length=1`` 校验。

        Args:
            value (str): 待校验的字段原始字符串值。

        Returns:
            str: 去除首尾空白后的非空字符串。

        Raises:
            ValueError: 当 ``value.strip()`` 为空字符串时抛出 ``ValueError("字段不能为空白")``。

        实现步骤与边界条件：
            1. 执行 ``cleaned = value.strip()``。
            2. 若 ``not cleaned``，抛出 ``ValueError("字段不能为空白")``。
            3. 返回 ``cleaned``。
        """
        # TODO: 去除首尾空白；若结果为空字符串，抛出 ValueError("字段不能为空白")。
        raise NotImplementedError("请实现 PaperInfo.strip_non_empty()")


def extract_json_text(raw_text: str) -> str:
    """从模型原始输出中清洗并提取最外层 JSON 对象字符串。

    需要兼容的 3 类常见输出形态：
        1. 本身就是干净的 JSON 字符串（如 ``'{"title": "..."}'``）
        2. 被 Markdown 代码围栏包裹（`` ```json ... ``` `` 或 `` ``` ... ``` ``）
        3. JSON 前后混杂自然语言寒暄（如 ``"好的，结果如下：{...} 希望有帮助！"``）

    Args:
        raw_text (str): LLM 返回的原始文本内容。

    Returns:
        str: 提取出的、以 ``{`` 开头且以 ``}`` 结尾的候选 JSON 对象字符串（已去除首尾空白）。

    Raises:
        ValueError: 当 ``raw_text`` 为空或无法定位合法 ``{ ... }`` 对象边界时抛出。

    实现步骤与边界条件：
        1. 去除首尾空白 ``text = raw_text.strip()``；若为空直接抛出 ``ValueError``。
        2. 优先使用正则 ``re.search(r"```(?:json)?\\s*(\\{.*?\\})\\s*```", text, flags=re.DOTALL | re.IGNORECASE)``
           提取围栏内 JSON（注意：若嵌套 JSON 中含多对大括号，可考虑贪婪 ``(\\{.*\\})`` 避免过早截断）。
        3. 若未匹配到围栏，定位 ``start = text.find("{")`` 与 ``end = text.rfind("}")``；
           若 ``start == -1`` 或 ``end == -1`` 或 ``end <= start``，抛出 ``ValueError("未找到有效 JSON 对象边界")``。
        4. 返回截取并 ``.strip()`` 后的子串。
        - 边界提示：被截断的 ``'{"title": "Broken"'`` 找不到闭合的 ``}``，应在这里抛出 ``ValueError``！
    """
    # TODO:
    # 1. 优先用正则匹配 ```(?:json)?\s*(\{.*?\})\s*```（注意 re.DOTALL）。
    # 2. 若未命中代码块，查找第一个 '{' 和最后一个 '}'，截取该子串。
    # 3. 若找不到 '{' 或 '}' 或位置非法，抛出 ValueError。
    _ = re.DOTALL
    raise NotImplementedError("请实现 extract_json_text()")


def parse_and_validate_paper(raw_text: str) -> PaperInfo:
    """将模型原始字符串依次经过提取、JSON 解析与 Pydantic Schema 校验，转为 ``PaperInfo`` 对象。

    Args:
        raw_text (str): LLM 原始响应字符串（可能带有 Markdown 围栏或多余说明）。

    Returns:
        PaperInfo: 通过全部字段类型、数值范围与非空校验的强类型对象。

    Raises:
        ValueError: 提取不到有效 JSON 边界，或解析出的 JSON 根节点不是对象（例如是数组 ``[]``）。
        json.JSONDecodeError: 提取出的字符串存在 JSON 语法错误（如末尾多余逗号、缺少引号）。
        pydantic.ValidationError: 缺少必填字段、类型不匹配或超出约束范围（如 ``publication_year=1800``）。

    实现步骤与边界条件：
        1. 调用 ``json_str = extract_json_text(raw_text)``。
        2. 调用 ``data = json.loads(json_str)``；检查 ``isinstance(data, dict)``，不是 dict 则抛 ``ValueError``。
        3. 调用并返回 ``PaperInfo.model_validate(data)``。
    """
    # TODO:
    # 1. 调用 extract_json_text(raw_text) 得到 json_str。
    # 2. 调用 json.loads(json_str) 解析为 Python 对象（确保结果是 dict）。
    # 3. 调用 PaperInfo.model_validate(data) 并返回 PaperInfo 实例。
    _ = json.loads
    raise NotImplementedError("请实现 parse_and_validate_paper()")


def build_extraction_messages(paper_text: str) -> list[dict[str, str]]:
    """构造内嵌 ``PaperInfo`` JSON Schema 约束的论文信息抽取对话消息。

    Args:
        paper_text (str): 待抽取的论文标题、作者、摘要或正文片段。

    Returns:
        list[dict[str, str]]: 包含 ``system`` 与 ``user`` 两条消息的标准 Chat 列表。

    Raises:
        无。

    实现步骤与边界条件：
        1. 调用 ``schema_str = json.dumps(PaperInfo.model_json_schema(), ensure_ascii=False, indent=2)``。
        2. 构造 ``system`` 消息：
           - 明确提及 ``JSON`` 关键字（满足 OpenAI JSON Mode 强制要求！）；
           - 附上 ``schema_str``，要求严格输出符合该 JSON Schema 的单个 JSON 对象，不要输出任何额外说明或 Markdown 围栏；
           - 强调忠于原文，不得编造未提及的信息（未提及的列表填 ``[]``，未提及年份填 ``null``）。
        3. 构造 ``user`` 消息：使用 ``<paper>\n{paper_text}\n</paper>`` 包裹论文原文。
        4. 返回 ``[system_msg, user_msg]``。
    """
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
    """调用 LLM 抽取论文结构化信息，并在校验失败时触发错误反馈自动修复循环。

    Args:
        paper_text (str): 论文标题、摘要或正文片段。
        max_repair_attempts (int): 首次调用校验失败后的最大修复重试次数，默认 ``2``
            （总调用上限 = ``1 + max_repair_attempts``）。
        use_json_mode (bool): 是否向 API 传递 ``response_format={"type": "json_object"}``，默认 ``True``。

    Returns:
        PaperInfo: 通过 Pydantic 严格校验的论文信息对象。

    Raises:
        RuntimeError: 缺少 ``LLM_API_KEY``，或耗尽全部修复重试次数后仍未能产出合法 ``PaperInfo`` 时抛出
            （异常信息中应保留最后一次失败原因）。

    实现步骤与边界条件：
        1. 读取 ``LLM_API_KEY`` / ``LLM_BASE_URL`` / ``LLM_MODEL``（缺失 Key 抛 ``RuntimeError``），初始化 ``OpenAI`` 客户端。
        2. 调用 ``messages = build_extraction_messages(paper_text)`` 获取初始上下文。
        3. 进入 ``for attempt in range(1 + max_repair_attempts):`` 循环：
           - 组装请求参数（``model``, ``messages``, ``temperature=0.0``；若 ``use_json_mode`` 为 True，
             加入 ``response_format={"type": "json_object"}``）；
           - 发起请求并检查 ``finish_reason == "length"``（若被截断，抛出/记作错误，避免拿半截 JSON 硬解）；
           - 尝试调用 ``return parse_and_validate_paper(raw_content)``；
           - 若捕获 ``(ValueError, json.JSONDecodeError, ValidationError) as err``：
             记录 ``last_err = err``，将 ``{"role": "assistant", "content": raw_content}`` 与一条包含具体 ``str(err)``
             的 ``{"role": "user", "content": ...}`` 修复指令追加到 ``messages``，进入下一轮修复。
        4. 循环结束仍未返回时，``raise RuntimeError(f"经过 {max_repair_attempts} 次修复仍无法抽取合法 JSON: {last_err}") from last_err``。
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
    """离线测试：验证清洗与校验函数面对 4 类典型坏输入时的防御表现。

    Args:
        无。

    Returns:
        None: 全部断言通过时正常返回。

    Raises:
        AssertionError: 任意坏输入未被正确处理或未抛出预期异常类型时失败。

    验证要点：
        - 用例 1（带围栏和废话的合法 JSON）：成功返回 ``PaperInfo``，断言 ``paper.title == "NeuroBridge: EEG-to-Text Decoding"``
          且 ``paper.publication_year == 2025``。
        - 用例 2（被截断的非法 JSON）：使用 ``try / except (ValueError, json.JSONDecodeError)`` 确认必定抛错。
        - 用例 3（缺少必填字段）：确认必定抛出 ``pydantic.ValidationError``。
        - 用例 4（年份越界 1800 + ``datasets`` 非列表）：确认必定抛出 ``pydantic.ValidationError``。
    """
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
