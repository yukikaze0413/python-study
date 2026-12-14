"""Day 28（第 5 周）动手练习（Part 2/2）：FastAPI 论文摘要服务自动化测试与验收。

学习目标 / 业务背景：
    LLM 输出具有天然随机性且在线调用又慢又花钱——如果自动化测试直接连真实 API，
    CI 流水线会既脆弱又昂贵。本练习示范工业级 AI 后端测试策略：
    通过编写可编程的 ``FakeLLMGateway`` 配合 FastAPI 的 ``app.dependency_overrides``，
    在不消耗 1 分钱 Token、不依赖外网的前提下，100% 确定性地覆盖正常抽取、坏 JSON 自动修复、
    502 耗尽兜底、429/504 上游错误映射、422 入参拦截以及 SSE 正常流与中途断流全部关键分支！

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install pytest httpx fastapi openai "pydantic>=2.0" python-dotenv
    2. 运行离线确定性测试（无需 API Key，秒级跑完）：
       pytest week05-llm-api-prompting/day28-llm-service-testing/test_llm_service.py -v
    3. 运行包含真实 API 调用的在线冒烟验收（需先配置 .env）：
       $env:RUN_LIVE_LLM_TESTS="1"; pytest week05-llm-api-prompting/day28-llm-service-testing/test_llm_service.py -v

任务清单：
    1. ``FakeLLMGateway.chat`` & ``.stream_chat``：实现按预设队列返回数据或抛出异常的测试替身（Test Double）。
    2. ``test_summarize_success``：验收正常抽取（含 Markdown 围栏清洗）、Token 统计与 ``X-Request-ID`` 头。
    3. ``test_summarize_repair_after_invalid_json``：验收首轮坏 JSON 触发自动修复并在第 2 轮返回 200。
    4. ``test_summarize_invalid_output_exhausted_returns_502``：验收连续 3 次坏输出耗尽修复后返回 502。
    5. ``test_summarize_upstream_error_mapping``：验收参数化测试 429 与 504 状态码映射。
    6. ``test_summarize_rejects_too_short_text``：验收短于 30 字符输入被 Pydantic 自动拦截返回 422。
    7. ``test_summarize_stream_sse_normal_and_error``：验收 SSE 正常流（``text/event-stream`` + ``[DONE]``）与中途断流（``event: error``）。

核心工具与函数参数速查（API Reference）：
    1. fastapi.testclient.TestClient(app: FastAPI)
       - 作用：基于 ``httpx`` 封装的同步内存 ASGI 测试客户端，无需启动 ``uvicorn`` 进程即可直接测试 FastAPI 路由。
       - 常用方法：
         * ``client.get(url)`` / ``client.post(url, json={...}, headers={...})`` -> ``httpx.Response``
         * 响应常用属性：``resp.status_code`` (int)、``resp.json()`` (Any)、``resp.text`` (str)、
           ``resp.headers``（大小写不敏感字典，如 ``resp.headers["x-request-id"]`` 或 ``"X-Request-ID" in resp.headers``）。

    2. app.dependency_overrides[orig_dep] = override_callable
       app.dependency_overrides.clear()
       - 作用：将路由中的 ``Depends(get_paper_summary_service)`` 临时替换为返回 ``FakeLLMGateway`` 服务的函数。
       - 隔离纪律：每个测试结束后必须 ``.clear()``，否则前一个测试的 Fake 对象会污染后续测试（本文件已由 ``autouse=True`` fixture 兜底）。

    3. @pytest.fixture(autouse=True, scope="function")
       - 参数：``autouse=True`` 表示每个测试函数前后自动生效，无需在测试签名中显式声明；
         ``yield`` 之前为 setup，``yield`` 之后为 teardown（清理逻辑）。

    4. @pytest.mark.parametrize(argnames: str | Sequence[str], argvalues: Iterable[tuple[Any, ...]])
       - 作用：数据驱动测试装饰器，把多组输入/预期输出自动展开为独立子用例分别报告通过状态。

    5. @pytest.mark.skipif(condition: bool, *, reason: str)
       - 作用：条件满足时跳过用例（本文件用环境变量 ``RUN_LIVE_LLM_TESTS != "1"`` 默认跳过真实收费接口测试）。

    6. pathlib.Path(__file__).resolve().parent & sys.path.insert(0, ...)
       - 作用：将当前测试文件所在目录（与 ``app.py`` 同目录）加入模块搜索路径，保证无论在仓库根目录
         还是子目录执行 ``pytest`` 都能稳定 ``import app``。

    7. 测试队列操作：
       - ``item = self._chat_responses.pop(0)``：按 FIFO 先进先出顺序消费预设响应；队列耗尽时 ``raise AssertionError(...)``。
       - ``isinstance(item, Exception)``：判定当前槽位是异常则 ``raise item``，否则返回/``yield`` 正常数据。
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

# 将当前目录（与 app.py 同目录）加入 sys.path，确保从仓库根目录运行 pytest 也能稳定导入 app.py
APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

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
    """可编程的测试用假 LLM 网关（满足 ``LLMGatewayProtocol``），支持按序返回结果或抛出指定异常。"""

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
        """按预设 FIFO 队列返回 ``GatewayChatResult`` 或抛出异常。

        Args:
            messages (list[dict[str, str]]): 服务层传入的消息列表（可用于扩展断言检查修复提示是否附加）。
            temperature (float): 采样温度。
            max_tokens (int): 最大生成 Token 数。
            json_mode (bool): 是否开启 JSON Mode。

        Returns:
            summary_app.GatewayChatResult: 队列头部预设的响应对象。

        Raises:
            AssertionError: 当队列已空却仍被调用时抛出（说明服务层发生了超出预期的多余调用）。
            Exception: 当弹出的元素是 ``Exception`` 实例时直接抛出该异常。

        实现步骤与边界条件：
            1. ``if not self._chat_responses: raise AssertionError("FakeLLMGateway.chat 响应队列已耗尽")``。
            2. ``item = self._chat_responses.pop(0)``。
            3. 若 ``isinstance(item, Exception)`` 则 ``raise item``，否则 ``return item``。
        """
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
        """按预设队列逐项 ``yield`` 文本增量，遇到 ``Exception`` 实例时在流中途抛出。

        Args:
            messages (list[dict[str, str]]): 服务层传入的消息列表。
            temperature (float): 采样温度。
            max_tokens (int): 最大生成 Token 数。

        Yields:
            str: 预设的文本块字符串。

        Raises:
            Exception: 遍历到预设的 ``Exception`` 对象时抛出，模拟流式传输中途断流。

        实现步骤与边界条件：
            - 注意：在 Python 中，包含 ``yield`` 的函数成为生成器函数，调用它不会立刻执行函数体，
              直到外部首次迭代才执行（因此 ``self.stream_call_count += 1`` 会在迭代开始时递增）。
            - 遍历 ``self._stream_chunks``：``if isinstance(item, Exception): raise item``，否则 ``yield item``。
        """
        _ = (messages, temperature, max_tokens)
        self.stream_call_count += 1
        # TODO:
        # 遍历 self._stream_chunks：若元素是 Exception 实例则 raise，否则 yield 该字符串。
        raise NotImplementedError("请实现 FakeLLMGateway.stream_chat()")


def make_test_client(gateway: FakeLLMGateway) -> TestClient:
    """使用指定 ``FakeLLMGateway`` 覆盖 FastAPI 依赖并返回 ``TestClient``。"""
    service = summary_app.PaperSummaryService(gateway=gateway, max_repair_attempts=2)
    summary_app.app.dependency_overrides[summary_app.get_paper_summary_service] = lambda: service
    return TestClient(summary_app.app)


@pytest.fixture(autouse=True)
def clear_dependency_overrides() -> Iterator[None]:
    """确保每个测试用例结束后清理 FastAPI 依赖覆盖，防止测试间相互污染。"""
    yield
    summary_app.app.dependency_overrides.clear()


def test_health_endpoint() -> None:
    """验收项：健康检查接口返回 200 与 ``status=ok``。"""
    client = TestClient(summary_app.app)
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "model" in body


def test_summarize_success() -> None:
    """验收项：正常结构化论文摘要接口返回完整 Schema、Token 用量与 ``X-Request-ID``。

    测试步骤与验证要点：
        1. 构造 ``FakeLLMGateway``，预设 1 条 ``GatewayChatResult``（内容可用 `` ```json\\n{VALID_SUMMARY_JSON}\\n``` ``
           包裹以顺便验收围栏清洗能力，设置 ``prompt_tokens=100, completion_tokens=50, total_tokens=150``）。
        2. 通过 ``make_test_client(gateway)`` 发送 ``POST /api/v1/summarize``（携带 ``SAMPLE_VALID_PAPER_TEXT``）。
        3. 断言 ``resp.status_code == 200``、响应头包含 ``"X-Request-ID"``、``body["request_id"] == resp.headers["X-Request-ID"]``、
           ``len(body["summary"]["keywords"]) >= 1`` 且 ``body["usage"]["total_tokens"] == 150``。
    """
    # TODO:
    # 1. 构造返回 VALID_SUMMARY_JSON（可加 ```json ... ``` 包裹测试清洗能力）的 FakeLLMGateway。
    # 2. POST /api/v1/summarize，断言 status_code == 200、响应头包含 "X-Request-ID"。
    # 3. 断言返回的 summary.keywords 非空、usage.total_tokens > 0。
    _ = (make_test_client, VALID_SUMMARY_JSON, SAMPLE_VALID_PAPER_TEXT)
    raise NotImplementedError("请实现 test_summarize_success()")


def test_summarize_repair_after_invalid_json() -> None:
    """验收项：首轮输出非法 JSON 时，服务应自动触发修复并在第 2 轮成功返回 200。

    测试步骤与验证要点：
        1. 构造 ``FakeLLMGateway``，预设 2 个 ``GatewayChatResult``：
           - 第 1 个返回截断坏 JSON（如 ``'{"title": "broken"'``）或缺少必填字段的 JSON；
           - 第 2 个返回 ``VALID_SUMMARY_JSON``。
        2. 发送 ``POST /api/v1/summarize``，断言 ``resp.status_code == 200`` 且 ``gateway.chat_call_count == 2``。
        3. 可选加分断言：检查返回的 ``usage.total_tokens`` 是否正确累加了 2 轮调用的 Token 总和！
    """
    # TODO:
    # 1. 在 FakeLLMGateway 中预设 2 次响应：
    #    第 1 次返回截断或缺少必填字段的坏 JSON；第 2 次返回 VALID_SUMMARY_JSON。
    # 2. 调用 POST /api/v1/summarize，断言 status_code == 200 且 gateway.chat_call_count == 2。
    raise NotImplementedError("请实现 test_summarize_repair_after_invalid_json()")


def test_summarize_invalid_output_exhausted_returns_502() -> None:
    """验收项：连续多次输出非法 JSON 耗尽修复次数时，应返回 502 Bad Gateway。

    测试步骤与验证要点：
        1. 因为 ``make_test_client`` 设置 ``max_repair_attempts=2``，总尝试次数为 ``1 + 2 = 3``，
           因此在 ``FakeLLMGateway`` 中预设 3 条无法解析为 JSON 的纯文本响应。
        2. 发送 ``POST /api/v1/summarize``，断言 ``resp.status_code == 502`` 且 ``gateway.chat_call_count == 3``。
    """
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
    """验收项：上游限流与超时领域异常应被路由层精准映射为 HTTP 429 和 504。

    Args:
        exc_to_raise (Exception): 参数化注入的上游异常实例。
        expected_status (int): 预期路由返回的 HTTP 状态码（429 或 504）。

    测试步骤与验证要点：
        1. 构造 ``FakeLLMGateway(chat_responses=[exc_to_raise])`` 并创建 ``TestClient``。
        2. 发送合法请求体到 ``POST /api/v1/summarize``，断言 ``resp.status_code == expected_status``，
           且响应 JSON 的 ``detail`` 中包含 ``"request_id"`` 与 ``"message"``。
    """
    # TODO: 构造抛出 exc_to_raise 的 FakeLLMGateway，发送请求并断言 resp.status_code == expected_status。
    _ = (exc_to_raise, expected_status)
    raise NotImplementedError("请实现 test_summarize_upstream_error_mapping()")


def test_summarize_rejects_too_short_text() -> None:
    """验收项：输入文本过短（少于 30 字符）时 Pydantic 自动拦截并返回 422 Unprocessable Entity。

    测试步骤与验证要点：
        1. 构造一个空的 ``FakeLLMGateway()``（因请求在到达路由函数前即被拦截，网关的 ``chat_call_count`` 必须保持为 0！）。
        2. 发送 ``{"text": "太短了"}`` 到 ``POST /api/v1/summarize``，断言 ``resp.status_code == 422`` 且
           ``gateway.chat_call_count == 0``。
    """
    # TODO: 发送 {"text": "太短了"} 到 /api/v1/summarize，断言 status_code == 422。
    raise NotImplementedError("请实现 test_summarize_rejects_too_short_text()")


def test_summarize_stream_sse_normal_and_error() -> None:
    """验收项：SSE 流式接口正常输出 ``data:`` 帧与 ``[DONE]``，中途异常输出 ``event: error`` 帧。

    测试步骤与验证要点：
        - 场景 A（正常流）：
          1. 构造 ``FakeLLMGateway(stream_chunks=["## 研究问题\\n", "脑电解码。"])``。
          2. 发送合法请求到 ``POST /api/v1/summarize/stream``。
          3. 断言 ``resp.status_code == 200``、``"text/event-stream" in resp.headers["content-type"]``、
             ``"X-Request-ID" in resp.headers``、``"脑电解码。" in resp.text`` 且 ``"data: [DONE]" in resp.text``。
        - 场景 B（中途断流）：
          1. 构造 ``FakeLLMGateway(stream_chunks=["第一段", RuntimeError("stream interrupted")])``。
          2. 发送合法请求到 ``POST /api/v1/summarize/stream``。
          3. 断言 ``resp.status_code == 200``，响应文本同时包含 ``"第一段"``、``"event: error"`` 与 ``"stream interrupted"``。
    """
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
    """可选在线冒烟测试：使用真实 ``.env`` 配置调用 ``/api/v1/summarize``。"""
    client = TestClient(summary_app.app)
    resp = client.post(
        "/api/v1/summarize",
        json={"text": SAMPLE_VALID_PAPER_TEXT, "language": "zh", "max_tokens": 512},
    )
    assert resp.status_code == 200, resp.text
    payload: dict[str, Any] = resp.json()
    assert payload["summary"]["one_sentence_summary"]
    assert payload["usage"]["total_tokens"] > 0
