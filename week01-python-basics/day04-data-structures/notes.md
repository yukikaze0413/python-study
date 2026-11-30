# Day 4 学习笔记｜列表、元组、字典与集合

- **日期**：2026 年 11 月 30 日
- **学习时长**：约 ___ 小时

---

## 一、今日学会的核心知识点

1. **`list` 常用增删改查与排序（`sort()` vs `sorted()`）**：
   - 有序、可变、允许重复；常用操作：`append()` 末尾追加、`insert()` 按位置插入、`remove()` 按值删除、`pop(idx)` 按索引弹出并返回。
   - **排序区别**：`list.sort()` 原地修改原列表，返回 `None`；`sorted(iterable, key=..., reverse=True)` 不改变原列表，返回排序后的新列表。
   - 遍历中删除元素时，用 `enumerate(students)` 找到索引后 `pop(i)` 并立即 `break`，避免边遍历边修改导致错位。
   - 判空用 `if not my_list:`（不要写成 `== None`，空列表 `[]` 不是 `None`）。

2. **`tuple` 的不可变性与解包用法**：
   - 有序、不可变、允许重复，适合存固定配置（如本练习中的 `menu_options`）、坐标、函数多返回值。
   - 支持解包：`lng, lat = (116.4, 39.9)`。
   - 单元素元组必须带逗号：`("only_one",)`，否则只是普通括号表达式。

3. **`dict` 的增删改查（`.get()`、`.pop()`、`.items()`）**：
   - 键值对映射，键唯一且不可变，按 key 查找速度极快（平均 O(1)）。
   - 取值用 `d.get("key", 默认值)` 可避免键不存在时抛出 `KeyError`。
   - 新增/修改直接赋值 `d["key"] = value`；安全删除用 `d.pop("key", None)`。
   - 遍历键值对常用 `for k, v in d.items():`。
   - **列表嵌套字典**（如 `students = [{"id": "S001", ...}, ...]`）是结构化数据、JSON 和 API 交互的常见形式。

4. **`set` 的去重特性与集合运算**：
   - 无序、元素唯一（自动去重），适合去重和高速成员判断（`in`）。
   - **创建空集合必须用 `set()`**，`{}` 创建的是空字典。
   - 常用方法：`add()` 添加、`discard()` 安全删除；集合推导式 `{s["subject"] for s in students}` 可快速提取去重后的科目。
   - 集合运算：交集 `&`、并集 `|`、差集 `-`。

5. **四大容器各自的适用场景总结**：

| 容器 | 有序 | 可变 | 允许重复 | 适用场景 |
|---|---|---|---|---|
| `list` | 是 | 是 | 是 | 需要按顺序存放、频繁增删改或排序的集合（如学生列表、消息记录） |
| `tuple` | 是 | **否** | 是 | 不希望被意外修改的固定数据（如菜单选项、坐标、多返回值） |
| `dict` | 是 | 是 | 键唯一 | 表达结构化对象或按唯一键快速查找（如单条学生记录、JSON） |
| `set` | 否 | 是 | **否** | 去重统计、白名单/黑名单高速判重、集合交并差运算 |

---

## 二、仍然模糊 / 卡壳的地方

- **列表判空习惯**：容易把空列表判断误写成 `== None`，应养成直接用 `if not students:` 的习惯。
- **列表嵌套字典的层级访问**：容易把列表直接当字典用（如 `students["id"]`），需要先遍历列表拿到单个字典 `s`，再取 `s["id"]`。
- **`while True` 校验循环的缩进与退出时机**：`break` 跳出循环后，真正保存数据（如 `students.append(...)`）的代码必须写在循环外部。
- **`lambda` 表达式配合 `sorted()` / `max()` / `min()`**：还不够熟练，后面结合 Day 5 函数再巩固。

---

## 三、报错与解决记录表

| 报错信息 | 触发场景 / 出错代码 | 根本原因 | 解决方案 |
|---|---|---|---|
| `TypeError: list indices must be integers or slices, not str` | 删除学生时写了 `enumerate(students["id"])` | `students` 是列表，不能用字符串键 `"id"` 索引 | 改为 `for i, v in enumerate(students):`，再访问 `v["id"]` |
| 无限死循环 | 添加成绩时超出 `0-100`，`while True` 中只打印提示未重新输入 | `else` 分支没有重新调用 `input()` 更新 `score` | 将 `try...except` 与 `0 <= score <= 100` 校验合并到同一个 `while True` 循环中 |
| 逻辑错误 / `ZeroDivisionError` | 查询和统计中写了 `if matches == None:` / `if students == None:` | 空列表 `[]` 不等于 `None`，导致判空失效、空列表时除以 0 | 统一改为 `if not matches:` / `if not students:` |
| 按学号查询始终无结果 | `kw.lower() == s["id"]` | 只把用户输入转了小写，未把 `s["id"]`（如 `"S001"`）转小写 | 两边统一转小写：`kw.lower() == s["id"].lower()` |
| 合法成绩未写入、非法成绩被写入 | `students.append(...)` 缩进在 `while True` 循环体内 | 合法成绩触发 `break` 直接跳过了 `append`，超范围时反而执行了 `append` | 将 `students.append(...)` 移到 `while True` 循环外部 |

---

## 四、Git Commit 记录

- Commit Hash：
- Commit Message：
- 推送状态：已本地提交 / 已推送 GitHub

---

## 五、明日待办（Day 5：函数与代码复用）

- [ ] 回顾今天 `exercise.py` 中 `main()` 代码是不是太长了？思考明天可以拆成哪几个函数（如 `add_student`、`list_students`、`search_students`、`delete_student`、`show_stats`）
- [ ] 预习函数定义、参数、返回值、局部变量与全局变量、递归
