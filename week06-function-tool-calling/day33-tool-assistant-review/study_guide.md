# Day 33｜1 月 8 日：Tool-using Assistant 集成与验收测试

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 48｜1 月 9 日：Tool-using Assistant

- **日期**：2027-01-09（周六）
- **所属阶段**：第 7 周 · Function Calling 与 Tool Calling
- **当天应掌握**：
  1. 能将本周前面 5 天的组件（Schema/Registry、多轮 Tool Loop、安全控制、文件/计算/搜索工具）组装为一个结构清晰、职责分明的 **Tool-using Assistant**。
  2. 能正确管理**多轮对话历史（Multi-turn Conversation History）**——既区分“单次问答内的多步工具循环”，又保留“多次用户提问之间的上下文记忆”。
  3. 能实现**结构化工具调用日志（JSONL 格式）**，记录每一次调用的时间戳、会话 ID、轮次、工具名、参数、耗时与执行结果，并整理出可展示的架构图与说明文档。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 复习工具调用完整架构，理清多轮会话历史与单次工具循环的边界 |
| 10:15–12:15 | 2 小时 | 在 `assistant.py` 中完成 `ToolUsingAssistant`、多轮对话管理和 JSONL 结构化日志 |
| 14:00–14:45 | 45 分钟 | 测试复杂跨工具任务与多轮追问（如“刚才那两个预算再减去 10% 是多少？”） |
| 14:45–15:15 | 30 分钟 | 整理架构图和 README，记录笔记并完成 Git Commit |

---

## 核心知识精讲

### 1. Tool-using Assistant 的分层架构

把 Day 43–47 学到的零散模块收拢起来，一个工程可维护的 Tool-using Assistant 应该清晰划分为 5 层：

```text
+---------------------------------------------------------------+
|  入口层 (CLI / FastAPI / Test Harness)                         |
+-------------------------------+-------------------------------+
                                │ user_input
                                ▼
+---------------------------------------------------------------+
|  会话编排层: ToolUsingAssistant                                 |
|  - 维护 session_id 与多轮 messages 历史                        |
|  - 控制 max_steps 循环与历史裁剪（防止超长上下文）              |
+---------------+-------------------------------+---------------+
                │ chat(messages, tools)         │ execute(name, args, ctx)
                ▼                               ▼
+-------------------------------+   +---------------------------+
|  模型适配层: LLM Adapter       |   |  安全工具执行层            |
|  - OpenAI / DeepSeek / Mock   |   |  - Tool Registry & Schema |
|  - 统一消息结构               |   |  - Pydantic 校验          |
+-------------------------------+   |  - 白名单 / 权限 / 超时    |
                                    +-------------+-------------+
                                                  │
                                                  ▼
                                    +---------------------------+
                                    |  具体工具层 & 日志层       |
                                    |  - 文件 / 计算器 / 搜索    |
                                    |  - JSONL ToolCallLogger   |
                                    +---------------------------+
```

### 2. 多轮对话历史（Multi-turn）vs. 单轮内多步循环（Multi-step）

初学者非常容易把“多轮对话”和“多轮工具调用”混为一谈。请务必区分两个维度：

- **用户轮次（Turn）**：用户发一句话并得到最终回答，算 1 个 Turn。
  - Turn 1：用户问“查一下 2027 预算里的 GPU 费用和 API 费用。”
  - Turn 2：用户追问“把刚才查到的这两项加起来，算一下占总预算的百分比。”
- **工具步数（Step）**：在**同一个 Turn 内部**，Agent 为了回答这一次提问，可能循环调用多次工具（Step 1 检索 → Step 2 读取 → Step 3 计算）。

**消息历史管理的关键注意事项**：
1. 在 Turn 2 开始时，把新的 `{"role": "user", "content": ...}` 追加到**同一个 `self.messages` 列表**，模型就能看到 Turn 1 查到的数字，实现自然追问！
2. **历史裁剪（Context Trimming）的坑**：如果对话很长需要截断旧消息，**绝对不能把一条 `assistant(tool_calls)` 和它后面对应的 `role="tool"` 消息从中间切开**！一旦截断后出现孤立的 `role="tool"` 消息，OpenAI 协议 API 会立刻报 `400 Bad Request`。
   - 正确做法：永远保留 `messages[0]`（System Prompt），裁剪时从某个 `role == "user"` 的边界开始保留后续消息。

### 3. 为什么要用 JSONL 记录结构化工具调用日志？

用 `print("调用了计算器")` 调试只能看一时；生产级和面试级项目都需要**可检索、可统计、可复盘的结构化日志（JSON Lines, `.jsonl`）**——每行一个完整 JSON 对象（概念演示）：

```python
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class JsonlEventLogger:
    """将每次工具调用以一行 JSON 追加写入日志文件。"""

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, record: dict[str, Any]) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **record,
        }
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
```

结构化 JSONL 日志带来的直接好处：
- **排错极快**：一眼看到哪一轮（`turn`）、哪一步（`step`）、模型传了什么参数、返回了什么错误码。
- **性能与成本分析**：后续用几行 Python 就能统计每个工具的平均耗时 `duration_ms`、失败率和调用频次。
- **平滑过渡到第 11–12 周可观测性（Langfuse / 评估集）**：现在打好结构化 Trace 基础，后面接入 Langfuse 几乎零成本。

---

## 动手练习说明

请打开同目录下的 [`assistant.py`](./assistant.py)，独立补全所有 `# TODO` 区域：

### 任务目标
实现一个可独立运行的完整 **Tool-using Assistant**，支持：
1. 注册至少 3 个工具（可以直接导入/复用你 Day 47 的工具逻辑，或在脚手架中接入）。
2. 多轮对话上下文记忆 + 安全历史裁剪（不破坏 `assistant(tool_calls)` 与 `tool` 的配对完整性）。
3. 工具白名单 / 权限检查 / 超时与异常隔离。
4. 结构化 JSONL 工具调用日志（默认写入 `logs/tool_calls.jsonl`）。
5. 交互式 CLI 模式 + 离线 Mock 多轮验证模式。

### 推荐测试的复杂组合任务
完成代码后，至少跑通以下 3 个端到端任务：
1. **单轮跨工具组合**：`"帮我查一下 2027 预算文档中的 GPU 费用和 API 费用，计算两者总和占总预算 45000 的百分比。"`
2. **多轮上下文追问**：紧接着上一问继续问 `"如果把 GPU 费用削减 20%，新的总预算会降到多少？"`（检验模型是否记得上一轮上下文并重新调用计算器）。
3. **混合知识对比**：`"对比一下本地文档和网络搜索中关于 EEG Semantic Decoding 的核心挑战，请给出资料来源。"`

### 运行验证
```bash
python assistant.py
```

---

## 常见坑与排错指南

1. **历史消息裁剪后触发 OpenAI 400 错误**
   - **现象**：聊到第 6 轮突然报 `messages with role 'tool' must be a response to a preceeding message with 'tool_calls'`。
   - **原因**：直接写了 `self.messages = [self.messages[0]] + self.messages[-10:]`，恰好把某个 `assistant(tool_calls)` 切掉了，留下了半截 `role="tool"`。
   - **修复**：向后找到最近一个 `role == "user"` 的索引再切片，确保工具调用对完整保留。
2. **一轮提问发生异常后污染了 `self.messages`**
   - **现象**：第 2 轮调用 LLM 网络超时失败，但 `user` 消息已经加进了 `self.messages`，导致第 3 轮出现连续两条 `user` 消息或残留未配对的 `tool_calls`。
   - **修复**：在单轮 `chat()` 内用临时副本或事务性回滚（出错时恢复到本轮开始前的 `len(self.messages)`），保证会话状态始终一致。
3. **JSONL 日志里直接序列化了不可序列化的对象（如 `Path`、`datetime`、自定义类）**
   - **现象**：日志写入时报 `TypeError: Object of type PosixPath is not JSON serializable`。
   - **修复**：记录前统一转为基本类型，或在 `json.dumps(..., default=str)` 中设置安全兜底。
4. **工具输出过大导致第 2 轮 Token 暴增**
   - **修复**：在写回 `role="tool"` 前对超长结果做长度截断（例如 `max_tool_output_chars=2500`）并加注 `"...[已截断]"`。

---

## 自测问答（不看资料能讲出来才算过）

1. “多轮对话（Multi-turn）”和“单次提问内的多步工具调用（Multi-step）”在 `messages` 列表结构上有什么区别？
2. 为什么不能简单使用 `messages[-N:]` 来裁剪带有 Function Calling 的对话历史？正确的裁剪策略是什么？
3. 一条规范的 Agent 工具调用日志应该包含哪些核心字段？它们在排查线上问题时各有什么用？
4. 如果今天让你画一张架构图向面试官介绍你的 Tool-using Assistant，你会分成哪几层？每一层的输入和输出是什么？

---

## 延伸阅读

- [Python `logging` 与结构化日志指南](https://docs.python.org/3/howto/logging.html)
- [OpenAI Managing Conversation State](https://platform.openai.com/docs/guides/conversation-state)
- [JSON Lines 官方格式说明](https://jsonlines.org/)

---

## 模块 2：Day 49｜1 月 10 日：第七周验收

- **日期**：2027-01-10（周日）
- **所属阶段**：第 7 周 · Function Calling 与 Tool Calling
- **验收目标**：严格按照计划总表的第 7 周验收标准，通过**自动化测试 + 真实自然语言端到端演示 + 异常/安全攻防验证 + 面试级流程口述**四个维度，检验本周学习成果是否真正达标。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 全面检查工具注册、Schema 生成、参数校验与执行循环代码 |
| 10:15–12:15 | 2 小时 | 从自然语言任务出发测试完整执行过程，并补全运行 `test_tool_assistant.py` 集成测试 |
| 14:00–14:45 | 45 分钟 | 逐项攻防测试异常场景（参数错、除零、超时、越权、路径穿越、死循环 `max_steps`） |
| 14:45–15:15 | 30 分钟 | 整理代码与日志、填写 `acceptance_checklist.md` 与 `../week_review.md`、提交 GitHub |

---

## 核心知识精讲：如何像工程师一样做 Agent 验收？

大模型应用具有概率性和不确定性，很多初学者测试 Agent 只会手动聊两句 `"1+1等于几"`，觉得能跑就算完工了——这在面试和真实工程中远远不够。

可靠的 Agent 验收必须采用 **两层测试金字塔**：

### 第一层：确定性离线集成测试（`pytest` + Scripted Mock LLM）
为什么一定要写 Mock LLM 集成测试？
- **零成本、毫秒级执行**：每次改完 `ToolRegistry`、`SafeExecutor` 或 `AgentLoop` 都能在 0.5 秒内跑完回归测试。
- **100% 复现极端边界**：你可以精准伪造出模型输出非法 JSON、编造不存在的工具名、尝试路径穿越 `../../.env`、单轮并行调用 2 个工具、或者陷入无限循环触发 `max_steps` 的剧本，验证你的框架代码是否牢不可破！

概念示例（如何用 `pytest` 断言工具调用链路）：

```python
def test_example_loop_stops_on_max_steps():
    # 构造一个永远不停请求工具的 Mock LLM
    class InfiniteLoopMock:
        def chat(self, messages, tools):
            return {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_forever",
                        "type": "function",
                        "function": {"name": "ping", "arguments": "{}"},
                    }
                ],
            }

    # 验证系统在 max_steps=3 时安全停止，而不是死循环
    ...
```

### 第二层：真实 LLM 端到端冒烟测试（End-to-End Smoke Test）
用真实模型 API 至少完整跑通 4 类自然语言任务，观察 `logs/tool_calls.jsonl`：
1. **无需工具直答**：确认模型不会过度调用工具。
2. **单工具精准选择**：确认模型能从多个工具中选对工具并传对参数。
3. **跨工具多步串联**：确认模型能“先查文档/搜索 → 再算数字 → 综合总结带来源”。
4. **错误自愈能力**：故意问一个不存在的文件名，观察工具返回结构化错误后，模型是否能够先调用 `search_local_files` 找到正确文件名再重新读取！

---

## 动手练习说明

今日包含两份核心验收文件：

1. **验收清单 [`acceptance_checklist.md`](./acceptance_checklist.md)**：
   - 覆盖本周总表全部 5 条硬指标 + 安全攻防检查项 + 面试口述自检标准。
   - 请一边验证一边勾选，未全部通过前不要草率进入第 8 周。
2. **自动化集成测试 [`test_tool_assistant.py`](./test_tool_assistant.py)**：
   - 使用 `pytest` 编写端到端测试，重点验证：
     - 工具数量 >= 3 且 Schema 导出符合 OpenAI 规范
     - 自动选择不同工具 & 无需工具时直接回答
     - 多轮串联工具调用 & 多轮上下文追问
     - 异常与安全控制（未知工具、参数缺失、白名单拦截、路径穿越拦截、AST 恶意表达式拦截、工具超时、`max_steps` 截断）
     - JSONL 结构化日志正确落盘且字段完整

### 运行验证
```bash
pytest -v test_tool_assistant.py
```

---

## 常见坑与排错指南

1. **`pytest` 找不到 `day47` / `day48` 目录下的模块（`ModuleNotFoundError`）**
   - **原因**：不同天数的文件夹没有配置为包，或运行 `pytest` 时的工作目录不同。
   - **修复**：在 `test_tool_assistant.py` 顶部通过 `Path(__file__).resolve().parent.parent` 显式把 `day32-search-file-tools` 和 `day33-tool-assistant-review` 加入 `sys.path`（脚手架已为你预置）。
2. **测试污染了真实日志目录或跨测试共享状态**
   - **修复**：使用 `pytest` 内置的 `tmp_path` fixture 把日志写到临时目录，确保每次测试完全隔离、可重复运行！
3. **真实 API 跑多步任务时偶尔选错工具**
   - **排查方向**：先看 `logs/tool_calls.jsonl` 里模型实际传了什么参数，再检查对应工具的 `description` 和 `Field(description=...)` 是否表述含糊，微调描述往往立竿见影。
4. **能写出代码，但面试一问流程就卡壳**
   - **修复**：对着镜子或录音，不看任何文档，用 2 分钟按顺序讲清楚：`user message` → `LLM(messages, tools)` → `assistant(tool_calls)` → `Registry + Pydantic + SafeExecutor` → `tool message(tool_call_id)` → `LLM 再次生成最终答案`。

---

## 自测问答（面试高频 5 连问）

1. 请完整解释从用户输入一个自然语言任务到 Tool-using Assistant 返回最终答案的每一步数据流转。
2. 普通 LLM Chatbot、Function Calling Agent 和 Workflow（固定流水线）三者的核心区别是什么？
3. 在你的工具调用系统中，如果 LLM 传入了错误参数、调用了不存在的工具、或者工具执行超时，系统分别怎么处理？
4. 如果你的文件工具和计算器工具面向真实用户开放，你采取了哪些具体的安全防护措施？
5. 如何给一个依赖大模型的 Tool-using Agent 编写稳定、可重复、不花钱的自动化集成测试？

---

## 延伸阅读

- [pytest 官方快速入门与 `tmp_path` 文档](https://docs.pytest.org/en/stable/how-to/tmp_path.html)
- [OpenAI Function Calling Evaluation 思路](https://platform.openai.com/docs/guides/evals)
- 下周预告（第 8 周：RAG 基础与知识库检索）：想想如何把向量检索封装成一个新的 Tool 注册进本周的 `ToolUsingAssistant`！
