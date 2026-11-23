"""Day 74 动手练习：Langfuse Trace / Span / Observation 接入与链路追踪实验室。

设计说明：
- 本脚手架封装了一个轻量级 `TraceCollector`，同时支持：
  1. **本地结构化追踪模式（默认保底）**：无需联网即可将完整 Trace 树保存为 `local_traces.json` 并在终端可视化打印。
  2. **Langfuse 远程上报模式**：配置 `.env` 中的 `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` 并安装 `langfuse` 后，
     在 `# TODO (Langfuse 接入)` 处对接真实 Langfuse SDK，即可在 Web 控制台实时查看完整调用树。

运行方式：
    python tracing_lab.py
"""

from __future__ import annotations

import json
import os
import time
import uuid
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


@dataclass
class ObservationRecord:
    """单个 Observation（Span / Generation / Event）的本地结构化记录。"""

    observation_id: str
    parent_id: str | None
    obs_type: str  # "span" | "generation" | "event"
    name: str
    start_time_iso: str
    end_time_iso: str = ""
    latency_ms: float = 0.0
    level: str = "DEFAULT"  # "DEFAULT" | "WARNING" | "ERROR"
    status_message: str = ""
    input_data: Any = None
    output_data: Any = None
    model: str | None = None
    usage: dict[str, int] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TraceRecord:
    """顶层 Trace 记录，包含全部子 Observations 和评测 Scores。"""

    trace_id: str
    name: str
    user_id: str
    session_id: str
    tags: list[str] = field(default_factory=list)
    input_data: Any = None
    output_data: Any = None
    start_time_iso: str = ""
    end_time_iso: str = ""
    total_latency_ms: float = 0.0
    observations: list[ObservationRecord] = field(default_factory=list)
    scores: list[dict[str, Any]] = field(default_factory=list)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class TraceCollector:
    """同时支持本地 Trace 树与 Langfuse 上报的统一追踪器。"""

    def __init__(self, enable_langfuse: bool = True) -> None:
        self.traces: list[TraceRecord] = []
        self._current_trace: TraceRecord | None = None
        self._obs_stack: list[str] = []  # 维护当前活跃父 Observation ID 栈，用于构建嵌套树
        self._langfuse_client: Any = None

        if enable_langfuse:
            self._init_langfuse_if_configured()

    def _init_langfuse_if_configured(self) -> None:
        """若环境变量完整且安装了 langfuse 包，则初始化客户端；否则降级为纯本地模式。"""
        public_key = os.getenv("LANGFUSE_PUBLIC_KEY", "").strip()
        secret_key = os.getenv("LANGFUSE_SECRET_KEY", "").strip()
        if not public_key or not secret_key or "your-" in public_key:
            print("[TraceCollector] 未检测到真实 Langfuse 密钥，当前运行在本地 Trace 模式。")
            return

        try:
            # TODO (Langfuse 接入):
            # 1. 导入 Langfuse 客户端：from langfuse import Langfuse
            # 2. 使用环境变量初始化 self._langfuse_client = Langfuse(...)
            # 3. 可选调用 auth_check() 确认密钥与 LANGFUSE_HOST 匹配
            print("[TraceCollector] 检测到 Langfuse 配置，请在 _init_langfuse_if_configured 中完成 SDK 初始化。")
        except Exception as exc:
            print(f"[TraceCollector] Langfuse 初始化失败，已降级为本地模式: {exc}")
            self._langfuse_client = None

    @contextmanager
    def trace(
        self,
        name: str,
        user_id: str = "learner_01",
        session_id: str = "session_default",
        tags: list[str] | None = None,
        input_data: Any = None,
    ) -> Iterator[TraceRecord]:
        """创建一个顶层 Trace 上下文。

        TODO:
        1. 创建 TraceRecord（生成唯一 trace_id、记录 start_time_iso）。
        2. 将其设为 `self._current_trace`，清空 `self._obs_stack`，并记录开始时间 `perf_counter()`。
        3. `yield trace_record` 让业务代码在其中设置 `trace_record.output_data` 并创建子 Span / Generation。
        4. 在 `finally` 块中补全 `end_time_iso`、`total_latency_ms`，将 `trace_record` 追加到 `self.traces`，并重置 `self._current_trace`。
        5. （进阶）若 `self._langfuse_client` 已初始化，同步创建/更新远程 Langfuse Trace。
        """
        raise NotImplementedError("请在 Day 74 练习中实现 TraceCollector.trace")

    @contextmanager
    def span(
        self,
        name: str,
        input_data: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[ObservationRecord]:
        """创建一个通用 Span 上下文（适合 RAG 检索、工具调用、LangGraph 节点）。

        TODO:
        1. 检查 `self._current_trace` 必须非空，否则抛出 RuntimeError。
        2. 确定 `parent_id = self._obs_stack[-1] if self._obs_stack else None`。
        3. 创建 `ObservationRecord(obs_type="span", ...)`，将 `observation_id` 压入 `self._obs_stack`。
        4. 在 `try` 中 `yield obs`；在 `except Exception as exc` 中将 `obs.level = "ERROR"`、`obs.status_message = str(exc)` 并重新抛出异常！
        5. 在 `finally` 中弹出 `self._obs_stack`、记录 `end_time_iso` 和 `latency_ms`，并追加到 `self._current_trace.observations`。
        6. （进阶）若 `self._langfuse_client` 已初始化，同步上报 Langfuse Span。
        """
        raise NotImplementedError("请在 Day 74 练习中实现 TraceCollector.span")

    @contextmanager
    def generation(
        self,
        name: str,
        model: str,
        input_data: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[ObservationRecord]:
        """创建一个专门记录 LLM 调用的 Generation 上下文。

        TODO:
        实现逻辑与 `span()` 类似，但 `obs_type="generation"` 且保存 `model` 字段。
        业务代码在 `with collector.generation(...) as gen:` 内部可填充：
            gen.output_data = "..."
            gen.usage = {"input_tokens": ..., "output_tokens": ..., "total_tokens": ...}
        （进阶）若 `self._langfuse_client` 已初始化，同步上报 Langfuse Generation（含 usage_details）。
        """
        raise NotImplementedError("请在 Day 74 练习中实现 TraceCollector.generation")

    def attach_score(self, trace_id: str, name: str, value: float, comment: str = "") -> None:
        """为指定 trace_id 挂载评估分数（例如 Faithfulness=0.95）。

        TODO:
        1. 在 `self.traces` 中找到对应的 `trace_id`（若还在当前活跃 trace 中也应兼容），追加 score 字典。
        2. 若 `self._langfuse_client` 已初始化，调用 Langfuse score API 同步打分。
        """
        raise NotImplementedError("请在 Day 74 练习中实现 TraceCollector.attach_score")

    def flush(self, local_output_path: Path | None = None) -> None:
        """刷新远程上报队列，并可选将本地 Trace 树保存为 JSON 文件。"""
        if self._langfuse_client is not None and hasattr(self._langfuse_client, "flush"):
            self._langfuse_client.flush()
        if local_output_path is not None:
            payload = [asdict(t) for t in self.traces]
            local_output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def render_trace_tree(trace: TraceRecord) -> str:
    """将单条 Trace 及其嵌套 Span / Generation 渲染为易读的终端缩进树。

    TODO:
    遍历 `trace.observations`，根据 `parent_id` 关系计算缩进层级，每行展示：
    `[OBS_TYPE] name | latency_ms | level | (若是 generation 展示 model 与 token 数)`
    """
    raise NotImplementedError("请在 Day 74 练习中实现 render_trace_tree")


def run_traced_research_agent(
    collector: TraceCollector,
    query: str,
    simulate_web_error: bool = False,
) -> str:
    """模拟一个带全链路 Trace 的多步骤 Research Agent 执行流程。

    TODO:
    请使用 `collector.trace(...)`、`collector.span(...)` 和 `collector.generation(...)`
    串联以下 4 个真实感步骤（观察嵌套关系与异常处理）：
    1. Span `planner_step` -> 内部嵌套 Generation `planner_llm`（规划检索子问题）。
    2. Span `tool:rag_search`（模拟检索本地论文库，设置 `output_data` 为命中文档列表）。
    3. Span `tool:web_search`（若 `simulate_web_error=True`，在此 Span 内抛出 `TimeoutError("web search timed out")`
       并在外层 `try/except` 捕获降级，观察 Trace 中该节点被标为 ERROR 而整个任务仍能优雅收尾）。
    4. Generation `synthesizer_llm`（汇总证据生成带引用答案，并记录 `usage` 字典）。
    最后设置 `trace_record.output_data` 并返回最终答案。
    """
    raise NotImplementedError("请在 Day 74 练习中实现 run_traced_research_agent")


if __name__ == "__main__":
    collector = TraceCollector(enable_langfuse=True)

    # 运行 1：正常全链路
    ans_ok = run_traced_research_agent(
        collector,
        query="对比 EEG-To-Text 与 DeWave 在眼动对齐和离散编码上的区别",
        simulate_web_error=False,
    )
    print("正常任务输出:", ans_ok[:100])

    # 运行 2：模拟外部工具超时并优雅降级，验证异常链路定位能力
    ans_degraded = run_traced_research_agent(
        collector,
        query="结合最新外部检索调研 EEG Semantic Decoding 评测争议",
        simulate_web_error=True,
    )
    print("降级任务输出:", ans_degraded[:100])

    if collector.traces:
        collector.attach_score(collector.traces[0].trace_id, name="faithfulness", value=5.0, comment="所有论点均有检索依据")
        print("\n=== Trace 执行树视图 ===")
        for tr in collector.traces:
            print(render_trace_tree(tr))
            print("-" * 60)

    out_file = Path(__file__).parent / "local_traces.json"
    collector.flush(local_output_path=out_file)
    print(f"Trace 已刷新并保存至: {out_file}")
