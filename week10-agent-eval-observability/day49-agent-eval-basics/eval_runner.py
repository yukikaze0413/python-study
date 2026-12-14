r"""Day 49（第 10 周）动手练习：Agent 30 任务自动化评估脚手架（Eval Harness）。

学习目标 / 业务背景：
    在 AI Agent 工程中，“感觉变聪明了”无法作为迭代依据。本练习要求构建一套可重复执行、
    支持确定性规则校验与分类汇总的自动化评测脚手架（Eval Harness），用于对 Research Agent
    的 30 条结构化评测任务进行批量回放、异常隔离、规则判定与 JSON 报告落盘，建立 V1 基线。

前置依赖与运行方式：
    - 依赖：仅使用 Python 标准库（Python 3.10+，无需额外 pip 安装）。
    - 数据准备：参考同目录下的 `eval_dataset_template.json`，将其扩展为至少 30 条覆盖
      5 类场景的真实研究任务并保存为 `eval_dataset_30.json`（调试阶段会自动回退到模板文件）。
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week10-agent-eval-observability\day49-agent-eval-basics"
      python eval_runner.py
      ```

任务清单（按推荐实现顺序）：
    1. `load_eval_dataset(dataset_path, min_recommended=30)`：读取并校验 JSON 任务集，转为 `list[EvalTask]`。
    2. `check_rule_criteria(task, output, latency_sec)`：执行 7 项确定性硬性规则检查，汇总失败原因。
    3. `evaluate_single_task(task, agent_fn)`：计时调用单个任务，捕获运行时异常并生成 `TaskEvalResult`。
    4. `summarize_results(results)`：聚合全局通过率、状态分布、平均延迟及按 `category` 分组统计。
    5. `run_evaluation(dataset_path, agent_fn, output_path, model_name)`：串联完整批量评测流程并落盘 JSON。

核心工具与函数参数速查（API Reference）：
    1. `Path.read_text(encoding: str | None = None, errors: str | None = None) -> str`
       - 参数：`encoding` 强烈建议显式传入 `"utf-8"`（Windows 默认 GBK 容易导致中文乱码或解码报错）。
       - 返回：文件全部文本内容（`str`）。
       - 异常：文件不存在抛 `FileNotFoundError`；编码不匹配抛 `UnicodeDecodeError`。
    2. `Path.write_text(data: str, encoding: str | None = None, errors: str | None = None, newline: str | None = None) -> int`
       - 参数：`data` 待写入文本；`encoding="utf-8"` 避免中文乱码。
       - 返回：写入的字符数（`int`）。
       - 异常：父目录不存在抛 `FileNotFoundError`（可先调用 `output_path.parent.mkdir(parents=True, exist_ok=True)`）。
    3. `json.loads(s: str | bytes | bytearray, *, parse_float=None, ...) -> Any`
       - 参数：`s` 为合法 JSON 字符串。
       - 返回：对应的 Python 对象（`dict` / `list` / 基本类型）。
       - 异常：JSON 语法非法时抛出 `json.JSONDecodeError`（`ValueError` 子类）。
    4. `json.dumps(obj: Any, *, ensure_ascii: bool = True, indent: int | str | None = None, default: Callable | None = None) -> str`
       - 参数：`ensure_ascii=False` 保留可读中文；`indent=2` 美化缩进便于人工核查与 Git Diff。
       - 返回：序列化后的 JSON 字符串（`str`）。
       - 异常：对象包含非 JSON 类型（如未转 dict 的 dataclass / Path）时抛 `TypeError`。
    5. `dataclasses.asdict(obj: Any) -> dict[str, Any]`
       - 参数：`obj` 为 dataclass 实例。
       - 返回：递归转换后的嵌套 `dict`，可直接交给 `json.dumps()` 序列化。
       - 异常：传入非 dataclass 实例时抛出 `TypeError`。
    6. `time.perf_counter() -> float`
       - 参数：无。
       - 返回：高精度单调递增时钟秒数（`float`），不受系统校时影响，专用于测量代码耗时差 `t1 - t0`。
       - 注意：返回值本身没有绝对日期含义，只能做差值计算。
    7. `datetime.now(tz: tzinfo | None = None) -> datetime` 与 `datetime.isoformat(sep: str = "T") -> str`
       - 参数：`tz=timezone.utc` 生成带时区的 UTC 时间，避免跨机器本地时区混乱。
       - 返回：ISO 8601 格式时间戳字符串（如 `"2026-05-01T08:30:00+00:00"`），适合写入 `run_metadata`。
    8. `re.search(pattern: str, string: str, flags: int = 0) -> re.Match[str] | None`
       - 参数：`pattern` 正则表达式（建议用原始字符串 `r"..."`）；`string` 目标文本；`flags` 如 `re.IGNORECASE`。
       - 返回：匹配成功返回 `Match` 对象，否则返回 `None`；本文件 `has_valid_citation_marker` 用其检测 `[...]` 引用。
    9. `round(number: float, ndigits: int | None = None) -> float | int`
       - 参数：`number` 浮点数；`ndigits` 保留小数位（如 `pass_rate` 保留 4 位，`avg_latency_sec` 保留 3 位）。
       - 返回：四舍五入后的数值（Python 采用银行家舍入法）。
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


@dataclass
class EvalTask:
    """单条 Agent 评测任务定义。"""

    task_id: str
    category: str
    difficulty: str
    query: str
    expected_doc_ids: list[str] = field(default_factory=list)
    expected_tools: list[str] = field(default_factory=list)
    reference_answer: str = ""
    must_include_keywords: list[str] = field(default_factory=list)
    must_not_include: list[str] = field(default_factory=list)
    require_citations: bool = True
    should_abstain: bool = False
    max_latency_sec: float = 30.0


@dataclass
class AgentExecutionOutput:
    """Agent 执行单条任务后返回的标准化输出结构。"""

    answer: str
    retrieved_doc_ids: list[str] = field(default_factory=list)
    used_tools: list[str] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    raw_trace: dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskEvalResult:
    """单条任务的评测结果记录。"""

    task_id: str
    category: str
    difficulty: str
    status: str  # "passed" | "failed" | "error"
    passed: bool
    latency_sec: float
    failure_reasons: list[str] = field(default_factory=list)
    answer_preview: str = ""
    retrieved_doc_ids: list[str] = field(default_factory=list)
    used_tools: list[str] = field(default_factory=list)
    error_message: str | None = None


AgentFn = Callable[[str], AgentExecutionOutput]

# 常见拒答提示语（供 boundary_unanswerable 任务规则校验参考）
ABSTENTION_CUES: tuple[str, ...] = (
    "未找到",
    "没有找到",
    "未收录",
    "不包含",
    "无法提供",
    "知识库中无",
    "不足以回答",
    "not found",
    "no information",
    "cannot answer",
)


def load_eval_dataset(dataset_path: Path, min_recommended: int = 30) -> list[EvalTask]:
    """从 JSON 文件加载评测任务集并执行基础完整性校验。

    Args:
        dataset_path (Path): 评测数据集 JSON 文件路径，顶层需包含 `"tasks"` 键（对应任务字典列表），
            字段格式参考 `eval_dataset_template.json`。
        min_recommended (int, optional): 建议的最小任务总数阈值，默认 `30`。
            当任务数量小于该值时仅打印告警提示，不中断执行，方便先使用 5 题模板调试脚手架。

    Returns:
        list[EvalTask]: 解析并校验通过的 `EvalTask` 实例列表，保持 JSON 中的原始顺序。

    Raises:
        FileNotFoundError: 当 `dataset_path` 对应的文件不存在时（由 `Path.read_text` 触发）。
        ValueError: 当 JSON 顶层缺少 `"tasks"` 列表、存在重复或空白 `task_id`、或某条任务的 `query` 为空/纯空白时抛出。

    实现步骤与边界条件:
        1. 使用 `json.loads(dataset_path.read_text(encoding="utf-8"))` 读取 JSON 数据，校验 `data.get("tasks")` 为非空 `list`。
        2. 维护 `seen_ids: set[str]` 遍历每条任务字典：
           - 检查 `task_id` 存在、去除空白后非空，且未在 `seen_ids` 中出现过；
           - 检查 `query` 存在且 `str(item.get("query", "")).strip()` 非空；
           - 合法后加入 `seen_ids`，并用 `EvalTask(**item)`（或逐字段读取并提供默认值）构造对象。
        3. 若 `len(tasks) < min_recommended`，使用 `print(...)` 输出醒目的警告信息。
        4. 注意边界：若 JSON 中某条任务省略了带默认值的可选字段（如 `must_not_include`、`max_latency_sec`），
           直接使用 `EvalTask(**item)` 会自动应用 dataclass 默认值，但若含未知多余字段会报 `TypeError`，可按需过滤或显式映射。
    """
    # TODO: 实现数据集加载、task_id 唯一性与 query 非空校验、以及不足 30 题时的告警提示
    # 提示：使用 json.loads(dataset_path.read_text(encoding="utf-8"))
    # 提示：用 seen_ids: set[str] 检查重复 task_id
    raise NotImplementedError("请在 Day 49 练习中实现 load_eval_dataset")


def has_valid_citation_marker(answer: str, citations: list[str]) -> bool:
    """判断回答中是否包含有效的来源引用标记（如 [1]、[paper_id] 或显式 citations 列表）。"""
    if citations:
        return True
    return bool(re.search(r"\[[^\]]+\]", answer))


def check_rule_criteria(
    task: EvalTask,
    output: AgentExecutionOutput,
    latency_sec: float,
) -> list[str]:
    """执行确定性硬性规则校验，返回所有未通过的失败原因列表。

    Args:
        task (EvalTask): 当前评测任务定义（包含关键词、禁止词、工具、引用、拒答与延迟要求）。
        output (AgentExecutionOutput): Agent 执行该任务后的标准化输出对象。
        latency_sec (float): 本次调用的实际耗时（单位：秒，非负浮点数）。

    Returns:
        list[str]: 所有未通过规则的人类可读失败说明列表；返回空列表 `[]` 表示 7 项确定性规则全部通过。
            示例：`["缺少必含关键词: ZuCo", "耗时超限: 32.40s > 30.00s"]`。

    Raises:
        无预期主动抛出异常（应稳健处理空字符串、空列表等常见输出情况）。

    实现步骤与边界条件:
        请依次检查以下 7 条规则，将所有触发的失败项都追加到 `failures: list[str]`（不要遇到第一条失败就提前 return）：
        1. 回答非空检查：`output.answer.strip()` 不能为空。
        2. 关键词覆盖检查：将 `output.answer.lower()` 与每个 `kw.lower()` 做子串匹配，缺失则记录具体缺失词。
        3. 禁止词检查：`task.must_not_include` 中的任何词（忽略大小写）出现在回答中时记录违规词。
        4. 预期工具检查：`task.expected_tools` 中的每个工具都应出现在 `output.used_tools` 中（建议转 `set` 提升查询清晰度）。
        5. 引用要求检查：当 `task.require_citations` 为 `True` 时，调用 `has_valid_citation_marker(output.answer, output.citations)`。
        6. 拒答任务检查：当 `task.should_abstain` 为 `True` 时，判断 `any(cue.lower() in answer_lower for cue in ABSTENTION_CUES)`。
        7. 延迟上限检查：当 `latency_sec > task.max_latency_sec` 时，记录实际耗时与上限。
    """
    # TODO: 实现 7 项确定性规则校验并返回全部失败原因列表
    # 提示：把 output.answer 转为 lower() 后再做子串判断，减少大小写误报
    raise NotImplementedError("请在 Day 49 练习中实现 check_rule_criteria")


def evaluate_single_task(task: EvalTask, agent_fn: AgentFn) -> TaskEvalResult:
    """执行单条评测任务，计时并捕获异常，生成标准化的 TaskEvalResult。

    Args:
        task (EvalTask): 单条待评测任务对象。
        agent_fn (AgentFn): 待测 Agent 可调用对象，签名为 `(query: str) -> AgentExecutionOutput`。

    Returns:
        TaskEvalResult: 包含状态（`"passed"` / `"failed"` / `"error"`）、是否通过、耗时（秒）、
            失败原因列表、回答前 160 字预览、检索文档与工具调用明细及错误信息的记录对象。

    Raises:
        本函数不向外传播 `agent_fn` 抛出的业务/网络异常，而是将其捕获并写入 `status="error"` 的结果对象，
        确保批量评测不会因单条任务崩溃而中断。

    实现步骤与边界条件:
        1. 在调用前记录 `start = time.perf_counter()`。
        2. 用 `try ... except Exception as exc:` 包裹 `output = agent_fn(task.query)`：
           - 若抛出异常，计算 `latency_sec = round(time.perf_counter() - start, 3)`，返回
             `TaskEvalResult(..., status="error", passed=False, failure_reasons=[f"运行异常: {exc}"], error_message=str(exc))`。
        3. 若调用成功，计算 `latency_sec`，调用 `check_rule_criteria(task, output, latency_sec)` 获取 `failures`。
        4. 根据 `len(failures) == 0` 决定 `passed` 与 `status`（`"passed"` 或 `"failed"`）。
        5. `answer_preview` 截取 `output.answer.strip()[:160]`，并透传 `retrieved_doc_ids` 与 `used_tools`。
    """
    # TODO: 实现单任务计时执行、异常捕获与规则校验封装
    raise NotImplementedError("请在 Day 49 练习中实现 evaluate_single_task")


def summarize_results(results: list[TaskEvalResult]) -> dict[str, Any]:
    """汇总整体评测指标与按任务类别（category）分组的通过率与耗时统计。

    Args:
        results (list[TaskEvalResult]): 全部已执行任务的评测结果列表（允许为空列表）。

    Returns:
        dict[str, Any]: 汇总统计字典，结构如下：
            ```python
            {
                "total_tasks": int,          # 总任务数
                "passed_tasks": int,         # status == "passed"（或 passed 为 True）的任务数
                "failed_tasks": int,         # status == "failed" 的任务数
                "error_tasks": int,          # status == "error" 的任务数
                "pass_rate": float,          # 通过率（0.0 ~ 1.0，保留 4 位小数）
                "avg_latency_sec": float,    # 平均耗时（秒，保留 3 位小数）
                "by_category": {
                    "<category>": {
                        "total": int,
                        "passed": int,
                        "pass_rate": float,  # 保留 4 位小数
                    }
                },
            }
            ```

    Raises:
        无（空列表输入时应安全返回 0 值统计，避免 ZeroDivisionError）。

    实现步骤与边界条件:
        1. 先计算 `total_tasks = len(results)`；若为 `0`，直接返回全 0 统计与空 `by_category: {}` 防止除零。
        2. 分别统计 `passed_tasks`、`failed_tasks`（`r.status == "failed"`）、`error_tasks`（`r.status == "error"`）。
        3. 使用 `round(passed_tasks / total_tasks, 4)` 与 `round(sum(r.latency_sec for r in results) / total_tasks, 3)`。
        4. 按 `r.category` 分组累加各分类的 `total` 与 `passed`，再为每个分类计算保留 4 位小数的 `pass_rate`。
    """
    # TODO: 实现全局统计与按 category 分组的通过率汇总
    raise NotImplementedError("请在 Day 49 练习中实现 summarize_results")


def run_evaluation(
    dataset_path: Path,
    agent_fn: AgentFn,
    output_path: Path,
    model_name: str = "mock-agent-v0",
) -> dict[str, Any]:
    """批量运行全部测试任务，打印实时进度并将完整评测报告落盘为 JSON。

    Args:
        dataset_path (Path): 输入测试集 JSON 文件路径。
        agent_fn (AgentFn): 待测 Agent 函数，接收 `query: str` 返回 `AgentExecutionOutput`。
        output_path (Path): 评测结果 JSON 输出路径（若父目录不存在建议自动创建）。
        model_name (str, optional): 被测 Agent / 模型版本标识，写入 `run_metadata`，默认 `"mock-agent-v0"`。

    Returns:
        dict[str, Any]: 完整评测报告字典，包含三大顶层键：
            - `"run_metadata"`: `{"timestamp_utc": str, "dataset": str, "model_name": str}`
            - `"summary"`: `summarize_results(results)` 返回的汇总统计字典
            - `"results"`: `[asdict(r) for r in results]` 逐条任务明细列表

    Raises:
        FileNotFoundError / ValueError: 若 `dataset_path` 不存在或任务集格式不合法，由 `load_eval_dataset` 向上抛出。

    实现步骤与边界条件:
        1. 调用 `tasks = load_eval_dataset(dataset_path)` 加载全部评测任务。
        2. 使用 `enumerate(tasks, start=1)` 逐条调用 `evaluate_single_task(task, agent_fn)`，
           并在终端输出清晰进度，例如：`[1/30] T001 PASSED (0.05s)`。
        3. 调用 `summary = summarize_results(results)` 计算全局与分类指标。
        4. 使用 `datetime.now(timezone.utc).isoformat()` 记录 UTC 时间，组装 `report` 字典。
        5. 确保 `output_path.parent.mkdir(parents=True, exist_ok=True)` 后，调用
           `output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")` 落盘并返回 `report`。
    """
    # TODO: 串联数据集加载、批量任务评测、汇总统计与 JSON 落盘
    raise NotImplementedError("请在 Day 49 练习中实现 run_evaluation")


def mock_research_agent(query: str) -> AgentExecutionOutput:
    """本地离线 Mock Agent，用于在接入真实 Research Agent 前验证评测脚手架。"""
    time.sleep(0.05)
    q_lower = query.lower()
    if "neuroquantum" in q_lower or "火星" in query:
        return AgentExecutionOutput(
            answer="在当前本地论文知识库中未收录 NeuroQuantum-2026 的相关实验数据，因此无法提供该 BLEU-4 得分。",
            retrieved_doc_ids=[],
            used_tools=["rag_search"],
            citations=[],
        )
    if "dewave" in q_lower and "对比" in query:
        return AgentExecutionOutput(
            answer="EEG-To-Text 依赖 eye-tracking 眼动切分并使用 BART 解码 [paper_eeg_to_text_2022]；而 DeWave 通过离散编码直接处理连续 EEG 波形 [paper_dewave_2023]。",
            retrieved_doc_ids=["paper_eeg_to_text_2022", "paper_dewave_2023"],
            used_tools=["rag_search"],
            citations=["paper_eeg_to_text_2022", "paper_dewave_2023"],
        )
    return AgentExecutionOutput(
        answer="基于 ZuCo 数据集的研究显示，DeWave 采用离散编码与对齐策略，但需警惕 Teacher Forcing 评测局限与基线对比问题 [paper_dewave_2023]。",
        retrieved_doc_ids=["paper_dewave_2023"],
        used_tools=["rag_search", "web_search"],
        citations=["paper_dewave_2023"],
    )


if __name__ == "__main__":
    base_dir = Path(__file__).parent
    # 当你构建好 30 题后，优先读取 eval_dataset_30.json；否则先回退到模板文件
    candidate_30 = base_dir / "eval_dataset_30.json"
    dataset_file = candidate_30 if candidate_30.exists() else base_dir / "eval_dataset_template.json"
    result_file = base_dir / "eval_results_day49.json"

    print(f"使用数据集: {dataset_file.name}")
    report = run_evaluation(
        dataset_path=dataset_file,
        agent_fn=mock_research_agent,
        output_path=result_file,
        model_name="mock-agent-v0",
    )
    print("\n=== 评测汇总 ===")
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    print(f"完整结果已保存至: {result_file}")
