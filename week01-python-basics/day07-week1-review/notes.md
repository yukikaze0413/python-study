# Day 7 学习笔记｜第一周复盘与验收

- **日期**：2026 年 12 月 3 日
- **学习时长**：约 ___ 小时

---

## 一、今日学会的核心知识点（第 1 周综合贯通）

1. **命令行任务管理器的代码规模与分层结构**：
   - 完整脚本共约 400 行（含注释、验收测试与菜单框架，核心实现约 180 行），拆分为清晰的 **三层结构**：
     - **存储层**（`load_tasks`、`save_tasks`）：只负责 JSON 文件的读写与异常处理，不关心业务规则。
     - **业务层**（`generate_next_id`、`find_task_by_id`、`add_task`、`filter_tasks`、`search_tasks`、`toggle_task_done`、`delete_task`、`get_task_summary`）：纯数据操作，不调用 `input()`，方便被 `run_acceptance_tests()` 自动化断言测试。
     - **交互层**（`print_tasks`、`read_task_id`、`handle_*`、`main`）：负责命令行输入清洗、菜单分发、调用业务函数、触发保存与结果展示。
   - **分层收益**：业务逻辑与终端交互解耦后，改交互不影响核心逻辑，也能用脚本一键跑回归测试。

2. **为什么自增 ID 要用 `max(...) + 1` 而不是 `len(tasks) + 1`？**：
   - 假设已有任务 ID `[1, 2, 3]`，删除中间任务 `2` 后剩下 `[1, 3]`，此时 `len(tasks)` 为 `2`。
   - 如果用 `len(tasks) + 1`，新任务 ID 会生成 `3`，与已有任务 `3` **发生 ID 冲突**，后续按 ID 查找、切换状态或删除都会出错。
   - 使用 `max(t["id"] for t in tasks) + 1`（空列表时返回 `1`），会生成 `4`，保证 ID 严格递增且永不重复。

3. **本周 6 天里哪一天对今天写完整项目帮助最大？**：
   - **Day 4（数据结构）+ Day 5（函数与作用域）+ Day 6（文件、异常与 JSON）** 共同构成了今天项目的骨架：
     - Day 4 的 `list[dict]` 列表嵌套字典模型与列表推导式，支撑了所有增删改查和筛选；
     - Day 5 的函数拆分、默认参数、元组多返回值 `(bool, result)`，让业务层和交互层边界清晰；
     - Day 6 的 `pathlib.Path`、`json.load/dump` 与 `try/except`，实现了安全可靠的本地持久化。

---

## 二、仍然模糊 / 卡壳的地方

- **数据类型边界容易疏忽**：`input()` 永远返回 `str`，在 `match` 分支里误写成整数 `case 1:`，在 `handle_toggle` / `handle_delete` 里直接传字符串给需要整数 `task_id` 的业务函数；`filter_tasks` 中误把布尔值 `t["done"]` 直接与字符串 `"done"` / `"todo"` 比较。
- **条件判断、赋值与缩进细节**：`add_task` 里将 `if not clean_title:` 写反；`toggle_task_done` 一度把赋值 `=` 写成比较 `==`、固定赋 `True` 而不是 `not t["done"]` 翻转，且 `return` 缩进错位导致第一次循环就提前返回。
- **状态变更后的持久化与默认值处理**：`handle_toggle`、`handle_delete` 修改内存列表后容易漏调 `save_tasks(DATA_FILE, tasks)`；`handle_add` 需用 `input(...).strip() or "medium"` 支持回车默认值；`get_task_summary` 的完成率容易忘记 `* 100` 换算成百分比。

---

## 三、报错与解决记录表

| 报错信息 | 触发场景 / 出错代码 | 根本原因 | 解决方案 |
|---|---|---|---|
| `AssertionError`（`add_task` 返回 `False`） | `add_task` 中写成了 `if clean_title: return (False, ...)` | 判空条件写反，非空标题反而被拒绝 | 改为 `if not clean_title:` |
| `KeyError: 'status'` / 筛选结果始终为 `[]` | `filter_tasks` 中访问 `s["status"]`，后来改为 `s["done"] == status` | 任务字典没有 `"status"` 键；改为 `"done"` 后又拿布尔值与字符串 `"done"`/`"todo"` 直接比较 | 按 `status` 分支判断：`"all"` 返回 `list(tasks)`、`"todo"` 筛 `not t["done"]`、`"done"` 筛 `t["done"]` |
| 切换完成状态无效或无法取消完成 | `toggle_task_done` 中写 `t["done"] == True`、`return t` 缩进在 `if` 外，后改为 `t["done"] = True` | 误用比较符 `==`、缩进导致首轮提前返回；写死 `True` 无法从已完成切回待办 | 修正缩进并改为 `t["done"] = not t["done"]`（也可直接复用 `find_task_by_id`） |
| 菜单选择 `1/2/3` 全部落入无效分支 | `handle_list` 用 `match num:` 匹配整数 `case 1:` / `2` / `3` | `input()` 返回字符串 `"1"`，与整数 `1` 不相等 | 改为匹配字符串 `case "1":` / `"2"` / `"3"`，并补 `case _:` |
| 命令行删除/切换任务找不到 ID 且重启后还原 | `handle_delete` / `handle_toggle` 直接用 `input()` 且漏调 `save_tasks` | 传入业务层的是字符串而非整数，匹配失败；修改内存后未落盘 | 统一改用 `read_task_id()` 读取整数 ID，操作成功后立即调用 `save_tasks(DATA_FILE, tasks)` |
| 回车输入优先级被拒绝 | `handle_add` 直接回车传 `""` 给 `add_task` | 空字符串不在 `VALID_PRIORITIES` 中 | 改为 `priority = input("请输入优先级").strip() or "medium"` |
| 完成率数值偏小（如 `0.33` 而非 `33.3`） | `get_task_summary` 中写 `cr = done / total` | 未将比例换算为 `0.0 ~ 100.0` 百分比 | 改为 `cr = (done / total) * 100` |

---

## 四、Git Commit 记录

- Commit Hash：
- Commit Message：
- 推送状态：已本地提交 / 已推送 GitHub

---

## 五、明日待办（进入第 2 周：Python 进阶、面向对象与模块化）

- [ ] 已完整填写 [`../week_review.md`](../week_review.md)
- [ ] 针对第 1 周仍薄弱的知识点做专项补练：类型转换与边界校验（`str`/`int`/`bool`）、函数复用与缩进排查、CLI 交互体验与持久化一致性
- [ ] 明天开启 `week02` 学习！
