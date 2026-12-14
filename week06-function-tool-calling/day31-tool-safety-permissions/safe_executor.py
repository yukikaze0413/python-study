"""Day 31（第 6 周）动手练习：工具异常和安全控制（SafeToolExecutor）。

================================================================================
一、学习目标与业务背景
================================================================================
将工具执行权限交给大语言模型后，系统必须假设模型可能被 Prompt Injection 诱导或产生幻觉：
它可能尝试调用未授权的高危工具、传入 `../../etc/passwd` 路径穿越参数、传入非法 JSON、
触发阻塞数分钟的慢接口，或者触发工具内部未捕获的除零/运行时异常。
本练习构建企业级 `SafeToolExecutor`，建立 6 道纵深防御流水线，保证任何非法调用
都能被安全拦截并转换为带标准 `error_code` 的结构化结果。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖安装：
       pip install pydantic
2. 运行命令（在当前目录执行，完全离线运行，无需 API Key）：
       python safe_executor.py

================================================================================
三、任务清单
================================================================================
1. 实现 `SafeToolExecutor._run_with_timeout()`：在独立线程中执行同步工具并在超时后非阻塞立即返回。
2. 实现 `SafeToolExecutor._check_dangerous_arguments()`：检测路径穿越与高危命令/SQL 关键字。
3. 实现 `SafeToolExecutor.execute()`：按严格顺序串联 6 步安全流水线并返回 `SafeToolResult`。
4. 取消 `__main__` 中的 8 组安全测试断言注释，验证每一道防线均准确生效。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `concurrent.futures.ThreadPoolExecutor(max_workers: int | None = None, thread_name_prefix: str = "")`
   - 核心方法：
     * `executor.submit(fn: Callable, /, *args, **kwargs) -> Future`：异步提交任务到线程池。
     * `future.result(timeout: float | None = None) -> T`：最多等待 `timeout` 秒获取结果；
       超时抛出 `concurrent.futures.TimeoutError`（本文件导入别名为 `FuturesTimeoutError`）；
       若任务函数内部抛出异常，`future.result()` 会原样重新抛出该异常！
     * `executor.shutdown(wait: bool = True, *, cancel_futures: bool = False) -> None`：
       关闭线程池。`wait=False` 表示不等待仍在运行的后台线程结束，立即返回主线程。
   - **极重要陷阱**：
     * 千万不要写 `with ThreadPoolExecutor(max_workers=1) as executor:` 来做超时保护！
       因为 `with` 语句块退出时会自动调用 `executor.shutdown(wait=True)`，会一直死等
       `time.sleep(3.0)` 彻底跑完才退出，导致超时保护形同虚设！
     * 必须手动管理 `executor`，并在超时及正常退出时调用 `executor.shutdown(wait=False, cancel_futures=True)`。

2. `enum.Enum`（与 `str` 组合：`class PermissionLevel(str, Enum)`）
   - 作用：定义强类型权限枚举 `READ_ONLY` / `WRITE` / `DANGEROUS`。
   - 优点：同时具备枚举成员比较（`spec.permission_level in ctx.granted_permissions`）和
     直接 JSON 序列化能力（`json.dumps` 不会报 `TypeError`）。

3. `pydantic.BaseModel.model_validate(obj: Any) -> Self` & `BaseModel.model_dump() -> dict[str, Any]`
   - `model_validate(parsed_dict)`：执行字段类型、下界（`ge=0.0`）、长度（`min_length=1`）和
     `extra="forbid"` 严格校验；失败抛出 `pydantic.ValidationError`。
   - `model_dump()`：将校验通过的模型对象导出为纯 Python `dict`，便于配合
     `json.dumps(validated_args.model_dump(), ensure_ascii=False).lower()` 统一扫描所有参数值。

4. `json.loads(s: str) -> Any` & `json.dumps(obj: Any, *, ensure_ascii: bool = True) -> str`
   - 常见异常：非法 JSON 字符串抛出 `json.JSONDecodeError`。
   - 注意事项：反序列化后需验证 `isinstance(parsed, dict)`，防止模型传入 JSON 数组或数字。

5. `dataclasses.dataclass`、`dataclasses.field(default_factory=...)` & `dataclasses.asdict(obj)`
   - `ExecutionContext` 中 `allowed_tools: set[str] | None = None` 的语义区分：
     * `None` -> 不额外做工具名白名单限制；
     * `set()`（空集合）-> 白名单生效但为空，**禁止所有工具**！
     * **切勿写成 `if ctx.allowed_tools:`**，因为 `bool(set())` 为 `False`，会导致空白名单失效！
       必须明确判断 `if ctx.allowed_tools is not None and tool_name not in ctx.allowed_tools:`！

6. `time.perf_counter() -> float` & `time.sleep(secs: float) -> None`
   - `perf_counter()`：高精度单调计时器，供 `_elapsed_ms()` 计算单次执行耗时。
   - `sleep(secs)`：阻塞当前线程指定秒数，测试中用于模拟耗时慢接口。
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
        """在独立工作线程中执行同步工具函数，并在超时后立即抛出 TimeoutError（非阻塞）。

        Args:
            func (Callable[[Any], Any]): 同步工具处理函数，接收单个已校验参数对象 `arg`。
            arg (Any): 传给 `func` 的参数（通常为 `pydantic.BaseModel` 实例）。
            timeout_seconds (float): 允许的最大执行时间（秒，应为正数）。

        Returns:
            Any: `func(arg)` 在超时前正常完成时的返回值。

        Raises:
            TimeoutError: 当任务在 `timeout_seconds` 秒内未完成时立即抛出内置 `TimeoutError`。
            Exception: 若 `func(arg)` 内部抛出任意运行时异常（如 `ZeroDivisionError`），
                `future.result()` 会将该异常原样向上抛出，由外层 `execute()` 捕获并隔离。

        实现步骤与边界条件：
            1. 手动实例化 `executor = ThreadPoolExecutor(max_workers=1)`（严禁使用 `with` 上下文管理器！）。
            2. 调用 `future = executor.submit(func, arg)` 提交任务。
            3. 在 `try` 块中调用 `return future.result(timeout=timeout_seconds)`。
            4. 捕获 `FuturesTimeoutError`：调用 `executor.shutdown(wait=False, cancel_futures=True)`
               并立即 `raise TimeoutError(f"工具执行超过 {timeout_seconds}s 限制")`。
            5. 在 `finally` 中确保调用 `executor.shutdown(wait=False, cancel_futures=True)` 释放资源且不阻塞主线程。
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
        """扫描已校验参数中是否包含高危关键字或路径穿越模式。

        Args:
            tool_name (str): 当前待执行的工具名称（可用于构造清晰的拦截原因说明）。
            validated_args (BaseModel): 已通过 Pydantic 校验的参数模型实例。

        Returns:
            str | None: 若命中 `self.DANGEROUS_PATTERNS` 中任意危险模式，返回明确的拦截原因字符串
                （如 `"工具 'read_note' 参数命中危险模式: '..'"`）；若全部安全则返回 `None`。

        实现步骤与边界条件：
            1. 通过 `validated_args.model_dump()` 获取参数字典，并用
               `json.dumps(..., ensure_ascii=False).lower()`（或递归提取全部字符串值并转小写）获得待检文本。
            2. 注意转义细节：若使用 `json.dumps`，Windows 反斜杠 `"c:\\windows"` 在 JSON 中会被转义为
               `"c:\\\\windows"`，因此更稳妥的做法是递归收集所有 `str` 值转小写后逐一检查，
               或者同时检查原始字符串值！
            3. 遍历 `self.DANGEROUS_PATTERNS`，一旦 `pattern in value_lower` 成立即返回拦截原因；
               全部未命中则返回 `None`。
        """
        # TODO: 将 validated_args.model_dump() 转为小写 JSON 字符串（或递归遍历字符串值），
        # 检查是否命中 self.DANGEROUS_PATTERNS 中的任意一项；命中时返回明确拦截原因。
        raise NotImplementedError("请完成 SafeToolExecutor._check_dangerous_arguments()")

    def execute(
        self,
        tool_name: str,
        raw_arguments: str | dict[str, Any],
        context: ExecutionContext | None = None,
    ) -> SafeToolResult:
        """按 6 步纵深防御流水线执行工具，任何非法调用或运行时异常均封装为 SafeToolResult(ok=False)。

        Args:
            tool_name (str): 模型请求调用的工具名。
            raw_arguments (str | dict[str, Any]): JSON 参数字符串或已解析的参数字典。
            context (ExecutionContext | None, optional): 当前调用的权限上下文；为 `None` 时默认使用
                最小权限的 `ExecutionContext()`（`guest` 角色、仅 `READ_ONLY`、未人工审批）。

        Returns:
            SafeToolResult: 包含 `ok`、`tool_name`、`data`、`error_code`、`error_message`、`duration_ms` 的结果对象。
                标准 `error_code` 枚举：
                - `"TOOL_NOT_FOUND"`: 工具未注册
                - `"TOOL_NOT_ALLOWED"`: 不在 `context.allowed_tools` 白名单内
                - `"PERMISSION_DENIED"`: `spec.permission_level` 不在 `context.granted_permissions` 内
                - `"APPROVAL_REQUIRED"`: `DANGEROUS` 级工具但 `context.human_approved` 为 `False`
                - `"INVALID_ARGUMENTS"`: JSON 解析失败、非 `dict` 或 Pydantic 校验失败
                - `"DANGEROUS_OPERATION_BLOCKED"`: 命中 `_check_dangerous_arguments()` 危险规则
                - `"TOOL_TIMEOUT"`: 触发 `_run_with_timeout()` 超时限制
                - `"EXECUTION_ERROR"`: 工具执行内部抛出未捕获异常

        Raises:
            不向外抛出任何异常！所有失败分支均需带上 `duration_ms=_elapsed_ms()` 返回 `SafeToolResult`。

        实现步骤与边界条件：
            严格按以下 6 步顺序执行（先拦截高风险/廉价检查，最后才执行业务代码）：
            1. 工具存在性检查 (`self._tools.get(tool_name)`) -> `"TOOL_NOT_FOUND"`。
            2. 白名单检查（务必判断 `ctx.allowed_tools is not None`，不能写成 `if ctx.allowed_tools:`！）
               -> `"TOOL_NOT_ALLOWED"`。
            3. 权限等级与人工审批检查 -> `"PERMISSION_DENIED"` / `"APPROVAL_REQUIRED"`。
            4. 解析 JSON（若为 `str`）+ 确认是 `dict` + `spec.args_model.model_validate(...)`
               -> 捕获 `(json.JSONDecodeError, ValidationError, TypeError)` 返回 `"INVALID_ARGUMENTS"`。
            5. 调用 `self._check_dangerous_arguments(tool_name, validated_args)` -> `"DANGEROUS_OPERATION_BLOCKED"`。
            6. 调用 `self._run_with_timeout(spec.handler, validated_args, spec.timeout_seconds)`：
               - `except TimeoutError` -> `"TOOL_TIMEOUT"`
               - `except Exception` -> `"EXECUTION_ERROR"`
               - 成功 -> `SafeToolResult(ok=True, tool_name=tool_name, data=output, duration_ms=_elapsed_ms())`。
        """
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
            handler=lambda args: {"filename": args.filename, "content": "模拟笔记内容：第 6 周学习安全控制"},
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
    print("=== Day 31 工具异常与安全控制自测 ===")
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
    # r1 = executor.execute("read_note", '{"filename": "week6.txt"}', guest_ctx)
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
