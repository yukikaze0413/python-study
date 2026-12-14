-- ============================================================================
-- Day 19（第 4 周）动手练习（Part 1/2）：SQL 基础（CRUD / WHERE / ORDER BY / LIMIT）
-- ============================================================================
--
-- 【学习目标 / 业务背景】
--   本练习围绕一个任务管理系统（tasks 表）展开，覆盖后端工程师日常最常用的单表 SQL 操作：
--   增（INSERT）、查（SELECT）、改（UPDATE）、删（DELETE），以及条件过滤、模糊搜索、
--   空值（NULL）判定、多字段排序、分页查询与列计算别名。
--
-- 【数据集概览】
--   表名：tasks（初始共 10 条记录，id 为 1 ~ 10）
--   字段：
--     - id        INTEGER PRIMARY KEY             任务唯一主键
--     - title     VARCHAR(200) NOT NULL           任务标题
--     - category  VARCHAR(50)  NOT NULL           分类：backend / database / devops / other
--     - status    VARCHAR(20)  NOT NULL           状态：todo / in_progress / done / cancelled
--     - priority  INTEGER      NOT NULL           优先级：1=低, 2=中, 3=高
--     - est_hours REAL         NOT NULL           预计耗时（小时）
--     - due_date  DATE                            截止日期（允许为 NULL，id=9,10 为 NULL）
--
-- 【运行方式】
--   1. 本脚本同时兼容 SQLite 3 和 PostgreSQL 14+。
--   2. 在线运行：直接复制全部内容到 https://sqliteonline.com/ 逐段执行。
--   3. 本地 SQLite（Windows PowerShell 示例）：
--        sqlite3 day19_part1.db
--        .read week04-sql-postgres-docker/day19-sql-core-joins/exercises_part1_basics.sql
--   4. 本地 PostgreSQL（Docker 容器 pg-study 示例）：
--        Get-Content -Encoding UTF8 .\exercises_part1_basics.sql | docker exec -i pg-study psql -U postgres -d tasks_db
--   5. 练习顺序：先执行【初始化建表与测试数据】，再逐题在每个 TODO 下方编写并验证 SQL。
--
-- ============================================================================
-- 【核心 SQL 语法与内置操作符速查（SQL Reference）】
-- ============================================================================
-- 1. DROP TABLE IF EXISTS table_name;
--    - 作用：若表存在则删除，不存在也不报错（保证脚本可重复执行 / 幂等性）。
--
-- 2. CREATE TABLE table_name (col_name DATA_TYPE [CONSTRAINTS], ...);
--    - 常用约束：PRIMARY KEY（主键：唯一且非空）、NOT NULL（禁止为 NULL）、DEFAULT val（默认值）。
--
-- 3. INSERT INTO table_name (col1, col2, ...) VALUES (v1, v2, ...), (v3, v4, ...);
--    - 参数：显式列出列名 + 与列顺序严格对应的多组值元组；省略有 DEFAULT 或允许 NULL 的列会自动填充。
--    - 返回值：受影响行数（PostgreSQL 可追加 RETURNING id 返回插入后的行）。
--    - 注意：字符串和 DATE 字面量必须用单引号 '...'，双引号在标准 SQL/PostgreSQL 中代表标识符（列名/表名）！
--
-- 4. SELECT [DISTINCT] expr1 [AS alias1], expr2 [AS alias2], ...
--    FROM table_name
--    [WHERE condition]
--    [ORDER BY col1 [ASC | DESC], col2 [ASC | DESC], ...]
--    [LIMIT count [OFFSET start]];
--    - 执行逻辑顺序：FROM -> WHERE -> SELECT（含 DISTINCT/表达式）-> ORDER BY -> LIMIT / OFFSET。
--    - DISTINCT：对 SELECT 列表中的所有列组合去重（不能只作用在单列上）。
--    - AS alias：给输出列或表达式起别名（如 est_hours * 60 AS est_minutes）；WHERE 中不能引用 SELECT 别名！
--
-- 5. WHERE 条件与运算符优先级：
--    - 比较运算符：=, != 或 <>（不等于）, <, <=, >, >=
--    - 集合判断：col IN (v1, v2, ...) / col NOT IN (v1, v2, ...)
--      * 踩坑提醒：NOT IN 列表中若包含 NULL，整条表达式结果会变成 UNKNOWN，导致 0 行返回！
--    - 区间判断：col BETWEEN low AND high（闭区间，等价于 col >= low AND col <= high）。
--    - 逻辑运算优先级：NOT > AND > OR。混用 AND 与 OR 时务必加圆括号 (...)！
--
-- 6. 模糊匹配：col LIKE 'pattern' / col ILIKE 'pattern'（PostgreSQL 专属）
--    - 通配符：% 匹配任意长度（含 0 个）字符；_ 匹配单个任意字符。
--    - 大小写差异：SQLite 的 LIKE 对 ASCII 字母默认不区分大小写；PostgreSQL 的 LIKE 严格区分大小写，
--      若需不区分大小写可用 PostgreSQL 的 ILIKE 或跨库写法 LOWER(col) LIKE '%keyword%'。
--
-- 7. NULL 值三值逻辑（TRUE / FALSE / UNKNOWN）：
--    - 必须使用 col IS NULL 或 col IS NOT NULL 判断空值。
--    - 绝对禁止写 col = NULL 或 col != NULL（在标准 SQL 中结果永远是 UNKNOWN，WHERE 会过滤掉所有行）。
--
-- 8. 排序与分页：
--    - ORDER BY col1 DESC, col2 ASC：默认 ASC（升序）；当第一排序键并列时，按第二排序键打破平局（tie-breaker）。
--    - NULL 排序位置：SQLite 升序时 NULL 在前，PostgreSQL 升序时 NULL 在后；跨库严格一致可写 NULLS LAST / NULLS FIRST。
--    - LIMIT page_size OFFSET (page_no - 1) * page_size：分页必须搭配确定性的 ORDER BY（最好以主键兜底），否则翻页顺序不稳定。
--
-- 9. UPDATE table_name SET col1 = val1, col2 = val2 WHERE condition;
--    DELETE FROM table_name WHERE condition;
--    - 安全铁律：执行前必须先用相同 WHERE 跑一遍 SELECT 确认命中行；漏写 WHERE 会修改或清空整张表！
-- ============================================================================

-- ---------------------------
-- 初始化建表与测试数据（无需修改）
-- ---------------------------
DROP TABLE IF EXISTS tasks;

CREATE TABLE tasks (
    id          INTEGER PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    category    VARCHAR(50)  NOT NULL,
    status      VARCHAR(20)  NOT NULL DEFAULT 'todo',   -- todo / in_progress / done / cancelled
    priority    INTEGER      NOT NULL DEFAULT 2,        -- 1=低, 2=中, 3=高
    est_hours   REAL         NOT NULL DEFAULT 1.0,
    due_date    DATE                                    -- 允许为 NULL（无明确截止日期）
);

INSERT INTO tasks (id, title, category, status, priority, est_hours, due_date) VALUES
(1,  '设计任务管理 REST API 接口',      'backend',  'done',        3, 2.5, '2026-12-15'),
(2,  '使用 FastAPI 实现 CRUD 路由',     'backend',  'done',        3, 4.0, '2026-12-16'),
(3,  '为任务 API 添加 Pydantic 验证',   'backend',  'done',        2, 2.0, '2026-12-17'),
(4,  '完成 SQLBolt 前五节基础练习',     'database', 'in_progress', 3, 1.5, '2026-12-21'),
(5,  '整理 SQL 常用增删改查笔记',       'database', 'todo',        2, 1.0, '2026-12-21'),
(6,  '阅读 PostgreSQL 官方建表文档',    'database', 'todo',        1, 2.0, '2026-12-23'),
(7,  '编写 SQLAlchemy ORM 模型',        'backend',  'todo',        3, 3.5, '2026-12-24'),
(8,  '学习 Dockerfile 镜像构建',        'devops',   'todo',        2, 2.5, '2026-12-26'),
(9,  '调研未来选修的图形学课程',        'other',    'cancelled',   1, 1.0, NULL),
(10, '整理长期想读的技术书单',          'other',    'todo',        1, 0.5, NULL);


-- ============================================================================
-- 开始练习：请逐题在 TODO 下方编写你的 SQL
-- ============================================================================

-- 练习 1（INSERT 多行插入）：
-- 题目：向 tasks 表插入 2 条新记录：
--   - id=11, title='配置 Docker Compose 环境', category='devops',   status='todo', priority=3, est_hours=2.0, due_date='2026-12-27'
--   - id=12, title='补充 SQL 查询错题本',       category='database', status='todo', priority=2, est_hours=1.0, due_date=NULL
-- 要求与验证：
--   - 显式写出全部列名，使用单条 INSERT INTO ... VALUES (...), (...); 一次插入两行。
--   - 插入完成后，执行 SELECT COUNT(*) FROM tasks; 应得到 12 条记录。
-- 边界提示：NULL 不要加单引号（'NULL' 会变成普通字符串而非空值！）。
-- TODO: 在下方编写你的 SQL


-- 练习 2（基础 SELECT + WHERE 排除条件）：
-- 题目：查询所有未完成（status 不是 'done' 且不是 'cancelled'）的任务。
-- 预期输出列：id, title, status, priority
-- 建议排序：按 id ASC 便于核对。
-- 预期结果（若已完成练习 1）：共 8 行（id 为 4, 5, 6, 7, 8, 10, 11, 12）。
-- 提示：可使用 status NOT IN ('done', 'cancelled') 或 status != 'done' AND status != 'cancelled'。
-- TODO: 在下方编写你的 SQL


-- 练习 3（复合条件 + 括号优先级）：
-- 题目：查询同时满足以下全部条件的任务：
--   1) category 为 'backend' 或 'database'
--   2) priority >= 2
--   3) status 为 'todo' 或 'in_progress'
-- 预期输出列：id, title, category, status, priority（或 SELECT *）
-- 预期结果（若已完成练习 1）：命中 id 为 4, 5, 7, 12 共 4 行。
-- 边界提示：如果用 OR 写条件 1 和条件 3，必须加括号 (...) 防止 AND 优先级高于 OR 导致逻辑错乱；
--           更推荐用 IN (...)，语义简洁且不易出错。
-- TODO: 在下方编写你的 SQL


-- 练习 4（模糊查询 LIKE）：
-- 题目：查询标题（title）中包含 'SQL' 或 'API' 的所有任务。
-- 预期输出列：id, title, category
-- 预期结果（若已完成练习 1）：命中 id 为 1, 3, 4, 5, 7, 12 共 6 行（注意 id=7 含 SQLAlchemy）。
-- 边界提示：
--   - 使用 LIKE '%SQL%' OR title LIKE '%API%'（注意两边都要写完整列名 title，不能写 title LIKE '%SQL%' OR '%API%'）。
--   - PostgreSQL 中 LIKE 区分大小写，跨库大小写无关可考虑 LOWER(title) LIKE '%sql%'。
-- TODO: 在下方编写你的 SQL


-- 练习 5（NULL 值判断）：
-- 题目：查询所有没有设置截止日期（due_date 为空）的任务。
-- 预期输出列：id, title, due_date（或 SELECT *）
-- 预期结果（若已完成练习 1）：命中 id 为 9, 10, 12 共 3 行。
-- 边界提示：千万不要写 due_date = NULL，必须使用 IS NULL！
-- TODO: 在下方编写你的 SQL


-- 练习 6（多字段排序 ORDER BY + 平局打破）：
-- 题目：查询所有 status != 'cancelled' 的任务，
--       先按 priority 从高到低（DESC）排，同一优先级内按 est_hours 从小到大（ASC）排；
--       若 est_hours 也相同，可再按 id ASC 保证结果完全确定。
-- 预期输出列：id, title, priority, est_hours
-- 预期结果首行（若已完成练习 1）：id=4（priority=3, est_hours=1.5）；末行应为 priority=1 中 est_hours 最大的 id=6（2.0）。
-- TODO: 在下方编写你的 SQL


-- 练习 7（分页查询 LIMIT / OFFSET）：
-- 题目：假设前端按每页 3 条展示全部任务（严格按 id ASC 排列），
--       请写出查询【第 2 页】数据的 SQL。
-- 预期输出列：id, title, status, priority（或 SELECT *）
-- 预期结果：精确返回 id 为 4, 5, 6 的 3 条记录。
-- 边界提示：第 N 页（从 1 开始）的计算公式为 LIMIT page_size OFFSET (N - 1) * page_size；
--           务必显式写 ORDER BY id ASC，否则数据库不保证返回顺序。
-- TODO: 在下方编写你的 SQL


-- 练习 8（去重 DISTINCT + 算术表达式 + 列别名 AS）：
-- 题目（请编写 2 条独立 SELECT 语句）：
--   1) 查询 tasks 表中所有不重复的 category，按 category ASC 排序（预期返回 4 行：backend, database, devops, other）。
--   2) 查询所有任务的 id, title，以及计算得到的预计分钟数（est_hours * 60），起别名为 est_minutes，按 id ASC 排序。
-- 预期输出列：
--   - 查询 1：category
--   - 查询 2：id, title, est_minutes
-- TODO: 在下方编写你的 SQL


-- 练习 9（安全 UPDATE）：
-- 题目：将 id = 4 的任务状态更新为 'done'，并同时把 est_hours 修改为 2.0。
-- 安全操作步骤：
--   1) 先执行一条 SELECT 确认只命中 id = 4 这一行；
--   2) 执行 UPDATE tasks SET ... WHERE id = 4;（多列赋值用英文逗号分隔，不要用 AND！）；
--   3) 再次 SELECT 确认 status='done' 且 est_hours=2.0。
-- TODO: 在下方编写你的 SQL


-- 练习 10（安全 DELETE）：
-- 题目：删除所有 status = 'cancelled' 的任务。
-- 安全操作步骤：
--   1) 先执行一条 SELECT 确认将要删除的记录（预期仅命中 id = 9 这一行）；
--   2) 执行 DELETE FROM tasks WHERE status = 'cancelled';
--   3) 再次查询确认 id = 9 已被移除且其他记录完好无损。
-- TODO: 在下方编写你的 SQL
