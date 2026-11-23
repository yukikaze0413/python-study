# Day 2｜11 月 24 日：字符串与运算符

## 今日学习目标（当天应掌握）

- 掌握字符串的定义、索引（正向与负向）和切片规则。
- 熟练使用 f-string 进行字符串格式化与数值排版。
- 掌握算术、比较、逻辑运算符以及成员运算符 `in` / `not in`。
- 掌握常用字符串清洗与统计方法（`strip`、`lower`、`upper`、`replace`、`split`、`join`、`count` 等）。
- 能独立编写一个健壮的文本清洗与统计程序，正确处理空字符串、多空格、大小写和特殊字符。

---

## 今日时间表

| 时间 | 时长 | 任务内容 |
|---|---:|---|
| 09:00–10:00 | 1 小时 | 学习字符串定义、索引、切片、拼接与 f-string 格式化 |
| 10:00–10:15 | 15 分钟 | 休息 |
| 10:15–12:15 | 2 小时 | 学习算术、比较、逻辑、`in` / `not in` 运算符；完成 `exercise.py` 中的字符串清洗练习 |
| 12:15–14:00 | — | 午休 |
| 14:00–14:45 | 45 分钟 | 完成文本统计程序，重点测试空字符串、全空格、纯标点、中英文混排等边界场景 |
| 14:45–15:15 | 30 分钟 | 在 `notes.md` 中整理字符串常用方法速查表；完成当日 Git 提交 |

---

## 核心知识精讲

### 1. 字符串的定义与不可变性

字符串可以用单引号 `'...'`、双引号 `"..."` 或三引号 `"""..."""`（多行字符串）定义：

```python
single = 'Python'
double = "AI Agent"
multiline = """第一行
第二行"""

# 字符串中嵌套引号时，外层与内层错开即可
sentence = "He said: 'Hello Python!'"
```

> **重要特性：字符串是不可变的（Immutable）**  
> 一旦创建，你不能通过 `s[0] = "P"` 直接修改其中某个字符，所有字符串方法（如 `.upper()`、`.replace()`）都是**返回一个新字符串**，不会原地修改原变量！

```python
word = "python"
upper_word = word.upper()
print(word)        # 仍然是 "python"
print(upper_word)  # "PYTHON"
```

---

### 2. 索引（Indexing）与切片（Slicing）

字符串中的每个字符都有编号（从 `0` 开始），也支持从末尾倒数（`-1` 表示最后一个字符）：

```text
字符:    P   y   t   h   o   n
正索引:  0   1   2   3   4   5
负索引: -6  -5  -4  -3  -2  -1
```

切片语法：`s[start:stop:step]`，规则是**左闭右开**（包含 `start`，不包含 `stop`）：

```python
text = "Python3.11"
print(text[0])       # 'P'
print(text[-1])      # '1'
print(text[0:6])     # 'Python'（索引 0 到 5）
print(text[:6])      # 'Python'（省略 start 默认从头开始）
print(text[6:])      # '3.11'（省略 stop 默认到结尾）
print(text[::2])     # 'Pto31'（步长为 2，隔一个取一个）
print(text[::-1])    # '11.3nohtyP'（经典反转字符串写法）
```

> **切片的安全特性**：索引越界（如 `text[100]`）会报 `IndexError`，但切片越界（如 `text[0:100]`）不会报错，而是自动截断到字符串末尾。

---

### 3. f-string 格式化（强烈推荐）

Python 3.6+ 提供的 f-string 是最清晰、最高效的字符串格式化方式：在引号前加 `f`，在花括号 `{}` 中直接写变量或表达式。

```python
name = "Alice"
score = 92.456
total = 100

print(f"学生：{name}，得分：{score:.2f} / {total}")
# 输出：学生：Alice，得分：92.46 / 100

# 还能直接写表达式和对齐格式
ratio = score / total
print(f"得分率：{ratio:.1%}")       # 92.5%
print(f"{name:>10} | {score:6.1f}") # 右对齐宽度 10 | 宽度 6 保留 1 位小数
```

---

### 4. 常用字符串清洗与分割方法

做 LLM Prompt 拼接、日志解析和用户输入处理时，下面这些方法每天都会用到：

```python
raw = "   Hello,   AI Agent World!   "

print(raw.strip())              # 去除首尾空白（空格、\t、\n）
print(raw.lower())              # 全部转小写
print(raw.upper())              # 全部转大写
print(raw.replace("AI", "LLM")) # 替换子串
print(raw.split())              # 不传参数时：按任意长度空白拆分并自动去掉首尾空白！
# 输出：['Hello,', 'AI', 'Agent', 'World!']

words = ["python", "backend", "agent"]
print(" - ".join(words))        # 用指定分隔符拼接列表 -> "python - backend - agent"

print("banana".count("a"))      # 3（统计子串出现次数）
print("hello.py".endswith(".py"))     # True
print("https://a.com".startswith("https://"))  # True
```

字符判断方法（常用于文本统计）：
- `ch.isalpha()`：是否为字母（注意：中文汉字在 Python 中 `isalpha()` 也返回 `True`！）
- `ch.isdigit()`：是否为数字字符
- `ch.isspace()`：是否为空白字符（空格、制表符、换行符）
- `ch.isalnum()`：是否为字母或数字

---

### 5. 四类核心运算符

#### (1) 算术运算符
| 运算符 | 含义 | 示例 | 结果 |
|---|---|---|---|
| `+`, `-`, `*` | 加、减、乘 | `3 * 4` | `12` |
| `/` | 真除法（结果总是 `float`） | `7 / 2` | `3.5` |
| `//` | 整除（向下取整） | `7 // 2` | `3` |
| `%` | 取余（模运算） | `7 % 2` | `1`（常用于判断奇偶 `n % 2 == 0`） |
| `**` | 幂运算 | `2 ** 10` | `1024` |

> 字符串也支持 `+`（拼接）和 `*`（重复）：`"=" * 20` 会生成 20 个等号，非常适合打印分割线！

#### (2) 比较运算符
`==`、`!=`、`>`、`>=`、`<`、`<=`，结果都是布尔值 `True` / `False`。Python 支持**链式比较**：

```python
score = 85
print(60 <= score < 90)  # True，非常优雅
```

#### (3) 逻辑运算符
`and`（与）、`or`（或）、`not`（非），优先级：`not` > `and` > `or`（不确定时多加括号！）。

```python
is_valid = True
has_text = len("hello") > 0
print(is_valid and has_text)   # True
print(not is_valid)            # False
```

#### (4) 成员运算符 `in` / `not in`
用于判断子串是否存在于字符串中（后续也用于列表、字典、集合）：

```python
email = "dev@example.com"
print("@" in email)             # True
print("admin" not in email)     # True
```

---

## 动手练习说明

打开本目录下的 [`exercise.py`](./exercise.py)，按 `# TODO:` 提示完成一个**字符串清洗与文本统计工具**。

### 功能要求
1. **`clean_text(text)`**：
   - 去除首尾空白字符，并将中间连续的多个空白（空格、Tab、换行）折叠成单个空格。
   - 例如：`"  Hello   \t  Python \n  World  "` -> `"Hello Python World"`。
   - 边界情况：空字符串 `""` 或全空格 `"   "` 应返回 `""`。
2. **`count_characters(text)`**：
   - 统计输入文本中以下 4 类字符的数量，返回一个包含统计结果的字典：
     - `total`：总字符数（`len(text)`）
     - `non_space`：非空白字符数
     - `digits`：数字字符数（`ch.isdigit()`）
     - `letters`：字母/文字字符数（`ch.isalpha()`）
     - `others`：其他符号数（如标点、特殊符号，不含空白）
3. **`analyze_words(text)`**：
   - 基于清洗后的文本统计词数（按空格切分）和指定关键词（不区分大小写）的出现次数或是否存在。
   - 边界情况：空字符串时词数必须为 `0`（注意 `"".split(" ")` 和 `"".split()` 的区别！）。
4. **`mask_sensitive(text, keywords)`**：
   - 检查文本中是否包含敏感词列表中的词（例如 `"password"`, `"secret"`），若存在则用 `"***"` 替换（进阶：支持忽略大小写）。
5. **`format_report(text, keyword="")`**：
   - 使用 **f-string** 将上述所有统计信息排版成一份美观的终端报告并打印。

### 必测用例清单
- 正常英文句子：`"  Python 3.11 is awesome!  2026  "`
- 空字符串：`""`
- 全空白字符串：`"    \t   "`
- 纯标点与数字：`"!@#$ 12345 ???"`
- 中英文混排：`"你好 Python, AI Agent 第1周!"`

---

## 常见坑与排错指南

1. **调用字符串方法后忘记重新赋值**
   - 错误写法：`text.strip()`（返回值直接丢弃了，`text` 根本没变）。
   - 正确写法：`text = text.strip()`。
2. **`"".split(" ")` 与 `"".split()` 的坑**
   - `"".split(" ")` 会返回 `[""]`（长度为 1，容易误判成有 1 个单词！）。
   - `"".split()` 会返回 `[]`（长度为 0），并且会自动处理连续多个空格和首尾空格。
3. **误用 `is` 代替 `==` 比较字符串**
   - `is` 比较的是内存地址是否相同，`==` 才比较值是否相等。判断字符串内容相等**永远用 `==`**。
4. **`in` 运算符区分大小写**
   - `"python" in "Hello Python"` 结果是 `False`！如果要做不区分大小写的包含判断，先统一转小写：`"python" in text.lower()`。
5. **在 f-string 里引号冲突**
   - 如果 f-string 外层用了双引号，里面尽量用单引号（如 `f"结果：{stats['total']}"`），避免低版本 Python 报语法错误。

---

## 自测问答（不看资料能讲出来才算过）

1. 为什么说 Python 的字符串是“不可变对象”？这对调用 `.replace()`、`.strip()` 有什么影响？
2. `s = "abcdefg"`，请口算 `s[1:5]`、`s[-3:]`、`s[::2]`、`s[::-1]` 的结果。
3. `"".split()` 和 `"".split(" ")` 的返回值有什么区别？为什么统计英文单词数时通常推荐用 `.split()`？
4. `/` 和 `//` 有什么区别？`10 / 2` 的返回值是什么类型？
5. 如何不区分大小写地判断字符串 `s` 中是否包含子串 `"agent"`？

---

## 延伸阅读

- Python 官方文档 - 字符串常用方法（`str` Methods）：<https://docs.python.org/zh-cn/3/library/stdtypes.html#string-methods>
- Python 官方教程 - 格式化字符串字面值（f-string）：<https://docs.python.org/zh-cn/3/tutorial/inputoutput.html#formatted-string-literals>
- CS50P Lecture 0（String Methods 部分）：<https://cs50.harvard.edu/python/2022/notes/0/>
