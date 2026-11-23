"""Day 57 动手练习：使用 LangGraph 实现两节点研究主题预处理工作流。

运行方式：
    python exercise.py

要求：
    1. 补全 TopicWorkflowState 字段定义。
    2. 实现 preprocess_node 与 build_prompt_node 两个节点（仅返回局部状态更新）。
    3. 使用 StateGraph 连接 START -> preprocess -> build_prompt -> END 并编译。
    4. 运行底部的验证测试，观察 invoke / stream 输出与 Mermaid 图结构。
"""

from __future__ import annotations

import re
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


class TopicWorkflowState(TypedDict, total=False):
    """两节点工作流的共享状态定义。

    注意：使用 total=False 可以让初始输入只需传入 raw_query（和可选的 step_count），
    其余字段由后续节点逐步填充。
    """

    # TODO: 确认或补充以下必需字段及其类型标注
    raw_query: str
    cleaned_query: str
    keywords: list[str]
    brief_prompt: str
    step_count: int


def preprocess_node(state: TopicWorkflowState) -> dict[str, Any]:
    """节点 1：清洗用户输入并提取关键词。

    要求：
    - 从 state 中取出 raw_query（默认 ""）。
    - 去除首尾空白，将中间连续空白（空格、换行、制表符）折叠为单个空格。
    - 若清洗结果为空，则将 cleaned_query 设为 "未指定研究主题"。
    - 按空白和常见中英文标点拆分关键词，过滤长度 < 2 的词，保持原有顺序去重，最多保留 5 个。
    - step_count 在原有值（默认 0）基础上 + 1。
    - 仅返回本节点负责更新的字段字典：cleaned_query, keywords, step_count。
    """
    # TODO: 实现文本清洗与关键词提取逻辑
    # 提示：
    #   1. 可用 re.sub(r"\s+", " ", raw).strip() 折叠空白。
    #   2. 可用 re.split(r"[\s,，。；;、:：/]+", cleaned) 拆分候选词。
    #   3. 用 dict.fromkeys(...) 或 seen set 实现保序去重。
    raise NotImplementedError("请完成 preprocess_node 的实现")


def build_prompt_node(state: TopicWorkflowState) -> dict[str, Any]:
    """节点 2：根据清洗结果构造标准研究提示词。

    要求：
    - 读取 state 中的 cleaned_query 与 keywords。
    - 生成结构化的 brief_prompt 字符串，至少包含：
        * 研究主题：{cleaned_query}
        * 核心关键词：{用逗号连接的 keywords，若为空显示 "无"}
        * 任务要求：例如要求给出背景、核心方法、代表成果与参考来源
    - step_count 在原有值（默认 0）基础上 + 1。
    - 仅返回 brief_prompt 与 step_count。
    """
    # TODO: 实现结构化提示词拼接逻辑
    raise NotImplementedError("请完成 build_prompt_node 的实现")


def build_two_node_graph():
    """构建并编译两节点 StateGraph 工作流。

    拓扑结构：
        START -> preprocess -> build_prompt -> END
    """
    # TODO:
    #   1. 初始化 builder = StateGraph(TopicWorkflowState)
    #   2. 注册节点 "preprocess" 和 "build_prompt"
    #   3. 添加边 START -> "preprocess" -> "build_prompt" -> END
    #   4. 返回 builder.compile()
    raise NotImplementedError("请完成 build_two_node_graph 的实现")


def run_demo() -> None:
    """运行端到端验证与流式观测。"""
    app = build_two_node_graph()

    print("=== 1. Mermaid 图结构 ===")
    print(app.get_graph().draw_mermaid())

    print("\n=== 2. 正常输入测试 (invoke) ===")
    sample_input: TopicWorkflowState = {
        "raw_query": "   基于  预训练语言模型  的 EEG   Semantic Decoding  研究进展，EEG 综述  ",
        "step_count": 0,
    }
    result = app.invoke(sample_input)
    print("最终 State:", result)

    assert result["cleaned_query"] == "基于 预训练语言模型 的 EEG Semantic Decoding 研究进展，EEG 综述"
    assert len(result["keywords"]) <= 5
    assert "EEG" in result["keywords"]
    assert result["step_count"] == 2
    assert result["cleaned_query"] in result["brief_prompt"]

    print("\n=== 3. 边界输入测试 (全空格) ===")
    empty_result = app.invoke({"raw_query": "   \n\t  "})
    print("空输入 State:", empty_result)
    assert empty_result["cleaned_query"] == "未指定研究主题"
    assert empty_result["step_count"] == 2

    print("\n=== 4. 流式观察每步更新 (stream_mode='updates') ===")
    for step_idx, chunk in enumerate(
        app.stream({"raw_query": "LangGraph Agent 工作流 设计模式"}, stream_mode="updates"),
        start=1,
    ):
        print(f"Step {step_idx} update -> {chunk}")

    print("\n全部自检通过！")


if __name__ == "__main__":
    run_demo()
