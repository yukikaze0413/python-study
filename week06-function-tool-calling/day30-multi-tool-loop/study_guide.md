# Day 30｜1 月 5 日：多轮工具调用循环（Agent Loop）

- **日期**：2027-01-06（周三）
- **所属阶段**：第 7 周 · Function Calling 与 Tool Calling
- **当天应掌握**：
  1. 能实现完整的**多轮工具调用循环（Tool Calling Loop）**，让 Agent 自主完成“思考 → 调工具 → 看结果 → 再调下一个工具 → 最终总结”的串联任务。
  2. 能正确处理**单轮并行调用（Parallel Tool Calls）**与**多轮串联调用（Sequential Tool Calls）**两种模式。
  3. 能设计健壮的循环终止条件（正常结束、`max_steps` 上限保护、兜底回复），彻底防止无限调用死循环和 API 账单爆炸。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 理解 Tool Calling Loop 的状态机模型、模型请求与工具返回的消息协议 |
| 10:15–12:15 | 2 小时 | 深入掌握多轮串联调用、并行工具调用、`ToolResult` 回填与终止条件设计 |
| 14:00–14:45 | 45 分钟 | 在 `agent_loop.py` 中实现支持多工具的 Agent 循环执行器 |
| 14:45–15:15 | 30 分钟 | 测试连续多步调用与 `max_steps` 触发场景，整理笔记并提交 Git |

---

## 核心知识精讲

### 1. 为什么单轮工具调用远远不够？

现实中的复杂任务往往需要**多个工具接力完成**。比如用户问：

> “先查一下我们项目文档里 Q1 的预算，再帮我算一下如果削减 15% 后还剩多少美元，最后按当前汇率换算成人民币。”

这至少需要 3 步串联：
1. **Step 1**：模型调用 `get_project_budget("Q1")` → 工具返回 `120000 USD`。
2. **Step 2**：模型拿到 `120000` 后，调用 `calculate("multiply", 120000, 0.85)` 和 `get_exchange_rate("USD", "CNY")`（甚至可以在同一轮里**并行**发起这两个调用！）。
3. **Step 3**：模型拿到 `102000` 和汇率 `7.25`，再调用 `calculate("multiply", 102000, 7.25)` → 返回 `739500`。
4. **Step 4**：模型不再发起 `tool_calls`，而是输出最终自然语言回答，循环结束。

这就是最经典的 **Agent Execution Loop（ReAct / Tool-Calling Loop）** 的工程本质。

### 2. Tool Calling Loop 的标准伪代码与状态流转

```text
初始化 messages = [system_msg, ..., user_msg]
循环 step = 1 .. max_steps:
  1. 调用 LLM(messages, tools) -> assistant_msg
  2. 将 assistant_msg 追加到 messages
  3. 如果 assistant_msg 没有 tool_calls:
       return 最终答案 (status="completed", steps=step)
  4. 否则，遍历 assistant_msg.tool_calls 中的每一个 tc:
       - 用 ToolRegistry.dispatch(tc.name, tc.arguments) 执行工具
       - 将 {"role": "tool", "tool_call_id": tc.id, "content": result.to_json()} 追加到 messages
       - 记录本步 trace（方便调试与排错）
循环结束仍未产出最终文本:
  -> 触发 max_steps 保护：返回降级提示或强制 tool_choice="none" 让模型做最终总结
```

下面是一个概念演示片段（注意它使用抽象接口，与今天的练习脚手架相互呼应）：

```python
def run_loop_concept(llm_call, registry, messages, max_steps: int = 5):
    """概念示例：标准多轮工具调用循环。"""
    for step in range(1, max_steps + 1):
        assistant_msg = llm_call(messages, tools=registry.get_openai_tools())
        messages.append(assistant_msg)

        tool_calls = assistant_msg.get("tool_calls") or []
        if not tool_calls:
            # 终止条件 1：模型不再请求工具，给出最终自然语言回复
            return assistant_msg.get("content", ""), step

        # 处理本轮可能返回的 1 个或多个并行 tool_calls
        for tc in tool_calls:
            result = registry.dispatch(
                tc["function"]["name"],
                tc["function"]["arguments"],
            )
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": result.to_json(),
                }
            )

    # 终止条件 2：达到最大步数上限，防止死循环
    return "已达到最大工具调用步数上限，任务已中止。", max_steps
```

### 3. 两种容易被忽略的细节

#### 细节 A：单轮并行工具调用（Parallel Tool Calls）
当用户问“北京和上海今天分别多少度？”时，现代模型（如 GPT-4o、DeepSeek、Qwen）会在**同一个 `assistant` 消息中返回两条 `tool_calls`**：
- `call_1`: `get_weather(city="北京")`
- `call_2`: `get_weather(city="上海")`

你的循环**必须一次性把 `call_1` 和 `call_2` 都执行完，并分别追加两条 `role="tool"` 消息**，之后才能发起下一次 LLM 请求。千万不要在 `for tc in tool_calls:` 循环里面去调用 LLM！

#### 细节 B：触发 `max_steps` 后的优雅降级
当 `step == max_steps` 但模型仍想继续调用工具时，业界常见有两种做法：
1. **直接截断返回**：返回 `finish_reason="max_steps_reached"` 和友好提示（推荐用于严格控制成本的场景）。
2. **强制总结一轮**：再调用一次 LLM，但设置 `tool_choice="none"`，并附加一条提示“工具调用次数已用完，请基于已有信息给出最佳总结”。

---

## 动手练习说明

请打开同目录下的 [`agent_loop.py`](./agent_loop.py)，独立补全所有 `# TODO` 区域：

### 任务目标
基于可插拔的 LLM 客户端接口（同时支持本地多步 Mock 和真实 OpenAI API）和工具注册表，实现一个健壮的 `AgentLoop` 执行引擎。

### 具体要求
1. **完善执行追踪结构 `StepRecord` 与 `AgentRunResult`**：
   - 记录每一轮调用了哪些工具、传入了什么参数、执行是否成功、耗时多少毫秒。
   - `AgentRunResult` 应包含 `final_answer`、`steps_used`、`finish_reason`（`"completed"` 或 `"max_steps_reached"`）、`trace` 以及更新后的 `messages`。
2. **实现 `AgentLoop.run(user_query: str) -> AgentRunResult`**：
   - 支持最多 `max_steps` 轮循环（默认 5）。
   - 每轮正确将 `assistant` 消息追加进 `messages`。
   - 若无 `tool_calls`，返回 `finish_reason="completed"`。
   - 若有 1 个或多个 `tool_calls`，逐个调用工具并将每条 `role="tool"` 结果（带正确的 `tool_call_id`）追加进 `messages`，同时记录 `StepRecord`。
   - 若达到 `max_steps` 仍未完成，返回 `finish_reason="max_steps_reached"`，不得抛出未捕获异常，更不能死循环。
3. **测试 3 个核心场景**：
   - **场景 1（连续串联调用）**：先查询商品价格（如 `get_product_price`），再查询会员折扣（如 `get_discount_rate`），最后用计算器算出折后总价。
   - **场景 2（单轮并行调用）**：一次查询两个商品价格并比较差价。
   - **场景 3（`max_steps` 截断保护）**：把 `max_steps=1` 传给多步任务，验证循环能否准确触发 `"max_steps_reached"`。

### 运行验证
```bash
python agent_loop.py
```

---

## 常见坑与排错指南

1. **在 `for tc in tool_calls:` 内部错误地嵌套了 LLM 调用**
   - **现象**：模型并行返回 2 个 tool_calls 时，程序只回了第一个 `tool_call_id` 就调 API，触发 OpenAI `400` 报错。
   - **修复**：`for tc in tool_calls:` 只负责执行工具并 `messages.append(tool_msg)`；循环结束后才进入下一轮 `for step` 调用 LLM。
2. **工具返回错误后，模型陷入“无限重试同一个错误参数”的死循环**
   - **现象**：模型连续 5 轮用一模一样的参数调用失败工具，浪费大量 Token。
   - **修复**：第一道防线是 `max_steps`；第二道防线是在错误信息中明确告诉模型“哪里错了、如何修正或改用什么工具”。
3. **`messages` 列表被多次 `run()` 意外共享污染**
   - **现象**：测试第二个独立问题时，受第一个问题的历史消息干扰。
   - **修复**：在单次无状态 `run()` 中初始化独立的 `messages` 列表；如果是多轮会话（Day 48），则显式维护并管理会话历史。
4. **忘记转换 SDK 对象为可序列化字典**
   - **现象**：直接把 OpenAI SDK 返回的 `ChatCompletionMessage` 对象放到自定义日志或序列化函数里报 `Object of type ChatCompletionMessage is not JSON serializable`。
   - **修复**：在适配器层统一把响应规范化为标准 `dict`（含 `role`、`content`、`tool_calls`），让 `AgentLoop` 核心逻辑完全解耦于具体 SDK！

---

## 自测问答（不看资料能讲出来才算过）

1. 在多轮工具调用循环中，循环何时正常退出？何时强制退出？
2. 什么是“并行工具调用（Parallel Tool Calls）”？它和“多轮串联调用”在 `messages` 序列上的形态有什么区别？
3. 为什么把 LLM 调用抽象成一个 `LLMClient` 协议/适配器，而不是把 `openai.OpenAI` 硬编码在 `AgentLoop` 里？
4. 如果某一步工具返回了非常长的文本（比如 5 万字网页内容），放进 `messages` 循环几轮后会发生什么问题？你有什么工程优化思路？

---

## 延伸阅读

- [OpenAI Parallel Function Calling 文档](https://platform.openai.com/docs/guides/function-calling#parallel-function-calling)
- [ReAct 论文解读：Synergizing Reasoning and Acting in Language Models](https://arxiv.org/abs/2210.03629)
- [Anthropic: Building Effective Agents](https://www.anthropic.com/research/building-effective-agents)
