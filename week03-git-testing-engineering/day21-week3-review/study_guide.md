# Day 21｜12 月 13 日：第三周验收

## 学习目标（当天应掌握）

- 站在“陌生开发者 / 面试官”的视角，用**从零运行（Clean-Room Verification）**的方式严格验收自己的 Task Manager 项目。
- 确认第 3 周全部硬性验收标准 100% 达标：完整功能、>= 10 个有效测试用例、规范日志、异常处理、依赖文件、完整 README 与整洁的 GitHub 仓库。
- 完成第一阶段（第 1–3 周）的总结复盘，明确薄弱项并做好进入第二阶段（后端开发与数据库）的准备。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 逐项检查项目目录结构、依赖清单（`requirements.txt`）、`.gitignore` 与 `.env.example` |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | **从零运行演练**：把项目 `git clone` 到一个全新临时目录，新建虚拟环境，严格按自己的 README 走完安装、运行全部核心功能与边界测试 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 补齐缺失的测试用例与 README 细节，确保 `pytest -v` 全部通过（>= 10 个有效测试） |
| 14:45–15:15 | 30 分钟 | 整理 GitHub 仓库主页（Description、Topics、README 渲染效果），填写 `week_review.md` 与 `notes.md` |

---

## 核心知识精讲

### 1. 为什么必须做“从零运行（Clean-Room）”验收？

工程师最常说的一句“名言”是：**“在我电脑上明明是好的啊！”**
造成这句话的常见原因包括：
- 忘了把新装的第三方库（如 `python-dotenv` 或 `pydantic`）写进 `requirements.txt`。
- 本地有 `.env` 文件，但忘了提供 `.env.example`，别人拉下代码直接报错。
- 代码里写死了自己电脑上的绝对路径（比如 `D:\my_files\tasks.json`）。
- 依赖了某个之前手动创建过的空目录或旧 JSON 文件。

**破解办法极其简单且有效**：模拟一个刚克隆你项目的陌生人，在一个**完全独立的临时目录**里走一遍完整流程：

```powershell
# 1. 到临时目录克隆你自己的 GitHub 仓库
cd D:\temp-verify
git clone https://github.com/<你的用户名>/task-manager-python.git
cd task-manager-python

# 2. 严格照着你 README 里的命令逐字复制执行！
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env

# 3. 跑测试
python -m pytest -v

# 4. 跑程序主流程（增、查、改、完成、删除、重开程序确认持久化、查看日志文件）
```

> 只要在这个过程中你发现“咦，这里我 README 漏写了一步”或者“居然报错了”，就立刻回到原仓库修好、提交、推送，再重新验证！

### 2. 本周验收标准逐条解读

对照总学习计划中的第 3 周硬性验收要求：

1. **一个完整的 Task Manager 项目**：
   - 采用清晰的多模块结构（不再是单文件脚本），具备增删改查、状态流转（待办/完成）、筛选/搜索与数据持久化。
2. **至少 10 个有效测试用例**：
   - 这里的“有效”指真正测试了业务逻辑、数据校验、边界条件和异常路径（例如参数化测试的每一组不同场景算独立用例，不要写 `assert 1 == 1` 凑数！）。
   - 使用了 `fixture`、`pytest.raises`、`tmp_path` 等规范手段，测试之间互相独立，重复跑 10 次都稳定通过。
3. **包含 README、依赖文件、日志和异常处理**：
   - `README.md` 排版美观、命令可直接复制运行。
   - `requirements.txt` 干净准确（只包含项目必需依赖，不要把无关包全塞进去）。
   - 核心流程与错误均通过 `logging` 输出到终端和文件，异常有明确分类与友好提示。
4. **可以让其他人按照 README 运行项目**：
   - 经过上面的 Clean-Room 验证，且 GitHub 仓库里没有 `.venv/`、`__pycache__/`、`.env` 等垃圾或敏感文件。

### 3. 顺手打磨你的 GitHub 个人展示门面

根据学习计划第四节，**第 3 周也是你正式建立 GitHub 并开始关注 Python 实习岗位的时间节点**：
- 给 Task Manager 仓库填写简短英文或中英双语的 **About / Description**（例如：`A modular Python CLI Task Manager with Pydantic v2 validation, logging, and pytest test suite.`）。
- 给仓库加上 3–5 个 **Topics** 标签：`python`、`pydantic`、`pytest`、`cli`、`clean-architecture`。
- 顺手在招聘平台浏览 3–5 个 **Python 后端开发实习生 / LLM 应用开发实习生** JD，看看它们对 Git、测试、FastAPI、SQL 的高频要求，把观察记录写进 [../week_review.md](../week_review.md)。

---

## 动手练习说明

本目录下为你准备了两份验收与文档工具：

1. [acceptance_checklist.md](./acceptance_checklist.md)：逐条细化的第 3 周验收核对表（涵盖仓库卫生、从零安装、核心功能、测试质量、日志与异常、README 质量六大维度）。请逐项实测并打勾。
2. [project_readme_template.md](./project_readme_template.md)：专业级开源/求职项目 README 模板，你可以直接参照它的结构来完善你的 Task Manager `README.md`。
3. 验收全部通过后，前往本周根目录填写 [../week_review.md](../week_review.md) 完成第 3 周周日复盘。

---

## 常见坑与排错指南

1. **坑 1：本地 `pytest` 通过，但在新目录克隆后 `pytest` 报 `ModuleNotFoundError`**
   - **原因**：原目录恰好在 IDE 里配置过 `PYTHONPATH`，而新目录没有。
   - **解决**：统一使用 `python -m pytest -v`，或在仓库根目录添加 `pyproject.toml` 配置：
     ```toml
     [tool.pytest.ini_options]
     pythonpath = ["src"]
     testpaths = ["tests"]
     ```
2. **坑 2：`requirements.txt` 缺少 `pytest` 或锁死了只在 Windows 有效的特殊包（如 `pywin32`）**
   - **解决**：检查 `requirements.txt`，对于小型项目推荐手工精简维护核心依赖（例如 `pydantic>=2.0,<3.0`、`python-dotenv>=1.0`、`pytest>=8.0`），或者区分 `requirements.txt` 与 `requirements-dev.txt`。
3. **坑 3：GitHub 网页上查看 README 时，代码块或目录树排版错乱**
   - **解决**：检查所有 Markdown 代码块是否成对闭合（三个反引号 `` ``` ``），推上 GitHub 后务必亲自在浏览器刷新查看最终渲染效果。
4. **坑 4：为了赶进度，验收标准有 2 项没做到就急着跳到第 4 周**
   - **提醒**：总计划的铁律是——**未达到本周验收标准前，不要跳过薄弱知识点**。FastAPI 直接建立在 Pydantic、pytest、logging 和模块化结构之上，花半天把漏洞补平比带着地基裂缝盖二楼快得多！

---

## 自测问答（不看资料能讲出来才算过）

1. 如果面试官现在打开你的 Task Manager GitHub 仓库，你能用 2 分钟讲清楚项目的目录结构、数据流向以及为什么引入 Pydantic、logging 和 pytest 吗？
2. 为什么需要通过“新建临时目录 `git clone` + 新建虚拟环境”来做项目验收？
3. 在第一阶段（第 1–3 周）学完后，写出一个“能跑的脚本”和写出一个“工程化项目”的核心差异体现在哪几个方面？

---

## 延伸阅读

- GitHub 官方文档 —— Managing your profile README：https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme
- Python Packaging Guide —— `pyproject.toml` 入门：https://packaging.python.org/en/latest/guides/writing-pyproject-toml/
