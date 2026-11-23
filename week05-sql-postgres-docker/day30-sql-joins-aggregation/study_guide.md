# Day 30｜12 月 22 日：关系型数据库进阶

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
