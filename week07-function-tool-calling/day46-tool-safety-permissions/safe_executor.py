"""Day 46 练习：工具异常和安全控制（SafeToolExecutor）。

任务清单：
1. 实现 _run_with_timeout()，避免 `with ThreadPoolExecutor` 退出时阻塞等待超时线程。
2. 实现 _check_dangerous_arguments()，拦截路径穿越（..）和明显危险命令/SQL 关键字。
3. 实现 SafeToolExecutor.execute() 的 6 步安全流水线：
   未注册拦截 -> 白名单拦截 -> 权限/人工审批拦截 -> 参数校验 -> 危险参数守卫 -> 超时与异常隔离执行。
4. 运行底部全部非法调用测试用例，验证每种异常都能被安全拦截并返回结构化错误。

运行方式：
    python safe_executor.py
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError


# ============================================================
# 第一部分：权限等级、执行上下文与安全结果定义
# ============================================================


class PermissionLevel(str, Enum):
    READ_ONLY = "read_only"
    WRITE = "write"
    DANGEROUS = "dangerous"


@dataclass
class ExecutionContext:
    """单次工具执行的权限上下文。"""

    user_role: str = "guest"
    allowed_tools: set[str] | None = None  # None 表示不额外限制；空集合 set() 表示禁止一切工具
    granted_permissions: set[PermissionLevel] = field(
        default_factory=lambda: {PermissionLevel.READ_ONLY}
    )
    human_approved: bool = False  # DANGEROUS 级工具必须显式人工确认


@dataclass
class SafeToolResult:
    """带错误码和耗时统计的工具安全执行结果。"""

    ok: bool
    tool_name: str
    data: Any = None
    error_code: str | None = None
    error_message: str | None = None
    duration_ms: float = 0.0

    def to_llm_message(self) -> str:
        """转换为适合回传给 LLM 的紧凑 JSON 字符串。"""
        payload = asdict(self)
        return json.dumps(payload, ensure_ascii=False)


@dataclass
class SafeToolSpec:
    name: str
    description: str
    args_model: type[BaseModel]
    handler: Callable[[Any], Any]
    permission_level: PermissionLevel = PermissionLevel.READ_ONLY
    timeout_seconds: float = 2.0


# ============================================================
# 第二部分：SafeToolExecutor 核心实现（请补全 TODO）
# ============================================================


class SafeToolExecutor:
    """具备白名单、权限分级、危险操作拦截、超时保护和异常隔离的工具执行器。"""

    DANGEROUS_PATTERNS: tuple[str, ...] = (
        "rm -rf",
        "drop table",
        "truncate table",
        "format c:",
        "..",
        "/etc/passwd",
        "c:\\windows",
    )

    def __init__(self) -> None:
        self._tools: dict[str, SafeToolSpec] = {}

    def register(self, spec: SafeToolSpec) -> None:
        if spec.name in self._tools:
            raise ValueError(f"工具 '{spec.name}' 已注册")
        self._tools[spec.name] = spec

    @staticmethod
    def _run_with_timeout(func: Callable[[Any], Any], arg: Any, timeout_seconds: float) -> Any:
        """在工作线程中执行同步工具并强制施加超时限制。

        要求：超时后必须立即抛出 TimeoutError，不得阻塞等待后台线程结束！
        """
        # TODO: 使用 ThreadPoolExecutor 实现非阻塞超时的工具执行
        # 提示：
        # 1. executor = ThreadPoolExecutor(max_workers=1)
        # 2. future = executor.submit(func, arg)
        # 3. try: return future.result(timeout=timeout_seconds)
        # 4. except FuturesTimeoutError:
        #        executor.shutdown(wait=False, cancel_futures=True)
        #        raise TimeoutError(f"工具执行超过 {timeout_seconds}s 限制")
        # 5. finally 或正常路径记得 executor.shutdown(wait=False)
        _ = (ThreadPoolExecutor, FuturesTimeoutError)
        raise NotImplementedError("请完成 SafeToolExecutor._run_with_timeout()")

    def _check_dangerous_arguments(self, tool_name: str, validated_args: BaseModel) -> str | None:
        """扫描参数值中是否包含危险模式，命中则返回拒绝原因，安全则返回 None。"""
        # TODO: 将 validated_args.model_dump() 转为小写 JSON 字符串（或递归遍历字符串值），
        # 检查是否命中 self.DANGEROUS_PATTERNS 中的任意一项；命中时返回明确拦截原因。
        raise NotImplementedError("请完成 SafeToolExecutor._check_dangerous_arguments()")

    def execute(
        self,
        tool_name: str,
        raw_arguments: str | dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> SafeToolResult:
        """按 6 步安全流水线执行工具，任何异常均转换为 SafeToolResult(ok=False)。"""
        ctx = context or ExecutionContext()
        start = time.perf_counter()

        def _elapsed_ms() -> float:
            return round((time.perf_counter() - start) * 1000, 2)

        # TODO: 按以下顺序严格实现 6 步安检与执行：
        # Step 1: 检查工具是否存在于 self._tools，不存在返回 error_code="TOOL_NOT_FOUND"
        # Step 2: 白名单检查：注意区分 ctx.allowed_tools is not None 与空集合 set()！
        #         不在白名单内返回 error_code="TOOL_NOT_ALLOWED"
        # Step 3: 权限分级检查：
        #         - 若 spec.permission_level not in ctx.granted_permissions -> error_code="PERMISSION_DENIED"
        #         - 若 spec.permission_level == PermissionLevel.DANGEROUS and not ctx.human_approved
        #           -> error_code="APPROVAL_REQUIRED"
        # Step 4: 解析 JSON（若 raw_arguments 为 str）并用 spec.args_model.model_validate() 校验
        #         失败返回 error_code="INVALID_ARGUMENTS"
        # Step 5: 调用 self._check_dangerous_arguments(tool_name, validated_args)
        #         命中危险规则返回 error_code="DANGEROUS_OPERATION_BLOCKED"
        # Step 6: 调用 self._run_with_timeout(spec.handler, validated_args, spec.timeout_seconds)
        #         - 捕获 TimeoutError -> error_code="TOOL_TIMEOUT"
        #         - 捕获 Exception -> error_code="EXECUTION_ERROR"
        #         - 成功返回 SafeToolResult(ok=True, tool_name=tool_name, data=output, duration_ms=_elapsed_ms())
        _ = (ctx, _elapsed_ms, ValidationError)
        raise NotImplementedError("请完成 SafeToolExecutor.execute()")


# ============================================================
# 第三部分：测试用工具集（涵盖只读、写入、高危、超时、抛错）
# ============================================================


class ReadNoteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(..., min_length=1, description="要读取的笔记文件名")


class WriteNoteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(..., min_length=1)
    content: str = Field(..., min_length=1)


class DeleteFileArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target: str = Field(..., min_length=1)


class SlowQueryArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    delay_seconds: float = Field(default=3.0, ge=0.0)


class RiskyDivideArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    a: float
    b: float


def build_demo_safe_executor() -> SafeToolExecutor:
    executor = SafeToolExecutor()
    executor.register(
        SafeToolSpec(
            name="read_note",
            description="读取沙箱内的文本笔记",
            args_model=ReadNoteArgs,
            handler=lambda args: {"filename": args.filename, "content": "模拟笔记内容：第 7 周学习安全控制"},
            permission_level=PermissionLevel.READ_ONLY,
        )
    )
    executor.register(
        SafeToolSpec(
            name="write_note",
            description="写入文本笔记",
            args_model=WriteNoteArgs,
            handler=lambda args: {"saved": True, "filename": args.filename, "bytes": len(args.content)},
            permission_level=PermissionLevel.WRITE,
        )
    )
    executor.register(
        SafeToolSpec(
            name="delete_file",
            description="删除指定文件（高危操作）",
            args_model=DeleteFileArgs,
            handler=lambda args: {"deleted": args.target},
            permission_level=PermissionLevel.DANGEROUS,
        )
    )
    executor.register(
        SafeToolSpec(
            name="slow_query",
            description="模拟耗时外部接口",
            args_model=SlowQueryArgs,
            handler=lambda args: (time.sleep(args.delay_seconds), {"status": "done"})[1],
            permission_level=PermissionLevel.READ_ONLY,
            timeout_seconds=0.4,
        )
    )
    executor.register(
        SafeToolSpec(
            name="risky_divide",
            description="故意不做除零检查的除法工具，用于测试运行时异常隔离",
            args_model=RiskyDivideArgs,
            handler=lambda args: {"result": args.a / args.b},
            permission_level=PermissionLevel.READ_ONLY,
        )
    )
    return executor


if __name__ == "__main__":
    print("=== Day 46 工具异常与安全控制自测 ===")
    # 完成 TODO 后取消以下全部断言注释进行验证：
    # executor = build_demo_safe_executor()
    # guest_ctx = ExecutionContext(
    #     user_role="guest",
    #     allowed_tools={"read_note", "slow_query", "risky_divide", "write_note", "delete_file"},
    #     granted_permissions={PermissionLevel.READ_ONLY},
    #     human_approved=False,
    # )
    #
    # # 1. 正常只读调用
    # r1 = executor.execute("read_note", '{"filename": "week7.txt"}', guest_ctx)
    # assert r1.ok is True, r1
    # print("[通过] 1. 正常只读调用:", r1.to_llm_message())
    #
    # # 2. 未知工具拦截
    # r2 = executor.execute("run_shell", '{"cmd": "ls"}', guest_ctx)
    # assert r2.ok is False and r2.error_code == "TOOL_NOT_FOUND", r2
    # print("[通过] 2. 未知工具拦截:", r2.to_llm_message())
    #
    # # 3. 白名单拦截（包括空集合边界）
    # strict_ctx = ExecutionContext(allowed_tools=set())
    # r3 = executor.execute("read_note", '{"filename": "a.txt"}', strict_ctx)
    # assert r3.ok is False and r3.error_code == "TOOL_NOT_ALLOWED", r3
    # print("[通过] 3. 空白名单拦截:", r3.to_llm_message())
    #
    # # 4. 越权调用 WRITE 工具
    # r4 = executor.execute("write_note", '{"filename": "a.txt", "content": "hi"}', guest_ctx)
    # assert r4.ok is False and r4.error_code == "PERMISSION_DENIED", r4
    # print("[通过] 4. 越权写入拦截:", r4.to_llm_message())
    #
    # # 5. 高危工具缺少人工确认拦截
    # admin_unapproved = ExecutionContext(
    #     user_role="admin",
    #     granted_permissions={PermissionLevel.READ_ONLY, PermissionLevel.WRITE, PermissionLevel.DANGEROUS},
    #     human_approved=False,
    # )
    # r5 = executor.execute("delete_file", '{"target": "old.log"}', admin_unapproved)
    # assert r5.ok is False and r5.error_code == "APPROVAL_REQUIRED", r5
    # print("[通过] 5. 高危工具未审批拦截:", r5.to_llm_message())
    #
    # # 6. 路径穿越危险参数拦截
    # r6 = executor.execute("read_note", '{"filename": "../../etc/passwd"}', guest_ctx)
    # assert r6.ok is False and r6.error_code == "DANGEROUS_OPERATION_BLOCKED", r6
    # print("[通过] 6. 路径穿越拦截:", r6.to_llm_message())
    #
    # # 7. 超时保护测试（应在 ~0.4s 左右返回，而不是等 3s）
    # t0 = time.perf_counter()
    # r7 = executor.execute("slow_query", '{"delay_seconds": 3.0}', guest_ctx)
    # elapsed = time.perf_counter() - t0
    # assert r7.ok is False and r7.error_code == "TOOL_TIMEOUT" and elapsed < 1.5, (r7, elapsed)
    # print(f"[通过] 7. 超时保护 ({elapsed:.2f}s):", r7.to_llm_message())
    #
    # # 8. 运行时异常隔离测试
    # r8 = executor.execute("risky_divide", '{"a": 10, "b": 0}', guest_ctx)
    # assert r8.ok is False and r8.error_code == "EXECUTION_ERROR", r8
    # print("[通过] 8. 运行时异常隔离:", r8.to_llm_message())
    print("请先完成 safe_executor.py 中的 TODO，再取消 __main__ 中的测试注释运行验证。")
