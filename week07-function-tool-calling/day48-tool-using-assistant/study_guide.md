# Day 48｜1 月 9 日：Tool-using Assistant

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
