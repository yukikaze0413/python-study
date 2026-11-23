# Day 16｜12 月 8 日：Git 分支与协作基础

## 学习目标（当天应掌握）

- 理解 Git 分支的底层模型（指向 Commit 的可移动指针）以及 `HEAD` 的作用。
- 熟练使用 `git branch`、`git switch`（及传统 `git checkout`）、`git merge` 创建、切换、合并和删除分支。
- 理解合并冲突（Merge Conflict）产生的根本原因，能冷静看懂冲突标记并手动解决冲突。
- 理解 GitHub Pull Request（PR）的标准协作流程，并在自己的 Task Manager 仓库上走完一次“功能分支 → 推送 → 合并”流程。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 理解分支机制，掌握 `branch`、`checkout`、`switch`、`merge`（Fast-Forward vs Three-Way Merge） |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 理解冲突产生原因、亲手制造并解决 Merge Conflict、理解 Pull Request 基本流程 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 在自己的 Task Manager 项目上创建功能分支（如 `feat/task-search`），开发提交并合并回 `main` |
| 14:45–15:15 | 30 分钟 | 整理一份属于自己的 Git 高频命令速查表，更新 `notes.md` 并提交 |

---

## 核心知识精讲

### 1. 分支到底是什么？为什么不能直接在 `main` 上写所有代码？

在团队开发或维护自己的项目时，`main` 分支应该始终保持**可运行、测试通过的稳定状态**。如果你正在开发一个半成品功能（例如给 Task Manager 加“标签过滤”），直接改 `main` 会导致主线代码崩溃，而且此时如果突然要修一个紧急 Bug，就会进退两难。

在 Git 里，**分支不是复制整个项目文件夹**，它仅仅是一个保存着 40 位 Commit 哈希值的轻量级指针。创建一个新分支几乎是毫秒级完成的，零额外磁盘开销：

```text
C0 <--- C1 <--- C2 (main, HEAD)
```

当你从 `main` 创建并切换到 `feat/search` 分支，并提交了一个新 Commit `C3` 时：

```text
C0 <--- C1 <--- C2 (main)
                  \
                   C3 (feat/search, HEAD)
```

- `HEAD` 是一个特殊指针，指向**你当前正在工作的分支**。
- 切换分支时，Git 会移动 `HEAD`，并把工作区文件瞬间恢复成目标分支所指快照的样子。

### 2. `branch`、`switch` 与 `checkout` 的区别

Git 2.23 之后官方推荐使用职责更清晰的 `git switch` 专门切换分支（过去 `git checkout` 既切分支又恢复文件，容易让新手困惑）：

```bash
# 查看本地所有分支
git branch

# 仅创建新分支（不切换）
git branch feat/filter

# 切换到已有分支（推荐现代写法）
git switch feat/filter
# 等价旧写法：git checkout feat/filter

# 一步创建并切换到新分支（最高频！）
git switch -c feat/filter
# 等价旧写法：git checkout -b feat/filter

# 合并完成后，删除已合并的本地功能分支
git branch -d feat/filter

# 强制删除尚未合并的废弃分支（慎用）
git branch -D experiment/failed-idea
```

### 3. `git merge`：快进合并 vs 三方合并

合并分支的口诀只有一句：**先切回“接收改动的目标分支”（通常是 `main`），再合并“来源分支”**。

```bash
git switch main
git merge feat/filter
```

Git 合并时常见两种情况：

1. **快进合并（Fast-Forward）**：在 `feat/filter` 开发期间，`main` 分支**没有任何新提交**。Git 只需要把 `main` 指针直接向前挪到 `C3`，不会产生多余的合并提交。
   ```text
   C0 <--- C1 <--- C2 <--- C3 (main, feat/filter)
   ```
2. **三方合并（Three-Way Merge）**：在 `feat/filter` 开发期间，`main` 分支也有了新的提交 `C4`。此时两条历史分叉了，Git 会找到共同祖先 `C2`，把 `C2->C3` 和 `C2->C4` 的改动合并起来，自动生成一个新的**合并提交（Merge Commit `C5`）**。
   ```text
   C0 <--- C1 <--- C2 <--- C4 <--- C5 (main)
                     \            /
                      C3 (feat/filter)
   ```

### 4. Merge Conflict（合并冲突）是怎么产生的？如何解决？

当两个分支修改了**不同文件**，或者同一文件的**不同行**时，Git 可以自动合并。
**只有当两个分支修改了同一个文件的同一块（相邻）区域**，Git 无法替你判断该保留哪边时，才会暂停合并并抛出 **Merge Conflict**。

冲突并不是“把仓库搞坏了”，它只是 Git 礼貌地请你做一次人工裁决。发生冲突的文件里会出现如下三段标记：

```python
def format_task(title: str) -> str:
<<<<<<< HEAD
    return f"[TASK] {title}"
=======
    return f"- [ ] {title.strip()}"
>>>>>>> feat/pretty-format
```

读懂这 3 个分隔符：
- `<<<<<<< HEAD` 到 `=======` 之间：是**当前所在分支**（通常是 `main`）的代码。
- `=======` 到 `>>>>>>> feat/pretty-format` 之间：是**正要被合并进来分支**的代码。

**标准解决冲突 4 步法**：
1. 运行 `git status`，查看 `Unmerged paths` 列表确认哪些文件冲突。
2. 打开冲突文件，根据业务逻辑决定：保留上面、保留下面、还是**两者融合重写**。
3. **务必删干净** `<<<<<<<`、`=======`、`>>>>>>>` 这三行标记，并运行代码/测试确认逻辑正确。
4. 标记冲突已解决并完成提交：
   ```bash
   git add <已解决的冲突文件>
   git commit
   ```
   （如果中途发现合并太乱想反悔，随时可以运行 `git merge --abort` 完整退回到合并前状态！）

### 5. Pull Request（PR）基本协作流程

在真实实习团队中，**`main` 分支通常是受保护的（Protected Branch）**，禁止直接 `git push origin main`。标准团队协作流程（GitHub Flow）如下：

1. **同步最新主干**：`git switch main && git pull origin main`
2. **新建功能分支**：`git switch -c feat/add-priority`（命名规范：`feat/...`、`fix/...`、`docs/...`）
3. **本地开发与小步提交**：多次 `git add` + `git commit`
4. **推送功能分支到远程**：`git push -u origin feat/add-priority`
5. **在 GitHub 上发起 Pull Request (PR)**：
   - Base 分支选 `main`，Compare 分支选 `feat/add-priority`
   - 写清楚 **Why（为什么改）**、**What（改了什么）**、**How to Test（怎么验证的）**
6. **Code Review 与 CI 检查**：同事评论审查、自动化测试跑绿；如有修改意见，在本地该分支继续 commit 并 `git push`，PR 会自动更新。
7. **Merge PR & 清理分支**：在 GitHub 点击 Merge，然后本地切回 `main`，`git pull` 拉取最新代码并 `git branch -d feat/add-priority` 删除旧分支。

---

## 动手练习说明

请打开同目录下的实验手册 [branch_conflict_lab.md](./branch_conflict_lab.md)，按步骤完成两个实战实验：

1. **实验一（沙盒冲突演练）**：在独立沙盒目录中，亲手制造一次 Fast-Forward 合并和一次真正的 Merge Conflict，手动解决冲突并用 `git log --oneline --graph --all` 观察分叉与汇合图形。
2. **实验二（Task Manager 真实功能分支 + PR 演练）**：在你的 Task Manager 仓库上拉出一条功能分支（如 `feat/task-stats` 或 `feat/search-by-keyword`），提交并推送到 GitHub，在 GitHub 网页上亲自发起一个 Pull Request、自己做一次自我 Code Review 并完成合并，再把合并结果同步回本地 `main`。

---

## 常见坑与排错指南

1. **坑 1：工作区还有未提交修改时强行切分支，Git 报错 `Your local changes would be overwritten`**
   - **原因**：你要切换的目标分支也改了同一个文件，Git 怕覆盖掉你还没保存的心血。
   - **解决**：要么先在当前分支 `git commit`；要么用 `git stash` 把未完成的改动临时“暂存进储藏室”，切完分支办完事再 `git stash pop` 取出来。
2. **坑 2：解决冲突时忘了删除 `<<<<<<< HEAD` 等标记，导致 Python 报 `SyntaxError`**
   - **排错**：解决完冲突后，在 `git commit` 前一定要全局搜索 `<<<<<<<`，并至少运行一次程序或 `python -m py_compile` 检查语法。
3. **坑 3：不小心进入 `detached HEAD`（游离 HEAD）状态**
   - **现象**：用了 `git checkout <某个历史commit哈希>`，Git 提示 `You are in 'detached HEAD' state`。此时直接 commit 的内容一旦切回分支就容易“找不到”。
   - **解决**：如果只是查看旧代码，直接 `git switch main` 回来即可；如果真在游离状态写了重要代码，立刻执行 `git switch -c rescue-branch` 给它安一个新分支名字。
4. **坑 4：Merge 完在 GitHub 上点了合并，本地 `main` 却看不到新代码**
   - **原因**：GitHub 网页上合并的是**远程** `origin/main`，本地 `main` 指针不会自动移动。
   - **解决**：合并 PR 后，务必回到本地执行 `git switch main` 和 `git pull origin main`。

---

## 自测问答（不看资料能讲出来才算过）

1. Fast-Forward 合并和 Three-Way Merge（三方合并）的区别是什么？什么条件下会触发后者？
2. 为什么合并时有时完全自动成功，有时会报 Merge Conflict？冲突发生后想放弃本次合并应该运行什么命令？
3. 在公司实习时，为什么通常不能直接往 `main` 分支 `git push`，而必须通过 Feature Branch + Pull Request？
4. 什么是 `git stash`？在什么场景下会用到它？

---

## 延伸阅读

- Pro Git 第 3 章 Git 分支：https://git-scm.com/book/zh/v2/Git-分支-分支简介
- GitHub Flow 官方指南：https://docs.github.com/en/get-started/using-github/github-flow
- 互动可视化学分支神器（强烈推荐玩通前两关！）：https://learngitbranching.js.org/?locale=zh_CN
