# 第 3 周：Git、测试与 Python 工程化

- **所属阶段**：第一阶段（Python 编程与工程基础）
- **日期范围**：2026.12.07 — 2026.12.13（Day 15 — Day 21）
- **本周目标**：建立基本的软件工程能力，能够把前两周编写的 Python 程序（尤其是任务管理器 Task Manager）整理成**版本可控、数据可校验、有自动化测试、有规范日志与清晰目录结构**的可维护项目。
- **求职同步动作**：建立并整理个人 GitHub 主页，开始关注 Python 开发实习岗位 JD，了解团队对工程化能力的基本要求。

---

## 本周推荐资料

- **Pro Git 中文版**：https://git-scm.com/book/zh/v2（重点阅读第 1–3 章：起步、Git 基础、Git 分支）
- **pytest 官方文档**：https://docs.pytest.org/en/stable/（重点阅读 Get Started、Fixtures、Parametrize）
- **Pydantic v2 官方文档**：https://docs.pydantic.dev/latest/（重点阅读 Models、Validators、Serialization）
- **Python `typing` 官方文档**：https://docs.python.org/3/library/typing.html
- **Python `logging` 官方指南**：https://docs.python.org/3/howto/logging.html

---

## 7 天学习目录

| 天数 | 日期 | 主题 | 学习指南 | 动手练习文件 | 每日笔记 |
|---|---|---|---|---|---|
| Day 15 | 12 月 7 日 | Git 基础 | [study_guide.md](./day15-git-basics/study_guide.md) | [git_practice_tasks.md](./day15-git-basics/git_practice_tasks.md)、[.gitignore.example](./day15-git-basics/.gitignore.example) | [notes.md](./day15-git-basics/notes.md) |
| Day 16 | 12 月 8 日 | Git 分支与协作基础 | [study_guide.md](./day16-git-branching/study_guide.md) | [branch_conflict_lab.md](./day16-git-branching/branch_conflict_lab.md) | [notes.md](./day16-git-branching/notes.md) |
| Day 17 | 12 月 9 日 | 类型标注与 Pydantic | [study_guide.md](./day17-typing-pydantic/study_guide.md) | [exercise.py](./day17-typing-pydantic/exercise.py) | [notes.md](./day17-typing-pydantic/notes.md) |
| Day 18 | 12 月 10 日 | pytest 单元测试 | [study_guide.md](./day18-pytest-unit-testing/study_guide.md) | [task_service.py](./day18-pytest-unit-testing/task_service.py)、[test_task_service.py](./day18-pytest-unit-testing/test_task_service.py) | [notes.md](./day18-pytest-unit-testing/notes.md) |
| Day 19 | 12 月 11 日 | 日志与项目结构 | [study_guide.md](./day19-logging-project-structure/study_guide.md) | [exercise.py](./day19-logging-project-structure/exercise.py)、[.env.example](./day19-logging-project-structure/.env.example) | [notes.md](./day19-logging-project-structure/notes.md) |
| Day 20 | 12 月 12 日 | 综合工程练习 | [study_guide.md](./day20-engineering-integration/study_guide.md) | [exercise.py](./day20-engineering-integration/exercise.py) | [notes.md](./day20-engineering-integration/notes.md) |
| Day 21 | 12 月 13 日 | 第三周验收 | [study_guide.md](./day21-week3-review/study_guide.md) | [acceptance_checklist.md](./day21-week3-review/acceptance_checklist.md)、[project_readme_template.md](./day21-week3-review/project_readme_template.md) | [notes.md](./day21-week3-review/notes.md) |

---

## 本周依赖准备

建议在独立虚拟环境中安装本周核心第三方库（推荐使用 Python 3.11+）：

```bash
python -m venv .venv
# Windows PowerShell 激活
.\.venv\Scripts\Activate.ps1
# 安装本周核心工具库
pip install pydantic pytest python-dotenv
```

---

## 本周验收标准

在周日（Day 21）完成验收，并填写 [week_review.md](./week_review.md)：

- [ ] 完成一个结构清晰、可独立运行的 **Task Manager** 项目（包含增删改查、状态流转与持久化）。
- [ ] 至少编写 **10 个有效测试用例**，且使用 `pytest` 全部通过（覆盖正常路径、边界条件与异常分支）。
- [ ] 项目包含完整的 **README.md**、依赖文件（`requirements.txt` 或 `pyproject.toml`）、**logging 日志系统**与**异常处理机制**。
- [ ] 使用 Pydantic 完成输入数据建模与校验，关键函数与类具备完整的类型标注（Type Hints）。
- [ ] 项目已规范托管至 GitHub，包含合理的 `.gitignore` 与清晰的 Commit 历史（无 `.venv`、`.env`、`__pycache__` 等垃圾/敏感文件）。
- [ ] 可以让其他开发者（或自己在新文件夹中）严格按照 `README.md` 从零搭建环境并成功运行项目与测试。

---

## 为什么这一周对后续 AI Agent 开发至关重要？

从第 4 周开始，你将进入 FastAPI 后端、数据库、LLM API 与 Agent 编排阶段：
1. **Pydantic** 是 FastAPI 请求校验和 LLM Structured Output（结构化输出）/ Tool Schema 定义的绝对核心。
2. **pytest** 决定你后续改完 Prompt、工具或数据库逻辑后，能否用 3 秒钟确认旧功能没有被改坏。
3. **logging + 环境变量** 是排查 API 超时、Token 消耗与保护 `OPENAI_API_KEY` 不泄露到 GitHub 的生命线。
4. **Git 分支与 PR 流程** 是进入任何实习团队第一天就会立刻用到的基本协作语言。
