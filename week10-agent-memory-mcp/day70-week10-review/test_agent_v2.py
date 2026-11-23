"""Day 70 验收脚手架：Week 10 自动化冒烟测试套件（pytest）

运行方式：
    pytest -v test_agent_v2.py

说明：
    本测试文件用于一次性回归验证第 10 周的 4 大核心工程能力：
    1. Day 64: 对话历史持久化与原子消息组 Token 预算裁剪
    2. Day 68: 持久化任务状态机、瞬时重试、永久错误 Fail Fast 与断点续跑
    3. Day 69: Research Agent V2 Checkpoint 跨实例持久化与 HITL 恢复
    4. Day 66 + Day 67: MCP Server 与 MCP Client 端到端工具发现与调用

    请完成测试函数中的 `# TODO:` 断言，确保全绿通过！
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest


WEEK10_DIR = Path(__file__).resolve().parent.parent


def _load_module_from_path(module_name: str, file_path: Path) -> ModuleType:
    """按文件路径动态加载相邻 Day 目录下的 Python 模块（解决目录名含 `-` 的问题）。"""
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载模块：{file_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_day64_memory_persistence_and_atomic_trimming(tmp_path: Path) -> None:
    """验收项 1：能保存对话历史，并在 Token 预算裁剪时不拆散 tool_calls/tool 消息对。"""
    mod = _load_module_from_path(
        "day64_memory_manager",
        WEEK10_DIR / "day64-agent-memory-basics" / "memory_manager.py",
    )

    # TODO:
    # 1. 创建 ShortTermMemory(session_id="test-s1", storage_dir=tmp_path)
    # 2. 添加多轮消息，包含一组 assistant(tool_calls=[...]) + tool(tool_call_id=...)
    # 3. 调用 save()，再新建另一个 ShortTermMemory 实例调用 load()，断言消息数一致
    # 4. 调用 get_trimmed_messages(max_tokens=100)，断言结果非空且首条消息 role != "tool"
    # 5. 创建 LongTermMemory，验证同一 key 重复 remember() 执行 Upsert 更新并可跨实例加载
    raise NotImplementedError("TODO: 完成 test_day64_memory_persistence_and_atomic_trimming")


def test_day68_task_recovery_and_retry_semantics(tmp_path: Path) -> None:
    """验收项 2：能正确区分瞬时/永久错误，并在重启后从失败步骤断点续跑。"""
    mod = _load_module_from_path(
        "day68_task_recovery",
        WEEK10_DIR / "day68-task-recovery-retries" / "task_recovery.py",
    )

    db_path = tmp_path / "tasks.db"

    # TODO:
    # 1. 创建 SQLiteTaskStore(db_path) 与 RecoverableTaskRunner(store, base_delay=0.005, max_delay=0.02)
    # 2. 构造 3 步任务 ["step1", "step2", "step3"]：
    #    - 第一次执行让 step2 连续抛 TransientTaskError 导致任务 FAILED
    #    - 关闭 store，重新打开 SQLiteTaskStore(db_path) 模拟重启
    #    - 修复 step2 后调用 run_or_resume，断言任务最终 COMPLETED 且 step1 执行次数仍为 1
    # 3. 构造单步任务抛 PermanentTaskError，断言任务 FAILED 且 retries == 0（未重试）
    _ = (mod, db_path)
    raise NotImplementedError("TODO: 完成 test_day68_task_recovery_and_retry_semantics")


def test_day69_research_agent_v2_checkpoint_and_hitl(tmp_path: Path) -> None:
    """验收项 3：能持久化 Agent 状态并在模拟重启后恢复 HITL 中断任务。"""
    pytest.importorskip("langgraph")
    pytest.importorskip("langgraph.checkpoint.sqlite")

    mod = _load_module_from_path(
        "day69_research_agent_v2",
        WEEK10_DIR / "day69-research-agent-v2" / "research_agent_v2.py",
    )

    db_path = tmp_path / "agent_v2.db"
    mem_path = tmp_path / "ltm.json"

    # TODO:
    # 1. 使用 LocalMockToolExecutor(fail_first_search=True) 和 SimpleUserMemoryStore(mem_path) 初始化 ResearchAgentV2App
    # 2. 调用 start_research(thread_id="smoke-t1", user_id="u1", topic="EEG Decoding")
    # 3. 断言 get_status("smoke-t1")["next"] 非空（停在人工审核中断点）
    # 4. 关闭 app，重新实例化一个全新的 ResearchAgentV2App 指向相同 db_path（模拟重启）
    # 5. 调用 resume_research("smoke-t1", {"action": "approve"})，断言生成了非空 final_report 且包含 citations
    _ = (mod, db_path, mem_path)
    raise NotImplementedError("TODO: 完成 test_day69_research_agent_v2_checkpoint_and_hitl")


def test_day66_day67_mcp_server_and_client_e2e() -> None:
    """验收项 4：能通过 MCP Client 启动并连接自研 MCP Server，动态发现并调用工具。"""
    pytest.importorskip("mcp")

    client_mod = _load_module_from_path(
        "day67_mcp_client",
        WEEK10_DIR / "day67-mcp-client-integration" / "mcp_client.py",
    )
    server_script = WEEK10_DIR / "day66-mcp-server-basics" / "mcp_server.py"

    async def _run() -> dict[str, Any]:
        # TODO:
        # 1. 使用 `async with client_mod.ResearchMCPClient(server_script) as client:` 连接 Server
        # 2. 调用 `tools = await client.discover_tools()`，断言包含 search_local_papers 等工具
        # 3. 调用 `search_res = await client.call_tool("search_local_papers", {"query": "EEG", "max_results": 2})`
        # 4. 调用 `catalog = await client.read_resource("papers://catalog")`
        # 5. 返回 {"tools": tools, "search_res": search_res, "catalog": catalog}
        _ = (client_mod, server_script)
        raise NotImplementedError("TODO: 完成 test_day66_day67_mcp_server_and_client_e2e")

    result = asyncio.run(_run())
    assert len(result["tools"]) >= 3
    assert result["search_res"]["ok"] is True
    assert "eeg-" in result["catalog"]
