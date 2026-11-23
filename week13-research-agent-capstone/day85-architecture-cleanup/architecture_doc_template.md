# Research Agent 系统架构与模块职责蓝图（模板）

> **使用说明**：请根据你自己的 Research Agent 实际代码结构，补全以下架构图、职责表、数据流与技术债清单。完成后可直接将第 1、2 节同步到项目根目录的 `README.md`。

---

## 1. 系统分层架构图（Mermaid）

> **TODO**：补全下面 Mermaid 图中的缺失组件和中文连线说明，确保体现：FastAPI、Task Service、LangGraph（Planner / Executor / Synthesizer）、RAG Engine、至少 3 个 Tools/MCP、PostgreSQL、Redis、Langfuse。

```mermaid
flowchart TB
    Client["用户 / 前端 / Postman"] -->|"HTTP REST / SSE"| API["FastAPI API Layer"]
    API --> Service["Task Service（任务编排层）"]

    subgraph AgentCore["Agent Workflow (LangGraph)"]
        Planner["Planner Node（研究计划拆解）"]
        Executor["Executor Node（工具调度与证据收集）"]
        Synthesizer["Synthesizer Node（报告合成与引用校验）"]
        Planner --> Executor
        Executor -->|"TODO: 补充条件边（继续执行 / 重试 / 进入合成）"| Synthesizer
    end

    Service --> AgentCore
    %% TODO: 补充 Executor -> RAG Engine、Web Search、ArXiv、MCP Server 的连线
    %% TODO: 补充 Service / AgentCore -> PostgreSQL（任务与 Checkpointer 持久化）连线
    %% TODO: 补充 Service / RAG -> Redis（缓存与任务锁）连线
    %% TODO: 补充 AgentCore -> Langfuse（Trace / Token / 延迟上报）连线
```

---

## 2. 端到端核心时序图（以 EEG Semantic Decoding 调研为例）

> **示例查询**：*“帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展”*  
> **TODO**：补全从用户提交任务到返回带引用报告（以及中途失败后恢复）的完整交互顺序。

```mermaid
sequenceDiagram
    actor User as 用户
    participant API as FastAPI
    participant DB as PostgreSQL
    participant Graph as LangGraph Agent
    participant RAG as Local Paper RAG
    participant Tools as External Tools / MCP

    User->>API: POST /api/v1/research (topic="EEG Semantic Decoding...")
    API->>DB: 创建 Task (status=PENDING)
    API-->>User: 202 Accepted (task_id)
    %% TODO: 补充 Planner 生成子问题、Executor 调用 RAG 和外部工具、
    %% 每步写入 Checkpoint、Synthesizer 生成带引用报告、更新 status=COMPLETED 的流程
```

---

## 3. 核心模块职责边界表

> **TODO**：填写每个模块的职责，重点写清**禁止事项**（防止日后代码腐化与循环依赖）。

| 模块路径 | 核心职责（做什么） | 对外暴露接口 | 允许依赖的模块 | 禁止事项（绝不做什么） |
|---|---|---|---|---|
| `app/core/` | 统一配置、日志、自定义异常 | `get_settings()`, `AppError` | 仅标准库与第三方基础库 | 禁止导入任何业务模块（`api/agent/rag/db`） |
| `app/api/` | | | | |
| `app/services/` | | | | |
| `app/agent/` | | | | |
| `app/rag/` | | | | |
| `app/tools/` | | | | |
| `app/db/` | | | | |

---

## 4. 数据与状态流转设计

> **TODO**：简述以下 3 类核心数据分别存在哪里、生命周期是什么：

1. **任务元数据与最终报告**：存储在 `___`，关键表名：`___`
2. **LangGraph 执行中间状态（Checkpoint）**：存储在 `___`，用于支持 `___`
3. **热点检索结果 / 工具响应缓存**：存储在 `___`，TTL 策略：`___`

---

## 5. 当前项目架构债（Technical Debt）整改清单

> **TODO**：审查你前 12 周写的代码，至少记录 3 个真实存在的架构问题及今天完成的修复动作。

| 编号 | 发现的问题（文件与症状） | 风险说明 | 整改方案 | 状态 |
|---|---|---|---|---|
| 1 | 例如：`os.getenv()` 散落在多个文件 | 缺少启动期校验，易漏配 | 统一收敛到 `app/core/config.py` | [ ] |
| 2 | | | | [ ] |
| 3 | | | | [ ] |
