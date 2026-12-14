r"""Day 39（第 8 周）动手练习（上）：使用 LangGraph 实现两节点研究主题预处理工作流。

================================================================================
一、学习目标与业务背景
================================================================================
在构建复杂的科研/问答 Agent 工作流之前，必须先掌握 LangGraph 最核心的四大抽象：
  1. State（共享状态）：用 TypedDict 定义节点间流转的数据契约；
  2. Node（处理节点）：纯 Python 函数，接收当前完整 State，仅返回“本节点更新的局部字典”；
  3. Edge（有向边）：用 START / END 与 add_edge 显式连接节点拓扑；
  4. Compile & Run（编译执行）：通过 invoke() 一次性执行、stream() 观测每步增量、draw_mermaid() 导出拓扑图。

本练习模拟“研究主题预处理流水线”：将用户杂乱的原始研究需求（含多余空格、换行、重复词）
清洗为规范主题、提取去重关键词，并拼接为结构化研究提示词，供下游 Planner / Search 节点消费。

================================================================================
二、前置依赖与运行方式
================================================================================
1. 安装依赖：
   pip install langgraph

2. 终端运行（Windows PowerShell）：
   cd "d:\python study\week08-langgraph-workflows\day39-langgraph-state-routing"
   python exercise.py

3. 预期现象：
   完成全部 `# TODO:` 后，程序会打印 Mermaid 图结构、正常输入与全空格边界测试结果、
   `stream_mode="updates"` 每步增量输出，并打印“全部自检通过！”。

================================================================================
三、任务清单
================================================================================
- [ ] 任务 1：核对 `TopicWorkflowState` 状态字段与类型标注（`total=False` 允许局部输入）。
- [ ] 任务 2：实现 `preprocess_node(state)` —— 折叠空白、空输入兜底、分词去重（最多 5 词）、累加 `step_count`。
- [ ] 任务 3：实现 `build_prompt_node(state)` —— 组装包含主题、关键词、任务要求的结构化 `brief_prompt` 并累加 `step_count`。
- [ ] 任务 4：实现 `build_two_node_graph()` —— 串联 `START -> preprocess -> build_prompt -> END` 并编译返回。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. typing.TypedDict
   - 签名：`class MyState(TypedDict, total=False): field: Type`
   - 参数说明：
     * `total: bool = True`：默认所有字段必填；设为 `False` 时所有字段均变为可选，
       非常适合 LangGraph 初始入参只提供部分字段、后续节点逐步补全的场景。
   - 返回值：运行时本质为普通 `dict` 的类型标注类（LangGraph 据此推导 State Schema）。
   - 注意事项：由于 `total=False` 下键可能缺失，节点内读取字段应优先使用 `state.get("key", default)`。

2. re.sub
   - 签名：`re.sub(pattern: str, repl: str, string: str, count: int = 0, flags: int = 0) -> str`
   - 参数说明：
     * `pattern`：正则表达式（如 `r"\s+"` 匹配连续空格、制表符 `\t`、换行 `\n`）；
     * `repl`：替换文本（如 `" "`）；
     * `string`：待处理原始字符串；
     * `count`：最大替换次数，`0` 表示全部替换；
     * `flags`：正则标志（如 `re.IGNORECASE`）。
   - 返回值：替换后的新字符串（原字符串不变）。
   - 常见异常：`re.error`（正则语法不合法时抛出）。

3. re.split
   - 签名：`re.split(pattern: str, string: str, maxsplit: int = 0, flags: int = 0) -> list[str]`
   - 参数说明：
     * `pattern`：分隔符正则（如 `r"[\s,，。；;、:：/]+"` 匹配空白与常见中英文标点）；
     * `string`：待切分字符串；
     * `maxsplit`：最多切分次数，`0` 表示不限制。
   - 返回值：切分后的子串列表 `list[str]`（首尾匹配分隔符时可能产生空字符串 `""`，需自行过滤）。
   - 常见异常：`re.error`。

4. dict.fromkeys / dict.get / str.strip / str.join（Python 内置方法）
   - `dict.fromkeys(iterable, value=None) -> dict`：
     * 利用 Python 3.7+ 字典保序特性实现 O(n) 保序去重：`list(dict.fromkeys(tokens))`。
   - `dict.get(key, default=None) -> Any`：键不存在时返回 `default`，避免 `KeyError`。
   - `str.strip(chars: str | None = None) -> str`：去除首尾空白（或指定字符集）。
   - `str.join(iterable: Iterable[str]) -> str`：用调用者字符串连接元素（元素必须全为 `str`，否则抛 `TypeError`）。

5. langgraph.graph.StateGraph
   - 构造签名：`StateGraph(state_schema: type)`
     * `state_schema`：状态类型（如 `TopicWorkflowState`），决定状态合并规则。
   - `add_node(node: str, action: Callable[[State], dict[str, Any]]) -> StateGraph`：
     * `node`：节点唯一名称（字符串，不可与 `START`/`END` 冲突）；
     * `action`：节点函数，接收当前完整状态，返回**局部更新字典**（未指定 Reducer 的字段会被新值覆盖）。
   - `add_edge(start_key: str, end_key: str) -> StateGraph`：
     * 添加固定有向边；`START`（`"__start__"`）为图入口，`END`（`"__end__"`）为图出口。
   - `compile(checkpointer=None, ...) -> CompiledStateGraph`：
     * 校验拓扑连通性并编译为可执行图对象；若存在未注册节点或悬空边会抛出 `ValueError`。

6. CompiledStateGraph 执行与观测方法
   - `app.invoke(input: dict[str, Any], config: dict[str, Any] | None = None) -> dict[str, Any]`：
     * 同步运行整个图直到 `END`，返回最终完整状态字典。
   - `app.stream(input: dict[str, Any], config: dict[str, Any] | None = None, *, stream_mode: str = "updates") -> Iterator[dict]`：
     * `stream_mode="updates"`：每执行完一个节点 yield `{node_name: partial_update}`；
     * `stream_mode="values"`：每步 yield 当前完整 State 快照。
   - `app.get_graph().draw_mermaid() -> str`：
     * 导出标准 Mermaid 流程图文本，便于可视化排查节点与边连接是否正确。
   - 注意事项：节点切勿直接原地修改并整份返回 `state`，只需返回本节点变更的字段字典！
"""

from __future__ import annotations

import re
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph


class TopicWorkflowState(TypedDict, total=False):
    """两节点工作流的共享状态定义。

    注意：
        使用 ``total=False`` 可以让初始输入只需传入 ``raw_query``（和可选的 ``step_count``），
        其余字段由后续节点逐步填充。未声明 Reducer 的字段在节点返回更新时均采用“覆盖（Overwrite）”语义。

    字段说明：
        raw_query (str): 用户输入的原始研究主题文本（可能含多余空白、换行、重复词）。
        cleaned_query (str): 经 ``preprocess_node`` 规范化后的研究主题；空输入时回退为 ``"未指定研究主题"``。
        keywords (list[str]): 保序去重后的核心关键词列表（过滤长度 < 2，最多 5 个）。
        brief_prompt (str): 经 ``build_prompt_node`` 组装的结构化研究提示词。
        step_count (int): 已执行节点计数，每个节点执行后在原值（默认 0）基础上 +1。
    """

    # TODO: 确认或补充以下必需字段及其类型标注
    raw_query: str
    cleaned_query: str
    keywords: list[str]
    brief_prompt: str
    step_count: int


def preprocess_node(state: TopicWorkflowState) -> dict[str, Any]:
    """节点 1：清洗用户输入并提取去重后的核心关键词。

    Args:
        state (TopicWorkflowState): 当前工作流共享状态字典。
            - ``state.get("raw_query", "")``: 原始研究主题字符串，可能为空或全空白，
              示例：``"   基于  预训练语言模型  的 EEG   Semantic Decoding  研究进展，EEG 综述  "``。
            - ``state.get("step_count", 0)``: 当前已执行步数（初始可能缺失，默认按 ``0`` 处理）。

    Returns:
        dict[str, Any]: 仅包含本节点负责更新的局部状态字典，结构示例::

            {
                "cleaned_query": "基于 预训练语言模型 的 EEG Semantic Decoding 研究进展，EEG 综述",
                "keywords": ["基于", "预训练语言模型", "EEG", "Semantic", "Decoding"],
                "step_count": 1,
            }

    Raises:
        无主动抛出的业务异常；全空白或缺失 ``raw_query`` 应平稳兜底。

    实现步骤与边界条件:
        1. 读取 ``raw = state.get("raw_query", "")``，使用 ``re.sub(r"\\s+", " ", raw).strip()``
           将首尾空白去除、中间连续空白（空格/换行/制表符）折叠为单个空格。
        2. 边界判断：若清洗结果为空字符串 ``""``，将 ``cleaned_query`` 设为 ``"未指定研究主题"``，
           此时 ``keywords`` 应为空列表 ``[]``（注意不要把兜底文案拆成关键词，或结合自检断言确认预期）。
        3. 若清洗结果非空，使用 ``re.split(r"[\\s,，。；;、:：/]+", cleaned)`` 拆分候选词，
           过滤掉 ``len(tok) < 2`` 的单字/空串，用 ``list(dict.fromkeys(...))`` 保序去重并截断为前 5 个（``[:5]``）。
        4. 计算 ``step_count = state.get("step_count", 0) + 1``。
        5. 仅返回 ``{"cleaned_query": ..., "keywords": ..., "step_count": ...}``，不要返回未修改的 ``raw_query``。
    """
    # TODO: 实现文本清洗与关键词提取逻辑
    # 提示：
    #   1. 可用 re.sub(r"\s+", " ", raw).strip() 折叠空白。
    #   2. 可用 re.split(r"[\s,，。；;、:：/]+", cleaned) 拆分候选词。
    #   3. 用 dict.fromkeys(...) 或 seen set 实现保序去重。
    raise NotImplementedError("请完成 preprocess_node 的实现")


def build_prompt_node(state: TopicWorkflowState) -> dict[str, Any]:
    """节点 2：根据清洗结果与关键词构造标准化的研究提示词。

    Args:
        state (TopicWorkflowState): 经过 ``preprocess_node`` 更新后的共享状态。
            - ``state.get("cleaned_query", "未指定研究主题")``: 清洗后的研究主题。
            - ``state.get("keywords", [])``: 提取出的核心关键词列表。
            - ``state.get("step_count", 0)``: 当前步数（本节点执行前通常为 1）。

    Returns:
        dict[str, Any]: 仅包含本节点更新字段的字典，结构示例::

            {
                "brief_prompt": "研究主题：...\\n核心关键词：...\\n任务要求：...",
                "step_count": 2,
            }

    Raises:
        无主动抛出的业务异常；当 ``keywords`` 为空列表时不应报错，应显示 ``"无"``。

    实现步骤与边界条件:
        1. 从 ``state`` 安全读取 ``cleaned_query``（默认 ``"未指定研究主题"``）与 ``keywords``（默认 ``[]``）。
        2. 使用 ``", ".join(keywords) if keywords else "无"`` 格式化关键词展示串。
        3. 拼接多行结构化 ``brief_prompt``，确保原文包含 ``cleaned_query``（满足自检断言
           ``result["cleaned_query"] in result["brief_prompt"]``），并至少涵盖：
           - 研究主题：{cleaned_query}
           - 核心关键词：{keywords_str}
           - 任务要求：要求输出研究背景、核心方法、代表成果与参考来源。
        4. 计算 ``step_count = state.get("step_count", 0) + 1``，仅返回 ``brief_prompt`` 与 ``step_count``。
    """
    # TODO: 实现结构化提示词拼接逻辑
    raise NotImplementedError("请完成 build_prompt_node 的实现")


def build_two_node_graph():
    """构建并编译两节点 ``StateGraph`` 工作流。

    目标拓扑结构::

        START -> preprocess -> build_prompt -> END

    Args:
        无参数。

    Returns:
        CompiledStateGraph: 编译完成的可执行 LangGraph 应用，支持 ``invoke()``、``stream()`` 与
        ``get_graph().draw_mermaid()``。

    Raises:
        ValueError: 若添加边时引用了未注册的节点名，``builder.compile()`` 会抛出校验错误。

    实现步骤与边界条件:
        1. 创建构建器：``builder = StateGraph(TopicWorkflowState)``。
        2. 注册两个节点：``builder.add_node("preprocess", preprocess_node)`` 与
           ``builder.add_node("build_prompt", build_prompt_node)``。
        3. 连接有向边：``START -> "preprocess"``、``"preprocess" -> "build_prompt"``、``"build_prompt" -> END``。
        4. 调用并返回 ``builder.compile()``。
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
