r"""Day 39（第 8 周）动手练习（下）：LangGraph 条件边（Conditional Edge）与状态 Reducer 管理。

================================================================================
一、学习目标与业务背景
================================================================================
真实世界的 AI Agent 很少只有一条直线流水线：面对“数学计算”“资料搜索”“文本总结”“闲聊兜底”等不同
用户意图，工作流需要根据运行时的状态动态分发到不同业务分支，并在最后统一格式化输出。
同时，为了便于排查 Agent 究竟走过哪些节点，我们希望 `trace` 日志字段采用“自动追加”而非“覆盖”语义。

本练习重点掌握两个生产必备机制：
  1. 条件边（`add_conditional_edges`）：用纯路由函数 + `path_map` 映射动态决定下一跳；
  2. 状态 Reducer（`Annotated[list[str], operator.add]`）：让每个节点只需返回增量列表即可自动拼接轨迹。

目标拓扑：
    START -> classify --(条件边)--> [calculate | search | summarize | fallback] -> format_response -> END

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph

2. 终端运行（Windows PowerShell）：
   cd "d:\python study\week08-langgraph-workflows\day39-langgraph-state-routing"
   python conditional_graph.py

3. 预期现象：
   完成全部 `# TODO:` 后，程序会打印 Mermaid 条件路由图，并依次跑通 calculate / search /
   summarize / unknown 四条分支，验证每条分支的 `trace` 长度恰好为 3（无重复追加）。

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：实现 `classify_node` —— 根据关键词与正则识别 4 类任务并写入 `task_type` 与增量 `trace`。
- [ ] 任务 2：实现 `route_by_task_type` —— 无副作用纯路由函数，返回 `TaskType` 路由键。
- [ ] 任务 3：实现 `calculate_node` —— 提取算术表达式并安全调用 `safe_eval_arithmetic`，捕获异常不崩溃。
- [ ] 任务 4：实现 `search_node`、`summarize_node`、`fallback_node` 三个业务分支节点。
- [ ] 任务 5：实现 `format_response_node` —— 统一汇总分支输出并记录最终 `trace`。
- [ ] 任务 6：实现 `build_conditional_graph` —— 注册全部 6 个节点与条件边，编译返回图对象。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. typing.Annotated + operator.add（LangGraph Reducer 机制）
   - 签名：`field_name: Annotated[list[str], operator.add]`
   - 参数说明：
     * 第 1 个类型参数 `list[str]`：字段的基础类型；
     * 第 2 个元数据 `operator.add`：二元合并函数 `reducer(old_value, new_value)`，等价于 `old_list + new_list`。
   - 返回值：供 LangGraph StateGraph 识别的带 Reducer 注解类型。
   - 常见踩坑：**节点只应返回增量列表**（如 `{"trace": ["calculate_node"]}`）；若把 `state["trace"] + [...]`
     整体返回，会导致旧轨迹被翻倍拼接，触发自检断言 `len(result["trace"]) == 3` 失败！

2. typing.Literal
   - 签名：`TaskType = Literal["search", "calculate", "summarize", "unknown"]`
   - 作用：在静态类型检查与 LangGraph 图结构推断阶段，限定路由函数可能的返回值枚举集合。

3. ast.parse（本文件已封装于 `safe_eval_arithmetic(expr: str) -> float`）
   - 签名：`ast.parse(source: str, filename: str = "<unknown>", mode: str = "eval") -> ast.Expression`
   - 参数说明：
     * `source`：待解析表达式字符串（如 `"(15 + 25) * 3 / 2"`）；
     * `mode="eval"`：仅允许单个 Python 表达式，拒绝语句（如 `import`、赋值）。
   - 返回值：`ast.Expression` 抽象语法树根节点（通过 `.body` 遍历 `ast.BinOp` / `ast.UnaryOp` / `ast.Constant`）。
   - 常见异常：
     * `SyntaxError`：提取出的表达式语法不完整（如括号不匹配、末尾多出运算符）；
     * `ValueError`：包含非法节点（函数调用、变量名等）；
     * `ZeroDivisionError`：表达式中除以 `0`。

4. re.search / re.findall
   - `re.search(pattern: str, string: str, flags: int = 0) -> re.Match | None`：
     * 在 `string` 中查找首个匹配；常用于判断文本是否包含算术表达式（如 `r"\d+\s*[\+\-\*/]\s*\d+"`）。
   - `re.findall(pattern: str, string: str, flags: int = 0) -> list[str]`：
     * 提取全部匹配片段（如 `r"[\d\s\+\-\*/\(\)\.]+"` 提取算术表达式候选片段，再筛选含运算符的最长片段）。
   - 常见异常：`re.error`（字符类 `[]` 中的 `-` 建议转义为 `\-` 或放末尾）。

5. StateGraph.add_conditional_edges
   - 签名：`builder.add_conditional_edges(source: str, path: Callable[[State], Hashable], path_map: dict[Hashable, str] | list[str] | None = None) -> StateGraph`
   - 参数说明：
     * `source`：发出条件分支的源节点名称（如 `"classify"`）；
     * `path`：纯路由函数，接收当前完整 `state`，返回路由键（如 `"calculate"` / `"unknown"`）；
     * `path_map`：路由键到目标节点名的显式映射字典（强烈推荐显式写出，既可读又能让 `draw_mermaid()` 精准画边）。
   - 常见异常：运行时若 `path(state)` 返回的键不在 `path_map` 中，会抛出 `KeyError` 或 `ValueError`。
"""

from __future__ import annotations

import ast
import operator
import re
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

TaskType = Literal["search", "calculate", "summarize", "unknown"]


class RouterState(TypedDict, total=False):
    """条件路由工作流的共享状态。

    注意：
    - task_type / raw_result / final_output 采用默认覆盖语义。
    - trace 使用 operator.add Reducer，各节点只需返回增量列表即可自动累加。
    """

    user_input: str
    task_type: TaskType
    raw_result: str
    final_output: str
    trace: Annotated[list[str], operator.add]


def safe_eval_arithmetic(expr: str) -> float:
    """安全计算基础四则运算表达式（仅允许数字与 + - * / ()）。

    已提供该工具函数，供 calculate_node 直接调用，避免裸用 eval 带来安全隐患。
    """
    ops: dict[type[ast.operator], Any] = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
    }
    unary_ops: dict[type[ast.unaryop], Any] = {
        ast.UAdd: operator.pos,
        ast.USub: operator.neg,
    }

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return float(ops[type(node.op)](_eval(node.left), _eval(node.right)))
        if isinstance(node, ast.UnaryOp) and type(node.op) in unary_ops:
            return float(unary_ops[type(node.op)](_eval(node.operand)))
        raise ValueError(f"不支持的表达式节点: {type(node).__name__}")

    tree = ast.parse(expr, mode="eval")
    return _eval(tree.body)


def classify_node(state: RouterState) -> dict[str, Any]:
    """分类节点：识别用户请求的任务类型并记录增量 ``trace``。

    Args:
        state (RouterState): 当前共享状态。
            - ``state.get("user_input", "")``: 用户自然语言输入，例如
              ``"请帮我计算 (15 + 25) * 3 / 2"`` 或 ``"今天天气真不错呀"``。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "task_type": "calculate",
                "trace": ["classify:calculate"],
            }

    Raises:
        无主动抛出的业务异常；空字符串应分类为 ``"unknown"``。

    实现步骤与边界条件:
        1. 读取 ``text = state.get("user_input", "").strip()``。
        2. 按优先级依次判定意图（避免含“总结一下计算结果”这类多关键词冲突时分类飘忽）：
           - 计算类（``"calculate"``）：包含 ``"计算"`` / ``"等于"`` / ``"求和"`` 等词，
             或 ``re.search(r"\\d+\\s*[\\+\\-\\*/]\\s*\\d+", text)`` 命中算术表达式；
           - 检索类（``"search"``）：包含 ``"搜索"`` / ``"调研"`` / ``"论文"`` / ``"查找"`` / ``"最新"`` 等词；
           - 总结类（``"summarize"``）：包含 ``"总结"`` / ``"概括"`` / ``"提炼"`` 等词；
           - 其他均归为 ``"unknown"``。
        3. 返回 ``{"task_type": task_type, "trace": [f"classify:{task_type}"]}``。
        4. **注意 Reducer 语义**：不要读取并拼接旧的 ``state["trace"]``，只返回单元素增量列表！
    """
    # TODO: 实现任务类型识别逻辑，注意只返回增量 trace 列表
    # 提示：可以用正则 r"\d+\s*[\+\-\*/]\s*\d+" 辅助识别算术表达式
    raise NotImplementedError("请完成 classify_node 的实现")


def route_by_task_type(state: RouterState) -> TaskType:
    """纯路由函数：根据 ``state["task_type"]`` 返回条件边路由键。

    Args:
        state (RouterState): ``classify_node`` 执行后的共享状态。

    Returns:
        TaskType: ``"search"``、``"calculate"``、``"summarize"`` 或 ``"unknown"`` 之一。

    Raises:
        无。若 ``task_type`` 缺失，默认回退为 ``"unknown"``，确保一定命中 ``path_map`` 中的 ``"fallback"``。

    实现步骤与边界条件:
        1. 路由函数必须是**无副作用纯函数**：不要修改 ``state``，也不要在内部发起外部 I/O。
        2. 直接返回 ``state.get("task_type", "unknown")``（若值不在 4 个合法值内也可兜底为 ``"unknown"``）。
    """
    # TODO: 返回 state.get("task_type", "unknown")
    raise NotImplementedError("请完成 route_by_task_type 的实现")


def calculate_node(state: RouterState) -> dict[str, Any]:
    """计算分支：提取输入中的算术表达式并调用 ``safe_eval_arithmetic`` 安全求值。

    Args:
        state (RouterState): 当前共享状态，读取 ``state.get("user_input", "")``。

    Returns:
        dict[str, Any]: 局部状态更新字典，包含计算结果（或友好错误提示）与增量轨迹::

            {
                "raw_result": "表达式 (15 + 25) * 3 / 2 的计算结果为 60.0",
                "trace": ["calculate_node"],
            }

    Raises:
        本节点**不应向外抛出** ``SyntaxError`` / ``ValueError`` / ``ZeroDivisionError``，
        所有解析与除零异常应在节点内捕获并转为可读的 ``raw_result`` 说明文本。

    实现步骤与边界条件:
        1. 使用正则（如 ``re.findall(r"[\\d\\s\\+\\-\\*/\\(\\)\\.]+", text)``）从 ``user_input`` 中提取候选片段，
           过滤掉纯空白或不含数字的片段，选取包含运算符（``+ - * /``）的有效表达式（并 ``.strip()``）。
        2. 若未提取到有效表达式，设置友好的提示文本（如 ``"未能提取有效算术表达式"``）。
        3. 在 ``try...except (SyntaxError, ValueError, ZeroDivisionError) as exc:`` 块中调用
           ``safe_eval_arithmetic(expr)``，成功时写入结果字符串，异常时写入友好错误说明。
        4. 返回 ``{"raw_result": ..., "trace": ["calculate_node"]}``。
    """
    # TODO:
    #   1. 从 state["user_input"] 中提取算术表达式片段（如仅含数字、空格、+-*/().）
    #   2. 调用 safe_eval_arithmetic 计算；若提取失败或除零，返回友好错误说明而非崩溃
    #   3. 返回 {"raw_result": ..., "trace": ["calculate_node"]}
    raise NotImplementedError("请完成 calculate_node 的实现")


def search_node(state: RouterState) -> dict[str, Any]:
    """搜索分支：模拟检索并返回带来源标注的候选资料。

    Args:
        state (RouterState): 当前共享状态，读取 ``state.get("user_input", "")`` 作为检索主题。

    Returns:
        dict[str, Any]: 局部状态更新字典，结构示例::

            {
                "raw_result": "[来源1] ...\\n[来源2] ...",
                "trace": ["search_node"],
            }

    Raises:
        无。

    实现步骤与边界条件:
        1. 读取 ``query = state.get("user_input", "").strip()``。
        2. 构造至少 2 条带来源编号（如 ``[WEB-01]``、``[WEB-02]``）的模拟资料摘要，并体现用户检索主题。
        3. 返回 ``{"raw_result": ..., "trace": ["search_node"]}``。
    """
    # TODO:
    #   返回模拟检索结果 raw_result（例如 2 条相关资料摘要）与 trace: ["search_node"]
    raise NotImplementedError("请完成 search_node 的实现")


def summarize_node(state: RouterState) -> dict[str, Any]:
    """总结分支：提炼输入文本的核心要点。

    Args:
        state (RouterState): 当前共享状态，读取 ``state.get("user_input", "")``。

    Returns:
        dict[str, Any]: 局部状态更新字典::

            {
                "raw_result": "核心要点摘要：...",
                "trace": ["summarize_node"],
            }

    Raises:
        无。

    实现步骤与边界条件:
        1. 读取 ``text = state.get("user_input", "").strip()``，可先去掉前缀指令词（如 ``"请总结一下："``）。
        2. 按标点或长度提炼简洁要点（如条目列表或浓缩摘要）写入 ``raw_result``。
        3. 返回 ``{"raw_result": ..., "trace": ["summarize_node"]}``。
    """
    # TODO:
    #   对 state["user_input"] 做简洁要点概括，写入 raw_result，并追加 trace: ["summarize_node"]
    raise NotImplementedError("请完成 summarize_node 的实现")


def fallback_node(state: RouterState) -> dict[str, Any]:
    """兜底分支：当任务类型无法识别（``unknown``）时，礼貌引导用户支持的指令类型。

    Args:
        state (RouterState): 当前共享状态，读取 ``state.get("user_input", "")``。

    Returns:
        dict[str, Any]: 局部状态更新字典::

            {
                "raw_result": "暂无法识别该请求，目前支持：计算、搜索、总结...",
                "trace": ["fallback_node"],
            }

    Raises:
        无。

    实现步骤与边界条件:
        1. 构造清晰友好的帮助提示，告知用户可尝试“计算表达式 / 搜索资料 / 总结文本”三类任务。
        2. 返回 ``{"raw_result": ..., "trace": ["fallback_node"]}``。
    """
    # TODO:
    #   返回引导提示 raw_result 与 trace: ["fallback_node"]
    raise NotImplementedError("请完成 fallback_node 的实现")


def format_response_node(state: RouterState) -> dict[str, Any]:
    """汇合节点：将各业务分支产出的 ``raw_result`` 统一格式化为面向用户的 ``final_output``。

    Args:
        state (RouterState): 分支节点执行完毕后的共享状态。
            - ``state.get("task_type", "unknown")``: 识别出的任务类型。
            - ``state.get("raw_result", "")``: 分支节点生成的原始结果。
            - ``state.get("trace", [])``: 到目前为止已经累加的执行轨迹（进入本节点前长度为 2）。

    Returns:
        dict[str, Any]: 局部状态更新字典::

            {
                "final_output": "[任务类型: calculate] ... (已执行节点数: 3)",
                "trace": ["format_response_node"],
            }

    Raises:
        无。

    实现步骤与边界条件:
        1. 从 ``state`` 安全读取 ``task_type``、``raw_result`` 与当前 ``trace`` 长度（加上本节点即 ``len(trace) + 1``）。
        2. 拼接清晰的多行 ``final_output`` 字符串。
        3. **注意 Reducer 语义**：返回 ``{"final_output": ..., "trace": ["format_response_node"]}``，
           确保最终完整 ``trace`` 长度恰好为 3（``classify -> 分支 -> format_response_node``）。
    """
    # TODO:
    #   拼接包含 task_type、raw_result、已执行节点数的 final_output，并追加 trace: ["format_response_node"]
    raise NotImplementedError("请完成 format_response_node 的实现")


def build_conditional_graph():
    """构建并编译多分支条件路由 ``StateGraph``。

    目标拓扑::

        START -> classify --(route_by_task_type)--> [calculate | search | summarize | fallback]
                                                                |
                                                                v
                                                        format_response -> END

    Args:
        无参数。

    Returns:
        CompiledStateGraph: 编译完成的可执行条件路由图对象。

    Raises:
        ValueError: 若 ``add_edge`` / ``add_conditional_edges`` 引用了未注册节点，编译阶段会抛出异常。

    实现步骤与边界条件:
        1. 创建 ``builder = StateGraph(RouterState)``。
        2. 注册全部 6 个节点：``"classify"``、``"calculate"``、``"search"``、
           ``"summarize"``、``"fallback"``、``"format_response"``。
        3. 添加入口边：``builder.add_edge(START, "classify")``。
        4. 添加条件边：
           ``builder.add_conditional_edges("classify", route_by_task_type, path_map={...})``，
           显式映射 ``"calculate" -> "calculate"``、``"search" -> "search"``、
           ``"summarize" -> "summarize"``、``"unknown" -> "fallback"``。
        5. 将 4 个业务分支全部汇聚到 ``"format_response"``，再添加 ``"format_response" -> END``。
        6. 返回 ``builder.compile()``。
    """
    # TODO:
    #   1. 创建 StateGraph(RouterState)
    #   2. 注册 6 个节点：classify, calculate, search, summarize, fallback, format_response
    #   3. 添加 START -> classify
    #   4. 添加条件边 builder.add_conditional_edges("classify", route_by_task_type, path_map={...})
    #      将 "calculate" -> "calculate", "search" -> "search", "summarize" -> "summarize", "unknown" -> "fallback"
    #   5. 将 4 个业务分支全部连接到 "format_response"，再连接到 END
    #   6. 返回 builder.compile()
    raise NotImplementedError("请完成 build_conditional_graph 的实现")


def run_tests() -> None:
    """测试全部 4 条条件分支并核查 Reducer 轨迹。"""
    app = build_conditional_graph()

    print("=== Mermaid 条件路由图 ===")
    print(app.get_graph().draw_mermaid())

    test_cases: list[tuple[str, TaskType, str]] = [
        ("请帮我计算 (15 + 25) * 3 / 2", "calculate", "calculate_node"),
        ("请搜索基于预训练语言模型的 EEG Semantic Decoding 论文进展", "search", "search_node"),
        ("请总结一下：LangGraph 通过 State、Node、Edge 和 Conditional Edge 管理复杂工作流。", "summarize", "summarize_node"),
        ("今天天气真不错呀", "unknown", "fallback_node"),
    ]

    for idx, (query, expected_type, expected_node) in enumerate(test_cases, start=1):
        print(f"\n--- 测试用例 {idx}: {query} ---")
        result = app.invoke({"user_input": query, "trace": []})
        print("task_type   :", result["task_type"])
        print("trace       :", result["trace"])
        print("final_output:\n", result["final_output"])

        assert result["task_type"] == expected_type, f"期望 {expected_type}，实际 {result['task_type']}"
        assert expected_node in result["trace"], f"未进入预期分支 {expected_node}"
        assert len(result["trace"]) == 3, f"期望 trace 长度为 3，实际为 {len(result['trace'])}（检查是否重复追加）"

    print("\n全部 4 条条件分支测试通过！")


if __name__ == "__main__":
    run_tests()
