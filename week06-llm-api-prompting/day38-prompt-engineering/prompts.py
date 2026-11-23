"""Day 38 动手练习：Prompt 模板引擎与多版本论文摘要 Prompt。

本模块将 Prompt 定义与业务逻辑解耦，支持：
- 变量完整性校验
- System / Few-shot / User 消息装配
- 多版本（V1 / V2 / V3）论文摘要模板管理
"""

from __future__ import annotations

import string
from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class PromptTemplate:
    """结构化、可版本管理的 Chat Prompt 模板。"""

    name: str
    version: str
    system_template: str
    user_template: str
    few_shot_examples: tuple[tuple[str, str], ...] = field(default_factory=tuple)

    @staticmethod
    def _extract_placeholders(template: str) -> set[str]:
        """解析 Python format 模板中所有的占位变量名。"""
        return {
            field_name
            for _, field_name, _, _ in string.Formatter().parse(template)
            if field_name is not None
        }

    def required_variables(self) -> set[str]:
        """返回 system_template 和 user_template 共同所需的全部变量名。"""
        # TODO: 合并 system_template 和 user_template 中的占位变量并返回 set[str]。
        # 提示：直接复用 self._extract_placeholders(...)。
        raise NotImplementedError("请实现 PromptTemplate.required_variables()")

    def render(self, **kwargs: str) -> list[dict[str, str]]:
        """渲染模板并返回标准 OpenAI Chat messages 列表。

        Args:
            **kwargs: 模板变量键值对（例如 paper_text="...", target_language="中文"）。

        Returns:
            [{"role": "system", "content": ...}, ..., {"role": "user", "content": ...}]

        Raises:
            ValueError: 缺少任意必需变量时抛出。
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

# TODO: 完善 V1（朴素基线版）—— 极简提示词，用于作为对比基线观察自由发挥的问题。
PAPER_SUMMARY_V1 = PromptTemplate(
    name="paper_summary",
    version="v1-naive",
    system_template="你是一个助手。",
    user_template="请帮我总结下面这篇论文：\n{paper_text}",
)

# TODO: 编写 V2（结构化约束版）：
# 要求：
# 1. 明确学术审稿人/AI研究员角色。
# 2. 用 <paper>...</paper> 包裹 {paper_text}，并注明仅根据标签内文本作答，严禁编造原文未提及的信息；
#    若某项信息原文未提及，请明确写“原文未提及”。
# 3. 强制要求严格输出以下 5 个 Markdown 二级标题（顺序固定）：
#    ## 研究问题
#    ## 核心方法
#    ## 主要结果
#    ## 局限性
#    ## 一句话总结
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
# 要求：复用 V2 的严格指令，并在 few_shot_examples 中提供至少 1 组高质量的
# (示例论文文本, 严格符合 5 个标题格式的示例输出)，特别是展示原文未提及局限性时如何填写“原文未提及”。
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
