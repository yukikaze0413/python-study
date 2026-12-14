# Day 59｜2 月 15 日：Capstone 项目架构整理与统一配置

> **日期**：2027.02.15  
> **所属阶段**：第 13 周 — Research Agent 项目完善  
> **当天应掌握**：能清楚解释项目各模块之间的关系，完成代码分层重构与配置统一管理，并输出系统架构图与更新后的项目 README。

---

## 一、时间安排（严格按时间盒推进）

| 时间段 | 核心任务 | 产出检查 |
|---|---|---|
| **09:00–10:00** | 复习项目整体架构；逐一检查 FastAPI、Agent、RAG、DB、Tools 模块职责边界与依赖方向 | 列出当前项目中“职责混乱/重复配置/循环导入”的问题清单 |
| **10:15–12:15** | 整理 FastAPI、Agent、RAG、数据库目录结构；使用 `pydantic-settings` 统一管理所有环境变量与配置 | 完成 `settings_template.py` 并落地到你的项目 `app/core/config.py` |
| **14:00–14:45** | 使用 Mermaid 绘制系统分层架构图与一次研究任务的端到端时序图 | 完成 `architecture_doc_template.md` 中的架构图与模块职责表 |
| **14:45–15:15** | 更新项目根 README 中的架构概览与目录说明；提交一次清晰的重构 Commit | `git commit -m "refactor: organize project architecture and unify settings"` |

---

## 二、核心知识精讲

### 1. 为什么 Capstone 整合第一天要做“架构整理”？

前 12 周我们分别做过 FastAPI 接口、PostgreSQL CRUD、RAG 检索、LangGraph 工作流、MCP 工具、Langfuse 监控。如果直接把这些脚本拼在一个大文件或混乱目录里，很快会出现以下典型“烂尾症”：
- **配置散落**：`os.getenv("OPENAI_API_KEY")` 写在 8 个文件里，某个文件忘了读 `.env` 或拼错了环境变量名，部署到 VPS 直接崩溃。
- **循环导入（Circular Import）**：`api/routes.py` 导入 `agent/graph.py`，`agent/graph.py` 又导入 `api/schemas.py`，Python 启动直接报 `ImportError`。
- **紧耦合难测试**：Agent 节点里直接写死 `psycopg.connect(...)` 和 `OpenAI()`，导致 Day 89 写 `pytest` 时无法 Mock 依赖。

### 2. Research Agent 推荐的分层架构（Clean Layered Architecture）

推荐将 **Research Agent** 按“**单向依赖原则**”划分为 5 层（上层只能依赖下层，绝不反向依赖）：

```text
research_agent/
├── app/
│   ├── main.py                # FastAPI 应用入口、lifespan 生命周期管理
│   ├── core/                  # 核心基础设施（无业务逻辑，供全局复用）
│   │   ├── config.py          # Pydantic Settings 统一配置
│   │   ├── logging.py         # 结构化日志配置
│   │   └── exceptions.py      # 自定义业务异常体系
│   ├── api/                   # 接口层（仅处理 HTTP 协议、参数校验、状态码）
│   │   ├── deps.py            # FastAPI Depends 依赖注入工厂
│   │   ├── schemas.py         # Request / Response Pydantic 模型
│   │   └── routes/
│   │       ├── health.py      # 健康检查 /health
│   │       └── research.py    # 创建任务、查询状态、恢复任务、获取报告
│   ├── services/              # 应用服务层（编排用例：创建任务 -> 触发 Agent -> 落库）
│   │   └── task_service.py
│   ├── agent/                 # Agent 工作流层（LangGraph 状态机）
│   │   ├── state.py           # TypedDict / Pydantic State 定义
│   │   ├── planner.py         # 任务拆解与计划生成
│   │   ├── executor.py        # 工具调用与子任务执行
│   │   ├── synthesizer.py     # 证据综合与带引用报告生成
│   │   └── graph.py           # StateGraph 编排与 Checkpointer 绑定
│   ├── rag/                   # 知识库检索层（PDF 切分、Embedding、混合检索、引用溯源）
│   │   ├── chunker.py
│   │   ├── retriever.py
│   │   └── citation.py
│   ├── tools/                 # 外部工具层（Web Search、ArXiv、MCP Client 封装）
│   │   ├── registry.py
│   │   └── mcp_adapter.py
│   └── db/                    # 数据持久层（PostgreSQL 模型、Repository、Redis 缓存）
│       ├── models.py
│       ├── session.py
│       └── repository.py
├── tests/                     # 自动化测试（对应 Day 89）
├── eval/                      # 评估脚本与 30+ 测试任务数据集
├── docker-compose.yml
├── Dockerfile
└── .env.example
```

**关键边界口诀**：
- `api/` 不直接写 SQL，也不直接调 LLM；它只调用 `services/`。
- `agent/` 不直接依赖 FastAPI 的 `Request`/`HTTPException`；它通过纯 Python 接口/协议调用 `rag/` 和 `tools/`。
- `db/` 不依赖 `agent/`；它只负责持久化任务记录、状态快照与研究报告。

### 3. 使用 `pydantic-settings` 实现配置统一与启动期 Fail-Fast

生产级 Python 后端遵循 **Fail-Fast（快速失败）** 原则：如果必填的 `LLM_API_KEY` 或 `DATABASE_URL` 缺失、或者 `LLM_TEMPERATURE=5.0` 越界，服务应该在**启动第 1 秒**就报错退出，而不是等到用户发请求跑了 3 分钟才崩。

下面的概念示例展示了如何使用 `pydantic-settings` 分组管理配置并校验合法性：

```python
from functools import lru_cache
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class DemoSettings(BaseSettings):
    """演示用配置模型：自动读取环境变量和 .env 文件。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # 忽略 .env 中未声明的多余字段
    )

    app_env: str = Field(default="dev", description="运行环境: dev / staging / prod")
    llm_api_key: SecretStr = Field(..., description="必填：LLM API 密钥，打印日志时自动脱敏")
    llm_timeout_seconds: float = Field(default=30.0, gt=0, le=300)
    rag_top_k: int = Field(default=5, ge=1, le=20)

    @field_validator("app_env")
    @classmethod
    def validate_env(cls, value: str) -> str:
        allowed = {"dev", "staging", "prod"}
        if value not in allowed:
            raise ValueError(f"app_env 必须是 {allowed} 之一，当前值: {value}")
        return value


@lru_cache(maxsize=1)
def get_demo_settings() -> DemoSettings:
    """使用 lru_cache 确保整个进程只解析一次 .env，测试时可用 cache_clear() 重置。"""
    return DemoSettings()
```

注意 `SecretStr` 的作用：即便你不小心写了 `logger.info(settings.model_dump())`，控制台也只会打印 `SecretStr('**********')`，防止 API Key 泄露到日志系统。

### 4. 架构图的正确画法（面试加分项）

面试官看 README 时，最先看的就是架构图。一张合格的架构图必须清楚标出：
1. **外部角色/系统**：用户客户端、LLM API、外部搜索 / MCP Server、Langfuse。
2. **内部核心组件**：FastAPI API、Task Service、LangGraph（Planner / Executor / Synthesizer）、RAG Engine、PostgreSQL、Redis。
3. **数据流向（箭头上的动词）**：例如 `POST /api/v1/research`、`读写检查点`、`向量相似度检索`、`上报 Trace`。

---

## 三、动手练习说明

今天的练习包含两个脚手架文件，请在同一目录下独立完成：

### 任务 A：实现统一配置中心（[settings_template.py](./settings_template.py)）
1. 补全 `AppSettings` 及其子配置类（LLM、RAG、Database/Redis、Observability/MCP）。
2. 实现字段约束与校验器（例如：环境枚举校验、`chunk_overlap < chunk_size` 跨字段校验、URL 格式校验）。
3. 实现 `get_settings()` 单例获取函数和 `export_env_example()` 工具函数（自动生成脱敏的 `.env.example` 内容，方便开源仓库维护）。
4. 运行 `python settings_template.py`，确保所有内置验收断言全部通过。

**边界情况要求**：
- 当 `chunk_overlap >= chunk_size` 时必须抛出 `ValidationError`。
- 当 `app_env == "prod"` 且 `debug == True` 时应拒绝启动（安全防御）。
- `SecretStr` 字段在脱敏摘要输出中绝不能暴露明文。

### 任务 B：绘制系统架构与模块职责蓝图（[architecture_doc_template.md](./architecture_doc_template.md)）
1. 补全 Research Agent 的 Mermaid 分层架构图与端到端时序图（以 **EEG Semantic Decoding** 研究请求为例）。
2. 填写 6 大模块的职责边界表（输入、输出、允许依赖的模块、禁止做的事情）。
3. 列出你在现有代码中发现的至少 3 个架构债（Technical Debt）及整改方案。

---

## 四、常见坑与排错指南

1. **坑 1：`pydantic_settings` 导入报错 `ModuleNotFoundError`**
   - **原因**：Pydantic v2 将 `BaseSettings` 从 `pydantic` 拆分到了独立包 `pydantic-settings`。
   - **解决**：执行 `pip install pydantic-settings`，并使用 `from pydantic_settings import BaseSettings`。
2. **坑 2：在模块顶层直接 `settings = AppSettings()` 导致 `pytest` 无法导入模块**
   - **原因**：CI 或本地测试环境没有 `.env` 文件时，模块一被 `import` 就立刻校验失败，连 fixture 都来不及设置环境变量。
   - **解决**：永远通过 `get_settings()` 延迟加载（配合 FastAPI `Depends(get_settings)`），测试时用 `monkeypatch.setenv(...)` 后调用 `get_settings.cache_clear()`。
3. **坑 3：循环导入（Circular Import）**
   - **症状**：`ImportError: cannot import name 'ResearchState' from partially initialized module ...`
   - **解决**：将共享的数据结构（如 `ResearchState`、异常类、核心配置）下沉到 `core/` 或独立的 `schemas.py`；仅用于类型标注的引用放进 `if TYPE_CHECKING:` 块中。
4. **坑 4：`.env` 文件被意外提交到 GitHub**
   - **症状**：API Key 泄露，几分钟内收到云厂商安全告警甚至被盗刷余额。
   - **解决**：检查 `.gitignore` 必须包含 `.env`，只提交 `.env.example`；若已提交过，立刻**吊销旧 Key** 并清理 Git 历史。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 在你的 Research Agent 项目中，一次 `POST /api/v1/research` 请求从进入 FastAPI 到生成报告，依次经过了哪些模块？为什么不直接在路由函数里调 LangGraph？
2. 为什么说“依赖方向必须是单向的”？如果 `rag/` 模块导入了 `api/schemas.py`，会带来什么工程隐患？
3. `pydantic-settings` 相比直接用 `os.getenv()` 有哪些优势？`SecretStr` 和 `@lru_cache` 各自解决了什么问题？
4. 如果面试官问你“为什么要把配置校验放在启动阶段（Fail-Fast）而不是运行阶段”，你怎么回答？

---

## 六、延伸阅读

- [FastAPI — Bigger Applications (Multiple Files)](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [Pydantic Settings — Official Documentation](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)
- [The Twelve-Factor App — III. Config](https://12factor.net/config)
- [Mermaid Flowchart & Sequence Diagram Syntax](https://mermaid.js.org/intro/)
