# Day 90｜2 月 20 日：项目展示与文档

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
