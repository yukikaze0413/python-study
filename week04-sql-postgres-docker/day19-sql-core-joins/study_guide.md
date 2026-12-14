# Day 19｜12 月 21 日：SQL 核心查询、多表 JOIN 与聚合统计

> 本日由原计划 7 天制中的关联主题精简合并而成（5 天制聚焦核心实战，去除重复练习）。

---

## 模块 1：Day 29｜12 月 21 日：SQL 基础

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

---

## 模块 2：Day 30｜12 月 22 日：关系型数据库进阶

> **所属阶段**：第 5 周 — SQL、PostgreSQL 与 Docker  
> **当天应掌握**：
> - 能清晰区分 `INNER JOIN` 与 `LEFT JOIN`，并完成两张及以上表的关联查询。
> - 能熟练使用聚合函数（`COUNT`、`SUM`、`AVG`、`MAX`、`MIN`）配合 `GROUP BY` 与 `HAVING` 做分组统计。
> - 理解子查询（Subquery）的基本写法与适用场景，并掌握完整 SQL 语句的逻辑执行顺序。

---

## 今日时间安排

| 时间段 | 学习内容 | 产出/检验标准 |
|---|---|---|
| 09:00–10:00 | `JOIN` 原理、`INNER JOIN`、`LEFT JOIN`（及多表链式 JOIN） | 能用集合图与示例数据解释 `INNER JOIN` vs `LEFT JOIN` 的行数差异 |
| 10:15–12:15 | `GROUP BY`、`HAVING`、常见聚合函数、子查询基础 | 能说清 `WHERE` 与 `HAVING` 的本质区别 |
| 14:00–14:45 | 完成 SQLBolt Lesson 6–12 + 完成本目录 `exercises.sql` 多表练习 | 跑通 3 张表的关联与聚合统计查询 |
| 14:45–15:15 | 总结完整 SQL 查询逻辑执行顺序，填写 `notes.md` 并 Git Commit | 画出自己的 SQL 执行顺序记忆图 |

---

## 一、核心知识精讲

### 1. 为什么要分表，以及 `JOIN` 是如何工作的？

如果把“用户姓名、邮箱”直接重复存在每一条任务记录里，用户一旦改邮箱，你就要修改成百上千条任务记录（数据冗余与更新异常）。  
因此关系型数据库把不同实体拆到不同表，用外键关联；查询时再通过 `JOIN` 按关联键拼在一起。

下面以一个电商场景的 `customers`（顾客）与 `orders`（订单）两张表来演示：

#### （1）`INNER JOIN`（内连接：取交集）
只返回**左右两表都能匹配上**的行。如果某顾客从未下过单，他**不会**出现在结果中。

```sql
SELECT
    c.id AS customer_id,
    c.name,
    o.id AS order_id,
    o.amount
FROM customers AS c
INNER JOIN orders AS o
    ON c.id = o.customer_id;
```

#### （2）`LEFT JOIN`（左外连接：保留左表全部行）
保留**左表的所有行**；右表能匹配上就拼上数据，匹配不上则右表字段全部填充 `NULL`。

```sql
-- 场景：列出所有顾客及其订单；从未下单的顾客也要展示出来
SELECT
    c.id AS customer_id,
    c.name,
    o.id AS order_id,
    o.amount
FROM customers AS c
LEFT JOIN orders AS o
    ON c.id = o.customer_id;
```

> **经典面试套路——用 `LEFT JOIN ... WHERE 右表主键 IS NULL` 找“无关联记录”**：
> ```sql
> -- 找出从未下过任何订单的顾客
> SELECT c.id, c.name
> FROM customers AS c
> LEFT JOIN orders AS o ON c.id = o.customer_id
> WHERE o.id IS NULL;
> ```

#### （3）三表及以上关联
只需继续往后链式写 `JOIN`：

```sql
SELECT c.name, o.id AS order_id, p.product_name
FROM customers AS c
INNER JOIN orders AS o ON c.id = o.customer_id
INNER JOIN products AS p ON o.product_id = p.id;
```

---

### 2. 聚合函数、`GROUP BY` 与 `HAVING`

常见聚合函数：
- `COUNT(*)`：统计总行数（含 NULL）。
- `COUNT(col)`：统计 `col` **非 NULL** 的行数；`COUNT(DISTINCT col)` 统计去重后的非 NULL 个数。
- `SUM(col)`、`AVG(col)`、`MAX(col)`、`MIN(col)`：求和、平均值、最大值、最小值（均自动忽略 NULL）。

#### `GROUP BY` 的黄金法则
当查询中出现 `GROUP BY` 时，**`SELECT` 中出现的每一个非聚合列，都必须出现在 `GROUP BY` 子句中**（PostgreSQL 会严格检查这一点！）。

#### `WHERE` vs `HAVING`（高频面试题！）
- **`WHERE`**：在**分组之前**过滤**原始行**，不能使用聚合函数（如 `WHERE COUNT(*) > 2` 是非法的）。
- **`HAVING`**：在**分组并聚合之后**过滤**分组结果**，可以使用聚合函数。

```sql
-- 统计 2026 年下单总金额超过 500 元的顾客（排除已取消订单）
SELECT
    c.id,
    c.name,
    COUNT(o.id) AS order_count,
    SUM(o.amount) AS total_amount
FROM customers AS c
INNER JOIN orders AS o ON c.id = o.customer_id
WHERE o.status != 'cancelled'          -- 先过滤掉已取消的订单行
GROUP BY c.id, c.name                  -- 按顾客分组
HAVING SUM(o.amount) > 500             -- 再过滤聚合后的分组
ORDER BY total_amount DESC;
```

> **重要细节**：做 `LEFT JOIN` + `COUNT` 统计时，想统计左表每个实体对应的右表数量，**必须写 `COUNT(右表.id)`，绝不能写 `COUNT(*)`**！  
> 原因：即使左表某行在右表没有匹配，它仍然会占 1 行（右表列为 `NULL`），`COUNT(*)` 会把它错误算成 `1`，而 `COUNT(o.id)` 会正确算成 `0`。

---

### 3. 子查询基础（Subquery）

子查询就是“嵌套在另一条 SQL 中的 `SELECT` 查询”，常见有三种出现位置：

1. **在 `WHERE` 中作为标量值或集合**：
   ```sql
   -- 查出金额高于“全部订单平均金额”的订单
   SELECT id, amount
   FROM orders
   WHERE amount > (SELECT AVG(amount) FROM orders);

   -- 查出所有“VIP 顾客”的订单
   SELECT id, amount
   FROM orders
   WHERE customer_id IN (
       SELECT id FROM customers WHERE level = 'VIP'
   );
   ```
2. **在 `FROM` 中作为临时派生表（必须起别名）**：
   ```sql
   SELECT AVG(customer_total) AS avg_spend_per_customer
   FROM (
       SELECT customer_id, SUM(amount) AS customer_total
       FROM orders
       GROUP BY customer_id
   ) AS sub;
   ```
3. **补充预览：CTE（`WITH` 子句）**——复杂子查询在现代 SQL/PostgreSQL 中更推荐写成 CTE，阅读性极高：
   ```sql
   WITH customer_totals AS (
       SELECT customer_id, SUM(amount) AS total_amount
       FROM orders
       GROUP BY customer_id
   )
   SELECT * FROM customer_totals WHERE total_amount > 500;
   ```

---

### 4. 完整 SQL 逻辑执行顺序（务必背下来）

```text
1. FROM / JOIN    -> 确定数据来源，按 ON 条件做表连接
2. WHERE          -> 对连接后的每一行进行过滤
3. GROUP BY       -> 按指定列将数据分组
4. 聚合函数计算    -> 计算每个分组的 COUNT / SUM / AVG 等
5. HAVING         -> 过滤分组后的聚合结果
6. SELECT         -> 挑选最终输出列、计算表达式、应用列别名
7. DISTINCT       -> 对结果集去重
8. ORDER BY       -> 排序（此时可以使用 SELECT 起的别名）
9. LIMIT / OFFSET -> 截取最终分页结果
```

---

## 二、动手练习说明

### 练习 A：SQLBolt 进阶练习
前往 <https://sqlbolt.com/> 完成 **Lesson 6 至 Lesson 12**：
- Lesson 6 & 7: Multi-table queries with `INNER JOIN` / `OUTER JOIN`
- Lesson 8: `NULL`s
- Lesson 9–11: Queries with expressions & Aggregates (`GROUP BY`, `HAVING`)
- Lesson 12: Order of execution of a Query

### 练习 B：多表关联与统计实战（`exercises.sql`）
打开本目录下的 [`exercises.sql`](./exercises.sql)，已内置三张关联表及测试数据：
- `users`（用户表，包含一名尚未分配任何任务的新成员）
- `projects`（项目表，包含一个尚未拆分任务的新项目）
- `tasks`（任务表，外键关联 `users.id` 与 `projects.id`）

请独立完成文件中的 **10 道 TODO 查询题**，覆盖：
1. 两表 `INNER JOIN`（任务 + 负责人）。
2. 三表 `INNER JOIN`（任务 + 负责人 + 项目）。
3. `LEFT JOIN` 展示全部用户及其任务（包含 0 任务用户）。
4. `LEFT JOIN ... WHERE ... IS NULL` 找出目前没有任何任务的空闲用户和空项目。
5. 单表聚合：按任务状态 `status` 统计任务数与总预估工时。
6. `LEFT JOIN` + `GROUP BY` + `COUNT(t.id)` 统计每个用户的任务数量与总工时（注意 `COALESCE` 把 `NULL` 转成 `0`）。
7. `GROUP BY` + `HAVING` 找出任务数 >= 2 且总工时 > 5 小时的项目。
8. 条件聚合 / `WHERE` + `GROUP BY`：统计每个部门（`department`）已完成（`done`）的任务数。
9. `WHERE` 标量子查询：找出预估工时高于全表平均工时的任务。
10. `WHERE IN` 子查询或派生表：找出负责了高优先级（`priority = 3`）任务的所有用户。

---

## 三、常见坑与排错指南

1. **`LEFT JOIN` 时把右表的过滤条件误放进 `WHERE`，导致退化成 `INNER JOIN`**
   - **错误示例**：想查“所有用户及其已完成任务数”，写了：
     ```sql
     SELECT u.username, COUNT(t.id)
     FROM users u
     LEFT JOIN tasks t ON u.id = t.user_id
     WHERE t.status = 'done'
     GROUP BY u.id, u.username;
     ```
   - **原因**：没有任务的用户 `t.status` 是 `NULL`，`WHERE t.status = 'done'` 直接把这些用户过滤掉了！
   - **修复**：把右表的过滤条件放到 `ON` 子句中：`LEFT JOIN tasks t ON u.id = t.user_id AND t.status = 'done'`。
2. **`LEFT JOIN` 统计数量误用 `COUNT(*)`**
   - **症状**：明明某用户 0 个任务，查询结果却显示 `1`。
   - **修复**：改用 `COUNT(t.id)`（计数右表非空主键）。
3. **两张表有同名列（如 `id`、`created_at`），未加表前缀导致歧义**
   - **症状**：报错 `ambiguous column name: id`（或 PostgreSQL 的 `column reference "id" is ambiguous`）。
   - **修复**：只要涉及 `JOIN`，**所有列名都加上表别名**（如 `u.id`、`t.id`）。
4. **`GROUP BY` 漏写非聚合列**
   - **症状**：在 PostgreSQL 中报错 `column "u.username" must appear in the GROUP BY clause or be used in an aggregate function`。
   - **修复**：把 `SELECT` 里所有未被聚合函数包裹的列都放进 `GROUP BY`。
5. **`SUM()` 在空分组上返回 `NULL` 而非 `0`**
   - **修复**：用 `COALESCE(SUM(t.est_hours), 0)` 把 `NULL` 优雅转换为 `0`。

---

## 四、自测问答（不看资料能讲出来才算过）

1. `INNER JOIN` 和 `LEFT JOIN` 的结果集有什么区别？请举一个在 Task Management 系统中必须用 `LEFT JOIN` 的真实业务场景。
2. 为什么在 `LEFT JOIN` 中把右表过滤条件写在 `ON` 后面和写在 `WHERE` 后面会产生完全不同的结果？
3. `WHERE` 和 `HAVING` 的区别是什么？分别在 SQL 逻辑执行顺序的哪一步执行？
4. `COUNT(*)`、`COUNT(col)` 和 `COUNT(DISTINCT col)` 三者有何区别？
5. 在写关联统计查询时，什么情况下你会选择 `JOIN`，什么情况下会选择子查询或 CTE？

---

## 五、延伸阅读

- SQLBolt Lesson 6–12：<https://sqlbolt.com/>
- PostgreSQL 官方文档 — Table Expressions (`JOIN`, `GROUP BY`, `HAVING`)：<https://www.postgresql.org/docs/current/queries-table-expressions.html>
- PostgreSQL 官方文档 — Aggregate Functions：<https://www.postgresql.org/docs/current/functions-aggregate.html>
