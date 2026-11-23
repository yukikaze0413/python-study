# Day 29｜12 月 21 日：SQL 基础

> **所属阶段**：第 5 周 — SQL、PostgreSQL 与 Docker  
> **当天应掌握**：
> - 理解关系型数据库中数据库、表、行、列、主键与外键的概念。
> - 能熟练编写基本增删改查（`SELECT`、`INSERT`、`UPDATE`、`DELETE`）SQL 语句。
> - 能使用 `WHERE`、`ORDER BY`、`LIMIT / OFFSET` 完成条件筛选、排序和分页查询。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出/检验标准 |
|---|---|---|
| 09:00–10:00 | 数据库、表、行、列；主键（Primary Key）和外键（Foreign Key） | 能画出一张任务表与用户表的关系草图并标出 PK/FK |
| 10:15–12:15 | `SELECT`、`INSERT`、`UPDATE`、`DELETE`；`WHERE`、`ORDER BY`、`LIMIT` | 理解每条语句的语法、执行顺序与高危操作防范 |
| 14:00–14:45 | 完成 SQLBolt Lesson 1–5 练习 + 完成本目录 `exercises.sql` | 全部查询能写出正确结果并理解原因 |
| 14:45–15:15 | 总结常见 SQL 语句与踩坑点，填写 `notes.md` 并 Git Commit | 整理出一份自己的 SQL 速查表 |

---

## 一、核心知识精讲

### 1. 数据库、表、行、列（关系模型基础）

在关系型数据库（RDBMS，如 PostgreSQL、MySQL、SQLite）中，数据的组织方式非常像“严格规范化的 Excel 工作簿”：

- **数据库（Database）**：一个独立的数据容器（比如 `task_manager`），通常对应一个项目或微服务。
- **表（Table）**：存储某一类实体的集合（比如 `users` 表存用户，`tasks` 表存任务）。表名习惯用**小写复数蛇形命名**（`task_items`）。
- **列 / 字段（Column / Field）**：定义实体的某个属性及其**严格的数据类型**（如 `title VARCHAR(200)`、`priority INTEGER`、`created_at TIMESTAMP`）。
- **行 / 记录（Row / Record）**：表中的一条具体数据（比如一条 ID 为 1 的任务记录）。

### 2. 主键（Primary Key）与外键（Foreign Key）

- **主键（Primary Key, PK）**：表中用于**唯一标识每一行**的列（或列组合）。
  - 两大核心约束：**非空（NOT NULL）** + **唯一（UNIQUE）**。
  - 常见做法：使用自增整数（如 PostgreSQL 的 `SERIAL` / `GENERATED ALWAYS AS IDENTITY`）或 `UUID`。
- **外键（Foreign Key, FK）**：一张表中的某一列，指向另一张表的主键，用来表达表与表之间的关联关系。
  - 例如：`tasks.user_id` 引用 `users.id`。
  - 作用：**保证引用完整性（Referential Integrity）**——你无法给一个不存在的用户 `user_id = 999` 创建任务，也无法随手删掉还有任务未处理的用户（除非显式设置了级联策略）。

### 3. 四大基础操作：CRUD

下面以一个与练习不同的 `books`（图书）示例表来演示核心语法：

```sql
-- 1) CREATE：插入数据（强烈建议显式写出列名，避免表结构变更后位置错位）
INSERT INTO books (title, author, price, published_year)
VALUES
    ('Designing Data-Intensive Applications', 'Martin Kleppmann', 89.00, 2017),
    ('Fluent Python', 'Luciano Ramalho', 79.50, 2022);

-- 2) READ：查询数据（生产代码尽量避免 SELECT *，明确写出需要的列）
SELECT id, title, price
FROM books;

-- 3) UPDATE：更新数据（千万不要漏写 WHERE！）
UPDATE books
SET price = 85.00
WHERE title = 'Fluent Python';

-- 4) DELETE：删除数据（同样千万不要漏写 WHERE！）
DELETE FROM books
WHERE published_year < 2000;
```

### 4. 条件过滤、排序与分页：`WHERE`、`ORDER BY`、`LIMIT`

SQL 子句的**书写顺序**与数据库引擎的**逻辑执行顺序**并不相同，记住这一点对后续学 `GROUP BY` 和 `HAVING` 极有帮助：

- **书写顺序**：`SELECT` → `FROM` → `WHERE` → `ORDER BY` → `LIMIT` → `OFFSET`
- **逻辑执行顺序**：`FROM`（找表） → `WHERE`（按行过滤） → `SELECT`（挑列/算表达式/起别名） → `ORDER BY`（排序） → `LIMIT / OFFSET`（截断分页）

常用条件运算符演示：

```sql
SELECT id, title, author, price
FROM books
WHERE published_year >= 2015
  AND price BETWEEN 50 AND 100
  AND author IN ('Martin Kleppmann', 'Luciano Ramalho')
  AND title LIKE '%Python%'      -- % 匹配任意多个字符，_ 匹配单个字符
  AND subtitle IS NOT NULL       -- 判断空值必须用 IS NULL / IS NOT NULL，不能用 = NULL
ORDER BY price DESC, published_year ASC
LIMIT 10 OFFSET 0;               -- 第 1 页，每页 10 条（第 2 页 OFFSET 10）
```

> **补充技巧**：
> - `DISTINCT` 用于去重，如 `SELECT DISTINCT author FROM books;`。
> - `AS` 用于给列或表起别名，如 `SELECT price * 0.8 AS discount_price FROM books;`。
> - 字符串字面量在标准 SQL 和 PostgreSQL 中**必须用单引号 `'...'`**，双引号 `"..."` 是用来包标识符（表名/列名）的！

---

## 二、动手练习说明

### 练习 A：SQLBolt 在线互动练习（推荐先做）
打开 <https://sqlbolt.com/>，独立完成 **Lesson 1 至 Lesson 5**：
- Lesson 1: SELECT queries 101
- Lesson 2 & 3: Queries with constraints (`WHERE`)
- Lesson 4: Filtering and sorting Query results (`DISTINCT`, `ORDER BY`, `LIMIT`, `OFFSET`)
- Lesson 5: Review: Simple SELECT Queries

### 练习 B：本地 SQL 实战演练（`exercises.sql`）
打开本目录下的 [`exercises.sql`](./exercises.sql)，文件顶部已经准备好了 `tasks` 表的建表语句和 10 条模拟任务数据（兼容 SQLite 与 PostgreSQL，你可以用 VS Code 插件、SQLite CLI、或在线环境 <https://sqliteonline.com/> 直接运行）。

你需要依次完成 `exercises.sql` 中的 **10 道 TODO 练习题**：
1. 插入 2 条新任务（含默认值与空值处理）。
2. 查询所有未完成任务（`status != 'done'`）的指定列。
3. 组合条件筛选：高优先级且状态为 `todo` 或 `in_progress` 的任务。
4. 模糊匹配标题中包含 `API` 或 `SQL` 的任务。
5. 查询没有截止日期（`due_date IS NULL`）的任务。
6. 按优先级降序、截止日期升序排列任务。
7. 实现分页查询：第 2 页，每页 3 条。
8. 去重查询当前表中出现过的所有 `category`。
9. 安全更新：将某条指定任务的 `status` 更新为 `done`，并在更新前先用 `SELECT` 验证条件。
10. 安全删除：删除已取消（`status = 'cancelled'`）的旧任务，并验证剩余行数。

**运行小贴士（无需提前装 PostgreSQL）**：  
今天重点是 SQL 语法本身，如果你还没安装 PostgreSQL（那是 Day 31 的任务），可以直接用 Python 内置的 `sqlite3` 或在线 SQL 编辑器跑完 `exercises.sql` 里的每一段语句。

---

## 三、常见坑与排错指南

1. **忘记写 `WHERE` 导致整表被改/被删**
   - **症状**：执行 `UPDATE tasks SET status = 'done';` 后全表数据全变了。
   - **防坑习惯**：执行任何 `UPDATE` 或 `DELETE` 之前，**先写一条相同 `WHERE` 条件的 `SELECT` 语句**确认命中的行数完全符合预期，再改写为 `UPDATE / DELETE`。
2. **用 `= NULL` 或 `!= NULL` 判断空值**
   - **症状**：`WHERE due_date = NULL` 永远返回 0 行，即使表里明明有空值。
   - **原理**：在 SQL 的三值逻辑（True / False / Unknown）中，`NULL` 表示“未知”，任何值与 `NULL` 做 `=` 比较结果都是 `UNKNOWN`（不会通过 `WHERE`）。
   - **修复**：必须写成 `IS NULL` 或 `IS NOT NULL`。
3. **单引号与双引号混用**
   - **症状**：在 PostgreSQL 中写 `WHERE status = "todo"` 报错 `column "todo" does not exist`。
   - **修复**：字符串值一律使用单引号 `'todo'`。
4. **混淆 `AND` 和 `OR` 的优先级**
   - **症状**：写 `WHERE status = 'todo' OR status = 'in_progress' AND priority = 1`，结果把所有 `todo`（不管优先级）全查出来了。
   - **原理**：`AND` 的优先级高于 `OR`。
   - **修复**：只要同时出现 `AND` 和 `OR`，**永远用括号明确逻辑分组**，如 `WHERE (status = 'todo' OR status = 'in_progress') AND priority = 1`（或改用 `IN`）。
5. **在 `WHERE` 中使用 `SELECT` 里起的别名**
   - **症状**：`SELECT priority * 10 AS score FROM tasks WHERE score > 20;` 报错 `column "score" does not exist`。
   - **原理**：`WHERE` 在 `SELECT` 之前执行，此时别名尚未生效。
   - **修复**：在 `WHERE` 中直接写原表达式 `priority * 10 > 20`（注：`ORDER BY` 在 `SELECT` 之后，因此可以使用别名）。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 主键（Primary Key）和唯一约束（UNIQUE）有什么区别？一张表可以有几个主键？
2. 为什么 SQL 中 `WHERE col = NULL` 查不到空值，必须写 `IS NULL`？
3. `SELECT`、`FROM`、`WHERE`、`ORDER BY`、`LIMIT` 的逻辑执行顺序是什么？为什么这解释了 `WHERE` 里不能用列别名？
4. 假设某列表每页展示 20 条记录，查询第 3 页数据应该写 `LIMIT` 多少、`OFFSET` 多少？
5. 在生产环境中，`SELECT *` 通常为什么不被推荐？

---

## 五、延伸阅读

- SQLBolt 交互教程：<https://sqlbolt.com/>
- PostgreSQL 官方文档 — SQL Syntax & Queries：<https://www.postgresql.org/docs/current/queries.html>
- PostgreSQL 官方文档 — Data Manipulation (INSERT/UPDATE/DELETE)：<https://www.postgresql.org/docs/current/dml.html>
