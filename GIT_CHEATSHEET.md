# Git 常用命令速查表（精简备查版）

> 原第 3 周的 2 天 Git 专项练习已从主线移除，日常开发边用边查本表即可。

## 1. 日常提交工作流
| 场景 | 命令 |
|---|---|
| 初始化仓库 | `git init` |
| 查看工作区与暂存区状态 | `git status` |
| 查看未暂存 / 已暂存差异 | `git diff` / `git diff --staged` |
| 暂存并提交 | `git add <file>` → `git commit -m "feat: ..."` |
| 查看简洁提交历史（带分支图） | `git log --oneline --graph --all --decorate -n 20` |
| 修改最后一次提交说明 | `git commit --amend -m "new message"` |

## 2. 分支与远程协作
| 场景 | 命令 |
|---|---|
| 创建并切换新分支 | `git switch -c feat/xxx` |
| 切回主分支并拉取最新代码 | `git switch main && git pull origin main` |
| 合并功能分支到当前分支 | `git merge feat/xxx` |
| 冲突太乱，取消本次合并 | `git merge --abort` |
| 删除已合并本地分支 | `git branch -d feat/xxx` |
| 首次推送并绑定上游分支 | `git push -u origin main` |

## 3. 撤销与安全补救
| 场景 | 命令 |
|---|---|
| 将已 `git add` 的文件撤回工作区 | `git restore --staged <file>` |
| 丢弃工作区某文件的未提交改动 | `git restore <file>` |
| 临时保存未提交改动 / 恢复 | `git stash` / `git stash pop` |
| 误提交 `.env` 等敏感文件后取消跟踪（保留本地文件） | `git rm --cached .env`（再加入 `.gitignore` 并提交） |
| 检查 `.gitignore` 哪条规则命中了某文件 | `git check-ignore -v <file>` |

## 4. Python / AI 项目 `.gitignore` 必写项
```gitignore
.venv/
__pycache__/
*.pyc
.env
.env.local
*.log
*.db
.pytest_cache/
chroma_db/
```
