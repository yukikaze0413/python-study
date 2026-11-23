"""Day 71 动手练习：Agent 30 任务自动化评估脚手架（Eval Harness）。

使用说明：
1. 先将同目录下的 `eval_dataset_template.json` 扩展为 30 个研究任务并保存为 `eval_dataset_30.json`。
2. 完成下方带有 `# TODO:` 标记的函数实现。
3. 先使用内置的 `mock_research_agent` 跑通整个评测流程，再接入你自己的真实 Research Agent。

运行方式：
    python eval_runner.py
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
    """从 JSON 文件加载测试集并执行基础完整性校验。

    TODO:
    1. 读取 JSON 文件，解析 `tasks` 列表。
    2. 校验每条任务的 `task_id` 唯一、且 `query` 非空；若不合法抛出 ValueError。
    3. 将每条字典转换为 `EvalTask` 实例。
    4. 若任务数量小于 `min_recommended`，打印醒目的警告提示（不要直接报错，方便先用模板调试）。
    """
    # 提示：使用 json.loads(dataset_path.read_text(encoding="utf-8"))
    # 提示：用 seen_ids: set[str] 检查重复 task_id
    raise NotImplementedError("请在 Day 71 练习中实现 load_eval_dataset")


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
    """执行确定性硬性规则校验，返回所有未通过的失败原因列表（空列表表示全部通过）。

    TODO:
    请依次检查以下规则并将具体失败说明加入 `failures` 列表：
    1. 回答非空检查：`output.answer.strip()` 不能为空。
    2. 关键词覆盖检查：`task.must_include_keywords` 中每个词（忽略大小写）都应出现在 `output.answer` 中。
    3. 禁止词检查：`task.must_not_include` 中的任何词（忽略大小写）均不得出现在 `output.answer` 中。
    4. 预期工具检查：`task.expected_tools` 中的每个工具都应出现在 `output.used_tools` 中。
    5. 引用要求检查：若 `task.require_citations` 为 True，调用 `has_valid_citation_marker` 检查是否带引用。
    6. 拒答任务检查：若 `task.should_abstain` 为 True，检查 `output.answer` 是否包含 `ABSTENTION_CUES` 中的至少一个提示语。
    7. 延迟上限检查：若 `latency_sec > task.max_latency_sec`，记录超时失败原因。
    """
    # 提示：把 output.answer 转为 lower() 后再做子串判断，减少大小写误报
    raise NotImplementedError("请在 Day 71 练习中实现 check_rule_criteria")


def evaluate_single_task(task: EvalTask, agent_fn: AgentFn) -> TaskEvalResult:
    """执行单条评测任务，捕获异常并生成 TaskEvalResult。

    TODO:
    1. 使用 `time.perf_counter()` 记录调用 `agent_fn(task.query)` 的耗时。
    2. 用 `try ... except Exception as exc:` 包裹 Agent 调用：
       - 若抛出异常，返回 `status="error"`, `passed=False`, `error_message=str(exc)`。
    3. 若调用成功，调用 `check_rule_criteria(task, output, latency_sec)` 获取失败原因。
    4. 根据失败原因列表是否为空设置 `status`（"passed" 或 "failed"）和 `passed`。
    5. `answer_preview` 截取前 160 个字符便于结果浏览。
    """
    raise NotImplementedError("请在 Day 71 练习中实现 evaluate_single_task")


def summarize_results(results: list[TaskEvalResult]) -> dict[str, Any]:
    """汇总整体指标与按 category 分组的通过率、平均耗时。

    TODO:
    返回包含以下字段的字典：
    - total_tasks: 总任务数
    - passed_tasks: 通过数
    - failed_tasks: 规则未通过数（status == "failed"）
    - error_tasks: 运行报错数（status == "error"）
    - pass_rate: 通过率（0.0 ~ 1.0，保留 4 位小数）
    - avg_latency_sec: 平均耗时（保留 3 位小数）
    - by_category: 每个类别的 {total, passed, pass_rate} 统计字典
    """
    raise NotImplementedError("请在 Day 71 练习中实现 summarize_results")


def run_evaluation(
    dataset_path: Path,
    agent_fn: AgentFn,
    output_path: Path,
    model_name: str = "mock-agent-v0",
) -> dict[str, Any]:
    """批量运行全部测试任务并将完整评测结果落盘为 JSON。

    TODO:
    1. 调用 `load_eval_dataset(dataset_path)` 加载任务。
    2. 逐条执行 `evaluate_single_task(task, agent_fn)`，并在终端打印简明进度（如 `[1/30] T001 PASSED (0.12s)`）。
    3. 调用 `summarize_results(results)` 计算汇总统计。
    4. 组装包含 `run_metadata`（时间、数据集文件名、模型名）、`summary` 和 `results` 的字典，写入 `output_path`。
    5. 返回该完整字典。
    """
    raise NotImplementedError("请在 Day 71 练习中实现 run_evaluation")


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
    result_file = base_dir / "eval_results_day71.json"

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
