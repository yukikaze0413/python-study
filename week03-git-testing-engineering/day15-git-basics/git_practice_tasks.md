# Day 15 动手练习：Git 基础与上传 GitHub 实战清单

> **练习原则**：不要只看命令，务必在终端（PowerShell / Git Bash）中亲手敲一遍，并观察每一步 `git status` 和 `git log` 的输出变化。

---

## 任务 A：本地沙盒仓库演练（预计 45 分钟）

在你的工作目录之外新建一个临时练习目录（例如 `D:\git-sandbox`），**不要**在当前学习仓库里嵌套 `git init`！

### Step 1：初始化与基础配置
- [ ] 检查全局身份配置：`git config user.name` 和 `git config user.email`
- [ ] 创建并进入 `D:\git-sandbox`，执行 `git init`
- [ ] 运行 `git status`，观察当前分支名和提示信息（记录分支名是 `main` 还是 `master`）

### Step 2：配置 `.gitignore` 并验证忽略规则
- [ ] 将本目录下的 `.gitignore.example` 复制到 `D:\git-sandbox\.gitignore`
- [ ] 在沙盒目录中手动创建以下测试文件/目录：
  - `app.py`（写一行 `print("hello git")`）
  - `.env`（写一行 `API_KEY=fake-secret-do-not-commit`）
  - `__pycache__/test.pyc`（随便写入任意内容）
  - `notes.log`（写一行 `INFO start`）
- [ ] 运行 `git status`，确认输出中**只出现** `.gitignore` 和 `app.py`，而 `.env`、`__pycache__/`、`notes.log` 全部被成功忽略！
- [ ] 使用 `git check-ignore -v .env` 验证是 `.gitignore` 中的哪一行规则命中了 `.env`。

### Step 3：分批次提交与查看差异
- [ ] 先只把 `.gitignore` 加入暂存区并提交：
  - `git add .gitignore`
  - `git commit -m "chore: add python gitignore rules"`
- [ ] 再把 `app.py` 加入暂存区并提交：
  - `git add app.py`
  - `git commit -m "feat: add initial app entrypoint"`
- [ ] 修改 `app.py`，新增一个 `greet(name)` 函数，此时**不要**立刻 `git add`：
  - 运行 `git diff`，观察工作区与暂存区的差异（绿色 `+` 与红色 `-`）
  - 运行 `git add app.py` 后，再运行 `git diff`（发现为空）与 `git diff --staged`（看到已暂存的差异）
  - 提交本次修改：`git commit -m "feat: add greet function"`
- [ ] 运行 `git log --oneline --stat`，检查 3 次提交记录是否清晰完整。

### Step 4：模拟“误跟踪敏感文件”的补救演练
- [ ] 创建一个新文件 `secret_backup.txt`，故意不把它写进 `.gitignore`，先执行 `git add secret_backup.txt` 和 `git commit -m "test: accidentally track secret"`。
- [ ] 现在把 `secret_backup.txt` 加进 `.gitignore`，然后修改 `secret_backup.txt` 的内容，再跑 `git status`。
  - **思考**：为什么已经加进 `.gitignore` 了，Git 仍然提示它被修改了？
- [ ] 使用正确命令解除跟踪但保留本地文件：
  - `# TODO: 在这里填入你实际执行的取消跟踪命令并验证`
  - 提示：`git rm --cached ...`
- [ ] 提交这次清理，并再次修改 `secret_backup.txt`，确认 `git status` 不再提示它！

---

## 任务 B：将你的 Task Manager 上传到 GitHub（预计 45 分钟）

### Step 1：检查项目状态
- [ ] 定位到你第 2 周重构完成的 Task Manager 项目目录。
- [ ] 确认项目目录中已经放置 `.gitignore`（务必忽略 `.venv/`、`__pycache__/`、`.env`、`*.log`）。
- [ ] 检查项目中是否包含任何硬编码的真实密码、Token 或私密路径。

### Step 2：本地初始化与提交
- [ ] 在 Task Manager 根目录执行 `git init`（如果尚未初始化）。
- [ ] 运行 `git status`，仔细核对即将纳入版本管理的文件列表。
- [ ] 完成至少 2 次语义清晰的本地 Commit（例如：基础设施/配置一次，核心业务代码一次）。

### Step 3：创建 GitHub 仓库并推送
- [ ] 登录 GitHub，点击右上角 `+` → `New repository`。
- [ ] 仓库名建议：`task-manager-python`（可先设为 Public，作为求职展示仓库雏形）。
- [ ] **不要勾选** `Add a README file` / `.gitignore` / `License`（保持空仓库）。
- [ ] 复制仓库地址（HTTPS 或 SSH），在本地执行：
  - `git remote add origin <你的仓库地址>`
  - `git remote -v`（确认地址无误）
  - `git push -u origin main`

### Step 4：线上验收检查
- [ ] 刷新 GitHub 仓库页面，确认代码已完整展示。
- [ ] 逐个点开文件夹检查：**没有** `.venv`、**没有** `__pycache__`、**没有** `.env`。
- [ ] 把你的 GitHub 仓库 URL 记录到今天的 `notes.md` 中！

---

## 挑战思考（选做）

1. 如何在不删除本地修改的前提下，把已经 `git add` 进暂存区的某个文件撤回工作区？（提示：查查 `git restore --staged <file>`）
2. 如何在不改动代码的情况下，把刚才手误写错的最后一次 commit message 修改过来？（提示：查查 `git commit --amend`）
