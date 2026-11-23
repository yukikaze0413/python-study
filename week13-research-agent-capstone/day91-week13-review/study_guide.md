# Day 91｜2 月 21 日：第十三周验收（Capstone 总验收日）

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
