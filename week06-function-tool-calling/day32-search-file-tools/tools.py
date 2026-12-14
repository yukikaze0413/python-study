"""Day 32（第 6 周）动手练习：本地文件检索与读取、AST 安全计算器、模拟网络搜索工具。

================================================================================
一、学习目标与业务背景
================================================================================
一个真正能落地的 Tool-using Assistant 不能只靠玩具工具。本练习构建 4 个贴近真实
研究与工程场景的核心工具，并融入两项至关重要的安全工程实践：
1. **文件沙箱隔离**：防止 LLM 传入 `../../etc/passwd` 或 `../tools.py` 逃逸目录。
2. **AST 安全求值**：严禁对模型传入的数学表达式调用 `eval()`（否则会被
   `__import__('os').system(...)` 任意代码执行），改用 `ast.parse(..., mode="eval")`
   白名单递归求值，并加防除零与大指数 DoS 保护。
这 4 个工具将被 Day 33 的 `ToolUsingAssistant` 与集成测试直接复用！

================================================================================
二、前置依赖与运行方式
================================================================================
1. 依赖安装：
       pip install pydantic
2. 前置数据：
   本目录下 `sample_docs/` 已提供示例文档（如 `project_budget_2027.txt`）。
3. 运行命令（在当前目录执行，完全离线运行，无需 API Key）：
       python tools.py

================================================================================
三、任务清单
================================================================================
1. 本地文件沙箱工具：
   - 实现 `resolve_safe_path()`：基于 `Path.resolve().is_relative_to()` 拦截路径穿越。
   - 实现 `search_local_files()`：检索 `sample_docs/` 下的 `.txt`/`.md` 文件与匹配行片段。
   - 实现 `read_local_file()`：安全读取文件内容，超长时按 `max_chars` 自动截断。
2. AST 安全计算器：
   - 实现 `_eval_ast_node()`：仅允许数字常量（排除 `bool`）与白名单算术运算符。
   - 实现 `safe_calculate()`：调用 `ast.parse(..., mode="eval")` 并封装结构化结果。
3. 模拟网络搜索工具：
   - 实现 `mock_web_search()`：对内置 `MOCK_WEB_CORPUS` 做关键词打分并按相关度降序返回。
4. 取消 `__main__` 中的测试注释，验证全部正常调用与安全攻防拦截用例。

================================================================================
四、核心工具与函数参数速查（API Reference）
================================================================================
1. `pathlib.Path` 沙箱与文件操作方法
   - `Path.resolve(strict: bool = False) -> Path`
     * 作用：将相对路径、`..` 和符号链接规范化为绝对路径。
     * 注意：必须同时对 `base_dir` 和 `(root / relative_path)` 调用 `.resolve()` 再比较！
   - `Path.is_relative_to(other: Path | str) -> bool`（Python 3.9+）
     * 作用：判断当前路径是否严格位于 `other` 目录之内（不会误判 `/tmp/docs_evil` 为 `/tmp/docs` 子目录，
       比字符串 `startswith()` 安全得多！）。
   - `Path.is_file() -> bool`：检查目标存在且是普通文件（而非目录）。
   - `Path.rglob(pattern: str) -> Iterator[Path]` / `Path.iterdir() -> Iterator[Path]`：
     遍历目录中的文件，可通过 `p.suffix.lower() in {".txt", ".md"}` 过滤文本文件。
   - `Path.read_text(encoding: str | None = None, errors: str | None = None) -> str`
     * **Windows 关键坑点**：务必显式传入 `encoding="utf-8"`！否则 Windows 默认使用 GBK 解码，
       读取含中文或特殊符号的 UTF-8 文档会报 `UnicodeDecodeError`。
   - `Path.relative_to(other: Path) -> Path`：计算相对路径（可配合 `.as_posix()` 输出统一的 `/` 风格文件名）。

2. `ast.parse(source: str, filename: str = '<unknown>', mode: str = 'exec') -> ast.AST`
   - 参数说明：
     * `source` (`str`): 待解析的表达式字符串。
     * `mode` (`"exec" | "eval" | "single"`): 计算器必须使用 `mode="eval"`，此时返回 `ast.Expression`，
       真正的表达式根节点位于 `tree.body`。
   - 常见异常：语法不合法（如 `"1 + * 2"` 或多条语句 `"a=1; b=2"`）时抛出 `SyntaxError`。
   - 核心 AST 节点属性：
     * `ast.Expression`: `node.body`
     * `ast.Constant`: `node.value`（需严格检查 `isinstance(val, (int, float)) and not isinstance(val, bool)`）
     * `ast.UnaryOp`: `node.op`（`ast.UAdd`/`ast.USub`）、`node.operand`
     * `ast.BinOp`: `node.left`、`node.op`（`ast.Add` 等）、`node.right`
     * **禁止放行**：`ast.Call`（函数调用）、`ast.Name`（变量名）、`ast.Attribute`（属性访问）等一切非算术节点！

3. `operator` 标准库函数
   - `operator.add(a, b)`、`operator.sub(a, b)`、`operator.mul(a, b)`、`operator.truediv(a, b)`、
     `operator.mod(a, b)`、`operator.pow(a, b)`、`operator.pos(a)`、`operator.neg(a)`。
   - 已在 `_BIN_OPS` 与 `_UNARY_OPS` 字典中建立 `AST 运算符类型 -> operator 函数` 映射，可直接查表调用。

4. `pydantic.BaseModel`、`ConfigDict(extra="forbid")` 与 `Field(...)`
   - `Field(..., min_length=1, max_length=200, ge=1, le=10, description="...")`：
     在参数模型层就提前拦截超长表达式、非法 `top_k`、负数 `max_chars` 与多余字段。

5. `sorted(iterable, *, key: Callable | None = None, reverse: bool = False) -> list`
   - 典型用法：`sorted(matches, key=lambda x: (-x["score"], x["source"]))[:args.top_k]`，
     按得分降序、文件名升序稳定排序。

6. `round(number: float, ndigits: int | None = None) -> float`
   - 典型用法：`round(value, 6)` 消除二进制浮点表示尾差（如 `0.1 + 0.2 = 0.30000000000000004`）。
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
    """将用户或模型传入的相对路径安全解析到 base_dir 沙箱目录内。

    Args:
        base_dir (Path): 允许访问的沙箱根目录（例如 `DEFAULT_DOCS_DIR`）。
        relative_path (str): 待访问的相对路径字符串（例如 `"project_budget_2027.txt"`）。
            若传入绝对路径（如 `"C:\\Windows\\win.ini"`）或含 `../` 的穿越路径将被拒绝。

    Returns:
        Path: 经过 `.resolve()` 规范化且确认存在于沙箱内的文件绝对路径。

    Raises:
        PermissionError: 当解析后的目标路径不在 `base_dir` 沙箱目录内（路径穿越或绝对路径逃逸）时抛出。
        FileNotFoundError: 当路径位于沙箱内，但目标文件不存在或目标是一个目录而非普通文件时抛出。

    实现步骤与边界条件：
        1. `root = base_dir.resolve()` 获取规范化沙箱根路径。
        2. `target = (root / relative_path).resolve()`（注意：在 Python `pathlib` 中，
           若 `relative_path` 是绝对路径，`root / relative_path` 会直接变为该绝对路径，
           接下来的 `is_relative_to(root)` 同样会将其精准拦截！）。
        3. 若 `not target.is_relative_to(root)`：`raise PermissionError(f"非法路径访问（超出沙箱目录）: {relative_path}")`。
        4. 若 `not target.is_file()`：`raise FileNotFoundError(f"沙箱内未找到文件: {relative_path}")`。
        5. 返回 `target`。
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
    """在本地文档沙箱目录中按关键词检索相关文本文件，返回来源文件名、得分与匹配行片段。

    Args:
        args (SearchLocalFilesArgs): 已校验参数，包含：
            - `query` (`str`): 检索关键词，支持空格分隔多个中英文词（如 `"GPU 预算"`）。
            - `top_k` (`int`, 默认 `3`, 范围 `1..10`): 最多返回的文件数量。
        base_dir (Path, optional): 检索根目录，默认为 `DEFAULT_DOCS_DIR`。

    Returns:
        dict[str, Any]: 结构化检索结果字典，格式示例：
            ```python
            {
                "query": "GPU 预算",
                "total_matches": 1,
                "results": [
                    {
                        "source": "project_budget_2027.txt",
                        "score": 4,
                        "snippets": ["L3: GPU 租用费：18000 元", ...],
                    }
                ],
            }
            ```

    Raises:
        FileNotFoundError: 若 `base_dir` 不存在时可抛出或返回空结果（建议先检查 `base_dir.exists()`）。

    实现步骤与边界条件：
        1. 将 `args.query.lower().split()` 拆分为非空关键词列表 `keywords`；若为空则返回空 `results`。
        2. 使用 `base_dir.rglob("*")`（或 `iterdir()`）遍历所有 `.txt` / `.md` 文件，
           按 `encoding="utf-8"` 读取文本内容。
        3. 逐行扫描（`enumerate(text.splitlines(), start=1)`）：
           对小写后的行统计各关键词命中次数并累加 `score`，若该行命中任意关键词则记录
           `f"L{line_no}: {line.strip()}"`（可限制每个文件最多保留前 3~5 条 snippet 避免输出过长）。
        4. 过滤 `score > 0` 的文件，按 `score` 降序排列并截取前 `args.top_k` 个，
           `source` 使用相对 `base_dir` 的文件名（如 `file_path.relative_to(base_dir).as_posix()`）。
    """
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
    """安全读取沙箱内指定文本文件的内容，超过 max_chars 时自动截断并标记。

    Args:
        args (ReadLocalFileArgs): 已校验参数，包含：
            - `filename` (`str`): 相对 `base_dir` 的文件名，例如 `"project_budget_2027.txt"`。
            - `max_chars` (`int`, 默认 `1200`, 范围 `100..5000`): 返回的最大字符数。
        base_dir (Path, optional): 沙箱根目录，默认为 `DEFAULT_DOCS_DIR`。

    Returns:
        dict[str, Any]: 文件内容字典：
            ```python
            {
                "source": "project_budget_2027.txt",
                "content": "...",       # 若被截断则长度为 max_chars
                "truncated": False,     # 原文总字符数 > args.max_chars 时为 True
                "total_chars": 420,     # 原文完整字符数
            }
            ```

    Raises:
        PermissionError: `args.filename` 尝试逃逸出 `base_dir` 沙箱时由 `resolve_safe_path()` 抛出。
        FileNotFoundError: 目标文件不存在时由 `resolve_safe_path()` 抛出。

    实现步骤与边界条件：
        1. 调用 `safe_path = resolve_safe_path(base_dir, args.filename)` 执行沙箱安全校验。
        2. 调用 `text = safe_path.read_text(encoding="utf-8")` 读取全文，计算 `total_chars = len(text)`。
        3. 判断 `truncated = total_chars > args.max_chars`，若超长则 `content = text[: args.max_chars]`，
           否则 `content = text`。
        4. 返回包含 `source`、`content`、`truncated`、`total_chars` 的字典。
    """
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
    """递归安全求值 AST 节点，仅允许数字常量（非 bool）与白名单算术运算符。

    Args:
        node (ast.AST): 由 `ast.parse(..., mode="eval")` 生成的抽象语法树节点。

    Returns:
        float: 当前子树计算得到的浮点数值。

    Raises:
        ValueError: 以下任一情况均须抛出 `ValueError`：
            - 遇到布尔常量（如 `True + 1`，因为 Python 中 `isinstance(True, int)` 为 `True`！）或字符串/None 常量；
            - 遇到不在 `_BIN_OPS` / `_UNARY_OPS` 白名单中的运算符（如按位运算、`//` 等）；
            - 除法或取模时除数为 0；
            - 幂运算底数过大（`abs(left) > 1e6`）或指数过大（`abs(right) > 100`），防止 CPU/内存耗尽攻击；
            - 遇到任意非算术节点（如 `ast.Call` 函数调用、`ast.Name` 变量、`ast.Attribute` 属性访问、`ast.List` 等）。

    实现步骤与边界条件：
        1. `isinstance(node, ast.Expression)` -> 递归返回 `_eval_ast_node(node.body)`。
        2. `isinstance(node, ast.Constant)` -> 严格检查
           `isinstance(node.value, (int, float)) and not isinstance(node.value, bool)`，通过则返回 `float(node.value)`。
        3. `isinstance(node, ast.UnaryOp)` -> 检查 `type(node.op) in _UNARY_OPS`，返回 `_UNARY_OPS[type(node.op)](_eval_ast_node(node.operand))`。
        4. `isinstance(node, ast.BinOp)` -> 检查 `type(node.op) in _BIN_OPS`，先递归求出 `left`、`right`：
           - 若 `isinstance(node.op, (ast.Div, ast.Mod))` 且 `right == 0` -> `raise ValueError("除数不能为 0")`；
           - 若 `isinstance(node.op, ast.Pow)` 且 `(abs(right) > 100 or abs(left) > 1e6)` -> `raise ValueError("幂运算超出安全范围")`；
           - 其余调用 `_BIN_OPS[type(node.op)](left, right)` 并转为 `float`（注意负数的小数次幂可能产生 `complex`，可做 `isinstance(res, complex)` 拦截）。
        5. 其他一切节点 -> `raise ValueError(f"包含不允许的表达式语法: {type(node).__name__}")`。
    """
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
    """安全解析并计算数学算术表达式（严禁使用 eval/exec）。

    Args:
        args (SafeCalculateArgs): 已校验的参数对象，包含 `expression`（长度 1..200）。

    Returns:
        dict[str, Any]: 计算结果字典，格式：
            `{"expression": "(18000 + 6500) / 45000 * 100", "result": 54.444444}`

    Raises:
        ValueError: 表达式语法错误（由 `SyntaxError` 转换而来）、包含危险语法、除零或超出安全范围时抛出。

    实现步骤与边界条件：
        1. 使用 `ast.parse(args.expression.strip(), mode="eval")` 解析表达式；
           捕获 `SyntaxError as exc` 并 `raise ValueError(f"表达式语法错误: {exc}") from exc`。
        2. 调用 `value = _eval_ast_node(tree)` 执行安全求值。
        3. 返回 `{"expression": args.expression, "result": round(value, 6)}`。
    """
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
    """在内置模拟网页知识库 MOCK_WEB_CORPUS 中按关键词检索，返回结构化搜索结果。

    Args:
        args (MockWebSearchArgs): 已校验的参数对象，包含：
            - `query` (`str`): 搜索查询词（支持空格分隔多个词，如 `"EEG BART decoding"`）。
            - `top_k` (`int`, 默认 `3`, 范围 `1..5`): 最多返回的结果条数。

    Returns:
        dict[str, Any]: 与主流搜索 API 对齐的结果字典：
            ```python
            {
                "query": "EEG BART decoding",
                "results": [
                    {
                        "title": "...",
                        "url": "https://...",
                        "published_date": "2023-09-25",
                        "snippet": "...",
                        "score": 5,
                    }
                ],
            }
            ```

    实现步骤与边界条件：
        1. 将 `args.query.strip().lower()` 拆分为词列表 `terms = query_lower.split()`；若无有效词返回空 `results`。
        2. 遍历 `MOCK_WEB_CORPUS` 每条记录：
           - 将 `title.lower()` 和 `snippet.lower()` 分别检查；
           - 统计每个词的命中次数（标题命中可给予更高权重如 `2 * title_lower.count(t)`，正文命中 `1 * snippet_lower.count(t)`）；
           - 若整句 `query_lower` 直接出现在标题或摘要中可额外加分。
        3. 仅保留 `score > 0` 的条目，按 `score` 降序排列并截取前 `args.top_k` 条，
           注意构造新字典（不要原地修改全局 `MOCK_WEB_CORPUS` 中的元素！）。
    """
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
    """返回 Day 32 的 4 个标准工具定义字典，供 Day 33 的 ToolUsingAssistant 加载复用。

    注：函数名保留 `get_week7_tool_definitions` 以兼容 Day 33 `assistant.py` 的既有导入。
    """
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
    print("=== Day 32 搜索、文件与安全计算工具自测 ===")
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
