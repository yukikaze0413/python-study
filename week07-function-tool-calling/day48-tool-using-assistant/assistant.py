"""Day 48 练习：完整的 Tool-using Assistant（多轮对话 + 安全工具执行 + 结构化日志）。

任务清单：
1. 实现 ToolCallLogger：以 JSONL 格式记录每次工具调用的 session_id、turn、step、tool_name、arguments、ok、error_code、duration_ms。
2. 实现 AssistantToolManager：整合工具注册、Pydantic 参数校验、白名单与超时/异常隔离。
3. 实现 ToolUsingAssistant：
   - 维护多轮对话历史 self.messages 与 turn_index
   - 实现安全的历史裁剪 _trim_history()（不切断 assistant(tool_calls) 与 tool 消息配对）
   - 实现 ask(user_input) 完整多步工具循环 + 失败回滚保护 + 日志记录
4. 接入至少 3 个工具（本地文件检索/读取、安全计算器、模拟搜索），完成 Mock 多轮验证和真实 CLI 交互测试。

运行方式：
    python assistant.py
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
        """创建日志条目，保存到内存列表并追加写入 JSONL 文件。"""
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
        """导出所有允许调用的工具的 OpenAI Function Calling Schema。"""
        # TODO: 遍历 self._tools.values()
        # 如果 self.allowed_tools is not None，只导出在白名单中的工具 Schema！
        # 每个工具通过 tool.args_model.model_json_schema() 生成参数 Schema（移除顶层 title）
        raise NotImplementedError("请完成 AssistantToolManager.get_openai_schemas()")

    def execute(self, name: str, raw_arguments: str) -> ToolExecResult:
        """安全执行指定工具：检查存在性、白名单、JSON 解析、Pydantic 校验、超时和运行时异常。"""
        start = time.perf_counter()

        def _ms() -> float:
            return round((time.perf_counter() - start) * 1000, 2)

        # TODO: 实现安全工具执行逻辑（参考 Day 44 与 Day 46）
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
        """当消息数超过 max_history_messages 时安全裁剪历史。

        关键约束：
        1. 始终保留索引 0 的 system 消息。
        2. 裁剪起点必须对齐到某条 role == 'user' 的消息，绝不切断 assistant(tool_calls) 与 tool 消息的配对！
        """
        # TODO: 实现安全的历史消息裁剪
        # 提示：
        # 1. 若 len(self.messages) <= self.max_history_messages，直接 return
        # 2. 找到所有索引 >= 1 且 role == "user" 的消息位置
        # 3. 选择最靠前的一个 user 边界索引 idx，使得 1 + (len(self.messages) - idx) <= self.max_history_messages
        # 4. 将 self.messages 更新为 [self.messages[0]] + self.messages[idx:]
        raise NotImplementedError("请完成 ToolUsingAssistant._trim_history()")

    def ask(self, user_input: str) -> TurnResponse:
        """处理用户的单轮输入（内部可能触发多步工具调用），并维护多轮上下文一致性。"""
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
# 第五部分：集成 Day 47 工具并运行 CLI / 演示
# ============================================================


def load_day47_tools_into_manager(manager: AssistantToolManager) -> None:
    """复用 Day 47 实现的本地文件检索/读取、安全计算器、模拟搜索工具。"""
    day47_dir = Path(__file__).resolve().parent.parent / "day47-search-file-tools"
    if str(day47_dir) not in sys.path:
        sys.path.insert(0, str(day47_dir))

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
    print("=== Day 48 Tool-using Assistant ===")
    # 完成 assistant.py（以及 Day 47 的 tools.py）中的 TODO 后，取消以下注释启动交互助手：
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
    #     print("未设置 OPENAI_API_KEY。请设置后运行交互模式，或直接前往 Day 49 运行 pytest Mock 集成测试。")
    print("请先完成 assistant.py 中的 TODO，然后取消 __main__ 中的启动注释进行交互测试。")
