# Day 16 动手实验：分支合并、冲突解决与 PR 协作演练

> **实验目标**：通过亲手“制造一次冲突并亲手修好它”，彻底消除对 Merge Conflict 的恐惧，并在自己的 Task Manager 仓库上跑通完整的 GitHub PR 流程。

---

## 实验一：沙盒仓库 —— Fast-Forward 与 Merge Conflict 实战（预计 50 分钟）

在你的工作目录之外新建临时目录 `D:\git-branch-lab`（不要在主学习仓库里嵌套 `git init`）。

### Part 1：演练 Fast-Forward 合并
- [ ] 初始化仓库并创建初始文件 `config.py`：
  ```python
  APP_NAME = "TaskManager"
  VERSION = "0.1.0"
  MAX_TASKS = 50
  ```
- [ ] 提交初始版本：`git add config.py && git commit -m "chore: add initial config"`
- [ ] 创建并切换到功能分支：`git switch -c feat/increase-limit`
- [ ] 将 `MAX_TASKS` 改为 `100`，提交：`git commit -am "feat: increase max tasks to 100"`
- [ ] 切回 `main` 分支并合并：`git switch main && git merge feat/increase-limit`
- [ ] **观察输出**：终端是否出现了 `Fast-forward` 字样？为什么没有生成新的 Merge Commit？
- [ ] 清理已完成的功能分支：`git branch -d feat/increase-limit`

### Part 2：亲手制造并解决一次 Merge Conflict
- [ ] 确保当前在 `main` 分支，创建并切换到分支 A：`git switch -c feat/rename-app-a`
- [ ] 修改 `config.py` 中的 `APP_NAME` 和 `VERSION`：
  ```python
  APP_NAME = "AI Task Manager Pro"
  VERSION = "0.2.0-alpha"
  MAX_TASKS = 100
  ```
- [ ] 提交分支 A 的改动：`git commit -am "feat: rename app on branch A"`
- [ ] **切回 `main` 分支**：`git switch main`（注意观察 `config.py` 瞬间变回旧内容！）
- [ ] 在 `main` 分支上直接修改同一处代码（模拟同事抢先合并了另一份改动）：
  ```python
  APP_NAME = "Smart Task CLI"
  VERSION = "0.2.0"
  MAX_TASKS = 100
  ```
- [ ] 在 `main` 上提交：`git commit -am "feat: update app name and version on main"`
- [ ] 现在尝试把 `feat/rename-app-a` 合并到 `main`：
  ```bash
  git merge feat/rename-app-a
  ```
- [ ] **观察冲突现象**：
  - [ ] 终端提示 `CONFLICT (content): Merge conflict in config.py`
  - [ ] 运行 `git status`，查看 `both modified: config.py`
  - [ ] 打开 `config.py`，找到 `<<<<<<< HEAD`、`=======`、`>>>>>>> feat/rename-app-a`
- [ ] **手动解决冲突**：
  - 业务决定：`APP_NAME` 保留 `"AI Task Manager Pro"`，`VERSION` 保留 `"0.2.0"`。
  - 删除所有冲突标记符号，保存文件。
  - 运行 `python -m py_compile config.py` 确认没有残留语法错误。
- [ ] **完成合并提交**：
  - `# TODO: 运行 git add 与 git commit 完成三方合并提交`
- [ ] **查看合并拓扑图**：
  - 运行 `git log --oneline --graph --all --decorate`
  - 你应该能看到清晰的“分叉 → 汇合”双线拓扑图！

---

## 实验二：在 Task Manager 仓库上走通 GitHub PR 流程（预计 45 分钟）

回到你昨天推送到 GitHub 的 **Task Manager** 仓库：

- [ ] 1. 确保本地在 `main` 且处于最新状态：`git switch main && git pull origin main`
- [ ] 2. 创建功能分支，例如：`git switch -c feat/task-summary`
- [ ] 3. 在功能分支上为 Task Manager 增加一个小而实用的功能（二选一或自定）：
  - 选项 A：新增任务统计输出（总任务数、已完成数、待办数、完成率百分比）
  - 选项 B：新增按关键词不区分大小写搜索任务的功能
- [ ] 4. 本地运行程序确认新功能正常，使用清晰 Commit Message 提交代码。
- [ ] 5. 将功能分支推送到 GitHub：
  ```bash
  git push -u origin feat/task-summary
  ```
- [ ] 6. 打开 GitHub 仓库页面，点击 `Compare & pull request`：
  - 填写规范的 PR 标题（如 `feat: add task summary statistics`）
  - 在 PR 描述里写清：**改动背景 / 主要改动点 / 自测方式**
  - 点开 `Files changed` 标签页，逐行审阅自己的代码 Diff（养成自我 Code Review 习惯！）
- [ ] 7. 点击 `Merge pull request` 合并到 `main`，并在 GitHub 上点击 `Delete branch` 删除远程功能分支。
- [ ] 8. 回到本地终端同步主干并清理本地分支：
  ```bash
  git switch main
  git pull origin main
  git branch -d feat/task-summary
  ```

---

## 任务三：整理你的个人 Git 命令速查表（填入下方空白处）

请不看教程，先凭记忆填写下表，填完再核对修正：

| 场景 | Git 命令 |
|---|---|
| 初始化本地仓库 | `# TODO` |
| 查看当前工作区与暂存区状态 | `# TODO` |
| 查看尚未暂存的改动 / 已暂存的改动 | `# TODO` |
| 创建并切换到新分支 `feat/xxx` | `# TODO` |
| 把 `feat/xxx` 合并到当前分支 | `# TODO` |
| 合并冲突太乱，放弃本次合并回到合并前 | `# TODO` |
| 临时保存未完成修改以便切换分支 / 恢复暂存 | `# TODO` |
| 图形化查看简洁提交历史 | `# TODO` |
| 取消跟踪某文件但保留本地磁盘文件 | `# TODO` |
| 将远程最新代码拉取到本地 `main` | `# TODO` |
