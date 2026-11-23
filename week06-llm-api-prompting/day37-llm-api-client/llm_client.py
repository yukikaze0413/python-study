"""Day 37 动手练习：独立可复用的 LLMClient 封装。

目标：
将底层 OpenAI 兼容 SDK 封装为干净、无状态、强类型的 LLMClient，
后续 Day 38 ~ Day 42 及最终 Research Agent 项目均可直接复用或扩展此类。
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


@dataclass(slots=True)
class LLMConfig:
    """LLM 客户端配置。"""

    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    timeout: float = 30.0
    default_temperature: float = 0.2
    default_max_tokens: int = 1024

    @classmethod
    def from_env(cls) -> LLMConfig:
        """从环境变量加载配置。

        读取的环境变量：
        - LLM_API_KEY (必填)
        - LLM_BASE_URL (可选，默认 https://api.openai.com/v1)
        - LLM_MODEL (可选，默认 gpt-4o-mini)
        - LLM_TIMEOUT (可选，默认 30.0)
        """
        # TODO: 读取上述环境变量并构造 LLMConfig 实例。
        # 提示：若 LLM_API_KEY 为空或未设置，抛出清晰的 ValueError；
        # 注意把 LLM_TIMEOUT 转换为 float。
        raise NotImplementedError("请实现 LLMConfig.from_env()")

    def masked_api_key(self) -> str:
        """返回脱敏后的 API Key，便于安全打印到日志。"""
        # TODO: 若长度 <= 8 返回 "****"，否则返回前 4 位 + "****" + 后 4 位。
        raise NotImplementedError("请实现 LLMConfig.masked_api_key()")


@dataclass(slots=True)
class LLMResponse:
    """统一的 LLM 调用响应对象，屏蔽底层 SDK 嵌套细节。"""

    content: str
    model: str
    finish_reason: str | None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: float
    response_id: str | None = None


class LLMClient:
    """无状态、可复用的 OpenAI 兼容协议 LLM 客户端。"""

    def __init__(self, config: LLMConfig) -> None:
        """初始化底层 SDK 客户端并保存配置。"""
        self.config = config
        # TODO: 初始化 self._client = OpenAI(...)，传入 api_key、base_url 和 timeout。
        # 提示：客户端对象在 __init__ 中创建一次并在整个实例生命周期复用。
        self._client: OpenAI | None = None
        raise NotImplementedError("请实现 LLMClient.__init__()")

    @staticmethod
    def _validate_messages(messages: list[dict[str, str]]) -> None:
        """校验 messages 结构合法性。"""
        # TODO:
        # 1. 若 messages 为空列表，抛出 ValueError。
        # 2. 检查每条消息是否为 dict，且包含合法的 "role"（system/user/assistant）和字符串 "content"。
        raise NotImplementedError("请实现 LLMClient._validate_messages()")

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        top_p: float | None = None,
        stop: str | list[str] | None = None,
        extra_params: dict[str, Any] | None = None,
    ) -> LLMResponse:
        """发送 Chat Completion 请求并返回标准化的 LLMResponse。

        Args:
            messages: 对话消息列表。
            model: 覆盖默认模型名（可选）。
            temperature: 覆盖默认采样温度（可选）。
            max_tokens: 覆盖默认最大输出 Token 数（可选）。
            top_p: 核采样阈值（可选，仅在非 None 时传递）。
            stop: 停止词（可选，仅在非 None 时传递）。
            extra_params: 透传给 SDK 的额外参数（如 response_format / seed 等）。

        Returns:
            标准化后的 LLMResponse。
        """
        # TODO:
        # 1. 调用 self._validate_messages(messages) 校验输入。
        # 2. 组装请求字典 payload：设置 model / messages / temperature / max_tokens；
        #    仅当 top_p、stop 不为 None 时加入；若有 extra_params 则合并进去。
        # 3. 用 time.perf_counter() 记录起止时间并调用 self._client.chat.completions.create(**payload)。
        # 4. 安全解析 choices[0].message.content、finish_reason、usage、id，构造并返回 LLMResponse。
        # 提示：若 raw.choices 为空，抛出 RuntimeError；usage 为 None 时 Token 计为 0。
        _ = time.perf_counter
        raise NotImplementedError("请实现 LLMClient.chat()")

    def ask(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> LLMResponse:
        """便捷单轮问答方法，内部构造 messages 后调用 self.chat()。"""
        # TODO:
        # 若提供了 system_prompt，先加入 {"role": "system", "content": system_prompt}；
        # 再加入 {"role": "user", "content": prompt}，最后返回 self.chat(messages, **kwargs)。
        raise NotImplementedError("请实现 LLMClient.ask()")


def run_parameter_experiments(client: LLMClient) -> None:
    """测试不同模型参数（temperature / max_tokens / stop）对输出的影响。"""
    # TODO:
    # 设计 3 组对照实验，调用 client.ask(...) 并打印：
    # - 实验 1：temperature=0.0 vs temperature=0.9（观察输出稳定性与多样性）
    # - 实验 2：max_tokens=30 vs max_tokens=200（观察 finish_reason 是否为 "length"）
    # - 实验 3：使用 stop=["3."] 让模型列举 5 个要点，观察是否在第 3 点前自动停止
    raise NotImplementedError("请实现 run_parameter_experiments()")


if __name__ == "__main__":
    print("=== Day 37 LLMClient 自测 ===")
    try:
        cfg = LLMConfig.from_env()
        print(f"已加载配置: base_url={cfg.base_url}, model={cfg.model}, key={cfg.masked_api_key()}")

        client = LLMClient(cfg)
        resp = client.ask(
            "请列出后端工程师封装独立 LLMClient 的 3 个核心好处，每条不超过 25 字。",
            system_prompt="你是一位资深 Python 后端架构师，回答简洁清晰。",
            temperature=0.1,
            max_tokens=200,
        )
        print(
            f"\n[单轮测试]\n内容:\n{resp.content}\n"
            f"finish_reason={resp.finish_reason}, tokens={resp.total_tokens}, "
            f"latency={resp.latency_ms:.1f}ms"
        )

        print("\n=== 开始参数对照实验 ===")
        run_parameter_experiments(client)
    except (NotImplementedError, ValueError) as exc:
        print(f"[提示] {exc}")
