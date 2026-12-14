r"""Day 48（第 9 周）验收测试套件：Week 9 自动化冒烟测试（pytest）。

================================================================================
一、学习目标与业务背景
================================================================================
在将 Research Agent V2 推向第 10 周（评估与可观测性）和第 11 周（工程部署）之前，
必须建立一套可一键重复执行的自动化回归测试套件，一次性验证第 9 周的 4 大核心工程能力：
  1. Day 44（`day44-memory-and-checkpoints/memory_manager.py`）：
     对话历史持久化、长期记忆 Upsert，以及原子消息组 Token 预算裁剪不拆散 `tool_calls/tool`；
  2. Day 47（`day47-task-recovery-retries/task_recovery.py`）：
     SQLite 任务状态机、瞬时错误重试、永久错误 Fail Fast 与模拟进程重启后的断点续跑；
  3. Day 48（`day48-research-agent-v2-review/research_agent_v2.py`）：
     Research Agent V2 跨实例 SQLite Checkpoint 持久化与 HITL 审批中断/恢复；
  4. Day 45 + Day 46（`day45-mcp-server-basics/mcp_server.py` + `day46-mcp-client-integration/mcp_client.py`）：
     MCP Client 跨进程拉起自研 MCP Server，动态发现工具、调用工具并读取只读资源。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install pytest langgraph langgraph-checkpoint-sqlite mcp

2. 前置条件：
   请先分别完成 Day 44 / 45 / 46 / 47 / 48 的对应练习脚本并通过各自单文件自检。

3. 终端运行（Windows PowerShell）：
   cd "d:\python study\week09-agent-memory-mcp\day48-research-agent-v2-review"
   pytest -v test_agent_v2.py

   # 只跑单个测试（示例）：
   pytest -v test_agent_v2.py -k "memory"

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：补全 `test_day64_memory_persistence_and_atomic_trimming`（验证 Day 44 记忆管理）。
- [ ] 任务 2：补全 `test_day68_task_recovery_and_retry_semantics`（验证 Day 47 任务恢复与分类重试）。
- [ ] 任务 3：补全 `test_day69_research_agent_v2_checkpoint_and_hitl`（验证 Day 48 V2 持久化与 HITL）。
- [ ] 任务 4：补全 `test_day66_day67_mcp_server_and_client_e2e`（验证 Day 45/46 MCP 端到端联调）。
（注：测试函数名与 `WEEK10_DIR` 常量名保持原样，以兼容外部脚本与历史引用。）

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. pytest 内置 Fixture：`tmp_path`
   - 签名：`def test_xxx(tmp_path: Path) -> None:`
   - 作用：pytest 为每个测试函数自动分配一个独立的 `pathlib.Path` 临时目录，保证测试之间磁盘状态完全隔离，
     无需手动在工作目录创建/清理临时 `.db` 或 `.json` 文件。
   - **Windows 踩坑提示**：测试结束时若 SQLite 连接未调用 `store.close()` / `app.close()`，
     Windows 可能因文件句柄占用导致临时目录清理警告，务必在 `try...finally` 中关闭连接！

2. pytest.importorskip
   - 签名：`pytest.importorskip(modname: str, minversion: str | None = None, reason: str | None = None) -> ModuleType`
   - 作用：尝试导入可选第三方依赖（如 `"langgraph"`、`"mcp"`）；若当前环境未安装，自动将该条用例标记为
     `SKIPPED` 而非直接以 `ImportError` 阻断其他纯标准库测试。

3. importlib.util 动态模块加载（本文件 `_load_module_from_path` 已封装）
   - `spec = importlib.util.spec_from_file_location(module_name: str, location: str)`：
     根据任意 `.py` 文件绝对路径创建模块规范，解决学习仓库目录名含连字符（如 `day44-memory-and-checkpoints`）
     无法使用普通 `import` 语法的问题。
   - `module = importlib.util.module_from_spec(spec)` + `sys.modules[module_name] = module` + `spec.loader.exec_module(module)`：
     **务必先注册进 `sys.modules`** 再 `exec_module`，否则模块内使用了 `from __future__ import annotations` +
     `@dataclass` 时在某些 Python 版本会触发类型解析异常。

4. asyncio.run
   - 签名：`asyncio.run(coro: Coroutine[Any, Any, T]) -> T`
   - 作用：在同步 pytest 测试函数中执行异步协程（如 `async with client_mod.ResearchMCPClient(...)`），
     返回协程最终结果供外层同步 `assert` 断言。

5. pytest 断言重写（Assertion Introspection）
   - 直接使用原生 Python `assert actual == expected, "中文诊断提示"` 即可；
     测试失败时 pytest 会自动展开左右两侧变量的实际值，无需记忆 `unittest.assertEqual` 系列 API。
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest


# 指向 week09-agent-memory-mcp 根目录（保留常量名 WEEK10_DIR 以兼容既有引用）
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
    """验收项 1（Day 44）：验证对话历史持久化、原子消息组 Token 预算裁剪与长期记忆 Upsert。

    Args:
        tmp_path (Path): pytest 自动注入的隔离临时目录 Fixture，用于存放测试期生成的 JSON 文件。

    Returns:
        None（通过 ``assert`` 断言验收；全部通过即测试绿灯）。

    Raises:
        AssertionError: 当持久化恢复条数不一致、裁剪出现孤立 ``tool`` 消息或 Upsert 失效时抛出。

    实现步骤与边界条件:
        1. 通过 ``mod.ShortTermMemory(session_id="test-s1", storage_dir=tmp_path)`` 实例化短期记忆。
        2. 追加多轮消息，其中**必须包含**一组 ``assistant(tool_calls=[...])`` + ``tool(tool_call_id=...)``
           以及其前后的普通 ``user`` / ``assistant`` 消息，制造触发预算裁剪的长度。
        3. 调用 ``save()`` 后，用相同 ``session_id`` 与 ``tmp_path`` 构造新实例并调用 ``load()``，
           断言返回 ``True`` 且加载后的消息条数与原实例完全一致。
        4. 调用 ``trimmed = reloaded.get_trimmed_messages(max_tokens=100)``，断言 ``len(trimmed) >= 1`` 且
           ``trimmed[0]["role"] != "tool"``（绝不拆散工具调用对）。
        5. 实例化 ``mod.LongTermMemory(user_id="test-u1", storage_dir=tmp_path)``，对同一 ``key`` 调用两次
           ``remember()`` 验证 Upsert 覆盖，并新建另一个实例验证跨会话持久化读取与 ``search()`` 召回。
    """
    mod = _load_module_from_path(
        "day64_memory_manager",
        WEEK10_DIR / "day44-memory-and-checkpoints" / "memory_manager.py",
    )

    # TODO:
    # 1. 创建 ShortTermMemory(session_id="test-s1", storage_dir=tmp_path)
    # 2. 添加多轮消息，包含一组 assistant(tool_calls=[...]) + tool(tool_call_id=...)
    # 3. 调用 save()，再新建另一个 ShortTermMemory 实例调用 load()，断言消息数一致
    # 4. 调用 get_trimmed_messages(max_tokens=100)，断言结果非空且首条消息 role != "tool"
    # 5. 创建 LongTermMemory，验证同一 key 重复 remember() 执行 Upsert 更新并可跨实例加载
    raise NotImplementedError("TODO: 完成 test_day64_memory_persistence_and_atomic_trimming")


def test_day68_task_recovery_and_retry_semantics(tmp_path: Path) -> None:
    """验收项 2（Day 47）：验证瞬时/永久错误分类治理，以及模拟重启后从失败步骤断点续跑。

    Args:
        tmp_path (Path): pytest 隔离临时目录 Fixture，用于存放测试数据库 ``tasks.db``。

    Returns:
        None

    Raises:
        AssertionError: 当失败步骤未持久化、重启后重跑已完成步骤、或永久错误发生重试时抛出。

    实现步骤与边界条件:
        1. 用 ``mod.SQLiteTaskStore(db_path)`` 与 ``mod.RecoverableTaskRunner(store, base_delay=0.005, max_delay=0.02)`` 初始化引擎
           （建议用 ``try...finally: store.close()`` 避免 Windows 句柄占用）。
        2. 构造 3 步任务 ``["step1", "step2", "step3"]`` 并维护执行计数器 ``counts``：
           - 首次执行让 ``step2`` 连续抛出 ``mod.TransientTaskError`` 直到超出 ``max_retries=1``，
             断言任务状态为 ``mod.TaskStatus.FAILED``、``step1`` 已完成且 ``step2`` 失败；
           - 关闭 ``store``，重新打开指向同一 ``db_path`` 的全新 ``SQLiteTaskStore`` 与 ``RecoverableTaskRunner`` 模拟进程重启；
           - 修复 ``step2`` 开关后调用 ``run_or_resume(...)``，断言任务变为 ``COMPLETED``、
             ``counts["step1"] == 1``（前序已完成步骤绝不重跑）且 ``step3`` 能读到前序输出。
        3. 构造单步任务抛出 ``mod.PermanentTaskError``，以 ``max_retries=3`` 执行，
           断言最终状态 ``FAILED``、执行次数为 ``1`` 且 ``step.retries == 0``（Fail Fast 不重试）。
    """
    mod = _load_module_from_path(
        "day68_task_recovery",
        WEEK10_DIR / "day47-task-recovery-retries" / "task_recovery.py",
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
    """验收项 3（Day 48）：验证 Research Agent V2 跨实例 SQLite Checkpoint 持久化与 HITL 审批恢复。

    Args:
        tmp_path (Path): pytest 隔离临时目录 Fixture，用于存放 ``agent_v2.db`` 与 ``ltm.json``。

    Returns:
        None

    Raises:
        AssertionError: 当任务未在审批点中断、跨实例恢复失败、报告为空或缺少来源引用时抛出。

    实现步骤与边界条件:
        1. 用 ``mod.LocalMockToolExecutor(fail_first_search=True)`` 和 ``mod.SimpleUserMemoryStore(mem_path)``
           实例化 ``app = mod.ResearchAgentV2App(tool_executor=..., memory_store=..., db_path=db_path)``。
        2. 调用 ``app.start_research(thread_id="smoke-t1", user_id="u1", topic="EEG Decoding")``。
        3. 断言 ``app.get_status("smoke-t1")["next"]`` 非空（确认已停在人工审核中断点）。
        4. 调用 ``app.close()`` 关闭旧实例，再新建一个指向同一 ``db_path`` 的全新 ``ResearchAgentV2App``（模拟服务重启），
           并在 ``try...finally: app2.close()`` 中确保释放连接。
        5. 调用 ``final_state = app2.resume_research("smoke-t1", {"action": "approve"})``，
           断言 ``final_state.get("final_report")`` 非空、``len(final_state.get("citations", [])) >= 1``，
           且恢复后 ``app2.get_status("smoke-t1")["next"]`` 为空（流程已完整到达 ``END``）。
    """
    pytest.importorskip("langgraph")
    pytest.importorskip("langgraph.checkpoint.sqlite")

    mod = _load_module_from_path(
        "day69_research_agent_v2",
        WEEK10_DIR / "day48-research-agent-v2-review" / "research_agent_v2.py",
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
    """验收项 4（Day 45 + Day 46）：验证 MCP Client 跨进程拉起自研 MCP Server、发现并调用工具与资源。

    Args:
        无参数（自动定位同周 ``day45-mcp-server-basics/mcp_server.py`` 与 ``day46-mcp-client-integration/mcp_client.py``）。

    Returns:
        None

    Raises:
        AssertionError: 当发现的工具少于 3 个、检索工具调用失败或只读目录不含预期论文 ID 时抛出。

    实现步骤与边界条件:
        1. 在内部协程 ``_run()`` 中使用 ``async with client_mod.ResearchMCPClient(server_script) as client:``
           自动建立并清理 stdio 子进程连接。
        2. 调用 ``tools = await client.discover_tools()``，断言工具名集合包含 ``"search_local_papers"`` 等核心工具。
        3. 调用 ``search_res = await client.call_tool("search_local_papers", {"query": "EEG", "max_results": 2})``。
        4. 调用 ``catalog = await client.read_resource("papers://catalog")``。
        5. 返回 ``{"tools": tools, "search_res": search_res, "catalog": catalog}`` 供下方外层断言验证。
        6. 排错提示：若连接超时或 JSON 解码异常，请优先检查 Day 45 ``mcp_server.py`` 是否误用了 ``print()`` 污染 ``stdout``。
    """
    pytest.importorskip("mcp")

    client_mod = _load_module_from_path(
        "day67_mcp_client",
        WEEK10_DIR / "day46-mcp-client-integration" / "mcp_client.py",
    )
    server_script = WEEK10_DIR / "day45-mcp-server-basics" / "mcp_server.py"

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
