"""Day 33（第 6 周）动手练习：完整的 Tool-using Assistant（多轮对话 + 安全工具执行 + 结构化日志）。

================================================================================
一、学习目标与业务背景
================================================================================
本练习是第 6 周 Function Calling 模块的综合收官工程，将 Day 29（工具注册与 Pydantic
校验）、Day 30（多轮工具循环）、Day 31（白名单/超时/异常隔离）与 Day 32（本地文件、
AST 安全计算器、模拟搜索）融为一体，打造一个可交互、可观测、可回滚的 `ToolUsingAssistant`。
同时，它也是 `test_tool_assistant.py` 端到端集成验收测试的被测核心系统。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 前置任务：需先完成 Day 32 `../day32-search-file-tools/tools.py` 中的 TODO。
2. 依赖安装：
       pip install pydantic pytest
       pip install openai          # 可选，仅在启动真实 CLI 交互对话时需要
3. 环境变量（可选，用于 CLI 真实对话，Windows PowerShell）：
       $env:OPENAI_API_KEY = "sk-..."
       $env:OPENAI_BASE_URL = "https://api.openai.com/v1"
       $env:OPENAI_MODEL = "gpt-4o-mini"
4. 运行命令（在当前目录执行）：
       python assistant.py                        # 启动 CLI 交互助手
       pytest -v test_tool_assistant.py           # 运行离线 Mock 端到端验收测试

================================================================================
三、任务清单
================================================================================
1. 实现 `ToolCallLogger.record()`：以 JSONL 格式持久化工具调用审计日志，并对长结果做预览截断。
2. 实现 `AssistantToolManager.get_openai_schemas()` 与 `execute()`：整合白名单过滤、Schema 导出、
   JSON/Pydantic 校验、非阻塞超时保护与运行时异常隔离。
3. 实现 `ToolUsingAssistant._trim_history()`：按 `role == "user"` 边界安全裁剪多轮历史，
   绝不破坏 `assistant(tool_calls)` 与 `role="tool"` 的协议配对。
4. 实现 `ToolUsingAssistant.ask()`：完成多步工具循环、日志埋点、`max_steps` 熔断及异常事务回滚。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `pathlib.Path.mkdir(parents: bool = False, exist_ok: bool = False) -> None`
   - 典型用法：`self.log_file.parent.mkdir(parents=True, exist_ok=True)`，自动递归创建日志父目录，
     目录已存在时不报错。
   - `self.log_file.open(mode="a", encoding="utf-8")`：以追加模式写入 JSONL（每行一条 JSON + `"\\n"`）。
     **Windows 注意**：务必指定 `encoding="utf-8"`，否则中文日志会乱码或触发 `UnicodeEncodeError`。

2. `datetime.datetime.now(tz=timezone.utc).isoformat() -> str`
   - 返回带 UTC 时区偏移的 ISO-8601 时间戳（如 `"2027-01-01T12:00:00.123456+00:00"`），是审计日志标准格式。

3. `uuid.uuid4().hex`
   - 生成 32 位随机十六进制字符串，取前 8 位构成默认 `session_id`（如 `"sess_a1b2c3d4"`）。

4. `dataclasses.asdict(obj)` 与 `json.dumps(obj, *, ensure_ascii=False, default=None) -> str`
   - `ToolExecResult.to_tool_content()` 使用 `default=str` 兜底（如返回了 `Path`/`datetime` 对象时不会崩溃）。

5. `pydantic.BaseModel.model_json_schema()` & `BaseModel.model_validate(obj)` & `pydantic.ValidationError`
   - `model_json_schema()` 导出参数 Schema（记得 `.pop("title", None)`）。
   - `model_validate(parsed_dict)` 执行严格参数校验；失败抛出 `ValidationError`，需映射为 `error_code="INVALID_ARGUMENTS"`。

6. `concurrent.futures.ThreadPoolExecutor` / `Future.result(timeout=...)` / `executor.shutdown(wait=False, cancel_futures=True)`
   - **关键坑点**：不要使用 `with ThreadPoolExecutor()` 做超时保护（退出时 `wait=True` 会死等超时线程）。
   - 超时捕获 `FuturesTimeoutError`（`concurrent.futures.TimeoutError`）并立即 `shutdown(wait=False, cancel_futures=True)`。

7. `time.perf_counter() -> float`
   - 用于 `_ms()` 闭包高精度计算每次工具执行耗时（毫秒）。

8. `openai.OpenAI` 与 `client.chat.completions.create(model=..., messages=..., tools=..., tool_choice=...)`
   - 已封装在 `OpenAIAdapter.chat()` 中。注意当白名单过滤导致 `tools` 为空列表 `[]` 时，
     必须传 `tools=None, tool_choice=None`，否则 OpenAI 接口会报 400 错误。

9. `del self.messages[snapshot_len:]`（事务性列表回滚）
   - 在 `ask()` 开头记录 `snapshot_len = len(self.messages)`；一旦 `self.llm.chat()` 抛出网络或协议异常，
     在 `except` 分支执行 `del self.messages[snapshot_len:]` 原子回滚本轮所有半成品消息，
     避免残留未闭合的 `user` 或 `assistant(tool_calls)` 导致后续所有轮次持续报错！
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ValidationError


# ============================================================
# 第一部分：结构化 JSONL 工具调用日志
# ============================================================


@dataclass
class ToolLogEntry:
    timestamp: str
    session_id: str
    turn: int
    step: int
    tool_call_id: str
    tool_name: str
    arguments_raw: str
    ok: bool
    error_code: str | None
    duration_ms: float
    result_preview: str


class ToolCallLogger:
    """以 JSONL（每行一个 JSON 对象）持久化工具调用轨迹。"""

    def __init__(self, log_file: Path) -> None:
        self.log_file = log_file
        self.records: list[ToolLogEntry] = []

    def record(
        self,
        *,
        session_id: str,
        turn: int,
        step: int,
        tool_call_id: str,
        tool_name: str,
        arguments_raw: str,
        ok: bool,
        error_code: str | None,
        duration_ms: float,
        result_text: str,
    ) -> ToolLogEntry:
        """创建一条结构化日志条目，保存到内存 self.records 并以 JSONL 格式追加写盘。

        Args:
            session_id (str): 会话唯一 ID（如 `"sess_1a2b3c4d"`）。
            turn (int): 当前用户对话轮次（从 1 开始）。
            step (int): 本轮内工具调用循环的步骤编号（从 1 开始）。
            tool_call_id (str): OpenAI 协议返回的 `tool_call.id`。
            tool_name (str): 被调用的工具名。
            arguments_raw (str): 模型传入的原始参数字符串。
            ok (bool): 工具执行是否成功。
            error_code (str | None): 失败时的标准错误码，成功时为 `None`。
            duration_ms (float): 本次工具执行耗时（毫秒）。
            result_text (str): 工具返回给模型的序列化内容（内部将截断预览后再存盘）。

        Returns:
            ToolLogEntry: 新建并已持久化的日志条目 dataclass 实例。

        Raises:
            OSError: 若日志路径无写权限时可能抛出（父目录不存在时需自动创建）。

        实现步骤与边界条件：
            1. 调用 `self.log_file.parent.mkdir(parents=True, exist_ok=True)` 确保日志目录存在。
            2. 将 `result_text` 裁剪为预览文本（例如超过 200 字符时截取 `result_text[:200] + "..."`），防止日志膨胀。
            3. 使用 `datetime.now(timezone.utc).isoformat()` 生成 UTC 时间戳，实例化 `ToolLogEntry`。
            4. 追加到 `self.records`，并以 `with self.log_file.open("a", encoding="utf-8") as f:`
               写入 `json.dumps(asdict(entry), ensure_ascii=False) + "\\n"`。
            5. 返回 `entry`。
        """
        # TODO: 实现结构化日志记录与 JSONL 追加写盘
        # 提示：
        # 1. 确保 self.log_file.parent.mkdir(parents=True, exist_ok=True)
        # 2. 对 result_text 做长度预览截断（例如最多 200 字符），避免日志文件膨胀
        # 3. 构造 ToolLogEntry（timestamp 用 datetime.now(timezone.utc).isoformat()）
        # 4. 追加到 self.records，并以 utf-8 追加一行 json.dumps(asdict(entry), ensure_ascii=False)
        _ = (datetime, timezone, asdict)
        raise NotImplementedError("请完成 ToolCallLogger.record()")


# ============================================================
# 第二部分：工具管理器（注册 + Schema + 安全执行）
# ============================================================


@dataclass
class RegisteredTool:
    name: str
    description: str
    args_model: type[BaseModel]
    handler: Callable[[Any], Any]
    timeout_seconds: float = 3.0


@dataclass
class ToolExecResult:
    ok: bool
    tool_name: str
    data: Any = None
    error_code: str | None = None
    error_message: str | None = None
    duration_ms: float = 0.0

    def to_tool_content(self, max_chars: int = 2500) -> str:
        text = json.dumps(asdict(self), ensure_ascii=False, default=str)
        if len(text) > max_chars:
            return text[:max_chars] + "...[truncated]"
        return text


class AssistantToolManager:
    """供 ToolUsingAssistant 使用的统一工具注册与安全执行器。"""

    def __init__(self, allowed_tools: set[str] | None = None) -> None:
        self._tools: dict[str, RegisteredTool] = {}
        self.allowed_tools = allowed_tools

    def register(self, tool: RegisteredTool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"工具 '{tool.name}' 已注册")
        self._tools[tool.name] = tool

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())

    def get_openai_schemas(self) -> list[dict[str, Any]]:
        """导出所有允许调用的工具的 OpenAI Function Calling Schema 列表。

        Returns:
            list[dict[str, Any]]: 符合 OpenAI 规范的 Tool Schema 列表；
                每项形如 `{"type": "function", "function": {"name": ..., "description": ..., "parameters": ...}}`。

        实现步骤与边界条件：
            1. 遍历 `self._tools.values()`。
            2. 若 `self.allowed_tools is not None` 且 `tool.name not in self.allowed_tools`，跳过该工具
               （注意：当 `self.allowed_tools == set()` 时，应返回空列表 `[]`！）。
            3. 调用 `params = tool.args_model.model_json_schema()` 并执行 `params.pop("title", None)`。
            4. 组装标准 OpenAI Tool Schema 字典并加入返回列表。
        """
        # TODO: 遍历 self._tools.values()
        # 如果 self.allowed_tools is not None，只导出在白名单中的工具 Schema！
        # 每个工具通过 tool.args_model.model_json_schema() 生成参数 Schema（移除顶层 title）
        raise NotImplementedError("请完成 AssistantToolManager.get_openai_schemas()")

    def execute(self, name: str, raw_arguments: str) -> ToolExecResult:
        """安全执行指定工具：依次校验存在性、白名单、JSON/Pydantic 参数、超时与运行时异常。

        Args:
            name (str): 请求调用的工具名称。
            raw_arguments (str): 模型传入的 JSON 参数字符串（也可兼容 dict，以 str 为主）。

        Returns:
            ToolExecResult: 统一执行结果对象，携带 `ok`、`tool_name`、`data`、`error_code`、
                `error_message`、`duration_ms`。标准错误码：
                - `"TOOL_NOT_FOUND"`: 工具未注册
                - `"TOOL_NOT_ALLOWED"`: 不在 `self.allowed_tools` 白名单内
                - `"INVALID_ARGUMENTS"`: JSON 语法错误、非 JSON 对象或 Pydantic 校验失败
                - `"TOOL_TIMEOUT"`: 超过 `tool.timeout_seconds` 超时限制
                - `"EXECUTION_ERROR"`: 工具函数内部抛出运行时异常（如 `PermissionError`、`ValueError` 等）

        Raises:
            不向外抛出任何异常！所有失败均封装为 `ToolExecResult(ok=False, ..., duration_ms=_ms())`。

        实现步骤与边界条件：
            1. 查表 `tool = self._tools.get(name)`，为 `None` 返回 `error_code="TOOL_NOT_FOUND"`。
            2. 检查白名单：`if self.allowed_tools is not None and name not in self.allowed_tools:`
               返回 `error_code="TOOL_NOT_ALLOWED"`。
            3. 解析参数：`json.loads(raw_arguments)`（若为 `str`），确认是 `dict`，再调用
               `validated = tool.args_model.model_validate(parsed)`；
               捕获 `(json.JSONDecodeError, ValidationError, TypeError)` 返回 `error_code="INVALID_ARGUMENTS"`。
            4. 手动创建 `executor = ThreadPoolExecutor(max_workers=1)`（禁用 `with`！），提交
               `future = executor.submit(tool.handler, validated)` 并等待 `future.result(timeout=tool.timeout_seconds)`：
               - `except FuturesTimeoutError`: 返回 `error_code="TOOL_TIMEOUT"`；
               - `except Exception as exc`: 返回 `error_code="EXECUTION_ERROR"`；
               - `finally`: 调用 `executor.shutdown(wait=False, cancel_futures=True)` 确保不阻塞主线程！
            5. 成功时返回 `ToolExecResult(ok=True, tool_name=name, data=output, duration_ms=_ms())`。
        """
        start = time.perf_counter()

        def _ms() -> float:
            return round((time.perf_counter() - start) * 1000, 2)

        # TODO: 实现安全工具执行逻辑（参考 Day 29 与 Day 31）
        # 提示：
        # 1. 不存在 -> error_code="TOOL_NOT_FOUND"
        # 2. 白名单校验（注意 allowed_tools is not None）-> error_code="TOOL_NOT_ALLOWED"
        # 3. json.loads + Pydantic model_validate -> error_code="INVALID_ARGUMENTS"
        # 4. 使用 ThreadPoolExecutor + future.result(timeout=tool.timeout_seconds) 执行
        #    超时 -> shutdown(wait=False, cancel_futures=True) 并返回 error_code="TOOL_TIMEOUT"
        # 5. 其他异常 -> error_code="EXECUTION_ERROR"
        _ = (_ms, ThreadPoolExecutor, FuturesTimeoutError, ValidationError)
        raise NotImplementedError("请完成 AssistantToolManager.execute()")


# ============================================================
# 第三部分：LLM 协议与适配器
# ============================================================


class LLMProtocol(Protocol):
    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]: ...


class OpenAIAdapter:
    """兼容 OpenAI Chat Completions 协议的真实模型适配器。"""

    def __init__(self, model: str | None = None) -> None:
        from openai import OpenAI

        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL") or None,
        )
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,  # type: ignore[arg-type]
            tools=tools if tools else None,  # type: ignore[arg-type]
            tool_choice="auto" if tools else None,  # type: ignore[arg-type]
        )
        msg = resp.choices[0].message
        out: dict[str, Any] = {"role": "assistant", "content": msg.content}
        if msg.tool_calls:
            out["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ]
        return out


# ============================================================
# 第四部分：ToolUsingAssistant 主类（请补全 TODO）
# ============================================================


@dataclass
class TurnResponse:
    turn: int
    answer: str
    steps_used: int
    finish_reason: str  # "completed" | "max_steps_reached" | "llm_error"
    tool_calls_count: int


class ToolUsingAssistant:
    """支持多轮对话、多步工具调用、安全控制与结构化日志的完整助手。"""

    def __init__(
        self,
        llm: LLMProtocol,
        tool_manager: AssistantToolManager,
        logger: ToolCallLogger,
        system_prompt: str = (
            "你是一个专业的 AI 研究与工程助手。"
            "遇到本地文档查询、精确数值计算或公开资料检索需求时，优先调用合适的工具并在回答中注明来源。"
        ),
        max_steps: int = 6,
        max_history_messages: int = 24,
        session_id: str | None = None,
    ) -> None:
        self.llm = llm
        self.tool_manager = tool_manager
        self.logger = logger
        self.max_steps = max_steps
        self.max_history_messages = max_history_messages
        self.session_id = session_id or f"sess_{uuid.uuid4().hex[:8]}"
        self.turn_index = 0
        self.messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt}
        ]

    def _trim_history(self) -> None:
        """当消息数超过 max_history_messages 时按 user 边界安全裁剪对话历史。

        关键约束：
            1. 始终保留索引 0 的 `system` 消息（`self.messages[0]`）。
            2. 裁剪起点 `idx` 必须对齐到某条 `role == "user"` 的消息，**绝不能**把某轮的
               `assistant(tool_calls)` 裁掉而留下孤立的 `role == "tool"` 消息，否则 OpenAI API 会报 400！

        Returns:
            None（原地更新 `self.messages`）。

        实现步骤与边界条件：
            1. 若 `len(self.messages) <= self.max_history_messages`，直接 `return`。
            2. 收集所有 `i >= 1` 且 `self.messages[i].get("role") == "user"` 的索引列表 `user_indices`。
            3. 从前往后找第一个满足 `1 + (len(self.messages) - idx) <= self.max_history_messages` 的 `idx`，
               将 `self.messages` 更新为 `[self.messages[0]] + self.messages[idx:]`。
            4. **极端边界**：若哪怕保留最近一轮完整消息（最后一个 `user` 边界）仍超过 `max_history_messages`
               （例如单轮触发了很多工具调用且 `max_history_messages` 很小），退化为只保留 `[self.messages[0]]`
               以严格满足 `len(self.messages) <= self.max_history_messages` 且无孤立 `tool` 消息！
        """
        # TODO: 实现安全的历史消息裁剪
        # 提示：
        # 1. 若 len(self.messages) <= self.max_history_messages，直接 return
        # 2. 找到所有索引 >= 1 且 role == "user" 的消息位置
        # 3. 选择最靠前的一个 user 边界索引 idx，使得 1 + (len(self.messages) - idx) <= self.max_history_messages
        # 4. 将 self.messages 更新为 [self.messages[0]] + self.messages[idx:]
        raise NotImplementedError("请完成 ToolUsingAssistant._trim_history()")

    def ask(self, user_input: str) -> TurnResponse:
        """处理用户的单轮输入（内部可触发多步工具调用），维护多轮上下文一致性与错误回滚。

        Args:
            user_input (str): 用户输入的自然语言问题。

        Returns:
            TurnResponse: 本轮执行摘要：
                - `turn` (`int`): 当前轮次编号 `self.turn_index`。
                - `answer` (`str`): 助手最终回答（或超时/报错/达到步数上限时的友好提示）。
                - `steps_used` (`int`): 本轮消耗的 LLM 调用次数。
                - `finish_reason` (`str`): `"completed"` | `"max_steps_reached"` | `"llm_error"`。
                - `tool_calls_count` (`int`): 本轮累计执行的工具调用次数。

        Raises:
            不向外抛出 LLM 网络异常或工具异常；LLM 异常须捕获、回滚 `self.messages` 并返回 `finish_reason="llm_error"`。

        实现步骤与边界条件：
            1. 追加 `{"role": "user", "content": user_input}` 到 `self.messages`，
               获取 `schemas = self.tool_manager.get_openai_schemas()`。
            2. 在 `try:` 块内循环 `for step in range(1, self.max_steps + 1):`：
               a) `assistant_msg = self.llm.chat(self.messages, schemas)` 并追加到 `self.messages`；
               b) 读取 `tool_calls = assistant_msg.get("tool_calls") or []`；
               c) 若 `not tool_calls`：调用 `self._trim_history()`，返回 `finish_reason="completed"` 的 `TurnResponse`；
               d) 若有 `tool_calls`：逐条执行 `exec_res = self.tool_manager.execute(name, args_json)`，
                  递增 `tool_calls_count`，序列化 `tool_content = exec_res.to_tool_content()`，
                  调用 `self.logger.record(...)` 落盘，再追加
                  `{"role": "tool", "tool_call_id": tc["id"], "content": tool_content}` 到 `self.messages`。
            3. 若 `max_steps` 耗尽仍未结束：
               - 确保 `self.messages` 最后已追加完最后一步对应的全部 `role="tool"` 消息（无悬挂 `tool_calls`），
                 可补充一条总结性 `assistant` 文本消息并调用 `self._trim_history()`；
               - 返回 `finish_reason="max_steps_reached"`、`steps_used=self.max_steps` 的 `TurnResponse`。
            4. `except Exception as exc:`：
               - 执行 `del self.messages[snapshot_len:]` 回滚本轮所有新增消息，保护历史一致性；
               - 返回 `finish_reason="llm_error"` 的 `TurnResponse`。
        """
        self.turn_index += 1
        snapshot_len = len(self.messages)
        tool_calls_count = 0

        # TODO: 实现完整的 ask() 多步执行与事务回滚保护
        # 提示：
        # 1. 追加 {"role": "user", "content": user_input} 到 self.messages
        # 2. 获取 schemas = self.tool_manager.get_openai_schemas()
        # 3. 在 try 块内循环 step = 1 .. self.max_steps：
        #      a) 调用 assistant_msg = self.llm.chat(self.messages, schemas)
        #      b) 追加 assistant_msg 到 self.messages
        #      c) 若无 tool_calls：
        #           调用 self._trim_history()
        #           返回 TurnResponse(turn=self.turn_index, answer=..., steps_used=step, finish_reason="completed", tool_calls_count=tool_calls_count)
        #      d) 若有 tool_calls：
        #           遍历每个 tc，调用 self.tool_manager.execute(name, args_json)
        #           tool_calls_count += 1
        #           调用 self.logger.record(...) 写入结构化日志
        #           追加 {"role": "tool", "tool_call_id": tc["id"], "content": exec_res.to_tool_content()} 到 self.messages
        # 4. 若循环结束仍未完成：
        #      返回 finish_reason="max_steps_reached" 的 TurnResponse（并确保最后一条不是悬挂的 tool_calls）
        # 5. except Exception as exc:
        #      将 self.messages 截断回滚到 snapshot_len（del self.messages[snapshot_len:]），防止脏历史污染后续轮次！
        #      返回 finish_reason="llm_error" 的 TurnResponse
        _ = (snapshot_len, tool_calls_count)
        raise NotImplementedError("请完成 ToolUsingAssistant.ask()")

    def reset(self) -> None:
        """清空历史对话，仅保留 System Prompt。"""
        self.messages = [self.messages[0]]
        self.turn_index = 0


# ============================================================
# 第五部分：集成 Day 32 工具并运行 CLI / 演示
# ============================================================


def load_day47_tools_into_manager(manager: AssistantToolManager) -> None:
    """复用 Day 32 (`day32-search-file-tools/tools.py`) 实现的 4 个工具并注册到 manager。

    注：函数名保留 `load_day47_tools_into_manager` 以兼容 `test_tool_assistant.py` 的既有导入。
    """
    day32_dir = Path(__file__).resolve().parent.parent / "day32-search-file-tools"
    if str(day32_dir) not in sys.path:
        sys.path.insert(0, str(day32_dir))

    from tools import get_week7_tool_definitions  # type: ignore[import-not-found]

    tool_defs = get_week7_tool_definitions()
    for name, cfg in tool_defs.items():
        manager.register(
            RegisteredTool(
                name=name,
                description=cfg["description"],
                args_model=cfg["args_model"],
                handler=cfg["handler"],
                timeout_seconds=3.0,
            )
        )


def run_cli(assistant: ToolUsingAssistant) -> None:
    """简单的交互式命令行对话入口。"""
    print(f"Tool-using Assistant 已启动 (session={assistant.session_id})")
    print(f"已加载工具: {assistant.tool_manager.list_tools()}")
    print("输入问题开始对话，输入 'reset' 清空历史，输入 'exit' 退出。\n")

    while True:
        try:
            user_text = input("你> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已退出。")
            break

        if not user_text:
            continue
        if user_text.lower() in {"exit", "quit"}:
            print("再见！")
            break
        if user_text.lower() == "reset":
            assistant.reset()
            print("[系统] 已清空对话历史。\n")
            continue

        result = assistant.ask(user_text)
        print(
            f"助手> {result.answer}\n"
            f"      [turn={result.turn}, steps={result.steps_used}, "
            f"tool_calls={result.tool_calls_count}, status={result.finish_reason}]\n"
        )


if __name__ == "__main__":
    print("=== Day 33 Tool-using Assistant ===")
    # 完成 assistant.py（以及 Day 32 的 tools.py）中的 TODO 后，取消以下注释启动交互助手：
    #
    # log_path = Path(__file__).resolve().parent / "logs" / "tool_calls.jsonl"
    # manager = AssistantToolManager()
    # load_day47_tools_into_manager(manager)
    # logger = ToolCallLogger(log_path)
    #
    # if os.getenv("OPENAI_API_KEY"):
    #     assistant = ToolUsingAssistant(
    #         llm=OpenAIAdapter(),
    #         tool_manager=manager,
    #         logger=logger,
    #     )
    #     run_cli(assistant)
    # else:
    #     print("未设置 OPENAI_API_KEY。请设置后运行交互模式，或直接运行 `pytest -v test_tool_assistant.py` 进行离线 Mock 集成测试。")
    print("请先完成 assistant.py 中的 TODO，然后取消 __main__ 中的启动注释进行交互测试。")
