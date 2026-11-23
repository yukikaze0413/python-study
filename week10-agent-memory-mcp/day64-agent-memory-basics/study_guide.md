# Day 64｜1 月 25 日：Agent Memory 基础

> **所属周次**：第 10 周 — Agent Memory 与 MCP  
> **学习日期**：2027.01.25（周一）  
> **当天应掌握**：
> - 能解释 **Agent Memory** 与 **普通聊天历史（Conversation History）** 的本质区别。
> - 能区分短期记忆（Short-Term Memory）与长期记忆（Long-Term Memory）的适用场景与存储方案。
> - 能实现基于 Token 预算的上下文窗口裁剪与摘要压缩，并避免破坏工具调用消息对。

---

## 一、今日时间安排

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习短期记忆、长期记忆与 Conversation History 的概念边界与典型架构 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 独立完成 `memory_manager.py`：对话历史持久化保存、上下文窗口 Token 预算管理与消息裁剪 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 为你的 Agent（或本地对话循环）接入 `MemoryManager`，支持多轮上下文连续对话 |
| **14:45–15:15** | 30 分钟 | 测试长对话裁剪、边界情况与跨会话长期记忆检索；记录 `notes.md` 并 Git Commit |

---

## 二、核心知识精讲

### 1. Agent Memory 与普通聊天历史（Conversation History）有什么区别？

初学者最容易犯的错误，是把 `messages = []` 不断 `append()` 就称作 "Agent Memory"。实际上，两者在定位、结构和生命周期上完全不同：

| 维度 | 普通聊天历史（Conversation History） | Agent Memory（记忆系统） |
|---|---|---|
| **本质** | 原始、线性、按时间追加的消息日志 | 经过筛选、结构化、索引或压缩后的**可用知识与状态** |
| **作用范围** | 单次会话（Single Thread） | 既包含单次会话内工作记忆，也支持**跨会话（Cross-Thread）**持久共享 |
| **信息形态** | `[{"role": "user", "content": ...}, ...]` | 事实画像（Semantic）、历史经验/案例（Episodic）、规则偏好（Procedural）、当前执行工作态 |
| **面对长度上限** | 超过上下文窗口就会报错或"遗忘"早期指令 | 通过裁剪、滚动摘要、向量/键值按需召回控制 Token 成本 |
| **写入方式** | 机械记录每一条消息 | 选择性写入、去重更新（Upsert）、甚至支持遗忘/过期（TTL） |

> 一句话记忆：**Conversation History 是 Agent 的"原始录像带"，而 Agent Memory 是 Agent 整理后的"笔记本 + 工作台"。**

---

### 2. 短期记忆（Short-Term Memory）与长期记忆（Long-Term Memory）

借鉴认知科学和主流 Agent 架构（如 LangGraph / CoALA 论文），Agent Memory 通常拆分为两层：

1. **短期记忆（Short-Term / Working Memory）**
   - **定位**：当前这一次会话（`thread_id`）内的上下文窗口，包括用户最近几轮提问、中间思考结果、工具调用参数和返回结果。
   - **存储方式**：通常与会话状态绑定（如内存、Redis、LangGraph Checkpointer）。
   - **核心挑战**：LLM 的上下文窗口有限，且输入 Token 越多，**延迟越高、费用越贵、注意力越分散（Lost in the Middle）**。

2. **长期记忆（Long-Term Memory）**
   - **定位**：跨会话、跨天依然有效的持久化知识，通常按 `user_id` 或 `namespace` 隔离。
   - **常见三类细分**：
     - **语义记忆（Semantic Memory）**：关于用户或领域的稳定事实，例如"用户研究方向是 EEG Semantic Decoding"、"用户偏好 Markdown 表格对比"。
     - **情景记忆（Episodic Memory）**：过去成功或失败的任务案例，例如"上次调研脑机接口论文时，用 arXiv + Semantic Scholar 组合召回效果最好"。
     - **程序性记忆（Procedural Memory）**：沉淀下来的操作指令、Prompt 模板或系统规则。
   - **存储方式**：键值存储（JSON / PostgreSQL / Redis）或向量数据库（Embedding + 相似度检索）。

```python
# 概念示例：长期记忆与短期记忆协同拼装 Prompt
from dataclasses import dataclass, field


@dataclass
class MemoryContext:
    system_prompt: str
    long_term_facts: list[str] = field(default_factory=list)
    running_summary: str = ""
    recent_messages: list[dict[str, str]] = field(default_factory=list)

    def build_messages(self) -> list[dict[str, str]]:
        """把长期记忆 + 历史摘要 + 近期短期消息组装成发给 LLM 的最终消息列表。"""
        system_parts = [self.system_prompt]
        if self.long_term_facts:
            facts_block = "\n".join(f"- {fact}" for fact in self.long_term_facts)
            system_parts.append(f"【已知用户长期偏好与背景】\n{facts_block}")
        if self.running_summary:
            system_parts.append(f"【此前对话摘要】\n{self.running_summary}")

        return [{"role": "system", "content": "\n\n".join(system_parts)}, *self.recent_messages]
```

---

### 3. 上下文窗口管理与三种主流裁剪策略

当会话越来越长，必须对短期记忆做**窗口治理（Context Window Management）**，常见有三种策略（实际工程中往往组合使用）：

1. **滑动窗口裁剪（Sliding Window / Token Budget Trimming）**
   - 始终保留 `system` 消息，从最新一条消息往前累加 Token 数，超出 `max_tokens` 的早期消息直接丢弃。
   - **优点**：实现简单、零额外 LLM 调用、延迟最低。
   - **缺点**：较早提到但仍重要的背景会彻底丢失。

2. **滚动摘要（Rolling Summary / Summarization）**
   - 当早期消息即将被裁掉时，触发一次轻量 LLM（或摘要函数）把"旧摘要 + 待裁剪消息"合并压缩成一段简短 `running_summary`，放到系统上下文中。
   - **优点**：兼顾 Token 成本与长期会话连贯性。
   - **缺点**：摘要可能丢失精确数字、代码片段或专有名词；会增加额外调用耗时。

3. **分层 + 工具结果压缩（Tool Output Pruning）**
   - 在 Research Agent 中，一次搜索或 RAG 工具返回可能高达 3,000–8,000 Token。
   - 常见工程优化：只保留完整原文在外部存储（按 `artifact_id` 索引），在历史消息中只保留精简版摘要或最近 1~2 轮的工具原始输出。

---

### 4. 裁剪时最致命的工程细节：消息结构完整性

在支持 Function Calling / Tool Use 的 Agent 中，消息序列往往是这样的：

```text
[system]
[user]          "帮我查 EEG 解码最新综述"
[assistant]     tool_calls=[{"id": "call_1", "name": "search", ...}]
[tool]          tool_call_id="call_1", content="搜索结果..."
[assistant]     "根据搜索结果，2025年主要进展如下..."
[user]          "再对比一下前两篇论文的方法"
```

如果你机械地按条数或按单条 Token 从中间截断，可能会出现：
- 裁掉了 `assistant(tool_calls)`，却留下了孤立的 `tool(tool_call_id="call_1")`；
- 或者留下了 `assistant(tool_calls)`，却把紧随其后的 `tool` 返回裁掉了。

**后果**：绝大多数 LLM API（OpenAI / Anthropic / Gemini 兼容接口）会直接返回 **400 Bad Request**！

**正确做法**：把**原子消息组（Message Group）**作为裁剪单位：
- 普通的 `user` 或无 `tool_calls` 的 `assistant` 自成一组；
- 带 `tool_calls` 的 `assistant` 必须与紧跟其后的所有对应 `tool` 响应绑定为同一个不可分割的组，要么一起保留，要么一起裁剪。

```python
# 概念示例：识别不可分割的消息组（原子单元）
def group_atomic_messages(messages: list[dict]) -> list[list[dict]]:
    """将 assistant(tool_calls) 与其紧随的 tool 结果打包为原子组，避免裁剪时拆散。"""
    groups: list[list[dict]] = []
    idx = 0
    while idx < len(messages):
        msg = messages[idx]
        if msg.get("role") == "assistant" and msg.get("tool_calls"):
            group = [msg]
            idx += 1
            while idx < len(messages) and messages[idx].get("role") == "tool":
                group.append(messages[idx])
                idx += 1
            groups.append(group)
        else:
            groups.append([msg])
            idx += 1
    return groups
```

---

## 三、动手练习说明

请打开本目录下的脚手架文件：[memory_manager.py](./memory_manager.py)，完成其中的所有 `# TODO:`。

### 练习目标
实现一个可独立运行、可复用于 Research Agent 的轻量级 `MemoryManager`，涵盖：
1. **Token 估算器 (`estimate_tokens`)**：在无外部依赖时使用中英文混合启发式估算（或可选对接 `tiktoken`），计算单条消息及消息列表的 Token 占用。
2. **短期对话历史管理 (`ShortTermMemory`)**：
   - 支持按 `session_id` 追加消息（`user`、`assistant`、含 `tool_calls` 的 `assistant`、`tool`）；
   - 支持持久化保存到 JSON 文件并从磁盘重新加载（模拟进程重启）；
   - 实现 `get_context_messages(max_tokens)`：始终保留 System Prompt，按原子消息组从新到旧装入 Token 预算，确保不会产生孤立的 `tool` 消息；
   - 实现 `trim_and_summarize(max_tokens, summarizer)`：对超出窗口被裁掉的早期消息生成滚动摘要并保存。
3. **长期记忆存储 (`LongTermMemory`)**：
   - 按 `user_id` + `key` 持久化保存用户偏好/研究背景（支持 `remember` / `recall` / `search` 关键词召回）；
   - 相同 `key` 再次写入时应更新（Upsert）而非无限重复追加。
4. **统一门面 (`AgentMemoryFacade`)**：
   - 将 System Prompt、长期记忆召回结果、滚动摘要与裁剪后的短期消息组装为可直接传入 LLM API 的 `messages` 列表。

### 边界条件要求
- 空会话调用 `get_context_messages()` 时仅返回 System Prompt（若有）。
- 单条最新 `user` 消息本身就大于 `max_tokens` 时，不要死循环，也不应静默丢光用户最新问题（应按策略截断或至少保留最新一条并记录告警）。
- 存在 `assistant(tool_calls)` + 多条并行 `tool` 响应时，裁剪边界绝不能拆散该消息组。

### 运行与验证
```bash
python memory_manager.py
```
当你完成全部 TODO 后，脚本自带的自检测试将依次验证持久化、Token 预算裁剪、工具消息组保护、滚动摘要与长期记忆跨会话召回。

---

## 四、常见坑与排错指南

1. **坑 1：把所有历史消息直接丢进 Prompt，导致费用暴涨或触发 `context_length_exceeded`**
   - **现象**：前 3 轮对话很正常，第 10 轮突然报 400 错误，或单次响应耗时超过 15 秒。
   - **排查与修复**：每次调用 LLM 前打印 `estimated_tokens` 与消息条数；严格设置 `input_token_budget`（例如模型上限 128k 时，业务侧仍建议将对话历史预算控制在 4k–16k，为 RAG 文档和模型输出留出空间）。

2. **坑 2：裁剪破坏 `tool_calls` 与 `tool` 消息的配对**
   - **现象**：OpenAI 兼容接口报错 `An assistant message with 'tool_calls' must be followed by tool messages responding to each 'tool_call_id'`。
   - **排查与修复**：严禁简单用 `messages[-10:]` 切片！务必使用"原子消息组"裁剪，或者裁剪后检查第一条非 `system` 消息不能是 `role == "tool"`。

3. **坑 3：中英文 Token 估算严重偏差**
   - **现象**：按 `len(text) // 4` 估算中文文本，导致实际 Token 是估算值的 2~3 倍，线上依然超窗。
   - **排查与修复**：英文平均约 4 字符 ≈ 1 token，而中文汉字通常 1 个字 ≈ 1~1.5 token。无 `tiktoken` 时应区分 ASCII 与非 ASCII 字符分别估算，并预留 10%~15% 安全余量。

4. **坑 4：长期记忆只增不改，造成"自相矛盾的画像"**
   - **现象**：用户第 1 天说"用中文写报告"，第 5 天说"改用英文"，长期记忆里同时存在两条冲突记录，模型开始左右摇摆。
   - **排查与修复**：为结构化偏好分配规范的 `key`（如 `output_language`），写入时做 Upsert 覆盖并记录 `updated_at` 时间戳。

---

## 五、自测问答（不看资料能讲出来才算过）

1. **面试高频题**：请解释 Agent Memory 和普通聊天历史（Conversation History）的区别。在 Research Agent 中，哪些信息适合放短期记忆，哪些适合放长期记忆？
2. 为什么在包含工具调用的 Agent 中不能直接用 `messages[-N:]` 做历史裁剪？应该如何设计裁剪逻辑？
3. 滑动窗口裁剪与滚动摘要各有什么优缺点？如果一个研究任务需要引用 5 轮前工具查到的精确论文年份和 DOI，仅靠滚动摘要会有什么风险？
4. 如果你是后端工程师，会如何设计一个多用户场景下的长期记忆存储结构，确保用户 A 的记忆绝对不会串到用户 B 的会话中？

---

## 六、延伸阅读

- LangGraph Memory 概念与实战：https://docs.langchain.com/oss/python/langgraph/add-memory
- LangChain `trim_messages` 文档：https://python.langchain.com/docs/how_to/trim_messages/
- OpenAI `tiktoken` 官方仓库：https://github.com/openai/tiktoken
- CoALA 论文（Cognitive Architectures for Language Agents，了解短期/语义/情景/程序性记忆分类）：https://arxiv.org/abs/2309.02427
