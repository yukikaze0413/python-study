# Day 63｜2 月 19 日：项目演示脚本、README 与最终项目验收

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 90｜2 月 20 日：项目展示与文档

> **日期**：2027.02.20  
> **所属阶段**：第 13 周 — Research Agent 项目完善  
> **当天应掌握**：把工程代码包装成面试官和开源开发者一眼就能看懂、5 分钟能跑通的高质量 GitHub 项目主页，并准备好结构化项目演示流程。

---

## 一、时间安排

| 时间段 | 核心任务 | 产出检查 |
|---|---|---|
| **09:00–10:00** | 编写项目一句话定位、核心亮点、技术栈选型理由与与普通“ChatGPT 套壳”的本质区别 | 明确项目的 4 个差异化卖点 |
| **10:15–12:15** | 完善 GitHub `README.md`：嵌入系统架构图、高清运行截图、Docker Compose 一键启动指南、API 请求/响应示例与评估数据表 | 完成 `project_readme_template.md` 并同步到项目仓库根目录 |
| **14:00–14:45** | 撰写并排练 5 分钟端到端 Demo 演示脚本（含正常调研 + 中断恢复 + Langfuse Trace 展示 + 故障备选录像） | 完成 `demo_script_template.md` 并至少完整彩排 1 遍 |
| **14:45–15:15** | 彻底整理 GitHub 仓库（检查 `.gitignore`、删除临时垃圾文件、设置仓库 Description / Topics / Pin） | 仓库整洁度达到可公开投递简历的标准 |

---

## 二、核心知识精讲

### 1. 面试官 / 技术 Leader 看你的 GitHub 仓库时，前 60 秒在看什么？

绝大多数实习简历上的 GitHub 链接，面试官平均只停留 **30 ~ 90 秒**。在这短短一分钟里，他们会按以下顺序扫视：
1. **首屏定位（Top Fold）**：项目叫什么？解决什么具体问题？用了哪些核心技术？（如果首屏只有一行 `# my-project`，基本直接关页面）。
2. **系统架构图（Architecture Diagram）**：是不是只会调一次 `openai.chat.completions.create()`？有没有清晰的后端分层、状态机工作流、RAG、持久化和可观测性？
3. **直观效果展示（Demo Screenshot / Sample Output）**：输入 *“帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展”*，实际跑出来的带引用报告长什么样？Langfuse Trace 截图长什么样？
4. **量化评估指标（Evaluation Table）**：这是**拉开与 90% 候选人差距的杀手锏**！写清楚测试集规模（>= 30 条）、引用准确率、平均耗时、单次 Token 成本，以及你做的优化带来了多少提升。
5. **可复现性（Quick Start + API Examples）**：别人 `git clone` 之后，按你的步骤能不能用 `docker compose up` 直接启动？有没有 `.env.example`？

### 2. 一份工业级 README 的黄金结构

推荐采用以下 9 段式结构（避免流水账，每段直奔重点）：
1. **标题 + Badges + 一句话价值主张**
2. **核心功能与工程亮点（Why Not a Thin Wrapper?）**
3. **系统架构图（Mermaid）与核心工作流说明**
4. **核心技术栈与选型理由**
5. **效果演示（EEG Semantic Decoding 报告示例 + 界面/Trace 截图）**
6. **快速启动（Docker Compose 推荐方式 + 本地开发方式）**
7. **API 使用说明（`curl` 创建任务、轮询状态、断点恢复、获取报告）**
8. **评估报告（30+ 测试任务指标、延迟与成本统计）**
9. **项目目录结构 & 自动化测试运行方法**

### 3. 5 分钟项目现场演示（Live Demo）防翻车指南

实习面试时经常要求共享屏幕演示项目。实时调 LLM 和外网 API 时最容易遇到网络波动，专业工程师会提前准备 **3 层演示方案**：
- **Plan A（现场流畅演示）**：提前预热 Docker 容器、确认 API 余额充足、提前把常见 `curl` 命令或 Swagger UI 页面打开，按“提交任务 -> 查看规划与步骤日志 -> 展示带引用报告 -> 演示断点恢复 -> 展示 Langfuse 耗时/Token Trace”节奏讲完。
- **Plan B（秒级回放历史任务）**：因为系统支持数据库持久化，提前跑好 1 个高质量的 **EEG Semantic Decoding** 任务，如果现场网络卡顿，可以直接调 `GET /api/v1/research/{completed_task_id}` 秒开完整步骤追踪和报告。
- **Plan C（录屏兜底）**：提前用 OBS / 系统录屏工具录一段 2 分钟无声或配音高清演示视频（或转成 GIF 放进 README `docs/demo.gif`），彻底杜绝“现场演示挂掉”的尴尬。

### 4. GitHub 仓库整理“最后体检清单”

在把仓库链接放上简历之前，必须执行一次彻底的仓库体检：
- **安全体检**：运行 `git log --all --stat | findstr /i ".env"`（或 `git status --ignored`），确认从未把真实 `.env`、`*.pem`、数据库密码提交过历史记录。
- **清洁体检**：删除仓库里无用的 `test_123.py`、`temp.pdf`、`__pycache__/`、`.DS_Store`、超大二进制文件。
- **门面体检**：在 GitHub 仓库右侧 About 栏填写清晰的英文/双语 Description，并添加 Topics 标签：`ai-agent`, `langgraph`, `fastapi`, `rag`, `llm`, `mcp`, `postgresql`, `python`。

---

## 三、动手练习说明

今天有两个核心模板文件，请在同一目录下认真补全并落地到你的 Research Agent 项目仓库：

### 任务 A：编写项目开源级 README（[project_readme_template.md](./project_readme_template.md)）
1. 补全所有 `[TODO]` 占位符，将你 Day 85 画好的系统架构图、Day 87/89 的真实测试与 RAG 评估数据、以及真实的 `curl` API 示例填入模板。
2. 在模板的“效果展示”板块，贴入你的 Research Agent 对 **EEG Semantic Decoding** 生成的一段真实报告节选（保留 `[S1][S2]` 内联引用和文末 References）。
3. 截取至少 3 张项目运行截图放入项目 `docs/images/` 目录并在 README 中引用（建议：Swagger API 文档、带引用研究报告输出、Langfuse Trace 耗时/成本面板、Docker Compose `ps` 运行状态）。

### 任务 B：准备 5 分钟项目演示脚本（[demo_script_template.md](./demo_script_template.md)）
1. 按时间轴（0:00–5:00）细化每分钟的**口述话术 + 屏幕操作命令 + 面试官可能追问的切入点**。
2. 提前写好可直接复制粘贴的 4 条 `curl` 演示命令（健康检查、创建任务、查询状态与报告、触发中断恢复）。
3. 补全 Plan B（网络波动兜底预案）和 3 个高频面试追问的 30 秒速答稿。

---

## 四、常见坑与排错指南

1. **坑 1：README 里的启动步骤自己都没在新环境里试过，别人一跑就报错**
   - **解决**：找一个全新的空目录做一次“冷启动演练”：`git clone <your-repo> -> cp .env.example .env -> docker compose up --build`，把踩到的每个依赖或端口问题都修掉并写进 README。
2. **坑 2：README 只有文字没有图，或者截图用本地绝对路径 `C:\Users\...\img.png`**
   - **症状**：推送到 GitHub 后图片全部裂开显示不出来。
   - **解决**：把截图提交到仓库内的 `docs/images/` 目录，用相对路径 `![Architecture](./docs/images/demo_trace.png)` 引用；架构图直接用 GitHub 原生支持的 Mermaid 代码块。
3. **坑 3：评估数据造假或写得极其含糊（“准确率很高”、“响应很快”）**
   - **解决**：面试官一定会追问怎么测出来的！如实记录你的 30+ 测试任务评测集构造方式、真实指标数值（哪怕 Citation 覆盖率是 86%、平均耗时 42s，真实可复现的数据远比吹嘘“99.9%”更有说服力）。
4. **坑 4：Commit 历史全是 `update`、`fix`、`111`、`asdf`**
   - **解决**：从现在开始坚持规范 Commit 信息（`feat:` / `fix:` / `refactor:` / `test:` / `docs:`），让 GitHub 提交记录本身就成为你的工程素养证明。

---

## 五、自测问答（不看资料能讲出来才算过）

1. 如果一个陌生开发者第一次打开你的 GitHub 仓库，他需要花几分钟、执行哪几条命令就能在本地跑起你的 Research Agent？
2. 你如何在 30 秒内向面试官解释：为什么你的 Research Agent 不是“ChatGPT 套壳”，而是真正的工程级 Agent 应用？
3. 在评估报告章节中，除了准确率指标，为什么还必须展示 **延迟（Latency）** 和 **单次成本（Token / USD）**？
4. 现场演示时如果遇到外部搜索 API 限流或 LLM 响应极慢，你的 Plan B 是什么？

---

## 六、延伸阅读

- [GitHub Docs — About READMEs & Mermaid Support](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-diagrams)
- [Make a README — Practical Guide to Good Documentation](https://www.makeareadme.com/)
- [Conventional Commits Specification](https://www.conventionalcommits.org/zh-hans/v1.0.0/)

---

## 模块 2：Day 91｜2 月 21 日：第十三周验收（Capstone 总验收日）

> **日期**：2027.02.21（周日）  
> **所属阶段**：第 13 周 — Research Agent 项目完善  
> **当天应掌握**：以“陌生面试官 + 生产上线评审”的严格视角，完成 Research Agent 全链路端到端演示、部署与测试核验，逐项通过计划书 3.3 节的全部 12 项最终验收标准并封版最终文档。

---

## 一、时间安排

| 时间段 | 核心任务 | 产出检查 |
|---|---|---|
| **09:00–10:00** | 完整静态体检：检查仓库代码结构、`.env.example`、Docker 配置、评估报告、README 与文档一致性 | 确认无明显缺漏项或失效链接 |
| **10:15–12:15** | 从用户输入开始完整端到端演示：测试 **EEG Semantic Decoding** 与额外复杂研究任务，实测工具调用、RAG 引用与中断任务恢复 | 保留完整 API 输出、DB 记录与 Langfuse Trace 证据 |
| **14:00–14:45** | 检查 Docker Compose 本地冷启动、Linux VPS 远程部署健康状态以及完整 `pytest` 自动化测试套件 | Docker 启动绿灯 + VPS 可访问 + `pytest` 全部通过 |
| **14:45–15:15** | 填写最终验收清单与第 13 周复盘文档，打上项目里程碑版本标签 `v1.0.0` | 完成 `final_project_acceptance.md`、`week_review.md` 与 `git tag v1.0.0` |

---

## 二、核心知识精讲

### 1. 什么叫“真正完成一个项目”（Definition of Done）？

很多同学觉得“在自己电脑 VS Code 里点 Run 能跑出结果”就算项目做完了，但在工程团队和面试官眼里，这只完成了 **50%**。一个可交付的 Capstone 项目达到 **Definition of Done（完成定义）** 必须同时满足 4 个维度：

1. **功能闭环（Functional Completeness）**：从 API 接收研究主题 -> 自动规划 -> 调用 >= 3 个工具 & 本地论文 RAG -> 输出带可追溯引用报告 -> 持久化 -> 中断恢复，全链路无断层。
2. **数据证明（Quantitative Evidence）**：不是靠嘴说“效果不错”，而是有 >= 30 个测试任务的评估数据集、RAG/引用指标、平均耗时与单次 Token 成本统计表。
3. **工程交付（Deployment & Quality）**：有自动化 `pytest` 测试保护核心逻辑；`docker compose up -d --build` 在干净环境可拉起全套依赖；已在 Linux VPS 上完成可访问部署。
4. **叙事清晰（Showcase Readiness）**：GitHub README 结构精美、架构图清晰、演示流程顺畅，为下周（第 14 周）写简历、投递和面试直接提供弹药。

### 2. 端到端验收的“黑盒验证法”

今天的验收请尽量**假装自己不是作者**，按黑盒用户路径逐项执行下面 5 组核验命令：

```bash
# 1. 干净启动容器栈
docker compose down -v
docker compose up -d --build
docker compose ps

# 2. 健康检查与 API 冒烟
curl -i http://localhost:8000/health

# 3. 发起经典 EEG Semantic Decoding 调研任务
curl -X POST http://localhost:8000/api/v1/research \
  -H "Content-Type: application/json" \
  -d '{"user_id":"acceptance_tester","topic":"帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展"}'

# 4. 运行自动化测试套件
pytest -v

# 5. 检查 Linux VPS 线上健康检查（替换为你的真实 VPS IP 或域名）
curl -i http://<your-vps-ip>:8000/health
```

### 3. 打上 `v1.0.0` 里程碑 Release 的工程仪式感

验收全部通过后，在 GitHub 上给你的项目创建一个正式的 `v1.0.0` Tag / Release：

```bash
git tag -a v1.0.0 -m "Release v1.0.0: Complete Research Agent Capstone"
git push origin v1.0.0
```

在 GitHub Release Notes 中简明列出核心特性与评估数据。面试官打开你的仓库看到规范的 `v1.0.0` Release，对你的工程成熟度印象会立刻加分！

### 4. 如何把第 13 周成果无缝衔接给第 14 周（简历 & 面试）？

今天验收收集到的所有“证据”都是下周写简历的黄金素材：
- **架构图** -> 面试自我介绍 / 项目深挖时的讲解骨架；
- **30+ 任务评估数据 + 成本/延迟数据** -> 直接变成简历上的量化成果（如：“构建 35 条科研调研评估集，通过章节感知切分与后置引用核验器将引用覆盖率提升至 XX%，幻觉引用率降至 X%”）；
- **断点恢复 & 工具降级 Bug 修复经历** -> 直接变成面试最爱问的“你在项目中遇到的最大技术难点是什么？”的标准 STAR 回答。

---

## 三、动手练习说明

请逐项完成以下两份验收与复盘文档：

1. **最终项目验收单（[final_project_acceptance.md](./final_project_acceptance.md)）**：
   - 对照主计划 3.3 节全部 **12 项最终验收标准**，逐项执行实测命令、填写实测证据（命令输出 / 任务 ID / 截图路径 / 指标数值）并勾选通过；
   - 对未通过的项，明确记录阻塞原因与限时修复计划（严禁“勾完事儿”式的虚假验收！）。
2. **第 13 周总结复盘（[../week_review.md](../week_review.md)）**：
   - 完成每周进度记录表、本周验收标准勾选与面试量化指标提炼。

---

## 四、常见坑与排错指南

1. **坑 1：本地 `localhost` 跑得好好的，Docker 容器里连不上 PostgreSQL / Redis**
   - **原因**：代码或 `.env` 里把主机名写成了 `localhost` / `127.0.0.1`，但在 Docker Compose 网络里容器间必须用服务名（如 `postgres:5432`、`redis:6379`）。
   - **解决**：检查 `docker-compose.yml` 中的 `DATABASE_URL` 和 `REDIS_URL` 环境变量覆盖配置。
2. **坑 2：容器刚启动时 FastAPI 比 PostgreSQL 先就绪，建表直接报 `ConnectionRefusedError`**
   - **解决**：在 `docker-compose.yml` 中为 `postgres` 配置 `healthcheck`（`pg_isready`），并在 `api` 服务下设置 `depends_on: postgres: condition: service_healthy`。
3. **坑 3：Linux VPS 上容器跑起来了，但浏览器/本地 `curl` 访问超时**
   - **排查顺序**：① `uvicorn` 监听地址必须是 `0.0.0.0` 而非 `127.0.0.1`；② 检查服务器防火墙（`ufw status`）和云厂商安全组是否放行对应端口（推荐通过 Nginx 反向代理 80/443 端口）。
4. **坑 4：30 个测试任务还没补齐，想先跳过直接准备简历**
   - **提醒**：30 条评测数据是区分“玩具 Demo”和“工程项目”的分水岭。即便时间紧张，今天也要用脚本把 30 条涵盖不同子领域的调研题跑完并生成真实统计报表（Markdown/CSV）。

---

## 五、自测问答（模拟面试终极压力测试）

请不看笔记，对着手机录音回答以下 5 个问题（每题控制在 1.5–2 分钟）：

1. 请整体介绍一下你的 **Research Agent** 项目，以及它和直接把问题丢给 ChatGPT 有什么本质区别？
2. 当用户输入“帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展”时，系统内部经历了哪些精确步骤？如果中途挂了怎么恢复？
3. 你的项目是如何保证回答里的结论有据可查、尽量减少幻觉引用的？你如何评估 RAG 和 Agent 的效果？
4. 在整个开发和部署到 Linux VPS 的过程中，你遇到过最难排查的一个线上/工程 Bug 是什么？你怎么定位并彻底解决的？
5. 如果现在要把这个项目交给团队上线，服务每天 5000 次研究请求，你会优先改造哪 3 个地方？

---

## 六、延伸阅读

- [Docker Compose — Healthcheck & Startup Order](https://docs.docker.com/compose/how-tos/startup-order/)
- [Git Tagging & GitHub Releases Guide](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)
- [12-Factor App — Full Production Readiness Checklist](https://12factor.net/)
