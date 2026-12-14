"""Day 24（第 5 周）动手练习（Part 2/2）：独立可复用的 LLMClient 封装。

学习目标 / 业务背景：
    在真实工程中，绝不应把 ``OpenAI(...)`` 与多层嵌套的 ``resp.choices[0].message.content``
    散落在每个业务路由里。本练习带你封装一个干净、无状态、强类型的 ``LLMClient``，
    统一管理配置加载与密钥脱敏（``LLMConfig``）、输入校验、耗时统计（``latency_ms``）
    和标准化返回结构（``LLMResponse``）。后续 Day 25 ~ Day 28 及最终 Research Agent 项目均可直接复用或扩展此类。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install openai python-dotenv
    2. 配置 ``.env``（填入 ``LLM_API_KEY``、可选 ``LLM_BASE_URL`` / ``LLM_MODEL`` / ``LLM_TIMEOUT``）。
    3. 运行自测：
       python week05-llm-api-prompting/day24-llm-fundamentals-client/llm_client.py

任务清单：
    1. ``LLMConfig.from_env()``：从环境变量安全加载配置并转换超时数值类型。
    2. ``LLMConfig.masked_api_key()``：返回脱敏 API Key，杜绝日志泄露明文密钥。
    3. ``LLMClient.__init__(config)``：一次性初始化并复用底层 ``OpenAI`` 客户端。
    4. ``LLMClient._validate_messages(messages)``：提前拦截空消息、非法角色或非字符串内容。
    5. ``LLMClient.chat(...)``：组装请求 payload、计时调用 API 并标准化解析为 ``LLMResponse``。
    6. ``LLMClient.ask(prompt, *, system_prompt=None, **kwargs)``：单轮问答快捷入口。
    7. ``run_parameter_experiments(client)``：对照测试 ``temperature`` / ``max_tokens`` / ``stop`` 参数效果。

核心工具与函数参数速查（API Reference）：
    1. @dataclasses.dataclass(slots=True, frozen=False)
       - 参数：``slots=True``（Python 3.10+）自动生成 ``__slots__``，减少内存占用并防止误拼属性名动态挂属性。
       - 用途：定义轻量的配置对象 ``LLMConfig`` 与响应 DTO ``LLMResponse``。

    2. @classmethod 与 @staticmethod
       - ``@classmethod``（如 ``LLMConfig.from_env(cls)``）：第一参数是类对象 ``cls``，适合做命名工厂构造方法。
       - ``@staticmethod``（如 ``LLMClient._validate_messages(messages)``）：不依赖实例或类状态的纯校验工具函数。

    3. openai.OpenAI(
           *,
           api_key: str,
           base_url: str | None = None,
           timeout: float | httpx.Timeout | None = None,
       ) -> OpenAI
       - 参数：
         * ``timeout`` (float)：单次 HTTP 请求超时秒数（如 ``30.0``），避免上游卡死耗尽后端工作线程。
       - 生命周期规范：底层持有一个 ``httpx.Client`` 连接池，应在 ``__init__`` 中创建一次并在整个实例生命周期复用，
         切勿在每次 ``chat()`` 调用中重复 ``OpenAI(...)``！

    4. client.chat.completions.create(**payload) -> ChatCompletion
       - 常用 payload 键与类型：
         * ``model`` (str)：模型名
         * ``messages`` (list[dict[str, str]])：对话上下文
         * ``temperature`` (float)：采样温度（``0.0 ~ 2.0``）
         * ``max_tokens`` (int)：最大输出 Token 数
         * ``top_p`` (float)：核采样概率阈值（``0.0 < top_p <= 1.0``，仅在非 None 时传递；通常与 temperature 二选一调优）
         * ``stop`` (str | list[str])：停止序列（模型一旦生成该字符串立即停止且不包含该停止词，最多 4 个）
         * ``extra_params`` 透传项：例如 ``response_format={"type": "json_object"}``、``seed=42``。
       - 响应解析注意事项：
         * ``raw.choices`` 为空列表时需抛 ``RuntimeError``。
         * ``raw.usage`` 可能为 ``None``，此时 ``prompt_tokens`` / ``completion_tokens`` / ``total_tokens`` 均兜底为 ``0``。
         * ``raw.id`` 为服务端生成的请求 ID（如 ``"chatcmpl-..."``），便于线上排障追踪。

    5. time.perf_counter() -> float
       - 返回值：高精度单调递增时钟（单位：秒），不受系统时间校时回拨影响。
       - 计算毫秒耗时：``latency_ms = (time.perf_counter() - start) * 1000.0``。

    6. os.getenv(key: str, default: str | None = None) & float(s: str) -> float
       - 异常提示：解析 ``LLM_TIMEOUT`` 时若环境变量是无效字符串（如 ``"abc"``）会抛出 ``ValueError``，建议给出清晰报错。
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
    """LLM 客户端配置数据类。"""

    api_key: str
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    timeout: float = 30.0
    default_temperature: float = 0.2
    default_max_tokens: int = 1024

    @classmethod
    def from_env(cls) -> LLMConfig:
        """从进程环境变量加载配置并构造 ``LLMConfig`` 实例。

        读取的环境变量：
            - ``LLM_API_KEY`` (必填，首尾空白会被去除)
            - ``LLM_BASE_URL`` (可选，默认 ``"https://api.openai.com/v1"``)
            - ``LLM_MODEL`` (可选，默认 ``"gpt-4o-mini"``)
            - ``LLM_TIMEOUT`` (可选，默认 ``"30.0"``，解析为 ``float``)

        Returns:
            LLMConfig: 填充完毕的配置对象。

        Raises:
            ValueError: 当 ``LLM_API_KEY`` 缺失/为空空白，或 ``LLM_TIMEOUT`` 无法转为正浮点数时抛出。

        实现步骤与边界条件：
            1. 读取 ``api_key = os.getenv("LLM_API_KEY", "").strip()``；为空时抛出带指引的 ``ValueError``。
            2. 读取 ``base_url`` 与 ``model``（注意处理环境变量设为空字符串时回退默认值）。
            3. 将 ``LLM_TIMEOUT`` 转为 ``float``，校验 ``timeout > 0``（非法字符串或非正数抛 ``ValueError``）。
            4. 返回 ``cls(api_key=api_key, base_url=base_url, model=model, timeout=timeout)``。
        """
        # TODO: 读取上述环境变量并构造 LLMConfig 实例。
        # 提示：若 LLM_API_KEY 为空或未设置，抛出清晰的 ValueError；
        # 注意把 LLM_TIMEOUT 转换为 float。
        raise NotImplementedError("请实现 LLMConfig.from_env()")

    def masked_api_key(self) -> str:
        """返回脱敏后的 API Key，便于安全打印到启动日志与排障信息。

        Returns:
            str: 脱敏字符串；若 ``len(self.api_key) <= 8`` 返回 ``"****"``，
                否则返回 ``f"{self.api_key[:4]}****{self.api_key[-4:]}"``
                （例如 ``"sk-p****9a2f"``）。

        Raises:
            无。

        实现步骤与边界条件：
            - 边界用例：空字符串 ``""`` 或 8 位短密钥均应返回 ``"****"``，绝不可切片重叠暴露完整密钥！
        """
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
        """初始化底层 ``OpenAI`` SDK 客户端并保存配置。

        Args:
            config (LLMConfig): 包含密钥、网关地址、默认模型及超时设置的配置对象。

        Raises:
            ValueError: 若 ``config.api_key`` 为空时（可选防御校验）。

        实现步骤与边界条件：
            1. 保存 ``self.config = config``。
            2. 创建并复用底层连接池客户端：
               ``self._client = OpenAI(api_key=config.api_key, base_url=config.base_url, timeout=config.timeout)``。
        """
        self.config = config
        # TODO: 初始化 self._client = OpenAI(...)，传入 api_key、base_url 和 timeout。
        # 提示：客户端对象在 __init__ 中创建一次并在整个实例生命周期复用。
        self._client: OpenAI | None = None
        raise NotImplementedError("请实现 LLMClient.__init__()")

    @staticmethod
    def _validate_messages(messages: list[dict[str, str]]) -> None:
        """校验 ``messages`` 列表及每条消息的结构合法性。

        Args:
            messages (list[dict[str, str]]): 待发送的对话消息列表。

        Returns:
            None: 校验通过时静默返回。

        Raises:
            ValueError: 遇到以下任意非法情况时抛出：
                - ``messages`` 不是非空列表（空列表 ``[]``）
                - 某条消息不是 ``dict``
                - 缺少 ``"role"`` 或其值不在 ``{"system", "user", "assistant"}`` 内
                - 缺少 ``"content"`` 或其值不是 ``str``

        实现步骤与边界条件：
            1. 检查 ``if not isinstance(messages, list) or not messages`` -> ``raise ValueError(...)``。
            2. 定义合法角色集合 ``valid_roles = {"system", "user", "assistant"}``。
            3. 使用 ``enumerate(messages)`` 逐条检查类型、``role`` 与 ``content``，报错信息带上索引 ``idx`` 方便排错。
        """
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
        """发送 Chat Completion 请求并返回标准化的 ``LLMResponse``。

        Args:
            messages (list[dict[str, str]]): 对话消息列表（必须非空且结构合法）。
            model (str | None): 覆盖默认模型名；为 ``None`` 时使用 ``self.config.model``。
            temperature (float | None): 覆盖默认采样温度；为 ``None`` 时使用 ``self.config.default_temperature``
                （注意：必须用 ``is not None`` 判断，切勿写 ``temperature or ...``，否则 ``0.0`` 会被当成 False 覆盖！）。
            max_tokens (int | None): 覆盖默认最大输出 Token 数；为 ``None`` 时使用 ``self.config.default_max_tokens``。
            top_p (float | None): 核采样阈值（可选，仅在非 ``None`` 时写入 payload）。
            stop (str | list[str] | None): 停止词或停止词列表（可选，仅在非 ``None`` 时写入 payload）。
            extra_params (dict[str, Any] | None): 透传给 SDK 的额外参数（如 ``{"response_format": {"type": "json_object"}}``）。

        Returns:
            LLMResponse: 标准化后的响应对象（包含文本、模型名、结束原因、Token 用量、毫秒耗时与响应 ID）。

        Raises:
            ValueError: ``messages`` 校验不通过时抛出。
            RuntimeError: 客户端未初始化，或上游响应的 ``raw.choices`` 为空时抛出。

        实现步骤与边界条件：
            1. 调用 ``self._validate_messages(messages)`` 校验输入，并确认 ``self._client is not None``。
            2. 组装 ``payload: dict[str, Any]``：
               - ``model``、``messages``、``temperature``（用 ``if temperature is not None``！）、``max_tokens``
               - 仅当 ``top_p is not None`` 时设置 ``payload["top_p"] = top_p``
               - 仅当 ``stop is not None`` 时设置 ``payload["stop"] = stop``
               - 若 ``extra_params`` 非空，调用 ``payload.update(extra_params)``
            3. 使用 ``start = time.perf_counter()`` 计时并执行 ``raw = self._client.chat.completions.create(**payload)``，
               计算 ``latency_ms = (time.perf_counter() - start) * 1000.0``。
            4. 校验 ``raw.choices`` 非空；提取 ``content = raw.choices[0].message.content or ""``、
               ``finish_reason = raw.choices[0].finish_reason``；若 ``raw.usage`` 为 ``None`` 则三项 Token 均记为 ``0``。
            5. 构造并返回 ``LLMResponse(...)``。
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
        """便捷单轮问答方法，内部构造 ``messages`` 后委托给 ``self.chat()``。

        Args:
            prompt (str): 本轮用户问题或指令。
            system_prompt (str | None): 可选系统提示词；为 ``None`` 或空时可不加 system 消息。
            **kwargs (Any): 透传给 ``self.chat()`` 的全部关键字参数（如 ``temperature``、``max_tokens``、``stop`` 等）。

        Returns:
            LLMResponse: ``self.chat()`` 返回的标准化响应对象。

        Raises:
            ValueError / RuntimeError: 由底层 ``self.chat()`` 传播抛出。

        实现步骤与边界条件：
            1. 初始化空列表 ``messages: list[dict[str, str]] = []``。
            2. 若 ``system_prompt`` 非空（如 ``system_prompt is not None and system_prompt.strip()``），
               先追加 ``{"role": "system", "content": system_prompt}``。
            3. 追加 ``{"role": "user", "content": prompt}``。
            4. 返回 ``self.chat(messages, **kwargs)``。
        """
        # TODO:
        # 若提供了 system_prompt，先加入 {"role": "system", "content": system_prompt}；
        # 再加入 {"role": "user", "content": prompt}，最后返回 self.chat(messages, **kwargs)。
        raise NotImplementedError("请实现 LLMClient.ask()")


def run_parameter_experiments(client: LLMClient) -> None:
    """运行 3 组模型参数对照实验，直观感受 ``temperature``、``max_tokens`` 与 ``stop`` 的作用。

    Args:
        client (LLMClient): 已初始化好的 ``LLMClient`` 实例。

    Returns:
        None: 将各组实验结果与关键元数据（``finish_reason``、``total_tokens``、``latency_ms``）打印到终端。

    实现步骤与边界条件：
        1. 实验 1（采样温度）：用同一创意类 prompt，分别在 ``temperature=0.0`` 和 ``temperature=0.9`` 下各调 1~2 次，
           观察输出的稳定性与发散度。
        2. 实验 2（长度截断）：用同一说明类 prompt，分别传 ``max_tokens=30`` 与 ``max_tokens=200``，
           重点打印 ``resp.finish_reason`` 验证前者是否为 ``"length"``、后者是否为 ``"stop"``。
        3. 实验 3（停止词）：让模型用编号 ``1. 2. 3. 4. 5.`` 列举 5 个要点，并传入 ``stop=["3."]``，
           观察模型是否在即将输出 ``"3."`` 前戛然而止且 ``finish_reason`` 为 ``"stop"``。
    """
    # TODO:
    # 设计 3 组对照实验，调用 client.ask(...) 并打印：
    # - 实验 1：temperature=0.0 vs temperature=0.9（观察输出稳定性与多样性）
    # - 实验 2：max_tokens=30 vs max_tokens=200（观察 finish_reason 是否为 "length"）
    # - 实验 3：使用 stop=["3."] 让模型列举 5 个要点，观察是否在第 3 点前自动停止
    raise NotImplementedError("请实现 run_parameter_experiments()")


if __name__ == "__main__":
    print("=== Day 24 LLMClient 自测 ===")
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
