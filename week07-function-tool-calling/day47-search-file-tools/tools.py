"""Day 47 练习：本地文件检索与读取、AST 安全计算器、模拟网络搜索工具。

任务清单：
1. 实现本地文件工具：
   - resolve_safe_path(): 基于 Path.resolve().is_relative_to() 的沙箱路径校验
   - search_local_files(): 检索 sample_docs/ 中匹配关键词的文件与行片段
   - read_local_file(): 安全读取文件内容并支持 max_chars 截断
2. 实现 AST 安全计算器 safe_calculate()：
   - 禁止使用 eval() / exec()
   - 支持 +, -, *, /, %, **, 一元正负号与括号
   - 做好长度限制、除零校验与指数上限保护
3. 实现模拟网络搜索工具 mock_web_search()：
   - 对内置模拟网页索引做关键词打分并返回标准搜索结果结构
4. 编写工具 Schema 导出与统一分发，测试本地调用及组合任务。

运行方式：
    python tools.py
"""

from __future__ import annotations

import ast
import json
import operator
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


DEFAULT_DOCS_DIR = Path(__file__).resolve().parent / "sample_docs"


# ============================================================
# 第一部分：本地文件检索与读取工具（带路径沙箱保护）
# ============================================================


class SearchLocalFilesArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=1, description="检索关键词，多个词可用空格分隔")
    top_k: int = Field(default=3, ge=1, le=10, description="最多返回的匹配文件数量")


class ReadLocalFileArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    filename: str = Field(..., min_length=1, description="sample_docs 目录下的相对文件名，例如 project_budget_2027.txt")
    max_chars: int = Field(default=1200, ge=100, le=5000, description="单次返回的最大字符数")


def resolve_safe_path(base_dir: Path, relative_path: str) -> Path:
    """将用户/模型传入的相对路径安全解析到 base_dir 沙箱内。

    若发生路径穿越（如 ../）或目标不存在，抛出 PermissionError / FileNotFoundError。
    """
    # TODO: 实现基于 Path.resolve() 和 is_relative_to() 的安全路径解析
    # 提示：
    # 1. root = base_dir.resolve()
    # 2. target = (root / relative_path).resolve()
    # 3. if not target.is_relative_to(root): raise PermissionError(...)
    # 4. if not target.is_file(): raise FileNotFoundError(...)
    # 5. return target
    raise NotImplementedError("请完成 resolve_safe_path()")


def search_local_files(
    args: SearchLocalFilesArgs,
    base_dir: Path = DEFAULT_DOCS_DIR,
) -> dict[str, Any]:
    """在本地文档目录中检索与 query 相关的文本文件，返回来源、得分和匹配行片段。"""
    # TODO: 实现本地文件关键词检索
    # 提示：
    # 1. 将 args.query.lower().split() 拆分成关键词列表（去掉空白词）
    # 2. 遍历 base_dir 下所有 .txt 和 .md 文件（注意指定 encoding="utf-8" 读取！）
    # 3. 按行扫描：记录包含任意关键词的行号与文本片段，并累加匹配得分
    # 4. 按得分降序排列，截取前 args.top_k 个文件
    # 5. 返回结构示例：
    #    {
    #        "query": args.query,
    #        "total_matches": len(results),
    #        "results": [
    #            {"source": "project_budget_2027.txt", "score": 3, "snippets": ["L5: ..."]}
    #        ]
    #    }
    raise NotImplementedError("请完成 search_local_files()")


def read_local_file(
    args: ReadLocalFileArgs,
    base_dir: Path = DEFAULT_DOCS_DIR,
) -> dict[str, Any]:
    """安全读取沙箱内指定文档的内容，超长时自动截断。"""
    # TODO: 调用 resolve_safe_path(base_dir, args.filename) 获取安全路径
    # 用 encoding="utf-8" 读取文本，若长度超过 args.max_chars 则截断并设置 truncated=True
    # 返回 {"source": args.filename, "content": ..., "truncated": bool, "total_chars": int}
    raise NotImplementedError("请完成 read_local_file()")


# ============================================================
# 第二部分：AST 安全计算器工具（严禁使用 eval）
# ============================================================


class SafeCalculateArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expression: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="数学算术表达式，例如 '(18000 + 6500) / 45000 * 100'",
    )


_BIN_OPS: dict[type[ast.operator], Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Any] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _eval_ast_node(node: ast.AST) -> float:
    """递归安全求值 AST 节点，仅允许数字常量与白名单算术运算符。"""
    # TODO: 实现递归 AST 求值
    # 提示：
    # 1. ast.Expression -> 递归 node.body
    # 2. ast.Constant -> 校验 isinstance(node.value, (int, float)) 且 not isinstance(node.value, bool)
    # 3. ast.UnaryOp -> 检查 type(node.op) in _UNARY_OPS，计算一元运算
    # 4. ast.BinOp -> 检查 type(node.op) in _BIN_OPS：
    #      - 若为 ast.Div 或 ast.Mod 且 right == 0 -> raise ValueError("除数不能为 0")
    #      - 若为 ast.Pow 且 (abs(right) > 100 or abs(left) > 1e6) -> raise ValueError("幂运算超出安全范围")
    # 5. 其他任何节点（如 ast.Call, ast.Name, ast.Attribute）全部 raise ValueError("包含不允许的表达式语法")
    raise NotImplementedError("请完成 _eval_ast_node()")


def safe_calculate(args: SafeCalculateArgs) -> dict[str, Any]:
    """安全解析并计算数学表达式。"""
    # TODO: 调用 ast.parse(args.expression, mode="eval") 并传给 _eval_ast_node()
    # 捕获 SyntaxError 转为清晰的 ValueError，成功时返回：
    # {"expression": args.expression, "result": round(value, 6)}
    raise NotImplementedError("请完成 safe_calculate()")


# ============================================================
# 第三部分：模拟网络搜索工具（结构化离线搜索索引）
# ============================================================


class MockWebSearchArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=1, description="网络搜索查询词")
    top_k: int = Field(default=3, ge=1, le=5, description="最多返回的搜索结果条数")


MOCK_WEB_CORPUS: list[dict[str, str]] = [
    {
        "title": "DeWave: Discrete Encoding of EEG Waves for EEG to Text Translation",
        "url": "https://arxiv.org/abs/2309.14030",
        "published_date": "2023-09-25",
        "snippet": "DeWave 提出使用离散编码（Discrete Codifying）将非侵入式脑电信号（EEG）映射到预训练语言模型（BART）语义空间，实现了无需眼动追踪的开放词汇 EEG 语义解码。",
    },
    {
        "title": "EEG-To-Text: Open-Vocabulary EEG Decoding with Pretrained Language Models",
        "url": "https://arxiv.org/abs/2112.02690",
        "published_date": "2022-04-12",
        "snippet": "该研究在 ZuCo 数据集上首次探索将词级 EEG 特征输入 BART 等预训练语言模型生成开放词汇文本，但后续社区研究也讨论了 teacher-forcing 评估偏差问题。",
    },
    {
        "title": "Building Effective AI Agents — Engineering Patterns for Tool Calling",
        "url": "https://www.anthropic.com/research/building-effective-agents",
        "published_date": "2024-12-19",
        "snippet": "优秀的 Agent 系统往往由简单可组合的模式构成：清晰的工具 Schema、防错的参数设计、受控的循环上限，以及完善的可观测日志。",
    },
    {
        "title": "OpenAI Function Calling Best Practices Guide",
        "url": "https://platform.openai.com/docs/guides/function-calling",
        "published_date": "2025-02-10",
        "snippet": "建议使用扁平化 JSON Schema、strict/additionalProperties 约束与明确的工具描述，并在工具出错时返回结构化错误信息供模型自我修正。",
    },
    {
        "title": "Cloud GPU Pricing Trends for AI Prototyping in 2027",
        "url": "https://example.org/reports/gpu-pricing-2027",
        "published_date": "2027-01-02",
        "snippet": "2027 年云端单卡消费级与中端推理 GPU 租用均价较 2025 年下降约 18%，多数初创团队在原型验证阶段优先调用商业 LLM API 以降低运维成本。",
    },
]


def mock_web_search(args: MockWebSearchArgs) -> dict[str, Any]:
    """在模拟网页知识库中按关键词检索，返回与主流搜索 API 对齐的结构化结果。"""
    # TODO: 实现关键词匹配打分逻辑
    # 提示：
    # 1. 将 args.query.lower().split() 拆词；也可把整串 query 作为加权匹配项
    # 2. 对 MOCK_WEB_CORPUS 每条记录拼接 title + snippet 转小写，统计命中关键词次数（标题命中可额外加分）
    # 3. 过滤 score > 0 的结果，按 score 降序取前 args.top_k 条
    # 4. 返回 {"query": args.query, "results": [...每条含 title, url, published_date, snippet, score...]}
    raise NotImplementedError("请完成 mock_web_search()")


# ============================================================
# 第四部分：工具集合导出与简易组合测试入口
# ============================================================


def get_week7_tool_definitions(base_dir: Path = DEFAULT_DOCS_DIR) -> dict[str, dict[str, Any]]:
    """返回 Day 47 的 4 个标准工具定义字典，方便接入 Day 48 的 ToolUsingAssistant。"""
    return {
        "search_local_files": {
            "description": "在本地 sample_docs 文档库中按关键词检索相关文件和匹配片段，适合查找内部笔记、预算或本地研究资料。",
            "args_model": SearchLocalFilesArgs,
            "handler": lambda args: search_local_files(args, base_dir=base_dir),
        },
        "read_local_file": {
            "description": "读取本地 sample_docs 目录中指定文件名的详细文本内容，通常在 search_local_files 找到文件名后调用。",
            "args_model": ReadLocalFileArgs,
            "handler": lambda args: read_local_file(args, base_dir=base_dir),
        },
        "safe_calculate": {
            "description": "安全执行精确数学算术表达式计算（支持加减乘除、括号、百分数计算等）。凡涉及数值运算请优先调用此工具。",
            "args_model": SafeCalculateArgs,
            "handler": safe_calculate,
        },
        "mock_web_search": {
            "description": "执行模拟网络搜索，获取公开论文、行业报告与外部参考资料（返回带 URL 来源的摘要）。",
            "args_model": MockWebSearchArgs,
            "handler": mock_web_search,
        },
    }


if __name__ == "__main__":
    print("=== Day 47 搜索、文件与安全计算工具自测 ===")
    print("示例文档目录:", DEFAULT_DOCS_DIR)

    # 完成 TODO 后取消下面注释进行逐项验证：
    # # 1. 测试本地文件检索与读取
    # search_res = search_local_files(SearchLocalFilesArgs(query="GPU 预算", top_k=3))
    # print("\n[1] 本地检索结果:", json.dumps(search_res, ensure_ascii=False, indent=2))
    #
    # read_res = read_local_file(ReadLocalFileArgs(filename="project_budget_2027.txt", max_chars=500))
    # print("\n[2] 本地读取结果:", json.dumps(read_res, ensure_ascii=False, indent=2))
    #
    # # 测试路径穿越防护
    # try:
    #     read_local_file(ReadLocalFileArgs(filename="../tools.py"))
    #     raise AssertionError("应当拦截路径穿越！")
    # except PermissionError as exc:
    #     print("\n[3] 路径穿越已成功拦截:", exc)
    #
    # # 2. 测试 AST 安全计算器
    # calc_res = safe_calculate(SafeCalculateArgs(expression="(18000 + 6500) / 45000 * 100"))
    # print("\n[4] 安全计算结果:", calc_res)
    #
    # for malicious in ["__import__('os').system('echo hack')", "9 ** 999", "10 / 0", "True + 1"]:
    #     try:
    #         safe_calculate(SafeCalculateArgs(expression=malicious))
    #         raise AssertionError(f"应当拦截非法表达式: {malicious}")
    #     except ValueError as exc:
    #         print(f"    [已拦截] {malicious} -> {exc}")
    #
    # # 3. 测试模拟网络搜索
    # web_res = mock_web_search(MockWebSearchArgs(query="EEG BART decoding", top_k=2))
    # print("\n[5] 模拟网络搜索:", json.dumps(web_res, ensure_ascii=False, indent=2))
    _ = (json, os)
    print("请先完成 tools.py 中的 TODO，再取消 __main__ 中的测试注释运行验证。")
