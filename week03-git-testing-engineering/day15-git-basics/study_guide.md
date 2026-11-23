# Day 15｜12 月 7 日：Git 基础

## 学习目标（当天应掌握）

- 理解 Git 与 GitHub 的本质区别，掌握版本控制的核心概念（工作区、暂存区、本地仓库、远程仓库）。
- 能独立使用 `git init`、`git status`、`git add`、`git commit`、`git log` 完成代码版本管理。
- 能正确编写 `.gitignore`，避免将虚拟环境、缓存文件、密钥文件提交到仓库。
- 能将前两周重构好的任务管理器（Task Manager）推送到 GitHub 远程仓库。

---

## 今日时间表

| 时间 | 时长 | 任务安排 |
|---|---:|---|
| 09:00–10:00 | 60 分钟 | 理解 Git 与 GitHub 的区别、Repository 概念、掌握 `git init` 与 `git status` |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 120 分钟 | 掌握 `git add`、`git commit`、`.gitignore` 与分支基础，完成本地 Git 演练任务 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 配置 GitHub 远程连接，将任务管理器项目上传到 GitHub 并检查文件清单 |
| 14:45–15:15 | 30 分钟 | 总结 Git 基本工作流，填写 `notes.md`，完成今日 Commit |

---

## 核心知识精讲

### 1. Git 和 GitHub 到底有什么区别？

很多初学者会把 Git 和 GitHub 混为一谈，记住一句话就能区分清楚：

- **Git** 是安装在你**本地电脑**上的**分布式版本控制系统（工具）**，不需要联网就能记录每一次代码修改历史、回退版本、切换分支。
- **GitHub** 是基于 Git 的**云端代码托管与协作平台（网站）**，用来存放远程仓库、展示个人项目、做 Pull Request 代码评审和团队协作（类似的平台还有 GitLab、Gitee）。

> 类比：Git 像是你手机上的相机和相册管理引擎，GitHub 像是你把照片同步上去、分享给别人看的云相册平台。

### 2. Repository（仓库）与 Git 的三个核心区域

当你在一个文件夹中执行 `git init` 后，Git 会在里面生成一个隐藏的 `.git/` 目录，这个文件夹就成了一个 **Git Repository（本地仓库）**。

Git 管理文件流转有三个核心区域，理解它就能看懂 90% 的 Git 命令：

```text
+-------------------+    git add     +-------------------+    git commit    +-------------------+
| Working Directory | -------------> |   Staging Area    | ---------------> | Local Repository  |
|   工作区（硬盘文件）  |                |   暂存区（Index）    |                  | 本地仓库（Commit历史）|
+-------------------+                +-------------------+                  +-------------------+
                                                                                      |
                                                                                  git push
                                                                                      v
                                                                            +-------------------+
                                                                            | Remote Repository |
                                                                            | 远程仓库（GitHub）  |
                                                                            +-------------------+
```

- **工作区（Working Directory）**：你平时在 VS Code 里直接编辑的文件。
- **暂存区（Staging Area / Index）**：准备纳入下一次提交的“待打包清单”。它的意义在于：即使你改了 5 个文件，也可以把相关的 2 个先 `git add` 打包成一个语义清晰的 commit，剩下 3 个另作一次 commit。
- **本地仓库（Local Repository）**：每次 `git commit` 都会生成一个不可变的快照（Snapshot），带着唯一的 SHA-1 哈希值、作者、时间和提交说明。

### 3. 首次使用配置与日常核心命令

在第一次提交代码前，先告诉 Git 你是谁（这些信息会写进每次 Commit 记录里）：

```bash
# 查看 Git 版本，确认已安装
git --version

# 配置全局用户名和邮箱（邮箱建议与 GitHub 账号一致）
git config --global user.name "Your Name"
git config --global user.email "your_email@example.com"

# 建议将默认主分支名统一设为 main
git config --global init.defaultBranch main

# 查看当前配置
git config --list
```

日常最高频的一组命令：

```bash
# 1. 初始化本地仓库
git init

# 2. 随时查看状态（排错第一命令！）
git status

# 3. 将改动加入暂存区
git add main.py           # 添加单个文件
git add src/              # 添加整个目录
git add .                 # 添加当前目录所有未忽略的改动（使用前务必先 git status 检查！）

# 4. 提交到本地仓库，并写清楚本次改动的意图
git commit -m "feat: initialize task manager project structure"

# 5. 查看提交历史
git log --oneline --graph --decorate
```

> **Commit Message 规范建议（Conventional Commits 入门）**：
> - `feat:` 新增功能（如 `feat: add task priority field`）
> - `fix:` 修复 Bug（如 `fix: handle empty task title`）
> - `docs:` 文档改动（如 `docs: add setup guide in README`）
> - `test:` 新增或修改测试（如 `test: add unit tests for delete_task`）
> - `chore:` 工程杂项（如 `chore: add .gitignore for python project`）

### 4. `.gitignore`：守住仓库干净与安全的第一道门

在 Python 和 AI Agent 项目中，**绝对不应该**把以下文件提交进 Git：
1. **虚拟环境目录**：`.venv/`、`venv/`（体积大、与本机路径绑定、用 `requirements.txt` 即可重建）。
2. **Python 编译缓存**：`__pycache__/`、`*.pyc`、`.pytest_cache/`。
3. **环境变量与密钥**：`.env`（里面往往存放 `OPENAI_API_KEY`、数据库密码等敏感信息，一旦上传公开仓库极易被盗刷！）。
4. **本地编辑器配置与临时数据**：`.vscode/`（除非团队统一规范）、`.idea/`、`.DS_Store`、运行时生成的临时日志 `*.log`。

`.gitignore` 基本匹配语法示例：

```gitignore
# 忽略所有 __pycache__ 目录
__pycache__/

# 忽略所有 .pyc 后缀文件
*.pyc

# 忽略虚拟环境与密钥文件
.venv/
.env

# 但保留环境变量示例文件（感叹号表示“例外，不忽略”）
!.env.example
```

> **关键细节**：`.gitignore` 只对**尚未被 Git 跟踪（Untracked）**的文件生效。如果某个文件之前不小心已经 `git add` 并 `git commit` 过了，后来再写进 `.gitignore` 是不会自动取消跟踪的，必须运行 `git rm --cached <文件名>` 将其从暂存区移除（保留本地磁盘文件）后再提交。

### 5. 分支基础与推送到 GitHub

**分支（Branch）** 本质上只是一个指向某次 Commit 的**轻量级可移动指针**。默认主分支叫 `main`，当你准备开发新功能时，可以开一条新分支（明天会深入演练分支与合并）：

```bash
# 查看本地分支（带 * 号的是当前所在分支）
git branch

# 查看本地与远程所有分支
git branch -a
```

将本地仓库关联并推送到 GitHub：

```bash
# 1. 在 GitHub 网页新建一个空仓库（注意：先不要勾选自动生成 README，避免首次 push 历史冲突）
# 2. 将远程仓库地址命名为 origin 关联到本地
git remote add origin https://github.com/<你的用户名>/<仓库名>.git
# 或使用 SSH 地址（推荐配置 SSH Key，后续免输令牌）：
# git remote add origin git@github.com:<你的用户名>/<仓库名>.git

# 3. 检查远程配置是否正确
git remote -v

# 4. 首次推送 main 分支，并用 -u 绑定上游追踪关系
git push -u origin main

# 5. 以后再推送只需简写：
git push
```

---

## 动手练习说明

请按顺序完成同目录下的两个实战文件：

1. 阅读并对照模板 [.gitignore.example](./.gitignore.example)，理解每一类忽略规则的含义。
2. 打开 [git_practice_tasks.md](./git_practice_tasks.md)，按步骤完成：
   - **任务 A**：在一个临时演练目录中完成初始化、配置 `.gitignore`、多次分批提交、查看 `git diff` / `git log`、模拟误加敏感文件并用 `git rm --cached` 补救。
   - **任务 B**：把你的 **Task Manager** 项目整理成规范的本地 Git 仓库，添加 `.gitignore`，检查无多余缓存/虚拟环境后，推送到你自己的 GitHub 远程仓库。

---

## 常见坑与排错指南

1. **坑 1：把 `.venv/` 或 `__pycache__/` 提交到了 GitHub**
   - **现象**：一次 commit 出现几千个文件，`git push` 极慢甚至报错超限。
   - **排错与修复**：先在 `.gitignore` 中加入 `.venv/` 和 `__pycache__/`，然后执行 `git rm -r --cached .venv __pycache__` 再 `git commit`。养成每次 `git add` 前先跑 `git status` 的习惯！
2. **坑 2：推送 GitHub 时报错 `Authentication failed` 或要求输入密码**
   - **原因**：GitHub 早已禁用账号密码方式进行 HTTPS 推送。
   - **解决**：方案一，在 GitHub Settings → Developer settings 生成 Personal Access Token (PAT) 代替密码；方案二（更推荐），生成本地 SSH Key（`ssh-keygen -t ed25519`）并将公钥 `.pub` 添加到 GitHub SSH Keys 中，使用 `git@github.com:...` 地址推送。
3. **坑 3：首次 `git push` 报错 `rejected - fetch first (non-fast-forward)`**
   - **原因**：在 GitHub 建仓库时顺手勾选了“Add a README file”，导致远程仓库比本地多了一个初始提交，两边提交历史没有共同祖先。
   - **解决**：如果远程只是自动生成的空 README，可先执行 `git pull origin main --allow-unrelated-histories` 合并后再 `git push -u origin main`（更省心的做法是新建仓库时保持完全空白）。
4. **坑 4：Windows 下出现大量 `warning: LF will be replaced by CRLF`**
   - **原因**：Windows 换行符是 `CRLF (\r\n)`，Linux/macOS 是 `LF (\n)`。
   - **解决**：在 Windows 上设置 `git config --global core.autocrlf true`（检出转为 CRLF，提交自动转为 LF），或者在 VS Code 右下角统一使用 LF 并设置 `core.autocrlf input`。

---

## 自测问答（不看资料能讲出来才算过）

1. Git 和 GitHub 分别是什么？没有网络的情况下能不能用 Git 提交代码和切换分支？
2. 工作区（Working Directory）、暂存区（Staging Area）和本地仓库（Local Repository）之间的关系是什么？为什么需要暂存区，而不是直接 commit？
3. 如果你不小心把 `.env` 里的 API Key 提交到本地仓库了，后来把 `.env` 加进 `.gitignore`，它会自动从 Git 跟踪里消失吗？正确处理步骤是什么？
4. `git push -u origin main` 中的 `-u`、`origin`、`main` 分别代表什么含义？

---

## 延伸阅读

- Pro Git 第 1 章 起步：https://git-scm.com/book/zh/v2/起步-关于版本控制
- Pro Git 第 2 章 Git 基础：https://git-scm.com/book/zh/v2/Git-基础-获取-Git-仓库
- GitHub 官方 Python `.gitignore` 模板：https://github.com/github/gitignore/blob/main/Python.gitignore
- GitHub 配置 SSH Key 官方文档：https://docs.github.com/en/authentication/connecting-to-github-with-ssh
