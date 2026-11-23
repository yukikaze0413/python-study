"""Day 49 验收：第 7 周 Tool-using Assistant 端到端集成测试脚手架（pytest）。

运行方式：
    pytest -v test_tool_assistant.py

说明：
- 本测试文件通过 ScriptedMockLLM 对 Day 47 的工具集和 Day 48 的 ToolUsingAssistant 进行确定性集成测试，
  无需消耗真实 API 额度即可验证本周全部 5 条验收标准。
- 请在完成 Day 47 (`tools.py`) 和 Day 48 (`assistant.py`) 后，补全下方测试中的 `# TODO` 断言并运行 pytest！
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, Field


# 将 day47 和 day48 目录加入 sys.path，方便直接导入复用
WEEK7_DIR = Path(__file__).resolve().parent.parent
DAY47_DIR = WEEK7_DIR / "day47-search-file-tools"
DAY48_DIR = WEEK7_DIR / "day48-tool-using-assistant"

for _p in (DAY47_DIR, DAY48_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from assistant import (  # noqa: E402
    AssistantToolManager,
    RegisteredTool,
    ToolCallLogger,
    ToolUsingAssistant,
    load_day47_tools_into_manager,
)


# ============================================================
# 测试辅助：可编程剧本 Mock LLM
# ============================================================


class ScriptedMockLLM:
    """按预设剧本依次返回响应，同时记录每次收到的 messages 和 tools 供断言检查。"""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        self._responses = list(responses)
        self.received_calls: list[dict[str, Any]] = []

    def chat(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        # 深拷贝保存当前请求快照，防止后续列表修改影响断言
        self.received_calls.append(
            {
                "messages": json.loads(json.dumps(messages, ensure_ascii=False)),
                "tools": json.loads(json.dumps(tools, ensure_ascii=False)),
            }
        )
        if not self._responses:
            return {"role": "assistant", "content": "（剧本结束）"}
        return self._responses.pop(0)


@pytest.fixture
def tool_manager() -> AssistantToolManager:
    """构建加载了 Day 47 全部工具的 AssistantToolManager。"""
    manager = AssistantToolManager()
    load_day47_tools_into_manager(manager)
    return manager


# ============================================================
# 验收项 1：至少 3 个可调用工具 & Schema 规范检查
# ============================================================


def test_at_least_three_tools_registered_and_valid_schemas(
    tool_manager: AssistantToolManager,
) -> None:
    """验收标准 1：至少注册 3 个可调用工具，且能导出合法 OpenAI Function Calling Schema。"""
    names = tool_manager.list_tools()
    assert len(names) >= 3

    schemas = tool_manager.get_openai_schemas()
    assert len(schemas) == len(names)

    # TODO: 补充断言检查每个 schema 的结构：
    # - schema["type"] == "function"
    # - "name"、"description"、"parameters" 均存在且非空
    # - parameters["type"] == "object"
    raise NotImplementedError("请补全 test_at_least_three_tools_registered_and_valid_schemas 的断言")


# ============================================================
# 验收项 2 & 3：自动选择工具 + 多轮串联工具调用 + 日志落盘
# ============================================================


def test_multi_step_search_read_and_calculate_workflow(
    tool_manager: AssistantToolManager,
    tmp_path: Path,
) -> None:
    """验收标准 2 & 3：模拟“先检索预算文件 -> 再读取 -> 再调用安全计算器 -> 输出最终答案”的 4 步串联。"""
    log_file = tmp_path / "tool_calls.jsonl"
    logger = ToolCallLogger(log_file)

    mock_llm = ScriptedMockLLM(
        [
            # Step 1: 检索本地文档
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_step1",
                        "type": "function",
                        "function": {
                            "name": "search_local_files",
                            "arguments": json.dumps({"query": "GPU 预算", "top_k": 2}),
                        },
                    }
                ],
            },
            # Step 2: 读取命中的预算文件
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_step2",
                        "type": "function",
                        "function": {
                            "name": "read_local_file",
                            "arguments": json.dumps({"filename": "project_budget_2027.txt"}),
                        },
                    }
                ],
            },
            # Step 3: 计算 GPU + API 费用占总预算百分比
            {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_step3",
                        "type": "function",
                        "function": {
                            "name": "safe_calculate",
                            "arguments": json.dumps({"expression": "(18000 + 6500) / 45000 * 100"}),
                        },
                    }
                ],
            },
            # Step 4: 最终回答
            {
                "role": "assistant",
                "content": "GPU 租用费 18000 元与 LLM API 费用 6500 元合计 24500 元，占总预算 45000 元的 54.44%。",
            },
        ]
    )

    assistant = ToolUsingAssistant(
        llm=mock_llm,
        tool_manager=tool_manager,
        logger=logger,
        max_steps=6,
    )
    res = assistant.ask("查一下 2027 预算中 GPU 和 API 费用之和占总预算的百分比")

    # TODO: 补全以下核心验收断言：
    # 1. assert res.finish_reason == "completed"
    # 2. assert res.steps_used == 4 and res.tool_calls_count == 3
    # 3. 检查第 4 次请求 LLM 时，messages 中包含 3 条 role == "tool" 的消息，
    #    且第 3 条 tool 消息内容解析后 ok=True 且结果约等于 54.444444
    # 4. 检查 log_file 已存在，且包含 3 行合法 JSON 日志
    _ = (res, log_file)
    raise NotImplementedError("请补全 test_multi_step_search_read_and_calculate_workflow 的断言")


# ============================================================
# 验收项 4：异常处理与安全控制（未知工具、参数错误、路径穿越、白名单、超时、max_steps）
# ============================================================


def test_security_and_error_handling(
    tool_manager: AssistantToolManager,
) -> None:
    """验收标准 4：验证未知工具、非法参数、路径穿越、恶意计算表达式均被安全拦截且不崩溃。"""
    # 1. 未知工具
    r_unknown = tool_manager.execute("drop_all_tables", "{}")
    assert r_unknown.ok is False and r_unknown.error_code == "TOOL_NOT_FOUND"

    # 2. 非法 JSON 与缺失必填参数
    r_bad_json = tool_manager.execute("safe_calculate", "{invalid")
    assert r_bad_json.ok is False and r_bad_json.error_code == "INVALID_ARGUMENTS"

    # TODO: 补充以下安全攻防测试断言：
    # 3. 路径穿越攻击：调用 read_local_file 传入 {"filename": "../tools.py"}，断言 ok is False
    # 4. 代码注入攻击：调用 safe_calculate 传入 {"expression": "__import__('os').system('echo pwned')"}，断言 ok is False
    # 5. 白名单限制：新建仅允许 {"safe_calculate"} 的 AssistantToolManager，调用 mock_web_search 应返回 TOOL_NOT_ALLOWED
    raise NotImplementedError("请补全 test_security_and_error_handling 的安全断言")


def test_tool_timeout_protection() -> None:
    """验收标准 4：验证耗时工具超过 timeout_seconds 后快速超时返回 TOOL_TIMEOUT。"""

    class SleepArgs(BaseModel):
        model_config = ConfigDict(extra="forbid")
        seconds: float = Field(default=2.0)

    manager = AssistantToolManager()
    manager.register(
        RegisteredTool(
            name="slow_tool",
            description="测试超时用的慢工具",
            args_model=SleepArgs,
            handler=lambda args: (time.sleep(args.seconds), {"done": True})[1],
            timeout_seconds=0.3,
        )
    )

    # TODO: 记录执行时间，调用 manager.execute("slow_tool", '{"seconds": 2.0}')
    # 断言：ok is False、error_code == "TOOL_TIMEOUT"、实际耗时 < 1.2 秒
    raise NotImplementedError("请补全 test_tool_timeout_protection 的超时断言")


def test_max_steps_prevents_infinite_loop(
    tool_manager: AssistantToolManager,
    tmp_path: Path,
) -> None:
    """验收标准 3 & 4：当模型陷入无限工具调用时，max_steps 必须强制安全终止。"""
    infinite_responses = [
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": f"call_loop_{i}",
                    "type": "function",
                    "function": {
                        "name": "safe_calculate",
                        "arguments": json.dumps({"expression": f"{i} + 1"}),
                    },
                }
            ],
        }
        for i in range(10)
    ]

    assistant = ToolUsingAssistant(
        llm=ScriptedMockLLM(infinite_responses),
        tool_manager=tool_manager,
        logger=ToolCallLogger(tmp_path / "loop.jsonl"),
        max_steps=3,
    )

    # TODO: 调用 assistant.ask("不断计算下去")
    # 断言：res.finish_reason == "max_steps_reached" 且 res.steps_used == 3 且 res.tool_calls_count == 3
    _ = assistant
    raise NotImplementedError("请补全 test_max_steps_prevents_infinite_loop 的断言")


def test_multi_turn_history_and_safe_trimming(
    tool_manager: AssistantToolManager,
    tmp_path: Path,
) -> None:
    """验收标准 3：多轮对话历史保留上下文，且裁剪历史时绝不出现孤立的 role='tool' 消息。"""
    responses = [
        {"role": "assistant", "content": "第 1 轮回答"},
        {"role": "assistant", "content": "第 2 轮回答"},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "call_t3",
                    "type": "function",
                    "function": {"name": "safe_calculate", "arguments": '{"expression": "2 * 21"}'},
                }
            ],
        },
        {"role": "assistant", "content": "计算结果是 42。"},
        {"role": "assistant", "content": "第 4 轮回答"},
    ]
    assistant = ToolUsingAssistant(
        llm=ScriptedMockLLM(responses),
        tool_manager=tool_manager,
        logger=ToolCallLogger(tmp_path / "history.jsonl"),
        max_history_messages=5,
    )

    # TODO: 连续调用 4 轮 assistant.ask(...)
    # 断言：
    # 1. assistant.messages[0]["role"] == "system"
    # 2. len(assistant.messages) <= 5
    # 3. 如果 len(assistant.messages) > 1，则 assistant.messages[1]["role"] == "user"（无孤立 tool 消息）
    _ = assistant
    raise NotImplementedError("请补全 test_multi_turn_history_and_safe_trimming 的断言")
