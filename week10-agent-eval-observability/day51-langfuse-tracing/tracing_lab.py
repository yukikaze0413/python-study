r"""Day 51（第 10 周）动手练习：Langfuse Trace / Span / Observation 接入与链路追踪实验室。

学习目标 / 业务背景：
    多步骤 Research Agent 一旦变慢或答错，单看最终输出根本无从排查：究竟是 Planner 拆分歪了、
    RAG 检索超时了、外部搜索报错触发降级了，还是 Synthesizer 消耗了过多 Token？本练习要求实现
    一套统一的可观测性采集器 `TraceCollector`，同时支持：
    1. **本地结构化追踪模式（离线保底）**：用栈维护父子 Observation 嵌套树，记录精准耗时与异常标记，
       并落盘为 `local_traces.json` + 终端树状视图。
    2. **Langfuse 远程上报模式（进阶生产）**：配置 `.env` 后对接真实 Langfuse SDK，在 Web UI 中
       可视化排查全链路调用树与评估分数（Score）。

前置依赖与运行方式：
    - 本地模式依赖：仅使用 Python 标准库（Python 3.10+）。
    - Langfuse 远程模式（可选）：`pip install langfuse python-dotenv`，复制同目录 `.env.example` 为 `.env`
      并填入 `LANGFUSE_PUBLIC_KEY`、`LANGFUSE_SECRET_KEY`、`LANGFUSE_HOST`（切勿提交 `.env` 至 Git）。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week10-agent-eval-observability\day51-langfuse-tracing"
      python tracing_lab.py
      ```

任务清单（按推荐实现顺序）：
    1. `TraceCollector.trace(...)`：管理顶层 Trace 生命周期，记录起止时间、总耗时并入库。
    2. `TraceCollector.span(...)`：基于 `_obs_stack` 维护父子 Span 嵌套关系，捕获异常标记 `level="ERROR"` 后重抛。
    3. `TraceCollector.generation(...)`：记录 LLM 调用节点（含 `model` 与 `usage` Token 明细）。
    4. `TraceCollector.attach_score(...)`：向指定 `trace_id` 挂载人工或自动评测分数。
    5. `render_trace_tree(trace)`：根据 `parent_id` 关系将 Trace 渲染为可读的终端缩进树。
    6. `run_traced_research_agent(collector, query, simulate_web_error=False)`：串联 4 步模拟链路，验证正常与降级追踪。
    7. （进阶）在 `_init_langfuse_if_configured` 及上下文方法中同步上报真实 Langfuse SDK。

核心工具与函数参数速查（API Reference）：
    1. `@contextlib.contextmanager`
       - 用法：装饰含单个 `yield` 的生成器函数，使其支持 `with collector.span(...) as obs:` 上下文协议。
       - 关键机制：`yield` 之前是 `__enter__` 逻辑；`yield` 之后是 `__exit__` 逻辑。
       - **必踩坑警告**：若 `with` 块内抛异常，异常会在 `yield` 处被重新注入生成器！必须用
         `try: yield obs / except Exception as exc: ...; raise / finally: ...` 才能既记录 ERROR 又保证栈弹出不泄漏！
    2. `uuid.uuid4() -> UUID`
       - 用法：`uuid.uuid4().hex`（32 位无连字符十六进制）或 `str(uuid.uuid4())` 生成全局唯一 `trace_id` / `observation_id`。
    3. `time.perf_counter() -> float`
       - 用法：记录开始/结束时刻，计算毫秒延迟 `round((time.perf_counter() - t0) * 1000.0, 2)`。
    4. `os.getenv(key: str, default: str | None = None) -> str | None`
       - 参数：`key` 环境变量名；`default` 未设置时的默认值。
       - 注意：仅读取进程环境变量；若使用 `.env` 文件，需先用 `dotenv.load_dotenv()` 加载或在 PowerShell 中 `$env:KEY="..."`。
    5. `datetime.now(timezone.utc).isoformat() -> str`
       - 用途：通过 `_utc_now_iso()` 生成标准 UTC ISO-8601 时间戳写入 `start_time_iso` / `end_time_iso`。
    6. `list.append(x)` / `list.pop()`
       - 用途：以 `self._obs_stack` 作为 LIFO 调用栈；进入 Span/Generation 时 `append(obs_id)`，在 `finally` 中 `pop()`，
         栈顶 `self._obs_stack[-1]` 即为当前活跃的 `parent_id`。
    7. `langfuse.Langfuse(public_key: str | None = None, secret_key: str | None = None, host: str | None = None)`（可选第三方 SDK）
       - 常用方法（以 Langfuse Python SDK v2/v3 文档为准）：
         - `client.auth_check() -> bool`：验证密钥与 Host 是否匹配；
         - `client.flush() -> None`：短生命周期脚本退出前**必须调用**，强制刷出后台异步缓冲队列，否则控制台看不到数据！
         - `client.score(...)` / `client.create_score(...)`：按 `trace_id` 挂载定量指标。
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
        """创建一个顶层 Trace 上下文，管理一次完整 Agent 请求的生命周期追踪。

        Args:
            name (str): 顶层 Trace 名称（例如 `"research_agent_run"`）。
            user_id (str, optional): 发起请求的用户标识，默认 `"learner_01"`。
            session_id (str, optional): 会话/对话线程 ID，用于串联多轮对话，默认 `"session_default"`。
            tags (list[str] | None, optional): 用于在控制台筛选的标签列表，默认 `None`（存为空列表）。
            input_data (Any, optional): 本次任务的原始输入（如用户 query 或字典）。

        Yields:
            TraceRecord: 活跃的顶层 Trace 记录对象，业务代码可在 `with` 块内写入 `trace_record.output_data`。

        Raises:
            原样向上传播 `with` 块中未被业务捕获的异常，同时确保 `finally` 块仍能记录耗时并保存 Trace。

        实现步骤与边界条件:
            1. 生成唯一 `trace_id = uuid.uuid4().hex`，构造 `TraceRecord(..., tags=list(tags or []), start_time_iso=_utc_now_iso())`。
            2. 将 `self._current_trace = trace_record`，清空 `self._obs_stack.clear()`，记录 `t0 = time.perf_counter()`。
            3. 在 `try:` 中 `yield trace_record`。
            4. 在 `finally:` 中补全 `end_time_iso = _utc_now_iso()` 与 `total_latency_ms = round((time.perf_counter() - t0) * 1000, 2)`，
               将 `trace_record` 追加至 `self.traces`，并重置 `self._current_trace = None`、`self._obs_stack.clear()`。
            5. （进阶）若 `self._langfuse_client` 已初始化，同步创建/更新远程 Langfuse Trace。
        """
        # TODO: 实现顶层 Trace 上下文管理器（起止计时、状态重置与可选 Langfuse 上报）
        raise NotImplementedError("请在 Day 51 练习中实现 TraceCollector.trace")

    @contextmanager
    def span(
        self,
        name: str,
        input_data: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[ObservationRecord]:
        """创建一个通用 Span 上下文（适合 RAG 检索、外部工具调用、LangGraph 节点）。

        Args:
            name (str): Span 名称（推荐规范命名，如 `"planner_step"`、`"tool:rag_search"`）。
            input_data (Any, optional): 该步骤的输入载荷。
            metadata (dict[str, Any] | None, optional): 附加元数据字典（如 `top_k`、工具参数等）。

        Yields:
            ObservationRecord: 活跃的 Span 记录对象，业务代码可填充 `obs.output_data` 与 `obs.metadata`。

        Raises:
            RuntimeError: 当在未进入 `with collector.trace(...)` 时直接调用 `span()` 抛出。
            Exception: 若 `with` 块内发生异常，必须先标记 `obs.level = "ERROR"` 与 `obs.status_message = str(exc)`，
                然后**重新抛出原异常**（`raise`），不可静默吞掉异常！

        实现步骤与边界条件:
            1. 检查 `self._current_trace is None` -> 抛出 `RuntimeError("必须在 trace 上下文内创建 span")`。
            2. 确定父节点：`parent_id = self._obs_stack[-1] if self._obs_stack else None`。
            3. 创建 `ObservationRecord(observation_id=uuid.uuid4().hex, parent_id=parent_id, obs_type="span", ...)`，
               将 `obs.observation_id` 压入 `self._obs_stack`；记录 `t0 = time.perf_counter()`。
               （提示：为保持执行开始顺序，可选择在进入时或退出时加入 `observations`；若在进入时加入，父节点会排在子节点之前！）
            4. `try: yield obs` / `except Exception as exc: obs.level = "ERROR"; obs.status_message = str(exc); raise`。
            5. `finally:` 弹出 `self._obs_stack.pop()`，补全 `end_time_iso` 与 `latency_ms`，确保已写入 `self._current_trace.observations`。
            6. （进阶）若 `self._langfuse_client` 已初始化，同步上报 Langfuse Span。
        """
        # TODO: 实现支持嵌套调用栈与异常错误标记的 Span 上下文管理器
        raise NotImplementedError("请在 Day 51 练习中实现 TraceCollector.span")

    @contextmanager
    def generation(
        self,
        name: str,
        model: str,
        input_data: Any = None,
        metadata: dict[str, Any] | None = None,
    ) -> Iterator[ObservationRecord]:
        """创建一个专门记录 LLM 调用的 Generation 上下文。

        Args:
            name (str): Generation 节点名称（如 `"planner_llm"`、`"synthesizer_llm"`）。
            model (str): 调用的模型名称（如 `"gpt-4o-mini"`、`"deepseek-chat"`）。
            input_data (Any, optional): 发送给模型的 Prompt 或 messages 列表。
            metadata (dict[str, Any] | None, optional): 附加推理参数（如 `{"temperature": 0.2}`）。

        Yields:
            ObservationRecord: `obs_type="generation"` 的记录对象。业务代码可在 `with` 块内填充：
                - `gen.output_data = "..."`
                - `gen.usage = {"input_tokens": ..., "output_tokens": ..., "total_tokens": ...}`

        Raises:
            RuntimeError: 在未激活 `trace` 上下文时调用抛出。
            Exception: 捕获内部异常并标记 `level="ERROR"` 后原样重抛。

        实现步骤与边界条件:
            1. 实现结构与 `span()` 一致，区别在于设置 `obs_type="generation"` 且保存 `model=model`。
            2. 注意同样要压入/弹出 `self._obs_stack`，这样即使 Generation 内部再触发回调子事件也能正确挂接父子关系。
            3. （进阶）若 `self._langfuse_client` 已初始化，同步上报 Langfuse Generation（含 `usage_details`）。
        """
        # TODO: 实现专门记录 LLM 调用（含 model 与 usage）的 Generation 上下文管理器
        raise NotImplementedError("请在 Day 51 练习中实现 TraceCollector.generation")

    def attach_score(self, trace_id: str, name: str, value: float, comment: str = "") -> None:
        """为指定 trace_id 挂载评估分数（例如 faithfulness=5.0、user_feedback=1.0）。

        Args:
            trace_id (str): 目标 Trace 的唯一 ID。
            name (str): 评分维度名称（如 `"faithfulness"`、`"relevance"`）。
            value (float): 数值型评估分数。
            comment (str, optional): 评分原因或人工批注，默认 `""`。

        Returns:
            None

        Raises:
            KeyError / ValueError: 若在 `self.traces` 和 `self._current_trace` 中均找不到该 `trace_id`，
                建议抛出 `KeyError(f"未找到 trace_id: {trace_id}")` 避免静默丢分。

        实现步骤与边界条件:
            1. 在 `self.traces`（以及若非空的 `self._current_trace`）中查找 `t.trace_id == trace_id`。
            2. 向目标 Trace 的 `scores` 列表追加字典：
               `{"name": name, "value": value, "comment": comment, "timestamp_utc": _utc_now_iso()}`。
            3. 若 `self._langfuse_client` 已初始化，调用 Langfuse score API 同步打分。
        """
        # TODO: 实现按 trace_id 挂载评估分数并可选同步至 Langfuse
        raise NotImplementedError("请在 Day 51 练习中实现 TraceCollector.attach_score")

    def flush(self, local_output_path: Path | None = None) -> None:
        """刷新远程上报队列，并可选将本地 Trace 树保存为 JSON 文件。"""
        if self._langfuse_client is not None and hasattr(self._langfuse_client, "flush"):
            self._langfuse_client.flush()
        if local_output_path is not None:
            payload = [asdict(t) for t in self.traces]
            local_output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def render_trace_tree(trace: TraceRecord) -> str:
    """将单条 Trace 及其嵌套 Span / Generation 渲染为易读的终端缩进树。

    Args:
        trace (TraceRecord): 完整的单条 Trace 记录对象。

    Returns:
        str: 多行缩进文本视图。第一行展示顶层 Trace（名称、trace_id、总耗时 ms、scores 概览），
            下方按父子层级缩进展示每个 Observation：
            `[OBS_TYPE] name | latency_ms | level | (若是 generation 展示 model 与 token 数; 若是 ERROR 展示 status_message)`。

    Raises:
        无。

    实现步骤与边界条件:
        1. 构建 `children_map: dict[str | None, list[ObservationRecord]]`，将所有 `obs` 按 `obs.parent_id` 分组
           （注意：`parent_id is None` 的是顶层子节点）。
        2. 编写递归 DFS 辅助函数 `_walk(parent_id, depth)`：
           - 用 `"  " * depth` 或 `"├─ "` 构造缩进；
           - 若 `obs.obs_type == "generation"`，附加 `model={obs.model}` 及 `tokens={obs.usage.get('total_tokens', 0)}`；
           - 若 `obs.level == "ERROR"` 且有 `status_message`，附加错误信息便于一眼定位故障节点。
        3. 边界：若 `trace.observations` 为空，仍应正常输出顶层 Trace 标题行。
    """
    # TODO: 根据 parent_id 嵌套关系构建并渲染终端 Trace 缩进树
    raise NotImplementedError("请在 Day 51 练习中实现 render_trace_tree")


def run_traced_research_agent(
    collector: TraceCollector,
    query: str,
    simulate_web_error: bool = False,
) -> str:
    """模拟一个带全链路 Trace 的多步骤 Research Agent 执行流程。

    Args:
        collector (TraceCollector): 追踪采集器实例。
        query (str): 用户研究问题。
        simulate_web_error (bool, optional): 为 `True` 时在 `tool:web_search` Span 内故意抛出
            `TimeoutError("web search timed out")` 并在外层捕获降级，用于演练异常定位能力；默认 `False`。

    Returns:
        str: Agent 综合生成的带引用最终回答字符串。

    Raises:
        无（即使 `simulate_web_error=True`，外层也应优雅捕获并降级仅使用本地论文库证据作答）。

    实现步骤与边界条件:
        请使用 `with collector.trace(...) as tr:`、`collector.span(...)` 和 `collector.generation(...)`
        串联以下 4 个真实感步骤（可适当 `time.sleep(0.02 ~ 0.05)` 模拟真实延迟）：
        1. Span `planner_step` -> 内部嵌套 Generation `planner_llm`（设置 `model`、`output_data` 与 `usage` 字典）。
        2. Span `tool:rag_search`（模拟检索本地论文库，设置 `output_data` 为命中文档 ID 列表）。
        3. Span `tool:web_search`：用外层 `try ... except TimeoutError:` 包裹 `with collector.span("tool:web_search", ...):`，
           当 `simulate_web_error=True` 时在 `with` 块内部 `raise TimeoutError("web search timed out")`，
           这样 Span 会被标记为 `ERROR` 而整个任务仍能优雅继续。
        4. Generation `synthesizer_llm`（汇总本地 + 可选外部证据生成带引用答案，并记录 `usage` 字典）。
        5. 最后设置 `tr.output_data = answer` 并返回 `answer`。
    """
    # TODO: 使用 collector.trace / span / generation 串联 4 步模拟 Research Agent 链路
    raise NotImplementedError("请在 Day 51 练习中实现 run_traced_research_agent")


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
