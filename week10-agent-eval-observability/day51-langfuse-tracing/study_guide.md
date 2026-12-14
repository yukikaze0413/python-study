# Day 51｜2 月 3 日：Langfuse Trace 链路追踪接入

- **阶段**：第四阶段 · Agent 框架与工程化（第 11 周 · Day 4）
- **当天应掌握**：
  - 理解 LLM 可观测性（Observability）三大核心概念：**Trace**、**Span**、**Observation（含 Generation / Event）** 及其父子嵌套树形关系。
  - 能完成 **Langfuse** 接入配置，对 Research Agent 中的**模型调用（LLM Generation）**、**RAG 检索**与**工具调用（Tool Span）**进行埋点追踪。
  - 能在 Langfuse 控制台（或本地 Trace 树视图）中查看 Agent 完整执行链路，快速定位哪一步出错、为什么慢、输入输出是什么。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| **09:00–10:00** | 1 小时 | 学习 Langfuse 核心概念（Trace / Span / Observation / Score）与可观测性设计 |
| **10:00–10:15** | 15 分钟 | 休息 |
| **10:15–12:15** | 2 小时 | 配置 Langfuse（Cloud 或本地），完成 `tracing_lab.py`，记录模型调用与工具调用 |
| **12:15–14:00** | — | 午休 |
| **14:00–14:45** | 45 分钟 | 运行模拟与真实 Research Agent 任务，在 Langfuse UI 中排查执行链路与异常节点 |
| **14:45–15:15** | 30 分钟 | 总结可观测性对 Agent 工程排错的价值，记录 `notes.md` 并完成 Git Commit |

---

## 核心知识精讲

### 1. 为什么传统 `print()` / 普通日志搞不定复杂 Agent？

当一个 Research Agent 接收到用户问题后，可能会执行：
`Planner LLM → web_search Tool → rag_search Tool → Reranker → Synthesizer LLM → Citation Checker`

如果只用 `print()`，并发请求一多日志全混在一起，而且你很难看清：
- 第 3 步 Synthesizer 收到的完整 Prompt 到底长什么样？
- 是不是第 2 步 `rag_search` 返回了空列表导致后面全在胡说？
- 整个任务花了 18 秒，到底是谁占了 14 秒？

**分布式追踪（Tracing）** 把一次完整的 Agent 请求组织成一棵带精确时间戳、输入输出、Token 和状态的**调用树**。

### 2. Trace、Span、Observation 核心概念辨析（面试必考）

在 Langfuse（以及 OpenTelemetry 体系）中，层级关系如下：

```text
Trace: "research_agent_run" (代表一次完整的用户请求，绑定 user_id / session_id / tags)
├── Observation [Span]: "planner_node" (普通耗时操作节点)
│   └── Observation [Generation]: "planner_llm" (专门记录 LLM 调用：model, prompt, output, usage, cost)
├── Observation [Span]: "tool:rag_search" (工具调用节点：input=query, output=top_k_docs, level/status)
├── Observation [Span]: "tool:web_search" (外部搜索工具调用节点)
└── Observation [Generation]: "synthesizer_llm" (最终生成模型调用)
    └── Observation [Event]: "citation_warning" (无持续时间的瞬时事件，例如告警或重试触发)
```

总结三者关系：
1. **Trace（追踪）**：顶层容器，对应**一次完整的业务请求或 Agent 任务执行**。可以挂载 `user_id`、`session_id`、`metadata`、`tags` 和后续评估的 `Score`（把 Day 72/73 的分数写回 Trace！）。
2. **Observation（观测单元）**：Trace 内部的**所有子步骤统称**，在 Langfuse 中分为三种子类型：
   - **Span（跨度）**：有开始和结束时间的通用步骤（例如 RAG 检索、工具调用、LangGraph 节点、数据清洗）。Span 可以嵌套子 Span 或子 Generation。
   - **Generation（模型生成）**：专门用于记录 **LLM API 调用**的特殊 Observation，额外记录 `model`、`model_parameters`（temperature 等）、`input`（messages）、`output`、`usage_details`（input/output/total tokens）和耗时/成本。
   - **Event（事件）**：时间点记录（无时长），适合记录“触发降级”、“工具参数校验失败”等瞬时事件。

### 3. Langfuse 的两种常见接入方式

1. **装饰器 / 上下文管理器方式（推荐，业务侵入小）**：
   - 使用 `@observe()` 装饰函数（`as_type="generation"` 标记 LLM 调用，默认记录为 Span）。
   - 或使用 SDK 的 `start_as_current_observation(...)` / `start_as_current_span(...)` 上下文管理器包裹代码块。
2. **框架回调方式（LangGraph / LangChain 原生集成）**：
   - 在调用 LangGraph `graph.invoke(state, config={"callbacks": [langfuse_handler]})` 时传入 `CallbackHandler`，自动捕获每个 Graph Node 和模型调用。

> **重要工程习惯**：Langfuse SDK 默认在后台线程异步批量上报数据（避免拖慢主流程）。在短生命周期脚本（如 CLI / 评测脚本）退出前，**必须调用 `langfuse.flush()`**，否则最后几条 Trace 会来不及发出去就被进程杀掉！

### 4. 概念示例：结构化埋点思路（带异常捕获）

```python
import time
from contextlib import contextmanager


@contextmanager
def demo_span(name: str, input_data: dict):
    """演示 Span 生命周期：记录开始时间、异常状态和结束耗时。"""
    start = time.perf_counter()
    print(f"[SPAN START] {name} | input={input_data}")
    try:
        yield
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(f"[SPAN OK]    {name} | {elapsed_ms:.1f} ms")
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(f"[SPAN ERROR] {name} | {elapsed_ms:.1f} ms | err={exc}")
        raise


with demo_span("tool:rag_search", {"query": "DeWave discrete encoding", "top_k": 5}):
    time.sleep(0.03)
```

---

## 动手练习说明

本目录包含两个文件：

1. **`.env.example`**：
   - 复制为 `.env`（**千万不要把包含真实 Key 的 `.env` 提交到 Git！**），填入你的 `LANGFUSE_PUBLIC_KEY`、`LANGFUSE_SECRET_KEY`、`LANGFUSE_HOST`（Cloud 通常为 `https://cloud.langfuse.com` 或 `https://us.cloud.langfuse.com`，自托管为 `http://localhost:3000`）。
2. **`tracing_lab.py`**（Langfuse 埋点与链路追踪实验室脚手架）：
   - 采用**双模式设计**：
     - 如果环境未配置 Langfuse Key，自动以**本地结构化 Trace 树模式**运行并保存 `local_traces.json`，确保你无需外部账号也能先完成编码与调试；
     - 一旦安装了 `langfuse` 且配置了 `.env`，即刻同步上报真实 Trace / Span / Generation 到 Langfuse 面板！
   - **需要你实现的 TODO**：
     1. `TraceCollector.start_trace()` & `end_trace()`：初始化顶层 Trace（记录 `trace_id`, `name`, `user_id`, `session_id`, `tags`, `input`），并在结束时更新 `output` 和总耗时。
     2. `TraceCollector.span()`（上下文管理器）：记录 RAG 检索与工具调用（`tool:rag_search`、`tool:web_search`）的输入、输出、耗时、父子关系与异常状态（`level="ERROR"`）。
     3. `TraceCollector.generation()`（上下文管理器）：记录 LLM 调用的模型名、Prompt、回复文本、`prompt_tokens`、`completion_tokens` 和耗时。
     4. `TraceCollector.attach_score()`：将 Day 73 算出的 `faithfulness` / `relevance` 等评分挂载回指定 `trace_id`。
     5. `run_traced_research_agent()`：串联「Planner LLM → RAG 工具 Span → Web 搜索工具 Span（可模拟偶发失败以观察异常链路）→ Synthesizer LLM」，最后调用 `flush()` 并在终端打印缩进树形链路图。

---

## 常见坑与排错指南

1. **坑 1：脚本跑完了，Langfuse 网页上却空空如也！**
   - **原因 1**：脚本退出前忘了调用 `langfuse.flush()`，后台异步发送队列直接随主进程销毁。
   - **原因 2**：区域 Host 填错——注册的是美区（`https://us.cloud.langfuse.com`）却填了欧区默认地址（`https://cloud.langfuse.com`），导致 401 鉴权失败。
   - **解决**：脚本末尾务必 `flush()`，并在初始化后调用 `auth_check()` 校验密钥和 Host 是否匹配。
2. **坑 2：Langfuse SDK v2 与 v3 API 差异导致 `AttributeError`**
   - **原因**：网上旧博客常用 v2 的 `langfuse.trace(...)`，而 Langfuse Python SDK v3 全面转向基于 OpenTelemetry 的 `start_as_current_observation()` / `@observe()`。
   - **解决**：先用 `pip show langfuse` 确认当前版本，以当前版本官方文档为准（本脚手架使用清晰抽象层封装，方便适配任意版本）。
3. **坑 3：把敏感信息（API Key、用户隐私密码）原样写进了 Trace Metadata**
   - **解决**：在埋点封装层对敏感字段脱敏（masking），永远不要把完整的 `Authorization` 请求头塞进 Span Input。
4. **坑 4：工具抛异常后没有把异常写入 Span 就吞掉了**
   - **现象**：最终 Agent 输出空报告，但在 Trace 面板上每个节点都显示绿色 `OK`，根本看不出哪步出错。
   - **解决**：在 `span()` 上下文管理器的 `except` 分支里，显式标记 `level="ERROR"`、`status_message=str(exc)`，再按需决定重抛或优雅降级。

---

## 自测问答（不看资料能讲出来才算过）

1. 请画出一个包含 Planner、RAG 检索、外部搜索、最终生成四个步骤的 Agent 请求在 Langfuse 中的 Trace / Span / Generation 树形结构。
2. `Generation` 和普通 `Span` 有什么区别？为什么 LLM 调用一定要用 `Generation` 而不是普通 `Span`？
3. 为什么在本地 Python 脚本里使用 Langfuse 时必须在程序退出前执行 `flush()`？
4. 如果线上用户反馈“今天 Research Agent 变慢了且经常不引用论文”，你会如何利用 Langfuse 在 3 分钟内定位根因？

---

## 延伸阅读

- [Langfuse 官方文档：Tracing Overview（Trace / Observation / Span / Generation）](https://langfuse.com/docs/tracing)
- [Langfuse Python SDK 官方指南](https://langfuse.com/docs/sdk/python/sdk-v3)
- [Langfuse + LangGraph 集成指南](https://langfuse.com/docs/integrations/langchain/example-python-langgraph)
