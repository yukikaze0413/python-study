# Day 32｜1 月 7 日：搜索、计算与本地文件工具集

- **日期**：2027-01-08（周五）
- **所属阶段**：第 7 周 · Function Calling 与 Tool Calling
- **当天应掌握**：
  1. 能设计面向 LLM 的搜索工具与文件工具输入输出结构（返回紧凑、有引用来源、限制最大长度）。
  2. 能实现 3 个高实用度且工程安全的真实工具：**本地文件检索与读取工具**、**基于 AST 的安全计算器工具**、**模拟网络搜索工具**。
  3. 能把三个不同类型的工具接入 Agent，完成需要跨工具协作的组合任务（例如“先搜文档找数据 → 再算汇总结果 → 再搜索背景知识补充说明”）。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习搜索工具与文件读取工具的输入输出设计、路径沙箱校验与 AST 安全计算原理 |
| 10:15–12:15 | 2 小时 | 在 `tools.py` 中实现本地文件检索/读取工具、安全计算器工具和模拟搜索工具 |
| 14:00–14:45 | 45 分钟 | 将三个工具注册并接入 Agent 循环 |
| 14:45–15:15 | 30 分钟 | 使用 `sample_docs/` 中的文档测试跨工具组合任务，整理笔记并提交 Git |

---

## 核心知识精讲

### 1. 面向 LLM 的工具输入输出设计原则

给人类写的函数和给 LLM 用的 Tool 在设计上有很大区别（参考 Anthropic *Building Effective Agents*）：
1. **输出必须精简且带出处**：搜索/文件工具如果一次吐出 200KB 全文，会瞬间撑爆上下文窗口并稀释注意力。应该返回：
   - 命中的文件名、行号或片段（snippet）
   - 显式限制 `top_k` 与 `max_chars`（如单次最多返回 1500 字符，并标记 `truncated: True`）
2. **输入参数自然且容错**：使用清晰的参数名（如 `query`、`top_k`、`relative_path`），并给出合理的默认值。
3. **来源可追溯（Citation-friendly）**：每个检索结果都带上 `source`（文件名或 URL），这直接为第 8 周的 RAG 和最终的 Research Agent 报告引用打基础！

### 2. 文件工具的核心安全防线：目录沙箱（Path Sandbox）

让 Agent 读本地文件时，**绝对不能**允许模型传 `C:\Users\...\id_rsa` 或 `../../.env`！标准做法是用 `pathlib.Path.resolve()` 把目标路径解析为绝对规范路径，再验证它是否严格位于 `base_dir` 内部（概念演示）：

```python
from pathlib import Path


def resolve_safe_path(base_dir: Path, relative_path: str) -> Path:
    """将相对路径解析到 base_dir 沙箱内，禁止一切路径穿越。"""
    root = base_dir.resolve()
    candidate = (root / relative_path).resolve()
    if not candidate.is_relative_to(root):
        raise PermissionError(f"非法路径访问，禁止越出工作目录: {relative_path}")
    if not candidate.is_file():
        raise FileNotFoundError(f"文件不存在: {relative_path}")
    return candidate
```

### 3. 为什么计算器工具绝对不能直接用 `eval()`？

很多入门教程图省事，写计算器工具直接写 `return eval(expression)`。这在 Agent 系统中是**严重远程代码执行（RCE）漏洞**！假如文档里藏了一段恶意提示词让模型传入：
```python
"__import__('os').system('whoami')"
```
`eval()` 会立刻在你的电脑上执行系统命令！

**工程正确做法：用 Python 内置 `ast` 模块解析语法树，只允许数字常量与白名单算术运算符**（概念演示）：

```python
import ast
import operator

ALLOWED_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

def eval_simple_ast_demo(node: ast.AST) -> float:
    """极简概念演示：只允许数字常量与加减乘除二元运算。"""
    if isinstance(node, ast.Expression):
        return eval_simple_ast_demo(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in ALLOWED_BIN_OPS:
        left = eval_simple_ast_demo(node.left)
        right = eval_simple_ast_demo(node.right)
        return ALLOWED_BIN_OPS[type(node.op)](left, right)
    raise ValueError(f"不允许的表达式节点: {type(node).__name__}")

tree = ast.parse("(12 + 8) * 3.5", mode="eval")
print(eval_simple_ast_demo(tree))  # 70.0
```

在今天的练习中，你可以基于这个思路进一步支持一元负号（`ast.UnaryOp`）、括号、幂运算（注意限制指数大小防止 `9**9**9` 内存炸弹！）和取余运算。

### 4. 模拟搜索工具的价值

在开发和测试阶段，直接依赖外部实时搜索 API 会遇到网络波动、配额费用和结果不可复现的问题。通过构建一个**结构化的模拟搜索工具（Mock Web Search）**——返回与真实搜索 API（如 Tavily / Serper / DuckDuckGo）一致的字段结构（`title`、`url`、`snippet`、`published_date`、`score`），可以让你：
1. 离线稳定测试 Agent 的多工具规划能力。
2. 将来无缝切换为真实搜索 API 时，**Agent 主循环和上层代码一行都不用改**！

---

## 动手练习说明

本目录已为你准备了 [`sample_docs/`](./sample_docs/) 文件夹，内含 3 份示例文档：
- `eeg_semantic_decoding.txt`（呼应最终 Research Agent 项目主题：EEG 语义解码研究笔记）
- `agent_architecture_notes.txt`（AI Agent 工具调用架构笔记）
- `project_budget_2027.txt`（2027 Q1 研发预算表，包含多笔具体金额，适合配合计算器做组合任务！）

请打开 [`tools.py`](./tools.py)，独立补全所有 `# TODO` 区域：

### 具体要求
1. **本地文件检索与读取工具**：
   - `search_local_files(query: str, top_k: int = 3)`：扫描 `sample_docs/` 下所有 `.txt` / `.md` 文件，按关键词（不区分大小写，支持多词拆分匹配）打分并返回最相关的文件列表、匹配行号与上下文片段（snippet）。
   - `read_local_file(filename: str, max_chars: int = 1200)`：通过 `Path.resolve().is_relative_to(...)` 严格限制在 `sample_docs/` 内读取文件，超出 `max_chars` 时截断并设置 `truncated=True`。
2. **AST 安全计算器工具 `safe_calculate(expression: str)`**：
   - 严禁使用 `eval()` / `exec()`。
   - 支持 `+`、`-`、`*`、`/`、`%`、`**`、一元正负号与括号。
   - 防御边界：表达式长度上限（如 200 字符）、除零拦截、指数绝对值上限（如超过 100 拒绝，防止 CPU/内存耗尽）、拒绝函数调用或变量名。
3. **模拟搜索工具 `mock_web_search(query: str, top_k: int = 3)`**：
   - 基于内置的结构化知识条目库，按关键词相关性匹配并返回带 `title`、`url`、`snippet`、`published_date`、`score` 的结果列表。
4. **将工具打包注册并测试组合任务**：
   - 在 `build_tool_suite()` 中将上述工具注册好，并运行组合任务测试，例如：
     - 组合任务 A：“查一下本地 2027 预算文档中 GPU 租用费和 LLM API 预算分别是多少，帮我算一下两者之和，以及占总预算的百分比。”
     - 组合任务 B：“分别查一下本地文档和网络搜索中关于 EEG Semantic Decoding 的信息，做个简要对比并标明来源。”

### 运行验证
```bash
python tools.py
```

---

## 常见坑与排错指南

1. **在 Python 中 `isinstance(True, int)` 返回 `True`！**
   - **坑点**：`bool` 是 `int` 的子类，AST 计算器如果只判断 `isinstance(node.value, (int, float))`，`True + True` 会被算出 `2.0`。
   - **修复**：显式排除布尔值：`and not isinstance(node.value, bool)`。
2. **Windows 下读取 UTF-8 中文文档忘记指定 `encoding="utf-8"`**
   - **现象**：在 Windows 中文系统下直接 `path.read_text()` 默认使用 GBK，遇到 UTF-8 文件立刻报 `UnicodeDecodeError`。
   - **修复**：读写文本文件永远显式传入 `encoding="utf-8"`！
3. **幂运算资源耗尽攻击（DoS）**
   - **现象**：模型或用户输入 `"9 ** 9 ** 9"`，即便用了 AST 安全解析器，Python 计算超大整数依然会让 CPU 100% 卡死。
   - **修复**：在 `ast.Pow` 分支检查 `abs(right) > 100` 或底数过大时直接抛出 `ValueError("指数超出安全范围")`。
4. **关键词检索对中英文混合查询匹配率太低**
   - **现象**：用户查 `"GPU 预算"`，原文写的是 `"GPU 算力租用预算"`，用 `if query in text:` 整个字符串精确包含就查不到了！
   - **修复**：把 `query` 按空格切分成多个关键词（tokens），只要命中部分词就累加得分，并按命中词数 + 出现频次排序。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么给 Agent 写计算器工具时绝不能直接调用 Python 的 `eval()`？AST 解析为什么安全？
2. 如何防止文件读取工具被诱导读取沙箱目录之外的敏感文件（如 `.env`）？
3. 搜索工具为什么要限制返回条目数（`top_k`）和单条片段长度（`max_chars`），并强制返回来源字段（`source` / `url`）？
4. 在你的测试中，面对“先查文档数字再算百分比”的组合任务，模型是如何分多步配合不同工具完成任务的？

---

## 延伸阅读

- [Python `ast` 抽象语法树官方文档](https://docs.python.org/3/library/ast.html)
- [Python `pathlib.PurePath.is_relative_to` 官方文档](https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.is_relative_to)
- [Anthropic: Writing Tools for Agents](https://www.anthropic.com/research/building-effective-agents)
