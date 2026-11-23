# Day 6 学习笔记｜文件操作、异常与 JSON

- **日期**：2026 年 11 月 28 日
- **学习时长**：约 ___ 小时

---

## 一、今日学会的核心知识点

1. `with open()` 常用模式（`r` / `w` / `a`）与 UTF-8 编码注意事项：
2. `pathlib.Path(__file__).resolve().parent` 解决路径问题的原理：
3. `json.load` / `json.dump` / `json.loads` / `json.dumps` 对比：
4. `try / except / else / finally` 各分支的执行时机与最佳实践：

---

## 二、仍然模糊 / 卡壳的地方

- 
- 

---

## 三、报错与解决记录表

| 报错信息 | 触发场景 / 出错代码 | 根本原因 | 解决方案 |
|---|---|---|---|
| 例：`json.decoder.JSONDecodeError` | 手动破坏 `students.json` 后运行程序 | JSON 语法不合法或文件为空 | 捕获 `json.JSONDecodeError` 并降级返回 `[]` |
| | | | |
| | | | |

---

## 四、Git Commit 记录

- Commit Hash：
- Commit Message：
- 推送状态：已本地提交 / 已推送 GitHub

---

## 五、明日待办（Day 7：第一周复盘与验收）

- [ ] 明天独立完成命令行任务管理器，今天确认所有 Day 1–Day 6 代码都能跑通
- [ ] 准备好填写 `week01-python-basics/week_review.md`
