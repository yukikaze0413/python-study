"""Day 28（第 5 周）动手练习（Part 1/2）：FastAPI 论文摘要服务（整合 Client + Prompt + JSON + Streaming + 容错）。

学习目标 / 业务背景：
    将第 5 周全部技能（Client 封装、Prompt 工程、Pydantic 结构化抽取与自动修复、SSE 流式输出、
    超时重试与领域异常映射）整合成一个具备清晰分层架构的生产级 FastAPI 服务，并通过 ``Protocol``
    与 ``Depends`` 依赖注入实现完全解耦，让同目录 ``test_llm_service.py`` 能够 100% 离线确定性测试。

架构分层一览：
    1. 领域异常层：``ServiceError`` / ``UpstreamTimeoutError(504)`` / ``UpstreamRateLimitError(429)`` / ``InvalidModelOutputError(502)``
    2. 接口 Schema 层：``PaperSummaryRequest`` / ``UsageInfo`` / ``PaperSummaryData`` / ``PaperSummaryResponse``
    3. 网关抽象层：``LLMGatewayProtocol``（契约） + ``OpenAILLMGateway``（真实 SDK 实现）
    4. 业务服务层：``PaperSummaryService``（不依赖 FastAPI，封装 Prompt、JSON 修复循环与 SSE 格式化）
    5. HTTP 路由层：``/health``、``POST /api/v1/summarize``、``POST /api/v1/summarize/stream``

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install fastapi uvicorn openai httpx "pydantic>=2.0" python-dotenv
    2. 启动本地开发服务：
       uvicorn app:app --reload --port 8000 --app-dir week05-llm-api-prompting/day28-llm-service-testing
    3. 打开在线 Swagger 文档调试：
       http://127.0.0.1:8000/docs
    4. 运行同目录自动化测试（无需真实 API Key）：
       pytest week05-llm-api-prompting/day28-llm-service-testing/test_llm_service.py -v

任务清单：
    1. ``OpenAILLMGateway.__init__`` / ``.chat`` / ``.stream_chat``：初始化客户端、退避重试与异常转译。
    2. ``PaperSummaryService._clean_json_text``：剥离围栏并提取 JSON 对象文本。
    3. ``PaperSummaryService.build_structured_messages`` & ``.build_stream_messages``：构建中/英文结构化与流式 Prompt。
    4. ``PaperSummaryService.summarize_structured``：执行结构化摘要、累计 Token、校验失败自动修复。
    5. ``PaperSummaryService.summarize_stream_sse``：包装文本增量流为标准 SSE 事件流（含 ``[DONE]`` 与 ``error`` 帧）。
    6. ``summarize_paper`` & ``summarize_paper_stream``：补全两个 FastAPI 路由及 ``ServiceError`` -> ``HTTPException`` 映射。

核心工具与函数参数速查（API Reference）：
    1. typing.Protocol
       - 作用：结构化子类型（鸭子类型静态契约）。任何实现了 ``default_model``、``chat()``、``stream_chat()``
         的类（无论是真实 ``OpenAILLMGateway`` 还是测试用 ``FakeLLMGateway``）无需显式继承即可满足该协议。

    2. fastapi.FastAPI / @app.get(path) / @app.post(path, response_model=...)
       fastapi.Depends(dependency: Callable)
       - 作用：``Depends(get_paper_summary_service)`` 声明路由依赖；单元测试可通过
         ``app.dependency_overrides[get_paper_summary_service] = lambda: fake_service`` 无侵入替换真实网关。

    3. fastapi.Response & fastapi.HTTPException(status_code: int, detail: Any = None)
       - ``response.headers["X-Request-ID"] = request_id``：向普通 JSON 响应注入请求追踪 ID。
       - ``HTTPException``：在路由层把领域异常 ``ServiceError`` 精准映射为 HTTP 429 / 502 / 504 / 500 JSON 错误体，
         ``detail`` 支持直接传字典 ``{"request_id": request_id, "message": exc.message}``。

    4. fastapi.responses.StreamingResponse(
           content: Iterable[str | bytes] | AsyncIterable[str | bytes],
           status_code: int = 200,
           headers: Mapping[str, str] | None = None,
           media_type: str | None = None,
       )
       - SSE 黄金配置：
         * ``media_type="text/event-stream"``：声明 SSE 媒体类型。
         * ``headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "X-Request-ID": request_id}``：
           禁用浏览器与 Nginx 反向代理缓冲，保证每个 token 产生后毫秒级推送到客户端！

    5. functools.lru_cache(maxsize: int | None = 1)
       - 作用：缓存 ``get_paper_summary_service()`` 的返回值，使应用进程级复用同一 ``OpenAI`` 连接池实例。

    6. uuid.uuid4().hex[:12]
       - 作用：生成 12 位随机十六进制请求追踪 ID，贯穿响应头、响应体与全部服务端日志，便于按请求排查线上问题。

    7. pydantic.BaseModel / Field / Literal["zh", "en"] / ValidationError
       - 路由请求体校验：当客户端传入少于 30 字符的 ``text`` 或非法 ``language`` 时，FastAPI 自动拦截并返回 HTTP 422。
       - ``PaperSummaryData.model_json_schema()`` / ``PaperSummaryData.model_validate(data)``：结构化抽取与校验核心。

    8. openai.OpenAI(..., timeout=httpx.Timeout(...), max_retries=0) 与异常转译：
       - ``APITimeoutError`` / ``APIConnectionError`` -> 重试耗尽抛 ``UpstreamTimeoutError`` (504)
       - ``RateLimitError`` -> 重试耗尽抛 ``UpstreamRateLimitError`` (429)
       - ``InternalServerError`` -> 重试耗尽抛 ``ServiceError(..., status_code=502)``
       - ``AuthenticationError`` / ``BadRequestError`` -> 绝不重试，直接抛 ``ServiceError``。
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Literal, Protocol

import httpx
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import StreamingResponse
from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    OpenAI,
    RateLimitError,
)
from pydantic import BaseModel, Field, ValidationError

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("week05.paper_summary_api")


# ---------------------------------------------------------------------------
# 1. 领域异常定义（供路由层精准映射为 HTTP 状态码）
# ---------------------------------------------------------------------------


class ServiceError(Exception):
    """论文摘要服务异常基类。"""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class UpstreamTimeoutError(ServiceError):
    """上游 LLM 建连或读取超时（映射 HTTP 504 Gateway Timeout）。"""

    def __init__(self, message: str = "上游 LLM 服务响应超时") -> None:
        super().__init__(message, status_code=504)


class UpstreamRateLimitError(ServiceError):
    """上游 LLM 触发限流（映射 HTTP 429 Too Many Requests）。"""

    def __init__(self, message: str = "上游 LLM 服务触发限流，请稍后重试") -> None:
        super().__init__(message, status_code=429)


class InvalidModelOutputError(ServiceError):
    """模型输出多次修复后仍无法满足 Schema（映射 HTTP 502 Bad Gateway）。"""

    def __init__(self, message: str = "模型未能生成合法的结构化摘要") -> None:
        super().__init__(message, status_code=502)


# ---------------------------------------------------------------------------
# 2. API 请求与响应 Pydantic Schema
# ---------------------------------------------------------------------------


class PaperSummaryRequest(BaseModel):
    """论文摘要请求体。"""

    text: str = Field(
        ...,
        min_length=30,
        max_length=20000,
        description="待摘要的论文标题、摘要或正文片段（30~20000 字符）",
    )
    language: Literal["zh", "en"] = Field(
        default="zh",
        description="输出摘要语言（zh 或 en）",
    )
    max_tokens: int = Field(
        default=1024,
        ge=128,
        le=4096,
        description="单次生成的最大 Token 数",
    )


class UsageInfo(BaseModel):
    """Token 用量统计。"""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class PaperSummaryData(BaseModel):
    """结构化论文摘要内容 Schema。"""

    title: str = Field(..., min_length=1, description="论文标题（原文未提及时可归纳简短标题）")
    research_problem: str = Field(..., min_length=1, description="研究问题概述")
    methodology: str = Field(..., min_length=1, description="核心方法概述")
    key_findings: list[str] = Field(default_factory=list, description="主要实验结果与发现")
    limitations: list[str] = Field(default_factory=list, description="论文提及的局限性，未提及则为 []")
    keywords: list[str] = Field(..., min_length=1, description="3~5 个关键技术标签")
    one_sentence_summary: str = Field(..., min_length=1, description="一句话总结核心贡献")


class PaperSummaryResponse(BaseModel):
    """结构化论文摘要接口统一返回体。"""

    request_id: str
    model: str
    latency_ms: float
    usage: UsageInfo
    summary: PaperSummaryData


# ---------------------------------------------------------------------------
# 3. 协议抽象层（LLMGatewayProtocol），便于同目录 test_llm_service.py 单元测试 Mock 注入
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class GatewayChatResult:
    """底层 LLM 网关单次调用返回值。"""

    content: str
    model: str
    finish_reason: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class LLMGatewayProtocol(Protocol):
    """LLM 网关接口契约（真实实现与测试 Fake 实现均遵循此协议）。"""

    @property
    def default_model(self) -> str: ...

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.1,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> GatewayChatResult: ...

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Iterator[str]: ...


class OpenAILLMGateway:
    """基于 OpenAI 兼容 SDK 的真实 LLM 网关实现（带超时、指数退避重试与领域异常转译）。"""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        """初始化 OpenAI 兼容网关客户端。

        Args:
            api_key (str): API 密钥。
            base_url (str): 兼容 OpenAI 协议的网关基地址。
            model (str): 默认模型名称。
            timeout (float): 读超时秒数，默认 ``30.0``。
            max_retries (int): 网关层最大重试次数，默认 ``2``。

        实现步骤与边界条件：
            - 使用 ``httpx.Timeout(connect=5.0, read=timeout, write=10.0, pool=5.0)`` 配置细粒度超时；
            - 传入 ``max_retries=0`` 关闭 SDK 内置重试，统一由网关层控制退避与异常转译。
        """
        self._model = model
        self._max_retries = max_retries
        # TODO: 初始化 self._client = OpenAI(api_key=..., base_url=..., timeout=httpx.Timeout(...), max_retries=0)
        self._client: OpenAI | None = None
        _ = (api_key, base_url, timeout, httpx.Timeout)

    @property
    def default_model(self) -> str:
        return self._model

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.1,
        max_tokens: int = 1024,
        json_mode: bool = False,
    ) -> GatewayChatResult:
        """发起非流式对话请求，整合超时、指数退避重试与领域异常转换。

        Args:
            messages (list[dict[str, str]]): OpenAI Chat 格式消息列表。
            temperature (float): 采样温度，默认 ``0.1``。
            max_tokens (int): 最大输出 Token 数，默认 ``1024``。
            json_mode (bool): 为 ``True`` 时附加 ``response_format={"type": "json_object"}``。

        Returns:
            GatewayChatResult: 包含模型输出文本、实际模型名、结束原因与 Token 用量的统一结构。

        Raises:
            UpstreamTimeoutError: 超时或连接错误重试耗尽时抛出（HTTP 504）。
            UpstreamRateLimitError: 429 限流重试耗尽时抛出（HTTP 429）。
            ServiceError: 上游 5xx 重试耗尽（502）、或 401/400 不可重试错误（500/400）或空响应时抛出。

        实现步骤与边界条件：
            1. 确认 ``self._client is not None``，构造请求字典 ``payload``（按需加入 ``response_format``）。
            2. 循环 ``attempt in range(self._max_retries + 1)``：
               - 捕获 ``(APITimeoutError, APIConnectionError, RateLimitError, InternalServerError)``：
                 若未耗尽则按指数退避 ``time.sleep(0.5 * (2 ** attempt))`` 重试；
                 耗尽时按具体异常类型分别转译为 ``UpstreamTimeoutError`` / ``UpstreamRateLimitError`` / ``ServiceError(502)``。
               - 捕获 ``(AuthenticationError, BadRequestError)``：绝不重试，记录错误日志并直接抛 ``ServiceError``。
            3. 成功响应后防御提取 ``choices[0].message.content`` 与 ``usage``（为 None 时置 0），返回 ``GatewayChatResult``。
        """
        # TODO:
        # 1. 构造请求参数，若 json_mode=True 则附带 response_format={"type": "json_object"}。
        # 2. 对 APITimeoutError / APIConnectionError / RateLimitError / InternalServerError 做指数退避重试；
        #    重试耗尽后分别转换为 UpstreamTimeoutError / UpstreamRateLimitError / ServiceError(502)。
        # 3. 对 AuthenticationError / BadRequestError 不重试，直接记录日志并抛出 ServiceError。
        # 4. 解析并返回 GatewayChatResult。
        _ = (
            APIConnectionError,
            APITimeoutError,
            AuthenticationError,
            BadRequestError,
            InternalServerError,
            RateLimitError,
        )
        raise NotImplementedError("请实现 OpenAILLMGateway.chat()")

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Iterator[str]:
        """发起流式对话请求，逐块 ``yield`` 非空文本增量。

        Args:
            messages (list[dict[str, str]]): OpenAI Chat 格式消息列表。
            temperature (float): 采样温度，默认 ``0.2``。
            max_tokens (int): 最大输出 Token 数，默认 ``1024``。

        Yields:
            str: 模型实时生成的非空文本片段。

        Raises:
            UpstreamTimeoutError / UpstreamRateLimitError / ServiceError: 建连阶段失败时抛出对应领域异常。

        实现步骤与边界条件：
            1. 仅在建立流式连接阶段（``self._client.chat.completions.create(..., stream=True)``）应用重试与异常转译。
            2. 遍历 ``stream``，跳过空的 ``chunk.choices`` 以及 ``delta.content`` 为 ``None``/空字符串的帧，逐块 ``yield``。
        """
        # TODO:
        # 1. 建立流式连接（建连阶段可复用重试逻辑）。
        # 2. 遍历 stream，安全提取非空 delta.content 并 yield。
        raise NotImplementedError("请实现 OpenAILLMGateway.stream_chat()")


# ---------------------------------------------------------------------------
# 4. 业务服务层（PaperSummaryService）：Prompt 装配 + JSON 修复 + SSE 包装
# ---------------------------------------------------------------------------


class PaperSummaryService:
    """论文摘要核心业务逻辑层，不依赖 FastAPI 框架细节。"""

    def __init__(self, gateway: LLMGatewayProtocol, max_repair_attempts: int = 2) -> None:
        self.gateway = gateway
        self.max_repair_attempts = max_repair_attempts

    @property
    def model_name(self) -> str:
        return self.gateway.default_model

    @staticmethod
    def _clean_json_text(raw_text: str) -> str:
        """从模型输出中剥离 Markdown 代码块并提取最外层 JSON 对象文本。

        Args:
            raw_text (str): 模型原始输出字符串。

        Returns:
            str: 以 ``{`` 开头、``}`` 结尾的候选 JSON 字符串。

        Raises:
            ValueError: 文本为空或找不到有效 ``{ ... }`` 对象边界时抛出。

        实现步骤与边界条件：
            - 复用 Day 26 的清洗逻辑：先正则匹配 `` ```(?:json)?\\s*(\\{.*\\})\\s*``` ``（``re.DOTALL``），
              未命中再取第一个 ``{`` 到最后一个 ``}`` 的子串；找不到合法边界时抛 ``ValueError``。
        """
        # TODO: 复用 Day 26 的提取逻辑（正则匹配 ```json ... ``` 或定位首尾 `{}`）。
        _ = re.DOTALL
        raise NotImplementedError("请实现 PaperSummaryService._clean_json_text()")

    @staticmethod
    def build_structured_messages(text: str, language: Literal["zh", "en"]) -> list[dict[str, str]]:
        """构建结构化论文摘要的 Prompt ``messages``（内嵌 ``PaperSummaryData`` JSON Schema）。

        Args:
            text (str): 论文原文文本。
            language (Literal["zh", "en"]): 目标摘要语言（``"zh"`` 输出中文，``"en"`` 输出英文）。

        Returns:
            list[dict[str, str]]: 包含 ``system`` 与 ``user`` 两条消息的列表。

        实现步骤与边界条件：
            1. 导出 ``schema_str = json.dumps(PaperSummaryData.model_json_schema(), ensure_ascii=False, indent=2)``。
            2. 在 system prompt 中明确写入 ``JSON`` 关键字（兼容 JSON Mode）、目标语言要求、严禁编造防幻觉约束与 ``schema_str``。
            3. 用 ``<paper>\\n{text}\\n</paper>`` 构造 user 消息并返回 ``[system_msg, user_msg]``。
        """
        # TODO:
        # 1. 导出 PaperSummaryData.model_json_schema() JSON 字符串。
        # 2. 根据 language 设置输出语言要求（中文或英文），强调不得编造原文未提及数据。
        # 3. 用 <paper>...</paper> 包裹 text，返回 [system_msg, user_msg]。
        _ = json.dumps
        raise NotImplementedError("请实现 PaperSummaryService.build_structured_messages()")

    @staticmethod
    def build_stream_messages(text: str, language: Literal["zh", "en"]) -> list[dict[str, str]]:
        """构建流式 Markdown 论文摘要的 Prompt ``messages``。

        Args:
            text (str): 论文原文文本。
            language (Literal["zh", "en"]): 目标摘要语言（``"zh"`` 或 ``"en"``）。

        Returns:
            list[dict[str, str]]: 包含 ``system`` 与 ``user`` 两条消息的列表。

        实现步骤与边界条件：
            - 参考 Day 25 的 V2 固定结构模板，根据 ``language`` 指示输出结构清晰的 Markdown 分节摘要，
              并用 ``<paper>...</paper>`` 包裹论文原文。
        """
        # TODO: 参考 Day 25 的 V2 固定结构模板，返回适合流式阅读的 [system_msg, user_msg]。
        raise NotImplementedError("请实现 PaperSummaryService.build_stream_messages()")

    def summarize_structured(
        self,
        req: PaperSummaryRequest,
        request_id: str,
    ) -> PaperSummaryResponse:
        """执行结构化论文摘要，含 Pydantic 校验、多轮修复重试与累计 Token/耗时统计。

        Args:
            req (PaperSummaryRequest): 经过入口校验的摘要请求对象。
            request_id (str): 本次请求的唯一追踪 ID。

        Returns:
            PaperSummaryResponse: 完整的接口响应对象（含 ``request_id``、``model``、``latency_ms``、
                累计 ``usage`` 及校验通过的 ``summary``）。

        Raises:
            UpstreamTimeoutError / UpstreamRateLimitError / ServiceError: 上游网关错误直接向上传播。
            InvalidModelOutputError: 初始尝试与全部 ``max_repair_attempts`` 轮修复均未能产出合法
                ``PaperSummaryData`` 时抛出（对应 HTTP 502）。

        实现步骤与边界条件：
            1. 记录 ``start = time.perf_counter()``，初始化累计变量 ``total_prompt = total_completion = total_tokens = 0``，
               调用 ``messages = self.build_structured_messages(req.text, req.language)``。
            2. 循环最多 ``1 + self.max_repair_attempts`` 次：
               - 调用 ``result = self.gateway.chat(messages, temperature=0.1, max_tokens=req.max_tokens, json_mode=True)``；
               - 累加三项 Token 用量并记录最新 ``model = result.model``；
               - 尝试 ``cleaned = self._clean_json_text(result.content)`` -> ``parsed = json.loads(cleaned)``
                 -> ``summary_data = PaperSummaryData.model_validate(parsed)``；
               - 校验通过则计算 ``latency_ms``，记录 ``logger.info(...)`` 并返回 ``PaperSummaryResponse(...)``；
               - 捕获 ``(ValueError, json.JSONDecodeError, ValidationError) as err``：记录 warning 日志，
                 把错误输出作为 ``assistant`` 消息、具体错误原因作为 ``user`` 修复消息追加到 ``messages`` 后重试。
            3. 循环耗尽仍失败，抛出 ``InvalidModelOutputError(f"模型输出多次修复失败: {last_err}")``。
        """
        # TODO:
        # 1. 记录开始时间 start = time.perf_counter()，构建 messages。
        # 2. 循环最多 (1 + self.max_repair_attempts) 次调用 self.gateway.chat(..., json_mode=True)：
        #    - 累加每轮调用的 prompt_tokens / completion_tokens / total_tokens
        #    - 调用 _clean_json_text -> json.loads -> PaperSummaryData.model_validate
        #    - 校验通过则记录 INFO 日志并返回 PaperSummaryResponse
        #    - 校验失败则把错误输出和具体错误信息追加到 messages 进行下一轮修复
        # 3. 耗尽修复次数仍失败，抛出 InvalidModelOutputError。
        _ = (time.perf_counter, ValidationError)
        raise NotImplementedError("请实现 PaperSummaryService.summarize_structured()")

    def summarize_stream_sse(
        self,
        req: PaperSummaryRequest,
        request_id: str,
    ) -> Iterator[str]:
        """生成标准 SSE 格式的流式论文摘要事件流。

        Args:
            req (PaperSummaryRequest): 经过入口校验的摘要请求对象。
            request_id (str): 本次请求的唯一追踪 ID。

        Yields:
            str: 标准 SSE 帧字符串：
                - 增量帧：``data: {"request_id": "...", "delta": "..."}\\n\\n``
                - 结束帧：``data: [DONE]\\n\\n``
                - 异常帧：``event: error\\ndata: {"request_id": "...", "message": "..."}\\n\\n``

        Raises:
            无（流中途发生的任何异常均被捕获，记入错误日志并输出 ``event: error`` 帧）。

        实现步骤与边界条件：
            1. 记录 ``start = time.perf_counter()``，调用 ``messages = self.build_stream_messages(req.text, req.language)``。
            2. 在 ``try`` 块内迭代 ``self.gateway.stream_chat(messages, temperature=0.2, max_tokens=req.max_tokens)``：
               - 跳过空 chunk；对非空 chunk 输出 JSON 编码的 ``data: ...\\n\\n`` 帧（使用 ``ensure_ascii=False``）。
               - 流正常结束后输出 ``"data: [DONE]\\n\\n"`` 并记录 ``logger.info``（含耗时）。
            3. 在 ``except Exception as exc:`` 块内记录 ``logger.error`` / ``logger.exception``，
               输出 ``event: error\\ndata: ...\\n\\n`` 帧。
        """
        # TODO:
        # 1. 构建流式 messages 并调用 self.gateway.stream_chat(...)。
        # 2. 对每个非空 chunk，yield f"data: {json.dumps({'request_id': request_id, 'delta': chunk}, ensure_ascii=False)}\n\n"。
        # 3. 正常结束时 yield "data: [DONE]\n\n" 并记录 INFO 日志（含耗时）。
        # 4. 捕获异常时记录 ERROR 日志并 yield f"event: error\ndata: {json.dumps({'request_id': request_id, 'message': str(exc)}, ensure_ascii=False)}\n\n"。
        raise NotImplementedError("请实现 PaperSummaryService.summarize_stream_sse()")


# ---------------------------------------------------------------------------
# 5. FastAPI 应用实例化与依赖注入
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def get_paper_summary_service() -> PaperSummaryService:
    """创建并缓存单例 PaperSummaryService（可在测试中通过 dependency_overrides 替换）。"""
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key:
        raise ServiceError("服务端未配置环境变量 LLM_API_KEY", status_code=500)
    gateway = OpenAILLMGateway(
        api_key=api_key,
        base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").strip(),
        model=os.getenv("LLM_MODEL", "gpt-4o-mini").strip(),
        timeout=float(os.getenv("LLM_TIMEOUT", "30.0")),
    )
    return PaperSummaryService(gateway=gateway)


app = FastAPI(
    title="AI Paper Summary Service",
    description="第 5 周综合实战：支持结构化 JSON 摘要与 SSE 流式摘要的 LLM 后端服务",
    version="0.1.0",
)


@app.get("/health")
def health_check() -> dict[str, Any]:
    """服务健康检查接口（不触发外部 LLM 请求）。"""
    return {
        "status": "ok",
        "model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
        "timestamp": int(time.time()),
    }


@app.post("/api/v1/summarize", response_model=PaperSummaryResponse)
def summarize_paper(
    req: PaperSummaryRequest,
    response: Response,
    service: PaperSummaryService = Depends(get_paper_summary_service),
) -> PaperSummaryResponse:
    """结构化论文摘要接口（``POST /api/v1/summarize``）。

    Args:
        req (PaperSummaryRequest): 自动由 FastAPI 解析并校验的 JSON 请求体。
        response (Response): FastAPI 注入的响应对象，用于写入 ``X-Request-ID`` 响应头。
        service (PaperSummaryService): 通过 ``Depends(get_paper_summary_service)`` 注入的服务实例。

    Returns:
        PaperSummaryResponse: 结构化论文摘要及耗时/Token 统计。

    Raises:
        HTTPException: 当 ``service.summarize_structured()`` 抛出 ``ServiceError`` 时，
            映射为对应的 ``exc.status_code``（429 / 502 / 504 / 500）与结构化 ``detail`` 返回。

    实现步骤与边界条件：
        - 用 ``try / except ServiceError as exc:`` 包裹 ``return service.summarize_structured(req, request_id)``；
        - 抛出 ``HTTPException(status_code=exc.status_code, detail={"request_id": request_id, "message": exc.message}) from exc``。
    """
    request_id = uuid.uuid4().hex[:12]
    response.headers["X-Request-ID"] = request_id
    # TODO:
    # 调用 service.summarize_structured(req, request_id) 并返回结果；
    # 捕获 ServiceError 并转换为 HTTPException(status_code=exc.status_code, detail={"request_id": request_id, "message": exc.message})。
    _ = (HTTPException, service)
    raise NotImplementedError("请实现 /api/v1/summarize 路由")


@app.post("/api/v1/summarize/stream")
def summarize_paper_stream(
    req: PaperSummaryRequest,
    service: PaperSummaryService = Depends(get_paper_summary_service),
) -> StreamingResponse:
    """SSE 流式论文摘要接口（``POST /api/v1/summarize/stream``）。

    Args:
        req (PaperSummaryRequest): 自动由 FastAPI 解析并校验的 JSON 请求体。
        service (PaperSummaryService): 注入的论文摘要服务实例。

    Returns:
        StreamingResponse: ``media_type="text/event-stream"`` 的 SSE 流式响应，
            包含 ``Cache-Control: no-cache``、``X-Accel-Buffering: no`` 与 ``X-Request-ID`` 响应头。

    实现步骤与边界条件：
        - 直接构造并返回 ``StreamingResponse(service.summarize_stream_sse(req, request_id), media_type="text/event-stream", headers={...})``。
    """
    request_id = uuid.uuid4().hex[:12]
    # TODO:
    # 返回 StreamingResponse(
    #     service.summarize_stream_sse(req, request_id),
    #     media_type="text/event-stream",
    #     headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "X-Request-ID": request_id},
    # )
    _ = (StreamingResponse, service, request_id)
    raise NotImplementedError("请实现 /api/v1/summarize/stream 路由")
