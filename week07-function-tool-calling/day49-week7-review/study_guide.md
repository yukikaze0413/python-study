# Day 49｜1 月 10 日：第七周验收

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
   - **修复**：在 `test_tool_assistant.py` 顶部通过 `Path(__file__).resolve().parent.parent` 显式把 `day47-search-file-tools` 和 `day48-tool-using-assistant` 加入 `sys.path`（脚手架已为你预置）。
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
