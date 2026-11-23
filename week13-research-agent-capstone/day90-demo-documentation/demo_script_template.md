# Research Agent — 5 分钟现场演示脚本（模板）

> **目标场景**：技术面试共享屏幕演示 / 录制项目介绍视频 / 第 13 周周日完整验收演示。  
> **核心原则**：节奏紧凑（总时长控制在 4–5 分钟）、以 **EEG Semantic Decoding** 为主线、重点突出“工程能力”而不是只展示文字生成。

---

## 演示前 3 分钟检查清单（Pre-Flight Check）

- [ ] `docker compose ps` 确认 FastAPI、PostgreSQL、Redis 全部为 `Up (healthy)`
- [ ] 提前打开 4 个标签页：
  1. GitHub 仓库主页（展示架构图）
  2. Swagger UI（`http://localhost:8000/docs`）或终端（预备好 `curl` 命令）
  3. 数据库客户端 / 终端 `psql`（展示真实落库记录）
  4. Langfuse Trace 面板（展示耗时与 Token 成本）
- [ ] 提前跑好 1 条已完成的 EEG Semantic Decoding 历史任务（记录 `COMPLETED_TASK_ID=____`，作为 Plan B 秒级兜底）
- [ ] 提前制造好 1 条 `interrupted` 状态的任务（记录 `INTERRUPTED_TASK_ID=____`，用于现场演示断点恢复）

---

## 时间轴演示脚本

### 第 1 阶段（0:00 — 0:45）：一句话定位与架构总览
- **屏幕展示**：GitHub README 的系统架构图（Mermaid）。
- **口述要点（TODO：用自己的话改写顺口）**：
  > “大家好，这个项目叫 Research Agent，是一个基于 FastAPI、LangGraph、PostgreSQL、RAG 和 MCP 的多步骤研究助手。它不是简单的单轮问答套壳——输入一个复杂研究主题后，系统会先由 Planner 拆解子任务，再由 Executor 调用本地论文 RAG 和外部工具收集证据，每一步状态都持久化到 PostgreSQL，最后由 Synthesizer 生成带可追溯引用的报告，并经过后置引用校验器过滤幻觉引用。”

### 第 2 阶段（0:45 — 2:00）：从用户输入触发完整研究任务
- **屏幕操作**：在终端或 Swagger UI 执行创建任务命令：
  ```bash
  # TODO: 确认端口号与路由路径与你的项目一致
  curl -X POST http://localhost:8000/api/v1/research \
    -H "Content-Type: application/json" \
    -d '{"user_id":"demo","topic":"帮我调研基于预训练语言模型的 EEG Semantic Decoding 研究进展"}'
  ```
- **口述要点**：
  > “我现在输入一个真实科研问题：调研基于预训练语言模型的 EEG Semantic Decoding 研究进展。请求进入 FastAPI 后，Task Service 先在 PostgreSQL 创建任务记录，然后触发 LangGraph 工作流。大家可以在日志里看到：Planner 先把主题拆成了 3~4 个子问题，Executor 依次调用了本地论文知识库、ArXiv 和网页搜索工具，并且每个工具都包裹了超时、指数退避重试和备选工具降级逻辑。”

### 第 3 阶段（2:00 — 3:00）：展示带可追溯引用的研究报告与防幻觉机制
- **屏幕操作**：查询任务结果并展开报告内容与 `verification` 字段：
  ```bash
  curl http://localhost:8000/api/v1/research/<TASK_ID>
  ```
- **口述要点**：
  > “报告生成完成后，可以看到关键结论后面都附带了 `[S1]`、`[S2]` 内联引用，文末给出了对应的论文标题、页码/来源和原文摘录。为了防止大模型胡编引用，我在 Synthesizer 后面加了一层确定性的 Citation Verifier：会自动检查是否存在幻觉编号、无引用数值声明以及数值张冠李戴，并在结果里输出引用覆盖率和可信标记。”

### 第 4 阶段（3:00 — 4:00）：演示任务持久化与中断恢复（加分王牌环节）
- **屏幕操作**：
  1. 展示 PostgreSQL 中 `research_tasks` 与 `task_steps` 的持久化记录；
  2. 对预先准备的 `INTERRUPTED_TASK_ID` 调用恢复接口：
     ```bash
     curl -X POST http://localhost:8000/api/v1/research/<INTERRUPTED_TASK_ID>/resume
     ```
- **口述要点**：
  > “一个复杂调研通常要跑几十秒到一两分钟，如果中途服务重启或外部接口异常，重头再跑非常浪费 Token。这里是一个在第 2 步后中断的任务，我调用 `/resume` 后，后端直接从数据库加载原始计划和前两步已收集的证据，只补跑剩余的第 3 步，最后在单个数据库事务里写入最终报告并把状态流转为 `completed`。”

### 第 5 阶段（4:00 — 5:00）：可观测性、评估结果与自动化测试收尾
- **屏幕展示**：切换 Langfuse 面板展示一次完整 Trace（各节点耗时、Token 消耗与估算成本），随后在终端展示 `pytest -v` 全绿截图或现场执行 `pytest -v`。
- **口述要点**：
  > “最后展示工程质量保障：我在 Langfuse 上接入了全链路追踪，并在 30+ 个测试任务上跑了系统评估，引用覆盖率从 `[TODO]%` 提升到了 `[TODO]%`，单次平均耗时 `[TODO]s`，平均成本约 `$[TODO]`。同时针对 API、工作流恢复和工具超时/幻觉引用等异常场景写了 `[TODO]` 个自动化 `pytest` 测试用例，支持 Docker Compose 一键部署到 Linux VPS。”

---

## 现场应急兜底预案（Plan B / Plan C）

| 突发状况 | 现场处理话术与动作 |
|---|---|
| 外部 LLM API 响应过慢（> 30s） | “因为实时调用外部模型受网络波动影响，我先直接调查询接口给大家看我刚刚持久化在 PostgreSQL 里的同主题完整执行结果（`COMPLETED_TASK_ID`），同时后台这个新任务继续跑。” |
| 某个搜索工具现场限流报错 | 顺势转化为亮点！“大家正好可以看到我做的降级保护生效了——日志里 ArXiv 返回了 429，Executor 重试后自动降级到了备选检索通道，没有导致整个任务崩溃。” |
| 断网或 VPS 临时异常 | 直接播放预先录制好的 2 分钟本地高清演示录屏，同步口述架构和代码实现。 |

---

## 高频面试追问 30 秒速答准备（TODO：亲手写出你的回答）

1. **追问 1：你的 RAG 评估和幻觉引用问题是怎么发现、怎么量化、怎么优化的？**
   - *你的 30 秒速答*：

2. **追问 2：如果多个用户同时并发提交 20 个研究任务，你现在的架构瓶颈在哪里？怎么扩展？**
   - *你的 30 秒速答*：

3. **追问 3：你为什么选 LangGraph 而不是纯手写 while 循环，或者为什么不直接用 CrewAI / AutoGen？**
   - *你的 30 秒速答*：
