# Day 6 学习笔记｜文件操作、异常与 JSON

- **日期**：2026 年 12 月 2 日
- **学习时长**：约 ___ 小时

---

## 一、今日学会的核心知识点

1. **`with open()` 常用模式（`r` / `w` / `a`）与 UTF-8 编码注意事项**：
   - **`with` 上下文管理器**：离开 `with` 代码块时（即使中途抛异常），Python 会自动关闭文件句柄，避免资源泄漏或写入不完整。
   - **常用模式**：
     - `"r"`：只读（默认），文件不存在时抛 `FileNotFoundError`。
     - `"w"`：覆盖写入，文件不存在自动创建，已存在会**清空原内容**（慎用）。
     - `"a"`：追加写入，保留原内容并在末尾追加，常用于日志。
     - `"x"`：独占创建写入，文件已存在时抛 `FileExistsError`（防误覆盖）。
   - **Windows 编码铁律**：Windows 默认编码常为 `gbk`，读写含中文的文本文件时**必须显式指定 `encoding="utf-8"`**，否则容易出现 `UnicodeDecodeError` 或乱码。

2. **`pathlib.Path(__file__).resolve().parent` 解决路径问题的原理**：
   - 直接写相对路径（如 `"students.json"`）依赖“当前终端的工作目录（CWD）”，在不同目录下运行脚本会找不到同目录数据文件。
   - `__file__` 指向当前 `.py` 文件路径，`.resolve()` 转为规范绝对路径，`.parent` 取其所在目录；再用 `/` 运算符拼接文件名（如 `BASE_DIR / "students.json"`），跨平台（Windows/Linux/macOS）兼容且 `open()` 可直接接收 `Path` 对象。

3. **`json.load` / `json.dump` / `json.loads` / `json.dumps` 对比**：
   - **记忆口诀**：不带 `s` 操作**文件对象**，带 `s` 操作**字符串（string）**；`dump(s)` 是序列化（Python → JSON），`load(s)` 是反序列化（JSON → Python）。
   - `json.dump(obj, fp, ensure_ascii=False, indent=2)`：写入 JSON 文件，返回 `None`。`ensure_ascii=False` 保留中文不转义，`indent=2` 美化缩进。
   - `json.load(fp)`：从文件对象读取并还原为 Python 对象（`dict` / `list` 等）。
   - `json.dumps(obj, ...)` / `json.loads(s)`：在内存中做 Python 对象与 JSON 字符串互转，常用于 API / LLM 响应解析和调试打印。
   - **注意事项**：JSON 键名和字符串必须用双引号、不支持尾逗号和注释；`set`、`datetime` 等类型不能直接序列化（抛 `TypeError`）；`tuple` 序列化后再读回会变成 `list`。

4. **`try / except / else / finally` 各分支的执行时机与最佳实践**：
   - `try`：只放可能出错的核心代码，不要把整段业务逻辑全包进去。
   - `except`：优先捕获**具体异常**（如 `FileNotFoundError`、`json.JSONDecodeError`、`OSError`、`ValueError`），**子类异常写在父类之前**（`FileNotFoundError` 写在 `OSError` 之前），禁止裸 `except:` 吞掉未知 Bug。
   - `else`：仅当 `try` 块完全没有抛异常时才执行，适合放正常流程的后续逻辑（如打印加载条数并返回数据）。
   - `finally`：无论是否发生异常、甚至前面已经 `return`，都会执行，常用于资源清理或记录状态日志。

---

## 二、仍然模糊 / 卡壳的地方

- **异常分支遗漏 `return`**：在 `load_students` 的 `except OSError` 分支忘记 `return []`，会导致函数隐式返回 `None`，进而在后续遍历/修改时引发连锁崩溃。
- **函数职责边界与复用**：`find_student` 原本只应按学号精确查找，混入姓名匹配后导致 `update_student_score` 在传入姓名时匹配不一致、隐式返回 `None`；另外找到字典对象后直接改 `result["score"]` 即可，无需再写一遍 `for` 循环。
- **输入清洗与查重边界**：`add_student` 容易漏掉 `.strip()` 和学号去重；`import_sample_data` 查重时要注意大小写一致，且应根据 `add_student` 的返回值 `(ok, msg)` 决定是否递增导入计数。
- **交互层展示与反馈**：列表展示和查询结果应格式化输出（而不是直接 `print(s)` 打印原始字典），且增删改导入成功及退出保存时都应给出明确的状态反馈。

---

## 三、报错与解决记录表

| 报错信息 | 触发场景 / 出错代码 | 根本原因 | 解决方案 |
|---|---|---|---|
| `json.decoder.JSONDecodeError` | 手动破坏 `students.json` 或文件为空时运行程序 | JSON 语法不合法或空文件无法解析 | 捕获 `json.JSONDecodeError` 打印原因并降级返回 `[]` |
| `TypeError: 'NoneType' object is not iterable` | `load_students` 触发 `OSError` 后，后续逻辑遍历 `students` | `except OSError:` 分支漏写 `return []`，函数隐式返回 `None` | 在 `except OSError as e:` 分支补齐 `return []` |
| `TypeError: cannot unpack non-iterable NoneType object` | 菜单 3 修改成绩时输入姓名（如 `林晓`） | `find_student` 同时匹配了姓名，但 `update_student_score` 内层循环只比对 `id`，循环结束隐式返回 `None` | `find_student` 严格只按学号匹配；`update_student_score` 找到 `result` 后直接 `result["score"] = new_score` |
| 学号重复 / 空格数据入库 | 添加重复学号、大小写不同学号（`s001` vs `S001`）或纯空格字段 | `add_student` 未做 `.strip()` 与学号查重；`import_sample_data` 查重区分大小写且未判断 `add_student` 返回值 | 添加前统一 `.strip()` 并调用 `find_student` 查重；导入时以 `ok, _ = add_student(...)` 的结果为准计数 |

---

## 四、Git Commit 记录

- Commit Hash：
- Commit Message：
- 推送状态：已本地提交 / 已推送 GitHub

---

## 五、明日待办（Day 7：第一周复盘与验收）

- [ ] 修复 `day06/exercise.py` 中的异常处理、查重与格式化输出问题并重测异常场景
- [ ] 明天独立完成命令行任务管理器，今天确认所有 Day 1–Day 6 代码都能跑通
- [ ] 准备好填写 `week01-python-basics/week_review.md`
