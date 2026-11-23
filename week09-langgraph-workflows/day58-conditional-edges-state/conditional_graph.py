"""Day 58 动手练习：条件边（Conditional Edge）与状态 Reducer 管理。

运行方式：
    python conditional_graph.py

目标拓扑：
    START -> classify --(条件边)--> [calculate | search | summarize | fallback] -> format_response -> END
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
    """分类节点：识别用户请求的任务类型并记录 trace。

    规则建议：
    - 若包含计算相关词（如 "计算", "等于", "求和"）或包含算术表达式（如 "12 * (3 + 4)"） -> "calculate"
    - 若包含检索相关词（如 "搜索", "调研", "论文", "查找", "最新"） -> "search"
    - 若包含摘要相关词（如 "总结", "概括", "提炼"） -> "summarize"
    - 否则 -> "unknown"

    返回：
        {"task_type": ..., "trace": [f"classify:{task_type}"]}
    """
    # TODO: 实现任务类型识别逻辑，注意只返回增量 trace 列表
    # 提示：可以用正则 r"\d+\s*[\+\-\*/]\s*\d+" 辅助识别算术表达式
    raise NotImplementedError("请完成 classify_node 的实现")


def route_by_task_type(state: RouterState) -> TaskType:
    """纯路由函数：根据 state['task_type'] 决定条件边走向。

    注意：路由函数不要修改 state，只返回路由键。
    """
    # TODO: 返回 state.get("task_type", "unknown")
    raise NotImplementedError("请完成 route_by_task_type 的实现")


def calculate_node(state: RouterState) -> dict[str, Any]:
    """计算分支：提取输入中的算术表达式并调用 safe_eval_arithmetic 计算结果。"""
    # TODO:
    #   1. 从 state["user_input"] 中提取算术表达式片段（如仅含数字、空格、+-*/().）
    #   2. 调用 safe_eval_arithmetic 计算；若提取失败或除零，返回友好错误说明而非崩溃
    #   3. 返回 {"raw_result": ..., "trace": ["calculate_node"]}
    raise NotImplementedError("请完成 calculate_node 的实现")


def search_node(state: RouterState) -> dict[str, Any]:
    """搜索分支：模拟检索并返回带来源标注的候选资料。"""
    # TODO:
    #   返回模拟检索结果 raw_result（例如 2 条相关资料摘要）与 trace: ["search_node"]
    raise NotImplementedError("请完成 search_node 的实现")


def summarize_node(state: RouterState) -> dict[str, Any]:
    """总结分支：提炼输入文本的核心要点。"""
    # TODO:
    #   对 state["user_input"] 做简洁要点概括，写入 raw_result，并追加 trace: ["summarize_node"]
    raise NotImplementedError("请完成 summarize_node 的实现")


def fallback_node(state: RouterState) -> dict[str, Any]:
    """兜底分支：当任务类型无法识别时，提示用户支持的指令类型。"""
    # TODO:
    #   返回引导提示 raw_result 与 trace: ["fallback_node"]
    raise NotImplementedError("请完成 fallback_node 的实现")


def format_response_node(state: RouterState) -> dict[str, Any]:
    """汇合节点：将各分支的 raw_result 统一格式化为 final_output。"""
    # TODO:
    #   拼接包含 task_type、raw_result、已执行节点数的 final_output，并追加 trace: ["format_response_node"]
    raise NotImplementedError("请完成 format_response_node 的实现")


def build_conditional_graph():
    """构建并编译多分支条件路由 StateGraph。"""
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
