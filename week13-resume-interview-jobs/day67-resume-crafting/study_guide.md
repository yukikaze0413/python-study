# Day 67｜2 月 25 日：AI Agent / Python 后端实习简历精修

> **所属周**：Week 14 — 简历、面试与实习投递  
> **学习目标（当天应掌握）**：
> - 产出 1 份针对 **AI Agent / LLM 应用开发 / Python 后端开发实习生**岗位的专业、真实、具体、一页纸中文简历（Markdown 源文件 + 排版整洁的 PDF）。
> - 准备好可一键访问、文档规范、含架构图与运行演示的 GitHub 项目链接。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出物 |
|---|---|---|
| 09:00–10:00 | 调研目标岗位 JD（BOSS 直聘 / 实习僧 / 牛客 / 官网），确定岗位关键词并梳理自身技术栈 | JD 关键词映射表 |
| 10:15–12:15 | 基于 `resume_template.md` 编写中文简历，用 STAR 法则打磨 Research Agent 及其他实践项目 | 中文简历初稿（1 页） |
| 14:00–14:45 | 逐句核查简历：去空话、核真实性、核量化数据、防“写了答不上来” | 简历自查与定稿 PDF |
| 14:45–15:15 | 检查 GitHub 主页、置顶核心仓库、测试简历中的外链可点击性并更新 `notes.md` | 投递就绪的简历 + GitHub 展示页 |

---

## 核心知识精讲

### 1. 实习生技术简历的底层逻辑：HR 看 15 秒，面试官看 2 分钟

- **HR / 简历初筛（15 秒）看什么？**
  1. 学历背景、毕业年份、可实习时长（如“每周可到岗 4–5 天，可稳定实习 3–6 个月”）与到岗时间。
  2. **岗位关键词匹配度**（FastAPI / Python / PostgreSQL / Redis / RAG / Function Calling / LangGraph / MCP / Docker / LLM API）。
  3. 有没有扎实的工程项目链接（GitHub / 在线 Demo）。
- **技术面试官（2 分钟）看什么？**
  1. 你的项目是不是停留在“调用 OpenAI SDK 写了个聊天框”，还是有完整的后端与 Agent 工程设计？
  2. 每一条项目描述是否体现**具体行动 + 技术选型 + 量化结果**？
  3. 简历上出现的每一个名词，面试官都可以当场拿来追问——**写进去 = 同意被考**。

### 2. 目标岗位关键词与技术栈分组规范

对齐总计划第四部分，重点瞄准 6 类实习岗位关键词：
- `AI Agent 开发实习生`、`LLM 应用开发实习生`、`大模型应用开发实习生`
- `RAG 开发实习生`、`AI 平台开发实习生`、`Python 后端开发实习生`

**专业技能栏写法建议**（按模块分类，克制使用“精通”，推荐用 **熟练掌握 / 熟悉 / 了解**）：
- **编程语言**：熟练使用 Python（异步编程 `asyncio`、类型注解、OOP、装饰器与生成器），熟悉 SQL；
- **后端与存储**：熟悉 FastAPI、Pydantic、RESTful API 设计，熟悉 PostgreSQL 数据库设计与 Redis 缓存应用；
- **LLM 与 Agent 工程**：熟悉 LLM API、Prompt Engineering、Function Calling、RAG 检索增强生成与评估，使用 LangGraph 构建状态化 Agent 工作流，了解 MCP 协议集成；
- **工程化与部署**：熟悉 Git/GitHub、pytest 自动化测试、Docker / Docker Compose 容器化与 Linux 服务器部署，了解 Langfuse 链路追踪与成本监控。

> **重要提醒**：按照计划第六部分，**不要**把没系统学过的 C++、CUDA、K8s、大模型预训练、RLHF 强行塞进简历凑字数，以免面试一问就露馅。

### 3. 用 STAR + 量化法则重写项目经历（好坏对比）

简历最忌讳写成“功能说明书”或“空洞形容词”。请对比下面两种写法：

- ❌ **差写法（套壳感重、空泛无细节）**：
  > 负责开发了一个基于大模型的 AI 科研助手，使用了 FastAPI、LangGraph 和 RAG 技术，效果很好，能够自动生成研究报告，部署到了服务器上。
- ✅ **好写法（STAR：场景/动作/技术/量化结果）**：
  > - **状态化 Agent 编排**：基于 **LangGraph** 设计 `Planner → Search/RAG/MCP → Synthesizer` 有向状态图，结合 **PostgreSQL Checkpointer** 实现执行快照持久化与断点续传，支持最大步数与超时熔断控制，避免死循环与异常中断导致的进度丢失。
  > - **RAG 检索与引用溯源**：搭建本地论文向量知识库（分块保留文档/页码元数据 + 向量检索），设计强制来源引用 Prompt 与后置引用核验逻辑，在 **30+ 个调研测试任务**中将结论可追溯性与引用准确性纳入自动化评估。
  > - **异步后端与可观测部署**：基于 **FastAPI + Pydantic + Redis** 实现异步任务提交与进度查询 API，集成 **Langfuse** 统计单任务 Token 消耗、成本与各节点延迟，编写 **pytest** 单元/集成测试并通过 **Docker Compose** 部署至 Linux VPS。

### 4. 一页纸排版与交付细节检查

- **长度**：实习生简历严格控制在 **1 页 A4**（最多不超过 1 页半，强烈建议恰好 1 页）。
- **文件名规范**：`姓名-AI Agent开发实习生-学校-可实习X个月.pdf`（千万不要叫 `新建简历(2).pdf` 或 `resume_final_v3.pdf`）。
- **格式**：投递一律发 **PDF**（不要发 `.docx` 防止排版错乱），确认 PDF 里的 GitHub URL、邮箱可复制/点击。
- **GitHub 门面检查**：
  - 把 Research Agent 仓库 **Pin（置顶）**在 GitHub 主页第一个位置；
  - 仓库 `README.md` 开头放一张清晰的**系统架构图** + 30 秒 GIF/截图演示 + 一键 `docker compose up` 启动步骤 + 评估结果表；
  - 严禁把 `.env`、真实 API Key、数据库密码提交到 Git 历史中！

---

## 动手练习说明

打开同目录下的 [`resume_template.md`](./resume_template.md)：
1. 完成顶部 **JD 关键词对照勾选清单**（先去招聘平台实际看 5–8 份真实 JD）。
2. 将模板中的所有 `[TODO: ...]` 替换为你的真实信息、教育背景、技能清单和 2 个核心项目经历（核心主项目 Research Agent + 1 个后端/RAG 阶段性项目或校园/科研相关经历）。
3. 使用 Markdown 转 PDF 工具（如 Typora / VS Code Markdown PDF / LaTeX / 专业在线简历工具如木及简历、超级简历）导出 **1 页整洁 PDF**。
4. 逐项完成模板底部的 **简历真实性与排雷自检清单**，并同步检查你的 GitHub 项目链接。

---

## 常见坑与排错指南

1. **简历写了“精通”，被面试官按高级工程师标准吊打**
   - 实习生极少能称得上“精通 Python/PostgreSQL”。用“熟练使用”“熟悉”“具备……实践经验”既谦虚专业，又给面试留下安全边界。
2. **只写技术名词堆砌，不写你具体做了什么**
   - 面试官看到“使用了 Redis”，就会问“用 Redis 存了什么？数据结构是什么？TTL 怎么设的？”。简历里每一个技术词都要绑定到具体业务动作上。
3. **GitHub 仓库没有 README、代码杂乱或泄露 API Key**
   - 简历挂了 GitHub 链接后，不少面试官真的会点开看。如果点进去只有几个零散文件、没有架构图甚至暴露了 `.env` 密钥，会直接大幅扣分。
4. **投所有岗位都用完全同一份简历**
   - 可以维护 1 份主版本 + 2 个微调侧重版：**AI Agent / LLM 应用版**（突出 LangGraph、RAG 评估、Function Calling、MCP）和 **Python 后端版**（突出 FastAPI、异步并发、PostgreSQL 索引/事务、Redis、Docker、pytest）。

---

## 自测问答（不看资料能讲出来才算过）

1. 如果面试官只花 30 秒扫你的简历，你最希望他一眼看到哪 3 个核心亮点？
2. 你简历上的每一条项目 bullet 是否都同时包含了“做了什么（技术动作）”和“解决了什么问题/达到什么结果”？
3. 简历技能栏里有没有任何一个你现在无法口述 1 分钟原理的词？如果有，应该怎么处理？
4. 面对“AI Agent 开发实习生”和“Python 后端开发实习生”两份不同 JD，你的简历应该分别微调哪些重点？

---

## 延伸阅读

- Google Tech Dev Guide（技术简历写作原则，STAR / XYZ 公式）：<https://www.inc.com/bill-murphy-jr/google-recruiters-say-these-5-resume-tips-including-x-y-z-formula-will-improve-your-odds-of-getting-hired-at-google.html>
- GitHub Profile README 配置指南：<https://docs.github.com/zh/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme>
