# Day 14 多文件任务管理器重构与验收清单

请对照以下清单，独立将你的任务管理器重构为结构清晰的多文件项目（建议放在 `day13-exceptions-async-review/task_manager_v2/` 目录下）。每完成一项打勾确认。

---

## 一、项目结构与工程规范

- [x] 不再是单文件脚本，已按职责拆分为包（含 `__init__.py`）与清晰入口 `main.py`：
  - [x] `exceptions.py`：自定义业务异常（至少包含基类 `TaskAppError`、`TaskNotFoundError`、`InvalidTaskError`）
  - [x] `models.py`：`Task`（及可选 `User` / `UrgentTask`），实现 `__str__`、`__repr__`、`to_dict`、`from_dict`
  - [x] `storage.py`：JSON 持久化读写，使用 `with open(..., encoding="utf-8")`
  - [x] `manager.py`：`TaskManager`，通过组合管理任务并委托 `storage` 存取数据
  - [x] `main.py`：仅负责 CLI 菜单交互与顶层异常捕获
- [x] 模块间无循环导入（依赖方向清晰单向）。
- [x] 业务模块（`models.py` / `manager.py` / `storage.py`）中不含 `input()`。
- [x] 已创建独立的 `.venv` 虚拟环境，且已在其中成功运行程序。
- [x] 已生成 `requirements.txt`，并通过 `git status` 确认 `.venv/` 未被纳入版本控制。
- [x] 项目根目录已编写 `README.md`（含简介、目录结构、安装与运行命令）。

---

## 二、核心功能测试

- [x] 新增普通任务（支持标题和优先级）并返回自增 ID。
- [x] 查看全部任务 / 仅查看未完成任务（使用优雅的 `__str__` 格式化输出）。
- [x] 按关键词或优先级筛选任务（尝试运用列表推导式或 `lambda` 排序）。
- [x] 将指定任务标记为已完成。
- [x] 删除指定 ID 的任务。

---

## 三、异常与边界情况检查

- [x] 新增空标题或纯空格标题 → 抛出 `InvalidTaskError`，CLI 给出友好提示且不崩溃。
- [x] 输入非法优先级（如 `"super_high"`）→ 抛出 `InvalidTaskError`，CLI 友好提示。
- [x] 完成/删除不存在的任务 ID（如 `999`）→ 抛出 `TaskNotFoundError`，CLI 友好提示。
- [x] 在 CLI 中输入非数字作为任务 ID（如 `"abc"`）→ 程序不崩溃，提示输入有效数字。
- [x] 删除数据文件后首次启动 → 自动初始化空任务列表，不报错。
- [x] 手动往 JSON 文件写入损坏内容（如 `"{bad json"`）再启动 → 优雅降级或给出清晰错误提示，不出现未捕获堆栈。

---

## 四、数据持久化验证

- [x] 新增 2 条任务并完成第 1 条 → 退出程序 → 重新启动程序 → 确认 2 条任务及完成状态均完整保留。
- [x] 重启后再新增第 3 条任务 → 确认新任务 ID 为 `3`（不会重置为 `1` 覆盖旧数据）。

---

## 五、第二周综合能力复核

- [x] 至少在一处合理应用了本周进阶特性（如 `@timer` 计时装饰器、自定义上下文管理器、生成器统计任务日志，或异步模拟提醒）。
- [x] 已填完 [notes.md](notes.md) 和 [../week_review.md](../week_review.md)。
- [ ] 已完成第 2 周最终 Git Commit 并检查提交记录清晰整洁。（待手动确认提交）
