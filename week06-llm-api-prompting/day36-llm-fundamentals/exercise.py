"""Day 36 动手练习：Token、上下文窗口探索与第一次 LLM API 对话。

运行前准备：
1. 复制 .env.example 为 .env 并填入 LLM_API_KEY / LLM_BASE_URL / LLM_MODEL
2. 安装依赖：pip install openai python-dotenv tiktoken
3. 运行：python exercise.py
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

# 加载当前目录或上级目录中的 .env 文件
load_dotenv()


def count_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """使用 tiktoken 计算一段文本的 Token 数量。

    Args:
        text: 待计算的字符串（可能为空字符串）。
        encoding_name: tiktoken 编码名称，默认 cl100k_base（GPT-4 / 常见兼容估算）。

    Returns:
        Token 数量（非负整数）。
    """
    # TODO: 使用 tiktoken.get_encoding(encoding_name) 获取编码器并返回 len(enc.encode(text))
    # 提示：先处理 text 为空字符串的情况；如果尚未安装 tiktoken，可抛出友好的 ImportError 提示
    raise NotImplementedError("请实现 count_tokens()")


def estimate_messages_tokens(
    messages: list[dict[str, str]],
    encoding_name: str = "cl100k_base",
) -> int:
    """估算一个 Chat messages 列表的大致输入 Token 数量。

    Args:
        messages: 形如 [{"role": "system", "content": "..."}, ...] 的消息列表。
        encoding_name: tiktoken 编码名称。

    Returns:
        估算的总输入 Token 数。
    """
    # TODO: 遍历每条消息，累加 role 和 content 的 Token 数，并加上每条消息约 4 个格式化开销 Token，
    # 最后加上约 2 个回复引导 Token（参考 OpenAI 官方 Token 估算经验公式）。
    # 提示：复用上面实现的 count_tokens()，使用 msg.get("content", "") 防止字段缺失报错。
    raise NotImplementedError("请实现 estimate_messages_tokens()")


def check_context_budget(
    messages: list[dict[str, str]],
    max_output_tokens: int,
    context_window: int = 8192,
) -> dict[str, Any]:
    """检查本次请求是否在上下文窗口预算内。

    Args:
        messages: 输入消息列表。
        max_output_tokens: 本次计划允许生成的最大输出 Token 数。
        context_window: 模型最大上下文窗口（输入 + 输出总量上限）。

    Returns:
        包含以下字段的字典：
        - input_tokens (int)
        - max_output_tokens (int)
        - total_required (int)
        - context_window (int)
        - remaining_tokens (int): context_window - total_required（可能为负）
        - fits (bool): 是否满足预算且 max_output_tokens > 0
    """
    # TODO: 校验 max_output_tokens > 0 和 context_window > 0，调用 estimate_messages_tokens()，
    # 计算 total_required、remaining_tokens 与 fits，返回约定结构的字典。
    # 提示：如果 max_output_tokens <= 0，应抛出 ValueError。
    raise NotImplementedError("请实现 check_context_budget()")


def simple_chat(
    prompt: str,
    system_prompt: str = "你是一个严谨、简洁的 AI 工程技术助教。",
    temperature: float = 0.2,
    max_tokens: int = 256,
) -> dict[str, Any]:
    """调用兼容 OpenAI 格式的 Chat Completions API 完成一次单轮对话。

    Args:
        prompt: 用户输入的提示词。
        system_prompt: 系统角色设定。
        temperature: 采样温度（0.0 ~ 2.0）。
        max_tokens: 最大生成 Token 数。

    Returns:
        结构化结果字典，包含：
        - content (str): 模型生成的文本内容
        - model (str): 实际响应的模型名
        - finish_reason (str | None): 结束原因（"stop" / "length" 等）
        - prompt_tokens (int | None)
        - completion_tokens (int | None)
        - total_tokens (int | None)
    """
    # TODO:
    # 1. 从环境变量读取 LLM_API_KEY、LLM_BASE_URL、LLM_MODEL，缺少 API Key 时抛出明确的 RuntimeError。
    # 2. 初始化 openai.OpenAI(api_key=..., base_url=...) 客户端。
    # 3. 构造 messages 并调用 client.chat.completions.create(...)。
    # 4. 提取 content、finish_reason 和 usage 字段并按约定字典返回。
    # 提示：注意 resp.usage 在部分兼容服务商下可能为 None，取值时做好防御判断。
    raise NotImplementedError("请实现 simple_chat()")


def compare_temperatures(prompt: str) -> None:
    """对比不同 temperature 与极小 max_tokens 的输出差异。"""
    # TODO:
    # 1. 在 temperature=0.0 下调用两次 simple_chat(prompt, temperature=0.0, max_tokens=120) 并打印结果。
    # 2. 在 temperature=1.0 下调用两次 simple_chat(prompt, temperature=1.0, max_tokens=120) 并打印结果。
    # 3. 额外做一次 max_tokens=15 的调用，观察输出是否被截断以及 finish_reason 的值。
    raise NotImplementedError("请实现 compare_temperatures()")


if __name__ == "__main__":
    print("=== 1. Token 计数与上下文预算本地测试（无需 API Key）===")
    sample_texts = [
        "Hello, LLM world!",
        "大语言模型通过预测下一个 Token 来生成文本。",
        "",
    ]
    try:
        for t in sample_texts:
            print(f"文本: {t!r} -> tokens={count_tokens(t)}")

        sample_messages = [
            {"role": "system", "content": "你是一个论文阅读助手。"},
            {"role": "user", "content": "请简要解释 Transformer 的核心思想。"},
        ]
        budget = check_context_budget(
            sample_messages,
            max_output_tokens=512,
            context_window=4096,
        )
        print("上下文预算检查:", budget)
        assert budget["fits"] is True
        assert budget["input_tokens"] > 0
    except NotImplementedError as exc:
        print(f"[待实现] {exc}")

    print("\n=== 2. 在线 API 对话测试（需先配置 .env）===")
    if not os.getenv("LLM_API_KEY"):
        print("未检测到环境变量 LLM_API_KEY，跳过在线调用。请先复制 .env.example 为 .env。")
    else:
        try:
            result = simple_chat("用 3 句话向后端工程师解释什么是 Context Window。")
            print("单轮对话结果:", result)
            compare_temperatures("请为一款 AI 论文阅读助手起 3 个有创意的中文名字。")
        except NotImplementedError as exc:
            print(f"[待实现] {exc}")
