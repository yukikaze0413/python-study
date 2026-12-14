"""Day 24（第 5 周）动手练习（Part 1/2）：Token、上下文窗口探索与第一次 LLM API 对话。

学习目标 / 业务背景：
    调用大语言模型（LLM）不只是“发字符串拿字符串”。要写出成本可控、不爆上下文窗口、
    输出行为可预测的 AI 应用，工程师必须先掌握 Token 分词计量（中英文 Token 密度差异）、
    上下文预算校验（input_tokens + max_output_tokens <= context_window），以及 Chat Completions
    API 中 ``temperature``、``max_tokens`` 与 ``finish_reason`` 的实际表现。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install openai python-dotenv tiktoken
    2. 配置环境变量（在当前目录或项目根目录复制 .env.example 为 .env 并填入）：
       - ``LLM_API_KEY``  : 你的 OpenAI / DeepSeek / 兼容厂商 API Key
       - ``LLM_BASE_URL`` : 接口地址（默认 ``https://api.openai.com/v1``）
       - ``LLM_MODEL``    : 模型名称（默认 ``gpt-4o-mini``）
    3. 运行脚本（无 API Key 时也能自动跑通离线 Token 预算自测）：
       python week05-llm-api-prompting/day24-llm-fundamentals-client/exercise.py

任务清单：
    1. ``count_tokens(text, encoding_name="cl100k_base")``：计算单段文本 Token 数量。
    2. ``estimate_messages_tokens(messages, encoding_name="cl100k_base")``：估算多轮 Chat 消息总输入 Token。
    3. ``check_context_budget(messages, max_output_tokens, context_window=8192)``：计算上下文预算并判定是否超限。
    4. ``simple_chat(prompt, system_prompt=..., temperature=0.2, max_tokens=256)``：完成单轮 Chat API 调用并提取用量。
    5. ``compare_temperatures(prompt)``：对照测试 ``temperature=0.0``、``1.0`` 及极小 ``max_tokens=15`` 截断现象。

核心工具与函数参数速查（API Reference）：
    1. tiktoken.get_encoding(encoding_name: str) -> tiktoken.Encoding
       Encoding.encode(text: str) -> list[int]
       - 参数：
         * encoding_name (str)：BPE 词表名，常用 ``"cl100k_base"``（GPT-4/3.5 通用估算）或 ``"o200k_base"``（GPT-4o）。
         * text (str)：待编码的纯文本字符串。
       - 返回值：``encode()`` 返回 Token ID 整数列表，``len(enc.encode(text))`` 即 Token 数量。
       - 注意事项：首次调用某些编码时 ``tiktoken`` 会尝试下载并缓存词表文件；对非 OpenAI 开源模型（如 DeepSeek/Qwen），
         ``cl100k_base`` 可作为 ±10%~15% 误差内的工程预算估算器。

    2. openai.OpenAI(
           *,
           api_key: str | None = None,
           base_url: str | None = None,
           timeout: float | httpx.Timeout | None = None,
           max_retries: int = 2,
       ) -> OpenAI
       - 参数：
         * api_key (str)：鉴权密钥；不传时 SDK 默认读 ``OPENAI_API_KEY``，本课程统一显式传 ``LLM_API_KEY`` 以兼容多家厂商。
         * base_url (str | None)：兼容 OpenAI 协议的网关地址（如 ``https://api.deepseek.com/v1``）。
       - 返回值：同步客户端实例。

    3. client.chat.completions.create(
           *,
           model: str,
           messages: list[dict[str, str]],
           temperature: float | None = None,
           max_tokens: int | None = None,
           top_p: float | None = None,
           stop: str | list[str] | None = None,
           stream: bool = False,
       ) -> ChatCompletion
       - 参数：
         * model (str)：目标模型 ID（如 ``"gpt-4o-mini"``、``"deepseek-chat"``）。
         * messages (list[dict[str, str]])：按时间排序的角色消息列表，``role`` 取 ``"system"`` / ``"user"`` / ``"assistant"``。
         * temperature (float)：采样温度（通常 ``0.0 ~ 2.0``）；越低越确定，越高越发散（生产结构化任务建议 ``0.0 ~ 0.2``）。
         * max_tokens (int)：限制本次生成的最大输出 Token 数，避免长回复拖慢延迟与飙升账单。
       - 返回值（``ChatCompletion`` 关键属性）：
         * ``resp.model`` (str)：服务端实际响应的模型版本名。
         * ``resp.choices[0].message.content`` (str | None)：生成的文本（注意防御 ``None`` -> ``or ""``）。
         * ``resp.choices[0].finish_reason`` (str | None)：结束原因：``"stop"``（正常结束）、``"length"``（被 ``max_tokens`` 截断！）、
           ``"content_filter"``、``"tool_calls"``。
         * ``resp.usage`` (CompletionUsage | None)：包含 ``.prompt_tokens``、``.completion_tokens``、``.total_tokens``；
           【踩坑提醒】部分第三方兼容中转站可能返回 ``resp.usage is None``，读取前务必先判空！
       - 常见异常：``AuthenticationError``（401 Key 错误）、``RateLimitError``（429 限流）、``APITimeoutError``（超时）、``BadRequestError``（400 参数或上下文超限）。

    4. dotenv.load_dotenv() / os.getenv(key: str, default: str | None = None)
       - 作用：自动从 ``.env`` 文件加载配置到进程环境变量，避免将真实 API Key 硬编码提交到 Git！
"""

from __future__ import annotations

import os
from typing import Any

from dotenv import load_dotenv

# 加载当前目录或上级目录中的 .env 文件
load_dotenv()


def count_tokens(text: str, encoding_name: str = "cl100k_base") -> int:
    """使用 ``tiktoken`` 计算一段文本的 Token 数量。

    Args:
        text (str): 待计算的字符串（可能为空字符串 ``""``）。
        encoding_name (str): ``tiktoken`` 编码器名称，默认 ``"cl100k_base"``。

    Returns:
        int: 该文本对应的 Token 数量（非负整数；空字符串返回 ``0``）。

    Raises:
        ImportError: 当运行环境尚未安装 ``tiktoken`` 时，抛出带安装提示的友好 ``ImportError``。
        ValueError: 当传入未知的 ``encoding_name`` 时由 ``tiktoken.get_encoding`` 抛出。

    实现步骤与边界条件：
        1. 若 ``not text``（空字符串），可直接返回 ``0``（避免无意义编码）。
        2. 局部 ``import tiktoken``（捕获 ``ImportError`` 并抛出提示 ``pip install tiktoken``）。
        3. 调用 ``enc = tiktoken.get_encoding(encoding_name)``，返回 ``len(enc.encode(text))``。
        - 观察要点：对比相同信息量的英文句子与中文句子的 Token 数差异。
    """
    # TODO: 使用 tiktoken.get_encoding(encoding_name) 获取编码器并返回 len(enc.encode(text))
    # 提示：先处理 text 为空字符串的情况；如果尚未安装 tiktoken，可抛出友好的 ImportError 提示
    raise NotImplementedError("请实现 count_tokens()")


def estimate_messages_tokens(
    messages: list[dict[str, str]],
    encoding_name: str = "cl100k_base",
) -> int:
    """估算一个 Chat ``messages`` 列表的大致输入 Token 数量。

    Args:
        messages (list[dict[str, str]]): OpenAI Chat 格式消息列表，
            例如 ``[{"role": "system", "content": "..."}, {"role": "user", "content": "..."}]``。
        encoding_name (str): 传递给 ``count_tokens()`` 的编码名称，默认 ``"cl100k_base"``。

    Returns:
        int: 估算的总输入 Token 数（包含角色/内容 Token 及消息协议边界开销）。

    Raises:
        ImportError: 当 ``tiktoken`` 未安装时由底层 ``count_tokens`` 传播抛出。

    实现步骤与边界条件：
        1. 空列表边界：若 ``messages`` 为空，可直接返回 ``0``（或 2 个引导 Token；建议空列表返回 ``0`` 更直观）。
        2. 按 OpenAI 官方经验公式估算：
           - 每条消息固定加 ``4`` 个格式化开销 Token（对应 ``<|start|>{role}\n{content}<|end|>\n``）。
           - 累加 ``count_tokens(msg.get("role", ""), encoding_name)`` 与
             ``count_tokens(msg.get("content", ""), encoding_name)``（使用 ``.get(..., "")`` 防止缺键或 None）。
           - 循环结束后统一加 ``2`` 个回复引导（priming）Token。
        3. 返回累加总和。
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
    """检查本次请求（输入 + 预留输出）是否在模型上下文窗口预算内。

    Args:
        messages (list[dict[str, str]]): 输入消息列表。
        max_output_tokens (int): 本次计划允许生成的最大输出 Token 数，必须为正整数（``> 0``）。
        context_window (int): 模型最大上下文窗口（输入 + 输出总量上限），默认 ``8192``，必须为正整数（``> 0``）。

    Returns:
        dict[str, Any]: 包含以下 6 个固定字段的预算报告字典::

            {
                "input_tokens": int,        # estimate_messages_tokens(messages) 的结果
                "max_output_tokens": int,   # 传入的 max_output_tokens
                "total_required": int,      # input_tokens + max_output_tokens
                "context_window": int,      # 传入的 context_window
                "remaining_tokens": int,    # context_window - total_required（超限时为负数）
                "fits": bool,               # remaining_tokens >= 0
            }

    Raises:
        ValueError: 当 ``max_output_tokens <= 0`` 或 ``context_window <= 0`` 时抛出。

    实现步骤与边界条件：
        1. 先校验参数：``if max_output_tokens <= 0`` 或 ``if context_window <= 0``，抛出清晰说明的 ``ValueError``。
        2. 调用 ``input_tokens = estimate_messages_tokens(messages)``。
        3. 计算 ``total_required = input_tokens + max_output_tokens``、``remaining_tokens = context_window - total_required``
           和 ``fits = remaining_tokens >= 0``。
        4. 按上述 6 个键名组装字典并返回。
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
        prompt (str): 用户输入的提示词。
        system_prompt (str): 系统角色设定，默认 ``"你是一个严谨、简洁的 AI 工程技术助教。"``。
        temperature (float): 采样温度（通常 ``0.0 ~ 2.0``），默认 ``0.2``。
        max_tokens (int): 最大生成 Token 数，默认 ``256``。

    Returns:
        dict[str, Any]: 结构化结果字典，包含以下 6 个键::

            {
                "content": str,                # 模型生成的文本内容（为 None 时兜底 ""）
                "model": str,                  # 实际响应的模型名
                "finish_reason": str | None,   # 结束原因（"stop" / "length" 等）
                "prompt_tokens": int | None,   # 输入 Token 消耗
                "completion_tokens": int | None, # 输出 Token 消耗
                "total_tokens": int | None,    # 总 Token 消耗
            }

    Raises:
        RuntimeError: 缺少环境变量 ``LLM_API_KEY`` 或模型响应的 ``choices`` 为空时抛出。
        openai.APIError: 上游接口鉴权失败、限流或网络异常时由 SDK 抛出。

    实现步骤与边界条件：
        1. 读取 ``api_key = os.getenv("LLM_API_KEY")``、``base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")``、
           ``model = os.getenv("LLM_MODEL", "gpt-4o-mini")``；缺少 ``api_key`` 时抛出 ``RuntimeError``。
        2. 局部导入或使用 ``from openai import OpenAI``，实例化 ``client = OpenAI(api_key=api_key, base_url=base_url)``。
        3. 组装 ``messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": prompt}]``
           并调用 ``client.chat.completions.create(model=model, messages=messages, temperature=temperature, max_tokens=max_tokens)``。
        4. 防御性提取 ``resp.choices[0].message.content or ""``、``finish_reason``，以及当 ``resp.usage is not None``
           时再读取 ``prompt_tokens / completion_tokens / total_tokens``（否则填 ``None``）。
    """
    # TODO:
    # 1. 从环境变量读取 LLM_API_KEY、LLM_BASE_URL、LLM_MODEL，缺少 API Key 时抛出明确的 RuntimeError。
    # 2. 初始化 openai.OpenAI(api_key=..., base_url=...) 客户端。
    # 3. 构造 messages 并调用 client.chat.completions.create(...)。
    # 4. 提取 content、finish_reason 和 usage 字段并按约定字典返回。
    # 提示：注意 resp.usage 在部分兼容服务商下可能为 None，取值时做好防御判断。
    raise NotImplementedError("请实现 simple_chat()")


def compare_temperatures(prompt: str) -> None:
    """对比不同 ``temperature`` 与极小 ``max_tokens`` 对模型输出的实际影响。

    Args:
        prompt (str): 用于多次对照实验的同一段用户提示词（例如起名、创意生成类提示词）。

    Returns:
        None: 将各组实验的文本输出与 ``finish_reason`` 清晰打印到终端供肉眼观察。

    Raises:
        RuntimeError: 当 ``simple_chat()`` 因缺少 ``LLM_API_KEY`` 失败时向上传播。

    实现步骤与边界条件：
        1. 在 ``temperature=0.0``、``max_tokens=120`` 下连续调用两次 ``simple_chat()``，对比两次输出的一致性。
        2. 在 ``temperature=1.0``、``max_tokens=120`` 下连续调用两次 ``simple_chat()``，对比两次输出的多样性。
        3. 额外做一次 ``max_tokens=15`` 的调用，打印 ``content`` 与 ``finish_reason``，
           重点观察输出是否被半句截断以及 ``finish_reason`` 是否变为 ``"length"``。
    """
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
