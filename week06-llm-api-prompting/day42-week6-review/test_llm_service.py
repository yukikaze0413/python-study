"""Day 42 第六周验收：FastAPI 论文摘要服务自动化冒烟测试脚手架。

运行离线确定性测试（无需 API Key）：
    pytest week06-llm-api-prompting/day42-week6-review/test_llm_service.py -v

运行包含真实 API 调用的在线测试（需先配置 .env）：
    PowerShell: $env:RUN_LIVE_LLM_TESTS="1"; pytest week06-llm-api-prompting/day42-week6-review/test_llm_service.py -v
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

# 将 Day 41 目录加入 sys.path 以便导入 app.py
DAY41_DIR = Path(__file__).resolve().parent.parent / "day41-llm-service-integration"
if str(DAY41_DIR) not in sys.path:
    sys.path.insert(0, str(DAY41_DIR))

import app as summary_app  # noqa: E402

SAMPLE_VALID_PAPER_TEXT = (
    "Title: Lightweight Adapters for EEG-to-Text Semantic Decoding. "
    "Abstract: We propose a compact cross-modal adapter aligning EEG representations "
    "with a frozen pretrained language model on ZuCo 2.0, achieving 42.8% BLEU-1 "
    "while updating only 1.2% of parameters. Cross-subject generalization remains challenging."
)

VALID_SUMMARY_JSON = json.dumps(
    {
        "title": "Lightweight Adapters for EEG-to-Text Semantic Decoding",
        "research_problem": "降低非侵入式脑电到文本语义解码的训练成本并提升准确率。",
        "methodology": "设计轻量级跨模态适配器，将 EEG 特征对齐至冻结大语言模型。",
        "key_findings": ["在 ZuCo 2.0 上达到 42.8% BLEU-1", "仅需微调 1.2% 参数"],
        "limitations": ["跨被试泛化仍具挑战"],
        "keywords": ["EEG", "LLM", "Adapter", "Semantic Decoding"],
        "one_sentence_summary": "轻量跨模态适配器在极低微调开销下提升了脑电文本解码效果。",
    },
    ensure_ascii=False,
)


class FakeLLMGateway:
    """可编程的测试用假 LLM 网关，支持按序返回结果或抛出指定异常。"""

    def __init__(
        self,
        chat_responses: list[summary_app.GatewayChatResult | Exception] | None = None,
        stream_chunks: list[str | Exception] | None = None,
        model: str = "fake-gpt-4o-mini",
    ) -> None:
        self._chat_responses = list(chat_responses or [])
        self._stream_chunks = list(stream_chunks or [])
        self._model = model
        self.chat_call_count = 0
        self.stream_call_count = 0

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
    ) -> summary_app.GatewayChatResult:
        """按预设队列返回结果或抛出异常。"""
        _ = (messages, temperature, max_tokens, json_mode)
        self.chat_call_count += 1
        # TODO:
        # 从 self._chat_responses 弹出第一个元素（若队列为空抛出 AssertionError）；
        # 若该元素是 Exception 实例则 raise 它，否则直接返回。
        raise NotImplementedError("请实现 FakeLLMGateway.chat()")

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> Iterator[str]:
        """按预设队列逐项 yield 文本，遇到 Exception 时在流中途抛出。"""
        _ = (messages, temperature, max_tokens)
        self.stream_call_count += 1
        # TODO:
        # 遍历 self._stream_chunks：若元素是 Exception 实例则 raise，否则 yield 该字符串。
        raise NotImplementedError("请实现 FakeLLMGateway.stream_chat()")


def make_test_client(gateway: FakeLLMGateway) -> TestClient:
    """使用指定 FakeLLMGateway 覆盖 FastAPI 依赖并返回 TestClient。"""
    service = summary_app.PaperSummaryService(gateway=gateway, max_repair_attempts=2)
    summary_app.app.dependency_overrides[summary_app.get_paper_summary_service] = lambda: service
    return TestClient(summary_app.app)


@pytest.fixture(autouse=True)
def clear_dependency_overrides() -> Iterator[None]:
    """确保每个测试用例结束后清理 FastAPI 依赖覆盖，防止测试间相互污染。"""
    yield
    summary_app.app.dependency_overrides.clear()


def test_health_endpoint() -> None:
    """验收项：健康检查接口返回 200 与 status=ok。"""
    client = TestClient(summary_app.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "model" in body


def test_summarize_success() -> None:
    """验收项：正常结构化论文摘要接口返回完整 Schema、Token 用量与 X-Request-ID。"""
    # TODO:
    # 1. 构造返回 VALID_SUMMARY_JSON（可加 ```json ... ``` 包裹测试清洗能力）的 FakeLLMGateway。
    # 2. POST /api/v1/summarize，断言 status_code == 200、响应头包含 "X-Request-ID"。
    # 3. 断言返回的 summary.keywords 非空、usage.total_tokens > 0。
    _ = (make_test_client, VALID_SUMMARY_JSON, SAMPLE_VALID_PAPER_TEXT)
    raise NotImplementedError("请实现 test_summarize_success()")


def test_summarize_repair_after_invalid_json() -> None:
    """验收项：首轮输出非法 JSON 时，服务应自动触发修复并在第二轮成功返回 200。"""
    # TODO:
    # 1. 在 FakeLLMGateway 中预设 2 次响应：
    #    第 1 次返回截断或缺少必填字段的坏 JSON；第 2 次返回 VALID_SUMMARY_JSON。
    # 2. 调用 POST /api/v1/summarize，断言 status_code == 200 且 gateway.chat_call_count == 2。
    raise NotImplementedError("请实现 test_summarize_repair_after_invalid_json()")


def test_summarize_invalid_output_exhausted_returns_502() -> None:
    """验收项：连续多次输出非法 JSON 耗尽修复次数时，应返回 502 Bad Gateway。"""
    # TODO:
    # 1. 在 FakeLLMGateway 中预设 3 次非法纯文本响应（1 次初始 + 2 次修复）。
    # 2. 调用 POST /api/v1/summarize，断言 status_code == 502。
    raise NotImplementedError("请实现 test_summarize_invalid_output_exhausted_returns_502()")


@pytest.mark.parametrize(
    ("exc_to_raise", "expected_status"),
    [
        (summary_app.UpstreamRateLimitError("429 limit"), 429),
        (summary_app.UpstreamTimeoutError("504 timeout"), 504),
    ],
)
def test_summarize_upstream_error_mapping(exc_to_raise: Exception, expected_status: int) -> None:
    """验收项：上游限流与超时异常应精准映射为 429 和 504。"""
    # TODO: 构造抛出 exc_to_raise 的 FakeLLMGateway，发送请求并断言 resp.status_code == expected_status。
    _ = (exc_to_raise, expected_status)
    raise NotImplementedError("请实现 test_summarize_upstream_error_mapping()")


def test_summarize_rejects_too_short_text() -> None:
    """验收项：输入文本过短（< 30 字符）时 Pydantic 自动拦截并返回 422。"""
    # TODO: 发送 {"text": "太短了"} 到 /api/v1/summarize，断言 status_code == 422。
    raise NotImplementedError("请实现 test_summarize_rejects_too_short_text()")


def test_summarize_stream_sse_normal_and_error() -> None:
    """验收项：SSE 流式接口正常输出 data 帧与 [DONE]，中途异常输出 event: error 帧。"""
    # TODO:
    # 场景 A（正常流）：stream_chunks=["## 研究问题\n", "脑电解码。"]
    #   -> POST /api/v1/summarize/stream，断言 status_code == 200、
    #      content-type 包含 "text/event-stream"、响应文本包含 "脑电解码。" 与 "data: [DONE]"。
    # 场景 B（中途断流）：stream_chunks=["第一段", RuntimeError("stream interrupted")]
    #   -> 断言响应文本同时包含 "第一段" 和 "event: error"。
    raise NotImplementedError("请实现 test_summarize_stream_sse_normal_and_error()")


@pytest.mark.skipif(
    os.getenv("RUN_LIVE_LLM_TESTS") != "1",
    reason="默认跳过真实 API 测试；设置环境变量 RUN_LIVE_LLM_TESTS=1 后启用在线验收。",
)
def test_live_summarize_smoke() -> None:
    """可选在线冒烟测试：使用真实 .env 配置调用 /api/v1/summarize。"""
    client = TestClient(summary_app.app)
    resp = client.post(
        "/api/v1/summarize",
        json={"text": SAMPLE_VALID_PAPER_TEXT, "language": "zh", "max_tokens": 512},
    )
    assert resp.status_code == 200, resp.text
    payload: dict[str, Any] = resp.json()
    assert payload["summary"]["one_sentence_summary"]
    assert payload["usage"]["total_tokens"] > 0
