"""Day 41 动手练习：FastAPI 论文摘要服务（整合 Client + Prompt + JSON + Streaming + 容错）。

启动服务：
    uvicorn app:app --reload --port 8000 --app-dir week06-llm-api-prompting/day41-llm-service-integration

在线文档：
    http://127.0.0.1:8000/docs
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
logger = logging.getLogger("week06.paper_summary_api")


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
    def __init__(self, message: str = "上游 LLM 服务响应超时") -> None:
        super().__init__(message, status_code=504)


class UpstreamRateLimitError(ServiceError):
    def __init__(self, message: str = "上游 LLM 服务触发限流，请稍后重试") -> None:
        super().__init__(message, status_code=429)


class InvalidModelOutputError(ServiceError):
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
# 3. 协议抽象层（LLMGatewayProtocol），便于 Day 42 单元测试 Mock 注入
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
    """基于 OpenAI 兼容 SDK 的真实 LLM 网关实现（带超时与指数退避重试）。"""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 30.0,
        max_retries: int = 2,
    ) -> None:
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
        """发起非流式对话请求，整合超时、指数退避重试与领域异常转换。"""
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
        """发起流式对话请求，逐块 yield 文本增量。"""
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
        """从模型输出中剥离 Markdown 代码块并提取最外层 JSON 对象。"""
        # TODO: 复用 Day 39 的提取逻辑（正则匹配 ```json ... ``` 或定位首尾 `{}`）。
        _ = re.DOTALL
        raise NotImplementedError("请实现 PaperSummaryService._clean_json_text()")

    @staticmethod
    def build_structured_messages(text: str, language: Literal["zh", "en"]) -> list[dict[str, str]]:
        """构建结构化论文摘要的 Prompt messages（内嵌 PaperSummaryData JSON Schema）。"""
        # TODO:
        # 1. 导出 PaperSummaryData.model_json_schema() JSON 字符串。
        # 2. 根据 language 设置输出语言要求（中文或英文），强调不得编造原文未提及数据。
        # 3. 用 <paper>...</paper> 包裹 text，返回 [system_msg, user_msg]。
        _ = json.dumps
        raise NotImplementedError("请实现 PaperSummaryService.build_structured_messages()")

    @staticmethod
    def build_stream_messages(text: str, language: Literal["zh", "en"]) -> list[dict[str, str]]:
        """构建流式 Markdown 论文摘要的 Prompt messages。"""
        # TODO: 参考 Day 38 的 V2 固定结构模板，返回适合流式阅读的 [system_msg, user_msg]。
        raise NotImplementedError("请实现 PaperSummaryService.build_stream_messages()")

    def summarize_structured(
        self,
        req: PaperSummaryRequest,
        request_id: str,
    ) -> PaperSummaryResponse:
        """执行结构化论文摘要，含 Pydantic 校验、修复重试与 Token/耗时统计。"""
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
        """生成标准 SSE 格式的流式论文摘要事件流。"""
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
    description="第 6 周综合实战：支持结构化 JSON 摘要与 SSE 流式摘要的 LLM 后端服务",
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
    """结构化论文摘要接口。"""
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
    """SSE 流式论文摘要接口。"""
    request_id = uuid.uuid4().hex[:12]
    # TODO:
    # 返回 StreamingResponse(
    #     service.summarize_stream_sse(req, request_id),
    #     media_type="text/event-stream",
    #     headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "X-Request-ID": request_id},
    # )
    _ = (StreamingResponse, service, request_id)
    raise NotImplementedError("请实现 /api/v1/summarize/stream 路由")
