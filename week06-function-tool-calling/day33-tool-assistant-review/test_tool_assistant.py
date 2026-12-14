"""Day 33（第 6 周）验收测试：Tool-using Assistant 端到端集成测试脚手架（pytest）。

================================================================================
一、学习目标与业务背景
================================================================================
在真实 AI Agent 工程中，直接调用线上大模型跑单元测试既昂贵又不可复现。本验收脚手架
使用可编程的 `ScriptedMockLLM` 替换真实 API，对 Day 32 的 4 个真实工具与 Day 33 的
`ToolUsingAssistant` 进行 100% 确定性的端到端集成测试，覆盖 Schema 规范、多步串联、
日志持久化、路径穿越与代码注入防线、超时保护、死循环熔断及多轮安全历史裁剪。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 前置任务：请先完成：
   - Day 32 `../day32-search-file-tools/tools.py`
   - Day 33 `./assistant.py`
2. 依赖安装：
       pip install pytest pydantic
3. 运行命令（在当前目录执行，完全离线运行，无需 API Key）：
       pytest -v test_tool_assistant.py
       pytest -v -k "timeout" test_tool_assistant.py   # 只运行指定名称的测试

================================================================================
三、任务清单（补全 6 个验收测试中的 TODO 断言）
================================================================================
1. `test_at_least_three_tools_registered_and_valid_schemas`: 校验工具数量及 OpenAI Schema 结构。
2. `test_multi_step_search_read_and_calculate_workflow`: 验证 4 步串联执行、tool 消息内容与 JSONL 日志落盘。
3. `test_security_and_error_handling`: 补充路径穿越、代码注入与白名单隔离断言。
4. `test_tool_timeout_protection`: 验证慢工具在 `timeout_seconds` 后快速返回 `TOOL_TIMEOUT`。
5. `test_max_steps_prevents_infinite_loop`: 验证无限循环被 `max_steps=3` 强制安全截断。
6. `test_multi_turn_history_and_safe_trimming`: 验证多轮裁剪保留 `system` 且不出现孤立 `tool` 消息。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `@pytest.fixture(scope: str = "function", ...)`
   - 参数说明：`scope` 默认 `"function"`，表示每个测试函数都会获得全新的 `tool_manager` 实例，
     避免测试用例之间相互污染状态。
   - 使用方式：在测试函数参数列表中声明与 fixture 同名的形参（如 `tool_manager: AssistantToolManager`），
     pytest 会自动注入其返回值。

2. pytest 内置 `tmp_path: pathlib.Path` fixture
   - 作用：pytest 自动为每个测试函数创建唯一的临时目录，测试结束后由系统清理，
     适合存放临时 `tool_calls.jsonl` 日志文件而不污染代码仓。

3. `pytest.approx(expected: float, rel: float | None = 1e-6, abs: float | None = 1e-12)`
   - 作用：用于浮点数近似相等断言，避免二进制浮点精度误差导致误报。
   - 示例：`assert payload["data"]["result"] == pytest.approx(54.444444, rel=1e-4)`。

4. `json.loads(s: str) -> Any` 与 `Path.read_text(encoding="utf-8").splitlines()`
   - 用途：
     * 解析 `role == "tool"` 消息中的 `content` 字符串，检查 `payload["ok"]` 与 `payload["data"]["result"]`。
     * 逐行读取并 `json.loads(line)` 验证 JSONL 日志文件每一行都是合法 JSON 且包含必要字段。

5. `time.perf_counter() -> float`
   - 用途：在 `test_tool_timeout_protection` 中测量 `manager.execute(...)` 实际耗时，
     验证其明显小于慢工具睡眠时间 `2.0s`（断言 `< 1.2s`），确认没有被线程池阻塞。

6. `ScriptedMockLLM.received_calls`（本文件内置测试辅助对象）
   - 结构：`list[dict[str, Any]]`，第 `i` 项对应第 `i+1` 次调用 `llm.chat()` 时收到的
     `{"messages": [...], "tools": [...]}` 深拷贝快照，可直接用 `mock_llm.received_calls[3]["messages"]`
     检查第 4 次请求 LLM 时的完整上下文。
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, Field


# 将 day32 和 day33 目录加入 sys.path，方便直接导入复用
WEEK6_DIR = Path(__file__).resolve().parent.parent
DAY32_DIR = WEEK6_DIR / "day32-search-file-tools"
DAY33_DIR = WEEK6_DIR / "day33-tool-assistant-review"

for _p in (DAY32_DIR, DAY33_DIR):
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
    """构建加载了 Day 32 全部工具的 AssistantToolManager。"""
    manager = AssistantToolManager()
    load_day47_tools_into_manager(manager)
    return manager


# ============================================================
# 验收项 1：至少 3 个可调用工具 & Schema 规范检查
# ============================================================


def test_at_least_three_tools_registered_and_valid_schemas(
    tool_manager: AssistantToolManager,
) -> None:
    """验收标准 1：至少注册 3 个可调用工具，且每个工具导出合法的 OpenAI Function Calling Schema。

    Args:
        tool_manager (AssistantToolManager): pytest fixture 自动注入的工具管理器。

    实现步骤与边界条件：
        遍历 `schemas` 中每个 `schema`，逐项断言：
        1. `schema["type"] == "function"`；
        2. `fn = schema["function"]` 中 `"name"`、`"description"` 为非空字符串；
        3. `params = fn["parameters"]` 为字典且 `params["type"] == "object"`，且不包含顶层 `"title"`（推荐校验）。
    """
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
    """验收标准 2 & 3：验证“先检索预算文件 -> 再读取 -> 再调用安全计算器 -> 输出最终答案”的 4 步串联与日志落盘。

    Args:
        tool_manager (AssistantToolManager): 加载了 Day 32 真实工具的管理器。
        tmp_path (Path): pytest 临时目录 fixture，用于存放临时 JSONL 日志。

    实现步骤与边界条件：
        1. 断言 `res.finish_reason == "completed"`、`res.steps_used == 4`、`res.tool_calls_count == 3`。
        2. 读取 `fourth_call_msgs = mock_llm.received_calls[3]["messages"]`，筛选所有 `role == "tool"` 消息，
           断言数量为 3；将第 3 条消息 `content` 用 `json.loads` 解析，断言 `ok is True` 且
           `data["result"] == pytest.approx(54.444444, rel=1e-4)`。
        3. 断言 `log_file.exists()`，按 `encoding="utf-8"` 读取全部非空行，断言共 3 行且每行能被
           `json.loads` 解析为包含 `tool_name`、`ok`、`duration_ms` 的字典。
    """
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
    """验收标准 4：验证未知工具、非法参数、路径穿越、代码注入与白名单隔离均被安全拦截且不崩溃。

    Args:
        tool_manager (AssistantToolManager): 加载了 Day 32 全部工具的管理器。

    实现步骤与边界条件：
        在已有前 2 条断言之后补充：
        1. 路径穿越：`tool_manager.execute("read_local_file", json.dumps({"filename": "../tools.py"}))`，
           断言 `ok is False` 且 `error_code` 非空（如 `"EXECUTION_ERROR"`）。
        2. 代码注入：`tool_manager.execute("safe_calculate", json.dumps({"expression": "__import__('os').system('echo pwned')"}))`，
           断言 `ok is False`。
        3. 白名单限制：新建 `restricted = AssistantToolManager(allowed_tools={"safe_calculate"})` 并调用
           `load_day47_tools_into_manager(restricted)`，调用 `restricted.execute("mock_web_search", '{"query": "EEG"}')`，
           断言 `ok is False` 且 `error_code == "TOOL_NOT_ALLOWED"`；同时可顺带检查 `len(restricted.get_openai_schemas()) == 1`。
    """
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
    """验收标准 4：验证耗时工具超过 timeout_seconds (0.3s) 后立即超时返回 TOOL_TIMEOUT，且主线程不被阻塞。

    实现步骤与边界条件：
        1. 用 `t0 = time.perf_counter()` 记录起始时刻。
        2. 调用 `res = manager.execute("slow_tool", '{"seconds": 2.0}')`。
        3. 计算 `elapsed = time.perf_counter() - t0`。
        4. 断言 `res.ok is False`、`res.error_code == "TOOL_TIMEOUT"` 以及 `elapsed < 1.2`
           （若使用了 `with ThreadPoolExecutor`，此处 `elapsed` 会达到 ~2.0s 而导致测试失败）。
    """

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
    """验收标准 3 & 4：当模型陷入无限工具调用时，max_steps 必须强制安全终止。

    Args:
        tool_manager (AssistantToolManager): 加载了 Day 32 全部工具的管理器。
        tmp_path (Path): pytest 临时目录 fixture。

    实现步骤与边界条件：
        1. 调用 `res = assistant.ask("不断计算下去")`。
        2. 断言 `res.finish_reason == "max_steps_reached"`、`res.steps_used == 3`、`res.tool_calls_count == 3`。
        3. 可额外断言 `assistant.messages[-1].get("tool_calls")` 为空（没有留下未配对的悬挂 `tool_calls`）。
    """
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
    """验收标准 3：多轮对话历史保留上下文，且按 user 边界裁剪时绝不出现孤立的 role='tool' 消息。

    Args:
        tool_manager (AssistantToolManager): 加载了 Day 32 全部工具的管理器。
        tmp_path (Path): pytest 临时目录 fixture。

    实现步骤与边界条件：
        1. 连续调用 4 次 `assistant.ask(...)`（例如第 1~4 轮问题分别触发剧本中的普通回答与工具调用）。
        2. 断言 `assistant.messages[0]["role"] == "system"`（System Prompt 永远在首位）。
        3. 断言 `len(assistant.messages) <= 5`（严格遵守 `max_history_messages=5` 上限）。
        4. 若 `len(assistant.messages) > 1`，断言 `assistant.messages[1]["role"] == "user"`，
           确保不存在失去配对 `assistant(tool_calls)` 的孤立 `role="tool"` 消息。
    """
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
