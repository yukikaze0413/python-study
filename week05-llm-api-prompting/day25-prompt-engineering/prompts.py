"""Day 25（第 5 周）动手练习（Part 1/2）：Prompt 模板引擎与多版本论文摘要 Prompt。

学习目标 / 业务背景：
    在生产级 LLM 应用中，Prompt 本质上是“自然语言源代码”——绝不能把大段 f-string 写死在业务函数里，
    而应抽离成可版本化管理（V1 / V2 / V3）、具备变量完整性校验、支持 System + Few-shot + User
    分层装配的独立模板模块，方便在 ``exercise.py`` 中进行严谨的 A/B 质量评测与迭代。

前置依赖与运行方式（Windows PowerShell）：
    1. 本模块仅使用 Python 标准库（无第三方依赖），可直接运行本地渲染自测：
       python week05-llm-api-prompting/day25-prompt-engineering/prompts.py
    2. 完成本文件后，继续在同目录的 ``exercise.py`` 中进行 V1/V2/V3 在线 A/B 对比实验。

任务清单：
    1. ``PromptTemplate.required_variables()``：解析并合并 ``system_template`` 与 ``user_template`` 所需全部占位变量。
    2. ``PromptTemplate.render(**kwargs)``：校验变量齐全性，渲染模板并按顺序组装 Chat ``messages``。
    3. 完善三个版本的论文摘要模板：
       - ``PAPER_SUMMARY_V1``（朴素基线版，已给出基础版本可按需微调）
       - ``PAPER_SUMMARY_V2``（角色设定 + XML 定界符防注入 + 防幻觉约束 + 5 个固定 Markdown 二级标题）
       - ``PAPER_SUMMARY_V3``（复用 V2 指令 + 至少 1 组高质量 Few-shot 示例，重点示范“原文未提及”的写法）

核心工具与函数参数速查（API Reference）：
    1. @dataclasses.dataclass(frozen=True, slots=True) 与 dataclasses.field(default_factory=tuple)
       - 参数：
         * ``frozen=True``：将模板对象设为不可变（只读），防止业务代码在运行时意外篡改全局模板单例。
         * ``default_factory=tuple``：提供不可变默认空元组（不能直接用可变 ``list`` 做默认值）。
       - 数据结构：``few_shot_examples`` 是 ``tuple[tuple[str, str], ...]``，每个二元组为
         ``(example_user_text, example_assistant_output)``。

    2. string.Formatter().parse(format_string: str) -> Iterable[tuple[str, str | None, str | None, str | None]]
       - 作用：标准库解析器，将模板拆分为四元组序列 ``(literal_text, field_name, format_spec, conversion)``。
       - 示例：解析 ``"摘要：\n{paper_text}"`` 会产出 ``("摘要：\n", "paper_text", "", None)``。
       - 重要坑点：如果模板文本中需要字面花括号（例如展示 JSON 示例 ``{"a": 1}``），必须双写转义为 ``{{"a": 1}}``，
         否则 ``parse()`` 会把 ``"a"`` 误认为必填变量，``str.format()`` 也会抛出 ``KeyError``！

    3. str.format(**kwargs: Any) -> str
       - 参数：关键字参数名需覆盖模板中所有占位符（额外多余的 kwargs 会被 ``str.format`` 安全忽略）。
       - 常见异常：缺少变量抛 ``KeyError``（因此我们在 ``render()`` 中先用集合差集校验，提前抛出语义更明确的 ``ValueError``）。

    4. Python 集合差集与排序：``missing = required - set(kwargs.keys())``
       - 提示：使用 ``sorted(missing)`` 构造报错信息，确保错误提示稳定、易于阅读和测试断言。

    5. Chat Messages 分层装配规范（OpenAI 协议）：
       - 第 1 条（若非空）：``{"role": "system", "content": system_content}`` —— 放置角色、规则与输出格式约束。
       - 中间 2*k 条：对每组 ``(ex_user, ex_assistant)`` 依次追加
         ``{"role": "user", "content": ex_user}`` 与 ``{"role": "assistant", "content": ex_assistant}`` —— Few-shot 示范。
       - 最后 1 条：``{"role": "user", "content": user_content}`` —— 本次真实用户输入（建议用 ``<paper>...</paper>`` XML 标签隔离数据与指令）。
"""

from __future__ import annotations

import string
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class PromptTemplate:
    """结构化、不可变、可版本管理的 Chat Prompt 模板。"""

    name: str
    version: str
    system_template: str
    user_template: str
    few_shot_examples: tuple[tuple[str, str], ...] = field(default_factory=tuple)

    @staticmethod
    def _extract_placeholders(template: str) -> set[str]:
        """解析 Python ``str.format`` 模板中所有的占位变量名。"""
        return {
            field_name
            for _, field_name, _, _ in string.Formatter().parse(template)
            if field_name is not None
        }

    def required_variables(self) -> set[str]:
        """返回 ``system_template`` 和 ``user_template`` 共同所需的全部占位变量名集合。

        Args:
            无。

        Returns:
            set[str]: 所有必需变量名的并集，例如 ``{"paper_text"}``。

        Raises:
            ValueError: 若模板中存在未闭合或未转义的非法花括号语法时由 ``string.Formatter().parse`` 抛出。

        实现步骤与边界条件：
            - 直接复用 ``self._extract_placeholders(self.system_template) | self._extract_placeholders(self.user_template)``。
            - 边界用例：若两个模板都不含任何占位符，返回空集合 ``set()``。
        """
        # TODO: 合并 system_template 和 user_template 中的占位变量并返回 set[str]。
        # 提示：直接复用 self._extract_placeholders(...)。
        raise NotImplementedError("请实现 PromptTemplate.required_variables()")

    def render(self, **kwargs: str) -> list[dict[str, str]]:
        """校验必需变量并渲染模板，返回标准 OpenAI Chat ``messages`` 列表。

        Args:
            **kwargs (str): 模板变量键值对（例如 ``paper_text="..."``）；允许传入额外未使用的变量。

        Returns:
            list[dict[str, str]]: 组装完成的对话消息列表，结构顺序为::

                [
                    {"role": "system", "content": "..."},      # 仅当 system_content.strip() 非空时包含
                    {"role": "user", "content": "..."},        # Few-shot 示例 1 输入（可选）
                    {"role": "assistant", "content": "..."},   # Few-shot 示例 1 输出（可选）
                    ...
                    {"role": "user", "content": "..."},        # 渲染后的真实用户输入
                ]

        Raises:
            ValueError: 当 ``kwargs`` 缺少 ``required_variables()`` 中的任意变量时抛出，
                错误消息中应列出缺失的变量名。

        实现步骤与边界条件：
            1. 计算 ``missing = self.required_variables() - set(kwargs.keys())``；
               若 ``missing`` 非空，抛出 ``ValueError(f"模板 {self.name}({self.version}) 缺少必需变量: {sorted(missing)}")``。
            2. 分别执行 ``system_content = self.system_template.format(**kwargs)`` 与
               ``user_content = self.user_template.format(**kwargs)``。
            3. 按 ``system``（非纯空白才加入） -> 遍历 ``self.few_shot_examples`` 追加 ``(user, assistant)``
               -> 追加最终 ``user`` 消息的顺序构建列表并返回。
        """
        # TODO:
        # 1. 调用 self.required_variables() 检查 kwargs 是否缺少变量，缺少则抛出 ValueError。
        # 2. 使用 .format(**kwargs) 渲染 system_content 和 user_content。
        # 3. 组装 messages：
        #    - 先放 system 消息（若 system_content.strip() 非空）
        #    - 遍历 self.few_shot_examples，将每组 (example_user, example_assistant) 追加为两条消息
        #    - 最后放入渲染后的 user 消息
        # 4. 返回 messages 列表。
        raise NotImplementedError("请实现 PromptTemplate.render()")


# ---------------------------------------------------------------------------
# 论文摘要 Prompt 模板定义（V1 / V2 / V3）
# 约定：所有版本至少接收 {paper_text} 变量，便于在 exercise.py 中统一对比。
# ---------------------------------------------------------------------------

# TODO: 完善 V1（朴素基线版）—— 保持极简提示词，用于作为对比基线观察自由发挥时的格式飘移与幻觉问题。
PAPER_SUMMARY_V1 = PromptTemplate(
    name="paper_summary",
    version="v1-naive",
    system_template="你是一个助手。",
    user_template="请帮我总结下面这篇论文：\n{paper_text}",
)

# TODO: 编写 V2（结构化约束版）：
# 要求：
# 1. 明确学术审稿人 / AI 研究员角色与严谨客观的中文表达风格。
# 2. 用 <paper>...</paper> 包裹 {paper_text}，并在 system_template 中注明仅根据 <paper> 标签内文本作答，
#    严禁编造原文未提及的实验指标、数据集或局限性；若某项信息原文未提及，必须原样写出“原文未提及”。
# 3. 强制要求严格输出以下 5 个 Markdown 二级标题（顺序和文字必须与 exercise.py 的 REQUIRED_SECTIONS 完全一致）：
#    ## 研究问题
#    ## 核心方法
#    ## 主要结果
#    ## 局限性
#    ## 一句话总结
# 注意：不要在模板文本里使用未转义的单花括号 { }，除 {paper_text} 外若需字面花括号请写 {{ }}。
PAPER_SUMMARY_V2 = PromptTemplate(
    name="paper_summary",
    version="v2-structured",
    system_template=(
        # TODO: 替换为完整的角色、防幻觉约束与 5 段式格式要求
        "TODO: 请编写 V2 System Prompt"
    ),
    user_template=(
        # TODO: 使用 <paper>{paper_text}</paper> 包裹用户输入
        "<paper>\n{paper_text}\n</paper>"
    ),
)

# TODO: 编写 V3（V2 + Few-shot 示例版）：
# 要求：
# 1. 复用 V2 的 system_template 与 user_template（确保 V2 已先完成！）。
# 2. 在 few_shot_examples 中提供至少 1 组高质量的 (example_user_text, example_assistant_output)：
#    - example_user_text 同样用 <paper>...</paper> 包裹一段简短示例论文摘要（建议刻意不包含局限性）
#    - example_assistant_output 严格按照 5 个二级标题排版，并在“## 局限性”下示范填写“原文未提及”
PAPER_SUMMARY_V3 = PromptTemplate(
    name="paper_summary",
    version="v3-few-shot",
    system_template=PAPER_SUMMARY_V2.system_template,
    user_template=PAPER_SUMMARY_V2.user_template,
    few_shot_examples=(
        # TODO: 填入至少 1 组 (example_user_text, example_assistant_output)
    ),
)

ALL_PROMPT_TEMPLATES: list[PromptTemplate] = [
    PAPER_SUMMARY_V1,
    PAPER_SUMMARY_V2,
    PAPER_SUMMARY_V3,
]


if __name__ == "__main__":
    print("=== PromptTemplate 本地渲染自测 ===")
    try:
        msgs = PAPER_SUMMARY_V1.render(paper_text="这是一段测试论文摘要。")
        print(f"V1 渲染成功，共 {len(msgs)} 条消息:", msgs)

        # 验证缺参时是否抛出 ValueError
        try:
            PAPER_SUMMARY_V1.render()
            raise AssertionError("缺少 paper_text 时应当抛出 ValueError！")
        except ValueError as err:
            print(f"缺参校验通过: {err}")
    except NotImplementedError as exc:
        print(f"[待实现] {exc}")
