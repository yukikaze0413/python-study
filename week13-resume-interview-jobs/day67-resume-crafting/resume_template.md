# Day 96 练习：AI Agent / LLM / Python 后端实习生中文简历模板

> **使用说明**：
> 1. 先完成下方“第一部分：JD 关键词调研清单”。
> 2. 将“第二部分”中的 `[TODO]` 替换为你的**真实信息与真实量化数据**，确保最终导出 PDF 严格控制在 **1 页 A4**。
> 3. 投递前完成“第三部分：真实性与排雷检查”。

---

## 第一部分：目标岗位 JD 关键词调研清单（先看 5–8 份真实 JD）

- **目标投递岗位方向**（可多选）：
  - [ ] AI Agent 开发实习生
  - [ ] LLM / 大模型应用开发实习生
  - [ ] RAG 开发实习生
  - [ ] Python 后端开发实习生
  - [ ] AI 平台开发实习生
- **从真实 JD 中高频出现的关键词摘录（TODO：至少摘录 10 个）**：
  - 语言与后端：`TODO`（如 Python、FastAPI、asyncio、PostgreSQL、Redis、Docker）
  - LLM 与 Agent：`TODO`（如 Prompt、Function Calling、RAG、LangGraph、MCP、评估）
  - 加分项：`TODO`（如 pytest、Linux 部署、Langfuse、流式输出 SSE）

---

## 第二部分：中文简历正文模板（可直接复制到排版工具生成 1 页 PDF）

# [TODO: 你的姓名]

**求职意向**：AI Agent 开发实习生 / LLM 应用开发实习生 / Python 后端开发实习生  
**联系方式**：手机 `[TODO]` | 邮箱 `[TODO]` | GitHub：`https://github.com/[TODO]`  
**到岗信息**：可到岗时间 `[TODO: 如 2027年3月]` | 每周出勤 `[TODO: 如 4–5 天]` | 可实习时长 `[TODO: 如 3–6 个月]` | 意向城市 `[TODO: 北京/上海/杭州/深圳]`

---

### 教育背景

- **[TODO: 学校名称]** | `[TODO: 专业名称]`（本科 / 硕士） | `[TODO: 202X.09 – 202X.06]`
  - 主修课程 / 科研方向（选填，如有与 AI / 计算机 / 信号处理相关可精简列出 3–4 项）：`[TODO]`
  - 英语能力 / 获奖情况（选填，如 CET-6、奖学金、竞赛）：`[TODO]`

---

### 专业技能

> 提示：每写一项技能，务必保证面试能讲清原理和实践细节；按你的真实掌握程度填写。

- **编程语言**：熟练使用 Python（面向对象、装饰器、生成器、`asyncio` 异步编程、类型注解），熟悉 SQL。
- **后端与存储**：熟悉 FastAPI、Pydantic、RESTful API 设计与 HTTP 协议；熟悉 PostgreSQL（表设计、JOIN、索引与事务）及 Redis 缓存应用。
- **LLM 与 Agent**：熟悉 LLM API 调用、Prompt Engineering、Function Calling、RAG（分块、向量检索、引用溯源与评估）；使用 LangGraph 构建状态化 Agent 工作流，了解 MCP 工具协议集成。
- **工程化与运维**：熟悉 Git/GitHub 协作、pytest 自动化测试、结构化日志、Docker / Docker Compose 容器化部署与 Linux（Debian）环境运维；了解 Langfuse 链路追踪与成本监控。

---

### 核心项目经历

#### 1. Research Agent：基于 LangGraph 与 RAG 的智能科研调研代理系统（个人独立全栈后端项目）
**时间**：`[TODO: 2027.01 – 2027.02]` | **代码仓库**：`https://github.com/[TODO]/research-agent`  
**技术栈**：Python, FastAPI, Pydantic, LangGraph, LLM API, Function Calling, RAG (Embedding + Vector Search), MCP, PostgreSQL, Redis, pytest, Langfuse, Docker Compose

- **项目背景**：针对科研文献调研多源信息分散、传统大模型单轮问答易产生幻觉且缺少过程追溯的问题，设计并实现具备自动规划、多工具协同、本地知识库检索与断点恢复能力的科研调研 Agent 服务。
- **核心工作（按 STAR 法则填入你的真实设计与量化指标）**：
  - **工作流与状态持久化**：`[TODO: 描述你用 LangGraph 设计了哪些节点与条件边，如何结合 PostgreSQL Checkpointer 实现任务保存与中断恢复，如何控制最大步数与超时重试]`
  - **多工具与本地论文 RAG**：`[TODO: 描述集成了哪 3+ 个工具（搜索/RAG/MCP），如何做论文切块与元数据管理，如何实现带来源引用的研究报告并降低幻觉]`
  - **异步后端与缓存设计**：`[TODO: 描述用 FastAPI + Pydantic + PostgreSQL + Redis 实现了哪些核心 API（任务创建、状态查询、历史记录、恢复执行）以及如何避免阻塞]`
  - **评估、测试与部署**：`[TODO: 描述构造的 30+ 测试任务评测集、通过 Langfuse 统计的平均延迟与单次成本、pytest 测试覆盖及 Docker Compose + Linux VPS 部署上线结果]`

#### 2. [TODO: 第二个补充项目，例如：基于 FastAPI + PostgreSQL 的知识库问答/后端 API 服务，或校园科研/课程工程项目]
**时间**：`[TODO: 2026.XX – 2027.01]` | **代码仓库**：`https://github.com/[TODO]`  
**技术栈**：`[TODO: 如 Python, FastAPI, PostgreSQL, Redis, Docker, pytest]`

- **项目背景**：`[TODO: 1 句话交代场景与目标]`
- **核心工作**：
  - `[TODO: STAR 条目 1 — 突出后端架构/数据库索引或 RAG 检索优化]`
  - `[TODO: STAR 条目 2 — 突出测试、容器化或性能/准确率量化改善]`

---

### 自我评价 / 个人优势（可选，若版面已满一页可删去）

- `[TODO: 2 句简洁、不空洞的总结，例如强调持续工程实践、GitHub 稳定提交记录与快速学习落地能力]`

---

## 第三部分：简历发出前 10 项强制自查清单

- [ ] **严格 1 页 A4**，排版对齐、字体统一、无错别字和标点混用。
- [ ] **文件名规范**：`姓名-岗位名称-学校-实习时长.pdf`。
- [ ] **PDF 外链可点**：GitHub 仓库地址在导出 PDF 后可正常打开。
- [ ] **零虚假夸大**：简历中每一个技术名词和指标都能在面试中脱口解释清楚。
- [ ] **量化具体**：项目描述包含真实数字（如工具数量、测试任务数、延迟/成本、检索或引用准确率）。
- [ ] **STAR 完整**：突出“为什么这么设计”和“解决了什么问题”，而不是罗列功能清单。
- [ ] **安全检查**：GitHub 仓库中无任何硬编码 API Key / `.env` / 密码。
- [ ] **GitHub 门面完整**：Research Agent 仓库已置顶，README 含架构图、功能演示、启动命令与评估结果。
- [ ] **到岗信息明确**：写清可实习月份、每周出勤天数和意向城市，减少 HR 反复确认。
- [ ] **准备好两套微调思路**：清楚投 AI Agent 岗和投 Python 后端岗时各自要强调哪两条 bullet。
