# Day 24｜12 月 28 日：LLM 核心原理与独立 LLMClient 封装

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 36｜12 月 28 日：LLM 基础原理

> **阶段**：第三阶段 — LLM 应用开发（第 6 周 Day 1）  
> **日期**：2026 年 12 月 28 日  
> **当天应掌握**：
> - 理解 Token 和上下文窗口（Context Window）
> - 能解释 LLM API 的基本调用流程

---

## 一、今日时间安排

| 时间段 | 学习/任务内容 |
|---|---|
| 09:00–10:00 | Token、Context Window、Transformer 基本概念 |
| 10:15–12:15 | Prompt、Completion、Temperature、Max Tokens、模型输入输出 |
| 14:00–14:45 | 使用兼容 OpenAI 格式的模型 API 完成简单对话（完成 `exercise.py`） |
| 14:45–15:15 | 总结 LLM 应用基本架构并记录到 `notes.md` |

---

## 二、核心知识精讲

### 1. Token：LLM 眼中的最小文本单位

大语言模型**并不是按“字符”或“汉字”阅读文本的**，而是先通过分词器（Tokenizer，常见算法为 BPE — Byte Pair Encoding）把文本切分成一个个 **Token**，再把每个 Token 映射成词表中的整数 ID。

- 英文中，1 个 Token 大约对应 0.75 个英文单词（常见词可能是 1 个 Token，生僻词会被拆成多个子词）。
- 中文中，1 个汉字通常占用 1～2 个 Token（不同模型的词表差异较大，中文优化较好的模型如 DeepSeek / Qwen 的中文压缩率更高）。
- **工程意义**：
  1. **计费单位**：API 几乎全部按 `prompt_tokens`（输入）+ `completion_tokens`（输出）分别计费，通常输出 Token 单价高于输入 Token。
  2. **延迟决定因素**：生成是逐 Token 自回归（Autoregressive）进行的，输出 Token 越多，总耗时越长。
  3. **容量限制**：输入 + 输出的总 Token 数不能超过模型的上下文窗口。

```python
# 概念演示：使用 tiktoken 查看文本如何被切分为 Token ID
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")
for text in ["Hello, AI Agent!", "大语言模型应用开发", '{"title": "EEG Decoding"}']:
    token_ids = enc.encode(text)
    print(f"{text!r} -> {len(token_ids)} tokens -> IDs={token_ids}")
```

### 2. Context Window（上下文窗口）

**Context Window** 是模型在**单次 API 请求**中能够同时“看到”的最大 Token 总数（包含 System Prompt、历史对话、检索到的参考文档、用户输入，以及模型本次将要生成的输出）。

- **关键误解澄清**：LLM API 本身是**无状态（Stateless）**的！模型并不会“记住”你上一轮说过什么。所谓“多轮对话”，其实是**你的应用后端把历史消息列表打包在一起，每一次请求都重新发给模型**。
- 当对话越来越长或塞入太多论文全文时：
  - 超出 Context Window 会直接报错（`context_length_exceeded`）。
  - 即使未超限，过长的上下文也会导致成本飙升、首字延迟变慢，以及“Lost in the Middle”（中间信息注意力衰减）现象。
- 因此，工程上必须学会**估算 Token、裁剪历史、或结合 RAG 只送入最相关片段**。

### 3. Transformer 基本概念（面向应用开发工程师）

作为应用与 Agent 工程师，无需手写底层矩阵乘法或预训练代码，但需要清晰理解以下核心机制，才能解释模型行为：

1. **Embedding（词嵌入）**：将离散的 Token ID 转换为高维连续向量，让语义相近的词在向量空间里距离更近。
2. **Self-Attention（自注意力机制）**：让序列中的每个 Token 都能动态计算与其他 Token 的关联权重（理解“代词指代谁”、“哪句话回答了哪个问题”）。这也是为什么上下文越长，计算量（传统注意力为 $O(n^2)$）和显存（KV Cache）开销越大。
3. **Next-Token Prediction（自回归预测）**：现代主流聊天大模型（GPT、DeepSeek、Qwen、Claude、Llama 等）大多采用 **Decoder-only Transformer** 架构。它的本质非常纯粹——给定前面的所有 Token，计算词表中下一个 Token 的概率分布，采样出一个 Token，拼接到末尾，循环往复，直到输出结束符（EOS）或达到 `max_tokens`。

### 4. Prompt、Completion 与核心生成参数

- **Prompt（输入提示）**：发送给模型的指令与上下文（在 Chat API 中表现为一个 `messages` 列表，包含 `system`、`user`、`assistant` 角色）。
- **Completion（模型补全/输出）**：模型根据 Prompt 续写生成的内容。
- **Temperature（温度，常见范围 `0.0 ~ 2.0`）**：
  - 控制采样概率分布的“平滑程度”。
  - `temperature = 0`（或极低如 `0.1`）：趋向确定性输出，每次挑选概率最高的 Token。适合**信息抽取、JSON 结构化输出、代码生成、事实问答**。
  - `temperature = 0.7 ~ 1.0`：保留多样性与创造力。适合**头脑风暴、文案改写、开放式对话**。
  - 过高（如 `> 1.5`）容易胡言乱语、破坏语法或格式。
- **Top-p（核采样，Nucleus Sampling）**：只从累计概率达到 `p`（例如 `0.9`）的最小候选词集合中采样。一般建议调节 `temperature` 或 `top_p` 其中之一即可，不要同时大幅调整。
- **Max Tokens（`max_tokens` / `max_completion_tokens`）**：限制单次请求模型**最多生成多少个输出 Token**。用于控制成本与响应时间；注意若设得太小，输出会被硬截断（此时 `finish_reason == "length"`，容易导致 JSON 截断损坏）。

### 5. LLM API 基本调用流程与最小应用架构

```text
用户请求 (User Input)
   │
   ▼
[应用后端 / FastAPI]
   ├── 1. 构造 Messages (System Prompt + 历史/上下文 + User Prompt)
   ├── 2. 校验长度与预算 (Token 估算 & Context Window 检查)
   ├── 3. HTTPS POST /v1/chat/completions (Bearer API Key + JSON Payload)
   ▼
[LLM 服务商网关] ──► Tokenizer ──► Transformer 推理 ──► Detokenizer
   │
   ▼
JSON 响应 (choices[0].message.content + finish_reason + usage)
   │
   ▼
[应用后端] ──► 解析/校验输出 + 记录 Token 用量与耗时 ──► 返回给用户
```

```python
# 概念演示：标准 OpenAI 兼容协议的最小调用结构（配置从环境变量读取）
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ["LLM_API_KEY"],
    base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1"),
)
resp = client.chat.completions.create(
    model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
    messages=[
        {"role": "system", "content": "你是一个简洁的技术助手。"},
        {"role": "user", "content": "用一句话解释什么是 Token。"},
    ],
    temperature=0.2,
    max_tokens=100,
)
print(resp.choices[0].message.content)
print("finish_reason:", resp.choices[0].finish_reason, "usage:", resp.usage)
```

---

## 三、动手练习说明

今日练习文件：
- 环境变量模板：[`.env.example`](./.env.example)
- 代码脚手架：[`exercise.py`](./exercise.py)

### 任务步骤

1. **准备配置**：复制 `.env.example` 为 `.env`（确保项目根目录的 `.gitignore` 已忽略 `.env`），填入你的 `LLM_API_KEY`、`LLM_BASE_URL` 和 `LLM_MODEL`（支持 OpenAI / DeepSeek / DashScope / SiliconFlow 等任意 OpenAI 兼容服务）。
2. **任务 1 — Token 计数与上下文窗口预算（`count_tokens` & `check_context_budget`）**：
   - 使用 `tiktoken` 计算中英文混合文本和 `messages` 列表的大致 Token 数量。
   - 判断 `input_tokens + max_output_tokens` 是否超出给定的 `context_window`，返回包含预算详情的字典（如剩余空间、是否超限）。
   - **边界情况**：空字符串、超长文本（超过窗口）、`max_output_tokens <= 0` 或大于窗口。
3. **任务 2 — 完成第一次 API 对话（`simple_chat`）**：
   - 使用 `openai.OpenAI` 客户端向兼容端点发送请求，支持传入 `prompt`、`system_prompt`、`temperature`、`max_tokens`。
   - 返回统一结构的字典：`content`、`model`、`finish_reason`、`prompt_tokens`、`completion_tokens`、`total_tokens`。
4. **任务 3 — 观察参数影响（`compare_temperatures`）**：
   - 用同一条开放性问题分别在 `temperature=0.0` 和 `temperature=1.0` 下各请求 2 次，打印对比结果，直观感受随机性与 `finish_reason`（再尝试将 `max_tokens=15`，观察输出被截断时 `finish_reason` 是否变为 `"length"`）。

运行方式：

```bash
python week05-llm-api-prompting/day24-llm-fundamentals-client/exercise.py
```

---

## 四、常见坑与排错指南

1. **把 API Key 写死在代码里并提交到 Git**
   - **症状**：密钥泄露、收到服务商安全警告或产生异常扣费。
   - **解决**：永远通过 `.env` + `python-dotenv`（或系统环境变量）读取；仓库里只提交 `.env.example` 占位文件。
2. **`base_url` 末尾路径配置错误导致 `404 Not Found`**
   - **症状**：调用兼容服务商（如 DeepSeek / 通义千问）时报错 `404`。
   - **解决**：OpenAI Python SDK 会自动在 `base_url` 后拼接 `/chat/completions`，因此 `base_url` 一般应到 `/v1` 为止（例如 `https://api.deepseek.com/v1` 或服务商文档指定的根路径），不要手动加上 `/chat/completions`。
3. **混淆 `max_tokens` 与上下文窗口**
   - **症状**：以为 `max_tokens=100` 是限制输入长度，或者把 `max_tokens` 设成和 `context_window` 一样大导致请求报 `400 Bad Request`。
   - **解决**：`max_tokens` 仅限制**输出长度**；请求合法前提是 `input_tokens + max_tokens <= context_window`（且不能超过该模型的最大单次输出上限，通常为 4K/8K/16K）。
4. **忽略 `finish_reason` 导致静默截断**
   - **症状**：模型回答说到一半突然没了，下游程序没报错却得到残缺内容。
   - **解决**：始终检查 `resp.choices[0].finish_reason`：正常结束是 `"stop"`，达到输出上限被截断是 `"length"`，触发内容审核是 `"content_filter"`。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 为什么同样字数的一段中文和英文，消耗的 Token 数往往不一样？Token 数直接影响哪三个工程指标？
2. 为什么说 LLM API 是“无状态”的？多轮对话系统在后端是如何实现“上下文记忆”的？
3. 如果你要做一个“从论文摘要中提取作者、数据集和指标的 JSON 工具”，`temperature` 和 `max_tokens` 应该怎么设置？为什么？
4. 当响应中的 `finish_reason` 为 `"length"` 时意味着什么？在生产系统中应该如何处理？
5. 请画出从“用户输入”到“后端返回结果”的 LLM 应用最小调用流程图，并标出最容易出故障的环节。

---

## 六、延伸阅读

- [Hugging Face LLM Course - How do Transformers work?](https://huggingface.co/learn/llm-course/chapter1/4)
- [OpenAI Tokenizer 在线可视化工具](https://platform.openai.com/tokenizer)
- [OpenAI Chat Completions API 参考](https://platform.openai.com/docs/api-reference/chat)
- [tiktoken GitHub 仓库](https://github.com/openai/tiktoken)

---

## 模块 2：Day 37｜12 月 29 日：LLM API 调用

> **阶段**：第三阶段 — LLM 应用开发（第 6 周 Day 2）  
> **日期**：2026 年 12 月 29 日  
> **当天应掌握**：
> - 能从 Python 规范地调用 LLM 模型
> - 能稳定解析模型响应与元数据，并封装独立的 `LLMClient`

---

## 一、今日时间安排

| 时间段 | 学习/任务内容 |
|---|---|
| 09:00–10:00 | API Key、Authentication（Bearer Token 鉴权）、Chat Completion 协议结构 |
| 10:15–12:15 | Python SDK（`openai` 同步/异步客户端）、常用请求参数、响应对象解析 |
| 14:00–14:45 | 编写独立可复用的 `LLMClient`（完成 `llm_client.py`） |
| 14:45–15:15 | 测试不同模型参数（`temperature`、`top_p`、`max_tokens`、`stop` 等），记录实验观察 |

---

## 二、核心知识精讲

### 1. API Key 与 Authentication（身份鉴权）

LLM 服务本质上是标准的 RESTful HTTPS API。客户端每次发起请求时，都在 HTTP 请求头中携带 **Bearer Token**：

```http
POST /v1/chat/completions HTTP/1.1
Host: api.openai.com
Authorization: Bearer sk-xxxxxxxxxxxx
Content-Type: application/json
```

工程安全规范：
- **配置与代码分离**：使用环境变量（`LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL`）注入凭证，并通过专门的 `LLMConfig`（`dataclass` 或 Pydantic `BaseSettings`）加载与校验。
- **日志脱敏**：打印配置或调试日志时，**绝对不要打印完整的 API Key**（最多只保留前 4 位和后 4 位用于排查）。
- **连接复用**：不要每次调用都重新 `OpenAI(...)` 实例化——`OpenAI` 底层基于 `httpx.Client`，维护了 TCP 连接池；复用同一个客户端实例可以显著降低 TLS 握手开销。

### 2. Chat Completion 协议与核心请求参数

标准请求体（JSON Payload）的核心字段：

| 参数 | 类型 | 说明 | 常见取值 |
|---|---|---|---|
| `model` | `str` | 目标模型 ID | `gpt-4o-mini`、`deepseek-chat`、`qwen-plus` |
| `messages` | `list[dict]` | 按顺序排列的对话消息列表 | `[{"role": "system", ...}, {"role": "user", ...}]` |
| `temperature` | `float` | 控制输出随机性 | 任务型 `0.0~0.3`；创作型 `0.7~1.0` |
| `top_p` | `float` | 核采样概率阈值（建议与 `temperature` 二选一调节） | 默认 `1.0` |
| `max_tokens` | `int` | 最大输出 Token 数 | 依业务场景设置（如 `512`、`2048`） |
| `stop` | `str \| list[str]` | 停止序列，模型生成到该字符串立即终止 | 如 `["\n---"]` |
| `seed` | `int` | 随机种子（尽力提升可复现性，非 100% 保证） | 测试/评测时可固定为 `42` |
| `timeout` | `float` | 单次请求超时时间（秒） | 建议显式设置，如 `30.0` 或 `60.0` |

### 3. 响应对象解析（Response Parsing）

OpenAI Python SDK 返回的是强类型 Pydantic 对象（`ChatCompletion`），核心字段路径如下：

```python
# 概念演示：标准响应对象的关键信息提取
# raw_resp: openai.types.chat.ChatCompletion
choice = raw_resp.choices[0]
text = choice.message.content or ""          # 注意：工具调用或过滤时可能为 None
finish_reason = choice.finish_reason         # "stop" | "length" | "tool_calls" | "content_filter"
usage = raw_resp.usage                       # prompt_tokens / completion_tokens / total_tokens
request_id = getattr(raw_resp, "id", None)   # 便于线上排错追踪
```

### 4. 为什么要封装独立的 `LLMClient`？（面试高频设计题）

如果业务代码（比如 FastAPI 路由、论文摘要模块、Agent 规划器）到处直接写 `openai.OpenAI().chat.completions.create(...)`，很快就会陷入维护灾难：

1. **厂商解耦**：将来从 OpenAI 切换到 DeepSeek / Qwen，只需修改配置或 `LLMClient` 一处，业务层零改动。
2. **返回结构统一**：屏蔽 SDK 原始嵌套对象 `resp.choices[0].message.content`，对外返回项目自定义的 `LLMResponse` 数据类（自带耗时 `latency_ms`、Token 统计、模型名）。
3. **横切能力集中治理**：超时控制、自动重试（Day 40）、结构化日志、成本统计、Mock 单测（Day 42）全都可以收敛在 `LLMClient` 内部。
4. **演进友好**：本周用于文本对话和 JSON 抽取，第 7 周无缝扩展 `tools`（Function Calling），第 8 周接入 RAG，第 10 周直接注入 LangGraph 节点。

```python
# 概念演示：用 dataclass 定义清晰的内部响应契约
from dataclasses import dataclass

@dataclass(slots=True)
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
```

---

## 三、动手练习说明

今日练习文件：[`llm_client.py`](./llm_client.py)

### 核心需求

设计并实现一个生产风格、零业务耦合的 `LLMClient` 模块：

1. **配置类 `LLMConfig`（`@dataclass`）**：
   - 字段：`api_key: str`、`base_url: str`、`model: str`、`timeout: float = 30.0`、`default_temperature: float = 0.2`、`default_max_tokens: int = 1024`。
   - 提供类方法 `from_env()`：自动从环境变量加载配置，缺少 `LLM_API_KEY` 时抛出清晰的 `ValueError`。
   - 提供 `masked_api_key()` 方法用于安全打印（例如只保留前 4 位和后 4 位，中间用 `****` 遮蔽）。
2. **统一响应结构 `LLMResponse`（`@dataclass`）**：
   - 包含：`content: str`、`model: str`、`finish_reason: str | None`、`prompt_tokens: int`、`completion_tokens: int`、`total_tokens: int`、`latency_ms: float`、`response_id: str | None`。
3. **核心客户端类 `LLMClient`**：
   - `__init__(self, config: LLMConfig)`: 初始化并复用单个 `openai.OpenAI` 实例（传入 `api_key`、`base_url`、`timeout`）。
   - `chat(self, messages: list[dict[str, str]], *, model=None, temperature=None, max_tokens=None, top_p=None, stop=None, extra_params=None) -> LLMResponse`:
     - 验证 `messages` 非空且每条消息包含 `role` 和 `content`。
     - 使用 `time.perf_counter()` 精确计算单次调用耗时 `latency_ms`。
     - 仅把非 `None` 的可选参数传给 SDK，并把原始响应解析为 `LLMResponse`。
   - `ask(self, prompt: str, system_prompt: str | None = None, **kwargs) -> LLMResponse`:
     - 便捷单轮问答封装，内部构造 `messages` 后委托给 `self.chat(...)`。
4. **参数对比实验函数 `run_parameter_experiments(client: LLMClient)`**：
   - 使用固定提示词测试不同组合：`temperature`（`0.0` vs `0.9`）、`max_tokens`（`30` vs `200`）、`stop` 停止词（如遇到 `"3."` 停止），打印每组的输出片段、`finish_reason`、`total_tokens` 和 `latency_ms`。

### 边界情况检查

- `messages` 为空列表 `[]` → 应抛出 `ValueError`。
- `resp.choices` 为空或 `message.content` 为 `None` → 妥善处理，避免 `AttributeError` 或返回 `None`。
- `resp.usage` 在部分第三方兼容服务商下可能为空 → 默认回退为 `0`。

---

## 四、常见坑与排错指南

1. **在函数内部每次调用都新建 `OpenAI()` 客户端**
   - **后果**：无法复用底层 HTTP 连接池，高并发下容易出现连接数暴涨（`Too many open files`）或额外握手延迟。
   - **解决**：在 `LLMClient.__init__` 中初始化一次 `self._client = OpenAI(...)`，整个应用生命周期复用。
2. **把 `None` 值直接传给 SDK 可选参数**
   - **后果**：某些 OpenAI 兼容服务商（非官方实现）对 `"stop": null` 或 `"top_p": null` 校验不兼容，直接返回 `400 Bad Request`。
   - **解决**：构造请求参数字典 `payload`，只在参数不为 `None` 时才放入 `payload`，再使用 `**payload` 传参。
3. **误用 `time.time()` 测耗时**
   - **后果**：系统时间同步（NTP 跳变）会导致耗时出现负数或漂移。
   - **解决**：测量代码或 API 耗时始终使用单调时钟 `time.perf_counter()`。
4. **把多轮对话历史直接存成 `LLMClient` 的实例属性**
   - **后果**：当该 `LLMClient` 被 FastAPI 多个用户共享时，A 用户的对话历史会串到 B 用户那里（严重的并发串话 Bug！）。
   - **解决**：`LLMClient` 必须保持**无状态**，对话历史（Session Memory）应该由上层业务按 `session_id` 单独管理并作为参数传入 `messages`。

---

## 五、自测问答（不看资料能讲出来才算过）

1. HTTP 层面上，OpenAI 兼容 API 是通过什么方式完成身份认证的？如果收到 `401 Unauthorized` 通常有哪几种原因？
2. 为什么说封装独立 `LLMClient` 时，客户端本身不应该保存用户的对话历史（`self.history`）？
3. 在调用 Chat Completions 接口时，`messages` 数组中的 `system`、`user`、`assistant` 三种角色各自承担什么作用？
4. 为什么同时调整 `temperature` 和 `top_p` 通常是不推荐的做法？
5. 如何衡量和记录一次 LLM API 调用的端到端延迟与 Token 消耗？这些数据在生产系统中有什么用途？

---

## 六、延伸阅读

- [OpenAI Python SDK 官方仓库与用法示例](https://github.com/openai/openai-python)
- [OpenAI Chat Completions Create 参数完整文档](https://platform.openai.com/docs/api-reference/chat/create)
- [Python `dataclasses` 官方文档](https://docs.python.org/3/library/dataclasses.html)
