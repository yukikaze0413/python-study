# Research Agent — An LLM-powered Research Assistant

> **TODO**：将本模板中的所有 `[TODO: ...]` 替换为你的真实项目信息、架构图、截图与实测数据，然后复制到项目根目录作为正式 `README.md`。

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)
![LangGraph](https://img.shields.io/badge/LangGraph-Agent_Workflow-orange.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)

**Research Agent** 是一个面向科研与技术调研场景的多步骤 LLM Agent 后端系统。输入一个复杂研究主题（例如：*“帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展”*），系统会自动拆解研究计划、并行/顺序调用外部搜索与 MCP 工具、检索本地学术论文向量知识库、核验引用溯源并生成带规范参考文献的结构化研究报告，同时支持任务状态持久化、中断任务断点恢复与全链路成本/延迟可观测性。

---

## 一、核心工程亮点（Why Not a Thin LLM Wrapper?）

- **多步状态机工作流（LangGraph）**：Planner 拆解结构化子任务 -> Executor 带超时/指数退避重试/备选工具降级执行 -> Synthesizer 证据综合与引用校验，内置最大步数与连续失败熔断守卫。
- **可追溯学术 RAG 与防幻觉引用**：支持章节感知的论文 PDF 切分与元数据保留，结合混合检索与三级后置引用核验器（识别幻觉编号、无依据数值声明与张冠李戴）。
- **任务持久化与断点恢复（PostgreSQL + Redis）**：完整保存用户任务、每步执行证据与最终报告；任务中途因异常中断后，可跳过已完成步骤从断点无缝续跑。
- **多工具与 MCP 集成**：统一工具注册表集成 `[TODO: 填写你的 3+ 个工具，如 local_rag / arxiv_search / web_search / mcp_paper_tool]`。
- **可观测性与量化评估（Langfuse + Eval Suite）**：自动追踪每次调研的 Trace、P50/P95 延迟与 Token 成本，并在 `30+` 研究任务数据集上完成系统化评测。

---

## 二、系统架构图

> **TODO**：粘贴你在 Day 85 完成的 Mermaid 系统分层架构图。

```mermaid
flowchart TB
    User["User / Client"] --> API["FastAPI REST API"]
    API --> Service["Task Service"]
    Service --> Graph["LangGraph Agent (Planner -> Executor -> Synthesizer)"]
    Graph --> RAG["Local Paper RAG (Embedding + Vector Search)"]
    Graph --> Tools["External Tools & MCP Servers"]
    Service --> PG[("PostgreSQL (Tasks / Steps / Reports / Checkpoints)")]
    Service --> Redis[("Redis (Cache & Task Lock)")]
    Graph --> Langfuse["Langfuse (Tracing / Cost / Latency)"]
```

---

## 三、技术栈总览

| 模块 | 选型技术 | 用途说明 |
|---|---|---|
| 后端框架 | Python 3.11 + FastAPI + Pydantic v2 | 异步 API、强类型校验与统一配置管理 |
| Agent 编排 | LangGraph + Function Calling | 有状态多步规划、工具调用与条件路由 |
| 知识库检索 | Embedding + Vector Search（+ BM25） | 本地论文切分、混合检索与引用溯源 |
| 数据与缓存 | PostgreSQL + Redis | 任务/步骤/报告持久化、断点恢复与缓存 |
| 外部工具协议 | MCP (Model Context Protocol) | 标准化接入外部科研与检索工具 |
| 可观测与评估 | Langfuse + 自定义 Eval 脚本 | Trace 链路追踪、RAG 引用指标与成本统计 |
| 测试与部署 | pytest + Docker Compose + Linux VPS | 自动化测试与一键容器化部署 |

---

## 四、效果演示（EEG Semantic Decoding 案例）

### 示例输入
> 帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展。

### 报告输出节选（TODO：替换为你的真实运行输出）
```markdown
# 基于预训练语言模型的 EEG Semantic Decoding 研究进展

## 1. 研究背景与核心范式
- 早期开放词表脑电到文本解码（EEG-to-Text）通过将词级 EEG 特征对齐到预训练 BART 模型，在 ZuCo 数据集上取得了 40.1% BLEU-1 [S1]。
- DeWave 进一步提出离散编码本（Discrete Codex），摆脱了对眼动注视对齐的强依赖，在原始脑电序列上实现端到端语义翻译 [S2]。

## 参考文献（References）
- **[S1]** Wang et al. (2022), *Open Vocabulary EEG-to-Text Decoding...* (`local_rag` | AAAI 2022, p.4)
- **[S2]** Duan et al. (2023), *DeWave: Discrete EEG Waves Encoding...* (`arxiv` | NeurIPS 2023, p.6)
```

### 运行截图（TODO：补充真实截图并提交到 `docs/images/`）
- **API 交互文档（Swagger UI）**：`![Swagger UI](./docs/images/swagger.png)`
- **Langfuse 链路追踪与成本面板**：`![Langfuse Trace](./docs/images/langfuse_trace.png)`
- **Docker Compose 运行状态**：`![Docker Services](./docs/images/docker_ps.png)`

---

## 五、快速启动（Quick Start）

### 方式一：Docker Compose 一键启动（推荐）

```bash
# 1. 克隆仓库
git clone https://github.com/<your-username>/research-agent.git
cd research-agent

# 2. 配置环境变量（填入你的 LLM API Key 等配置）
cp .env.example .env

# 3. 启动 API、PostgreSQL、Redis 服务
docker compose up -d --build

# 4. 检查健康状态
curl http://localhost:8000/health
```

### 方式二：本地开发环境启动

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

---

## 六、API 使用说明

> **TODO**：核对你的实际路由前缀与字段名，确保每条 `curl` 都能直接复制运行成功。

### 1. 创建研究任务
```bash
curl -X POST http://localhost:8000/api/v1/research \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "demo_user",
    "topic": "帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展"
  }'
```

### 2. 查询任务执行状态与最终报告
```bash
curl http://localhost:8000/api/v1/research/<task_id>
```

### 3. 恢复中断任务
```bash
curl -X POST http://localhost:8000/api/v1/research/<task_id>/resume
```

---

## 七、评估报告与性能统计（TODO：填入你的实测数据）

在自建的 **`[TODO: >= 30]` 个研究任务测试集**上（涵盖 AI/NLP、脑机接口 EEG、系统工程等主题），系统评估结果如下：

| 评估维度 | 基线版本（优化前） | 最终版本（优化后） | 备注 |
|---|---|---|---|
| 测试任务总数 | `[TODO]` | `[TODO: >= 30]` | 含多跳复杂综述题 |
| 端到端任务成功率 | `[TODO]%` | `[TODO]%` | 含工具降级场景 |
| 引用覆盖率（Citation Coverage） | `[TODO]%` | `[TODO]%` | 关键结论句带合法引用占比 |
| 幻觉引用率（Hallucinated Rate） | `[TODO]%` | `[TODO]%` | 经 Citation Verifier 拦截 |
| 平均端到端延迟（Avg / P95） | `[TODO]s` | `[TODO]s` | 统计自 Langfuse / DB |
| 单次调研平均 Token / 成本 | `[TODO]` | `[TODO] tokens / $0.0xx` | 按当前调用模型计费 |

---

## 八、自动化测试与项目结构

```bash
# 运行全部自动化测试（零外部 LLM Token 消耗）
pytest -v

# 代码静态质量检查
ruff check app/ tests/
```

```text
research-agent/
├── app/
│   ├── core/          # 统一配置、日志与异常
│   ├── api/           # FastAPI 路由与请求/响应 Schema
│   ├── services/      # 任务编排服务层
│   ├── agent/         # LangGraph Planner / Executor / Synthesizer
│   ├── rag/           # 论文切分、向量检索与引用校验器
│   ├── tools/         # 外部工具与 MCP 适配层
│   └── db/            # PostgreSQL 模型、仓储与 Redis 缓存
├── tests/             # API + 工作流 + 失败模式 pytest 套件
├── eval/              # 30+ 任务评测集与评估报告
├── docs/              # 架构文档与演示截图
├── docker-compose.yml
└── .env.example
```

---

## 九、后续优化规划（Roadmap）

- [ ] 支持 SSE 流式推送每步规划进度与工具调用状态到前端界面
- [ ] 引入更细粒度的跨论文对比表格自动生成能力
- [ ] 增加多用户配额与 Token 预算限流保护
