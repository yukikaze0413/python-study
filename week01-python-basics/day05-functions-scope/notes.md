# Day 5 学习笔记｜函数与代码复用

- **日期**：2026 年 12 月 1 日
- **学习时长**：约 ___ 小时

---

## 一、今日学会的核心知识点

1. **函数参数类型（位置参数、默认参数、关键字参数）与多返回值**：
   - **位置参数**：按定义顺序依次传入，调用时所有位置参数必须写在关键字参数前面，否则报 `SyntaxError`。
   - **默认参数**：定义时赋予默认值（如 `def print_students(students, sort_by_score=True):`），调用时可省略。**注意可变默认参数陷阱**：绝对不能写 `items=[]`，应写 `items=None` 并在函数内初始化。
   - **关键字参数**：调用时显式指定参数名（如 `print_students(students, sort_by_score=False)`），可读性强且不依赖顺序。
   - **多返回值**：本质是返回一个元组（如 `return True, "添加成功"`），调用处可直接解包 `ok, info = add_student(...)`。
   - **`print` vs `return`**：`print()` 只负责屏幕显示，调用者拿不到结果；`return` 把数据交还给调用者并立即结束函数。函数不写 `return` 默认返回 `None`。

2. **局部变量、全局变量与作用域要点**：
   - **局部变量**：在函数内部定义，只在函数执行期间存在，函数结束后销毁。
   - **全局变量**：在模块顶层定义，函数内可读，但不能直接重新赋值（直接 `count += 1` 会触发 `UnboundLocalError`）。
   - **避免滥用 `global`**：工程上应通过**参数传入数据、`return` 返回结果**，而不是靠全局变量偷偷通信；全大写的全局常量（只读不改）除外。
   - **可变对象传参**：`list` / `dict` 作为参数传入函数时传递的是引用，函数内执行 `students.append(...)` 或 `students.pop(i)` 会直接修改外部原列表；如需保留原顺序（如排序展示），应使用 `sorted()` 返回新列表。

3. **为什么“数据逻辑层”和“交互打印层”要拆分？今天重构后的感受**：
   - **可自动化测试**：数据逻辑函数（`add_student`、`search_students`、`delete_student`、`calculate_stats`）不调用 `input()` 和 `print()`，可以直接用 `run_logic_tests()` 中的 `assert` 批量验证，不用每次手动敲键盘测菜单。
   - **代码更清爽易维护**：Day 4 把所有逻辑塞在 `main()` 的一个大 `while` 循环里，超过 80 行；Day 5 拆分成“数据逻辑层 + `handle_*` 交互层 + `main()` 调度层”后，每个函数只做一件事，定位和修改 Bug 快了很多。
   - **高复用性**：例如 `find_student_by_id` 可以被 `add_student` 复用查重，`print_students` 可以同时被查看全部、按录入顺序查看和查询结果展示复用。

4. **递归的两大要素（基线条件、递归步骤）**：
   - **基线条件（Base Case）**：递归的停止条件（如 `recursive_sum` 中 `if not numbers: return 0`），缺少会导致无限递归并抛出 `RecursionError`。
   - **递归步骤（Recursive Step）**：将问题规模严格缩小并调用自身（如 `numbers[0] + recursive_sum(numbers[1:])`），逐步逼近基线条件。
   - 树结构、目录遍历、嵌套 JSON 适合递归；普通线性求和与遍历在工程中优先用循环或内置函数，更高效且不爆栈。

5. **我总结的 3 条函数设计原则**：
   - **单一职责（SRP）**：一个函数只干一件事，动词开头命名（如 `add_student`、`calculate_stats`），计算逻辑和 `input()/print()` 分离。
   - **善用卫语句（早返回）**：把判空、非法参数等异常情况放在函数开头用 `if not ...: return ...` 提前拦截，减少多层 `if/else` 嵌套，也能有效避免把条件写反。
   - **清晰的数据流向**：不依赖 `global`，需要的数据通过参数传入，产出通过 `return` 返回；数据清洗（如 `.strip()`）后应存入清洗过的干净数据。

---

## 二、仍然模糊 / 卡壳的地方

- **`if not ...` 条件判断容易写反**：在多个函数（`add_student`、`search_students`、`calculate_stats`、`handle_delete`、`handle_stats`）中把“空值拦截”和“正常执行”的分支写反了，需要刻意练习“先拦截异常并早返回”的写法。
- **复合布尔表达式的优先级**：`not a or b or c` 等价于 `(not a) or b or c`，要判断“任一为空”必须写成 `not a or not b or not c`。
- **赋值 `=` 与比较 `==` 混用**：在 `delete_student` 中曾误写成 `flag == True`，其实找到目标直接 `return students.pop(i)` 更简洁。
- **函数复用意识还需加强**：例如 `handle_search` 应直接把搜索结果传给 `print_students()` 格式化输出，而不是直接 `print` 原始字典列表。

---

## 三、报错与解决记录表

| 报错信息 | 触发场景 / 出错代码 | 根本原因 | 解决方案 |
|---|---|---|---|
| `UnboundLocalError` / `ZeroDivisionError` | `calculate_stats` 中把空列表判断写成了 `if not students:` 后直接执行统计 | 条件写反：空列表进入计算除以 0，非空列表跳过计算导致变量未定义 | 改为卫语句：开头 `if not students: return None`，后面写正常统计逻辑 |
| `AttributeError: 'dict' object has no attribute 'set'` | `calculate_stats` 中写 `subject = {}` 和 `subject.set(s["subject"])` | `{}` 创建的是空字典不是集合，且集合添加元素的方法是 `.add()` | 改为 `subjects = set()` 并使用 `subjects.add(s["subject"])` |
| `KeyError: 'subjects'` | `calculate_stats` 返回字典的键写成了 `"subject"` | 键名单复数拼写不一致（测试和 `handle_stats` 读取的是 `"subjects"`） | 统一改为 `"subjects"` |
| 搜索结果为空 / 漏查姓名 | `search_students` 写了 `if not clean_key:` 且只用 `clean_key in s["id"]` | 条件写反、漏了 `s["name"]`，且未对 `s["id"]` 和 `s["name"]` 转 `.lower()` | 空关键词直接 `return []`；匹配条件改为 `clean_key in s["id"].lower() or clean_key in s["name"].lower()` |
| `delete_student` 永远返回 `None` | 循环内写了 `flag == True` | 把赋值 `=` 写成了比较 `==`，`flag` 始终为 `False` | 去掉 `flag`，匹配到学号时直接 `return students.pop(i)`，循环结束 `return None` |
| 删除/统计提示语完全相反 | `handle_delete` / `handle_stats` 中写了 `if not delete_student(...): print("删除成功")` | 成功时返回非空字典（真值），失败返回 `None`（假值），加了 `not` 导致分支反转 | 先用变量接住返回值（如 `removed = delete_student(...)`），再按 `if removed:` / `if not stats:` 分支处理 |

---

## 四、Git Commit 记录

- Commit Hash：
- Commit Message：
- 推送状态：已本地提交 / 已推送 GitHub

---

## 五、明日待办（Day 6：文件操作、异常与 JSON）

- [ ] 确认 `run_logic_tests()` 全部断言通过
- [ ] 预习 `with open()`、文件路径、JSON 读写与 `try / except / finally`
