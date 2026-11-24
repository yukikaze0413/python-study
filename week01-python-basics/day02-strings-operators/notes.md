# Day 2 学习笔记｜字符串与运算符

- **日期**：2026 年 11 月 24 日
- **学习时长**：约 ___ 小时

---

## 一、今日学会的核心知识点

1. 字符串索引与切片规则（含负索引与步长）：
2. 常用字符串方法速查（`strip` / `split` / `join` / `replace` / `lower` / `count` 等）：
3. f-string 常用格式（小数位、对齐、百分比）：
4. 算术、比较、逻辑与 `in / not in` 运算符要点：

---

## 二、仍然模糊 / 卡壳的地方

- 列表与字典的创建
- .join\\.append

---

## 三、报错与解决记录表

| 报错信息 | 触发场景 / 出错代码 | 根本原因 | 解决方案 |
|---|---|---|---|
| 例：`IndexError: string index out of range` | 对空字符串执行 `text[0]` | 空字符串长度为 0，不存在索引 0 | 访问前先判断 `if text:` 或用切片 `text[:1]` |
| | | | |
| | | | |

---

## 四、Git Commit 记录

- Commit Hash：
- Commit Message：
- 推送状态：已推送 GitHub

---

## 五、明日待办（Day 3：条件判断与循环）

- [ ] 复查今天边界测试有没有漏掉空字符串/纯空格情况
- [ ] 预习 `if / elif / else`、`for`、`while`、`break`、`continue`
