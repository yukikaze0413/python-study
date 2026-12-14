-- ============================================================================
-- Day 19（第 4 周）动手练习（Part 2/2）：关系型数据库进阶（JOIN / GROUP BY / HAVING / 子查询 / CTE）
-- ============================================================================
--
-- 【学习目标 / 业务背景】
--   真实后端数据库几乎不会把所有数据塞进一张表。本练习构建了一个包含 users、projects、
--   tasks 三张关联表的迷你项目管理系统，帮助你攻克多表关联与分组统计中最常见的工程坑点：
--   - INNER JOIN 与 LEFT JOIN 的核心差异（以及“孤儿/空关联记录”排查）
--   - LEFT JOIN 搭配 GROUP BY 时 COUNT(*) vs COUNT(右表列) 的经典计数错误
--   - LEFT JOIN 中过滤条件写在 ON 与写在 WHERE 的本质区别
--   - WHERE（分组前过滤行）与 HAVING（分组后过滤组）的分工
--   - 标量子查询、IN 子查询、派生表与 CTE（WITH）
--
-- 【表结构与关联关系（ER 概览）】
--   - users (5 行：alice, bob, charlie, diana, evan)
--       * evan (id=5) 是新入职实习生，目前没有任何任务（0 条）
--   - projects (4 行：id=1..4)，外键 owner_id -> users(id)
--       * Docs Refactor (id=4) 是新建项目，目前没有任何任务（0 条）
--   - tasks (9 行：id=1..9)，外键 user_id -> users(id) [可为 NULL]，project_id -> projects(id) [非空]
--       * id=9 的任务暂未指派负责人（user_id IS NULL），属于 project_id=3
--
-- 【运行方式】
--   1. 同时兼容 SQLite 3 和 PostgreSQL 14+（ROUND 差异见下方速查说明）。
--   2. 在线运行：复制到 https://sqliteonline.com/ 逐段执行。
--   3. 本地 SQLite（Windows PowerShell 示例）：
--        sqlite3 day19_part2.db
--        .read week04-sql-postgres-docker/day19-sql-core-joins/exercises_part2_joins.sql
--   4. 本地 PostgreSQL（Docker 容器 pg-study 示例）：
--        Get-Content -Encoding UTF8 .\exercises_part2_joins.sql | docker exec -i pg-study psql -U postgres -d tasks_db
--   5. 编码规范：多表查询务必给每张表起简短别名（u / p / t）并写全列前缀（如 t.id AS task_id），
--      避免出现 ambiguous column name（列名歧义）错误。
--
-- ============================================================================
-- 【核心 SQL 语法与内置函数参数速查（SQL Reference）】
-- ============================================================================
-- 1. INNER JOIN（内连接，简写 JOIN）：
--    语法：FROM left_tbl AS l INNER JOIN right_tbl AS r ON l.fk = r.pk
--    行为：仅保留左右两表在 ON 条件上能匹配成功的行；若左表外键为 NULL 或在右表无匹配，该行会被丢弃。
--
-- 2. LEFT [OUTER] JOIN（左外连接）：
--    语法：FROM left_tbl AS l LEFT JOIN right_tbl AS r ON <join_condition>
--    行为：保留左表【全部】行；右表无匹配时，右表的所有列自动补 NULL。
--    反连接（Anti-Join）找无关联记录：LEFT JOIN right_tbl r ON ... WHERE r.id IS NULL。
--    CRITICAL 坑点（ON vs WHERE）：
--      - 条件写在 ON 中：先按条件匹配右表，匹配不到依然保留左表行（右表补 NULL）。
--      - 条件写在 WHERE 中（如 WHERE t.status = 'done'）：连接完成后再过滤，
--        会把右表为 NULL 的左表行一并过滤掉，相当于把 LEFT JOIN 退化成了 INNER JOIN！
--
-- 3. 聚合函数（Aggregate Functions）：
--    - COUNT(*)            -> BIGINT/INTEGER：统计分组内【所有行】数量（包含 NULL 行！LEFT JOIN 无匹配也会计为 1！）
--    - COUNT(col)          -> BIGINT/INTEGER：仅统计 col IS NOT NULL 的行数（LEFT JOIN 统计右表记录数必须用 COUNT(r.id)！）
--    - COUNT(DISTINCT col) -> BIGINT/INTEGER：去重计数（忽略 NULL）。
--    - SUM(expr)           -> 数值或 NULL：求和，忽略 NULL；若全组都是 NULL（如无任务用户），返回 NULL！
--    - AVG(expr)           -> 浮点/NUMERIC 或 NULL：求均值，分母只计非 NULL 行。
--    - MIN(expr) / MAX(expr) -> 最小/最大值，忽略 NULL。
--
-- 4. 空值兜底函数 COALESCE(val1, val2, ..., fallback)：
--    - 参数：接受 2 个及以上同类型表达式。
--    - 返回值：从左到右返回第一个非 NULL 的值；常用于将 SUM(t.est_hours) 的 NULL 转为 0（COALESCE(SUM(t.est_hours), 0)）。
--
-- 5. 四舍五入函数 ROUND(number, decimal_places)：
--    - SQLite：ROUND(REAL, INTEGER) 直接可用，如 ROUND(AVG(est_hours), 2)。
--    - PostgreSQL 踩坑提醒：双参数 ROUND(numeric, int) 要求第一参数是 NUMERIC 类型！
--      因为 est_hours 是 REAL，AVG(est_hours) 返回 double precision，PostgreSQL 中需强转：
--      ROUND(AVG(est_hours)::numeric, 2) 或 ROUND(CAST(AVG(est_hours) AS NUMERIC), 2)（后者跨库兼容！）。
--
-- 6. GROUP BY 与 HAVING：
--    - 执行顺序：FROM/JOIN -> WHERE -> GROUP BY -> 聚合计算 -> HAVING -> SELECT -> ORDER BY -> LIMIT。
--    - 规则（PostgreSQL 严格校验）：SELECT 中凡是未包裹在聚合函数内的非主键依赖列，都必须出现在 GROUP BY 中。
--    - WHERE vs HAVING：WHERE 在分组前过滤原始行，不能用聚合函数；HAVING 在分组后过滤聚合结果（如 HAVING COUNT(t.id) >= 2）。
--
-- 7. 子查询与 CTE（Common Table Expression）：
--    - 标量子查询（Scalar Subquery）：返回单行单列，可直接用于 WHERE col > (SELECT AVG(...) FROM ...)。
--    - 集合子查询（IN Subquery）：WHERE id IN (SELECT user_id FROM tasks WHERE ... AND user_id IS NOT NULL)。
--    - 派生表（Derived Table）：FROM (SELECT ...) AS sub（注意 SQL 标准/PostgreSQL 要求派生表必须有别名！）。
--    - CTE（公用表表达式）：WITH cte_name AS (SELECT ...) SELECT ... FROM cte_name; 层次更清晰、易读易维护。
-- ============================================================================

-- ---------------------------
-- 初始化多表与测试数据（无需修改）
-- ---------------------------
DROP TABLE IF EXISTS tasks;
DROP TABLE IF EXISTS projects;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id          INTEGER PRIMARY KEY,
    username    VARCHAR(50)  NOT NULL UNIQUE,
    department  VARCHAR(50)  NOT NULL,
    role        VARCHAR(30)  NOT NULL
);

CREATE TABLE projects (
    id          INTEGER PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    owner_id    INTEGER      NOT NULL REFERENCES users(id)
);

CREATE TABLE tasks (
    id          INTEGER PRIMARY KEY,
    title       VARCHAR(200) NOT NULL,
    status      VARCHAR(20)  NOT NULL,   -- todo / in_progress / done
    priority    INTEGER      NOT NULL,   -- 1=低, 2=中, 3=高
    est_hours   REAL         NOT NULL,
    user_id     INTEGER      REFERENCES users(id),
    project_id  INTEGER      NOT NULL REFERENCES projects(id)
);

INSERT INTO users (id, username, department, role) VALUES
(1, 'alice',   'backend',  'engineer'),
(2, 'bob',     'backend',  'engineer'),
(3, 'charlie', 'ai',       'researcher'),
(4, 'diana',   'devops',   'sre'),
(5, 'evan',    'ai',       'intern');   -- 新入职，目前没有任何任务

INSERT INTO projects (id, name, owner_id) VALUES
(1, 'Task Management API', 1),
(2, 'Research Agent MVP',  3),
(3, 'CI/CD Pipeline',      4),
(4, 'Docs Refactor',       2);          -- 新建项目，目前没有任何任务

INSERT INTO tasks (id, title, status, priority, est_hours, user_id, project_id) VALUES
(1,  '实现 FastAPI CRUD 接口',        'done',        3, 4.0, 1, 1),
(2,  '接入 PostgreSQL 与 ORM',        'in_progress', 3, 5.0, 1, 1),
(3,  '编写 Pydantic 参数验证',        'done',        2, 2.0, 2, 1),
(4,  '补充 pytest 单元测试',          'todo',        2, 3.0, 2, 1),
(5,  '实现论文向量检索原型',          'in_progress', 3, 6.0, 3, 2),
(6,  '设计 Planner Prompt 模板',      'todo',        2, 2.5, 3, 2),
(7,  '编写 FastAPI Dockerfile',       'done',        2, 2.0, 4, 3),
(8,  '配置 Docker Compose 编排',      'in_progress', 3, 3.5, 4, 3),
(9,  '调研线上监控方案（暂未指派）',  'todo',        1, 1.5, NULL, 3);


-- ============================================================================
-- 开始练习：请逐题在 TODO 下方编写你的 SQL
-- ============================================================================

-- 练习 1（两表 INNER JOIN）：
-- 题目：查询所有【已指派负责人】的任务。
-- 预期输出列：task_id, title, status, username（负责人用户名）
-- 建议排序：按 t.id ASC 便于核对。
-- 预期结果：共 8 行（id=1..8）；思考：为什么 id=9 的任务不会出现在结果中？
--           （因为 t.user_id 为 NULL，NULL = u.id 的结果是 UNKNOWN，INNER JOIN 不会保留未匹配行）
-- TODO: 在下方编写你的 SQL


-- 练习 2（三表 INNER JOIN）：
-- 题目：查询所有【已指派负责人】的任务，同时带出负责人用户名与所属项目名称。
-- 预期输出列：task_id, title, username（负责人）, project_name（所属项目名）, priority
-- 排序规则：按 priority DESC，同一优先级按 task_id ASC（平局打破）。
-- 预期结果：共 8 行；前 4 行为 priority=3 的任务（task_id=1, 2, 5, 8），后 4 行为 priority=2 的任务（3, 4, 6, 7）。
-- TODO: 在下方编写你的 SQL


-- 练习 3（LEFT JOIN 保留未指派任务 / 保留全部用户）：
-- 题目（请编写 2 条独立 SELECT 语句）：
--   A) 查询【所有任务】（必须包含未指派负责人的 id=9），
--      预期输出列：task_id, title, username（id=9 的 username 应为 NULL），按 t.id ASC 排序，共 9 行。
--   B) 查询【所有用户】及其负责的任务标题（必须包含没有任何任务的 evan），
--      预期输出列：user_id, username, title（evan 的 title 应为 NULL），按 u.id ASC, t.id ASC 排序，共 9 行。
-- TODO: 在下方编写你的 SQL


-- 练习 4（LEFT JOIN 找“无关联记录” / Anti-Join）：
-- 题目（请编写 2 条独立 SELECT 语句）：
--   A) 找出目前没有任何任务的空闲用户。
--      预期输出列：id, username, department（预期仅返回 1 行：evan）。
--   B) 找出目前没有任何任务的项目。
--      预期输出列：id, name（预期仅返回 1 行：Docs Refactor）。
-- 提示：使用 LEFT JOIN ... WHERE 右表.id IS NULL（注意不要误写成 = NULL）。
-- TODO: 在下方编写你的 SQL


-- 练习 5（基础聚合 + GROUP BY）：
-- 题目：按任务状态（status）分组，统计每种状态的任务数、总预估工时和平均预估工时。
-- 预期输出列：status, task_count, total_hours, avg_hours
-- 建议排序：按 status ASC。
-- 预期结果（共 3 组）：
--   - done        : task_count=3, total_hours=8.0,  avg_hours=2.67
--   - in_progress : task_count=3, total_hours=14.5, avg_hours=4.83
--   - todo        : task_count=3, total_hours=7.0,  avg_hours=2.33
-- 跨库提示：使用 ROUND(CAST(AVG(est_hours) AS NUMERIC), 2) 可同时兼容 PostgreSQL 和 SQLite！
-- TODO: 在下方编写你的 SQL


-- 练习 6（LEFT JOIN + GROUP BY + COUNT 坑点检验）：
-- 题目：统计【每一位用户】（必须包含没有任何任务的 evan！）负责的任务数量和总预估工时。
-- 预期输出列：user_id, username, task_count, total_hours
-- 排序规则：按 task_count DESC，并列时按 user_id ASC。
-- 边界与坑点要求：
--   - evan 的 task_count 必须显示为 0（千万不能用 COUNT(*)，必须用 COUNT(t.id)！）
--   - evan 的 total_hours 必须显示为 0（使用 COALESCE(SUM(t.est_hours), 0) 处理 NULL）
--   - GROUP BY 务必同时包含 u.id, u.username（满足 PostgreSQL 严格分组规范）
-- 预期结果（共 5 行）：alice(2, 9.0), bob(2, 5.0), charlie(2, 8.5), diana(2, 5.5), evan(0, 0)。
-- TODO: 在下方编写你的 SQL


-- 练习 7（LEFT JOIN + ON 条件 vs WHERE 条件）：
-- 题目：统计【每一位用户】已经完成（status = 'done'）的任务数量。
-- 预期输出列：user_id, username, done_count
-- 排序规则：按 user_id ASC。
-- 预期结果（共 5 行）：alice(1), bob(1), charlie(0), diana(1), evan(0)。
-- 关键思考：status = 'done' 必须放在 LEFT JOIN 的 ON 子句中，还是 WHERE 子句中？
--           如果放进 WHERE，charlie 和 evan 会从结果中消失！请先想清楚再动手。
-- TODO: 在下方编写你的 SQL


-- 练习 8（GROUP BY + HAVING 过滤分组）：
-- 题目：统计每个项目的任务数量与总预估工时，
--       仅保留【任务数量 >= 2 且总预估工时 > 6.0】的项目。
-- 预期输出列：project_id, project_name, task_count, total_hours
-- 排序规则：按 total_hours DESC（并列按 project_id ASC）。
-- 预期结果（共 3 行）：
--   - Task Management API (id=1): task_count=4, total_hours=14.0
--   - Research Agent MVP  (id=2): task_count=2, total_hours=8.5
--   - CI/CD Pipeline      (id=3): task_count=3, total_hours=7.0
--   （注意：id=9 虽然无负责人，但属于 project_id=3，应计入 CI/CD Pipeline 的统计！）
-- TODO: 在下方编写你的 SQL


-- 练习 9（WHERE 标量子查询）：
-- 题目：查询所有预估工时（est_hours）严格大于【全表任务平均预估工时】的任务。
-- 预期输出列：id, title, est_hours
-- 排序规则：按 est_hours DESC，并列按 id ASC。
-- 预期结果（全表均值 = 29.5 / 9 ≈ 3.28）：命中 id 为 5(6.0), 2(5.0), 1(4.0), 8(3.5) 共 4 行。
-- 提示：不能在 WHERE 中直接写 est_hours > AVG(est_hours)，必须用子查询 (SELECT AVG(est_hours) FROM tasks)。
-- TODO: 在下方编写你的 SQL


-- 练习 10（IN 子查询 & 派生表 / CTE）：
-- 题目（请编写 2 条独立 SELECT 语句）：
--   A) 使用 IN 子查询，找出所有至少负责了一个高优先级（priority = 3）任务的用户。
--      预期输出列：username, department（按 id ASC 排序，预期返回 alice, charlie, diana 共 3 行）。
--      边界提示：子查询中可加上 AND user_id IS NOT NULL 养成防御 NULL 的好习惯。
--   B) （进阶）使用派生表（FROM (SELECT ...) AS sub）或 CTE（WITH project_hours AS (...)），
--      先计算每个“有任务的项目”的总工时，再求这些项目的平均项目总工时（avg_project_hours）。
--      预期输出列：avg_project_hours（预期结果 = (14.0 + 8.5 + 7.0) / 3 ≈ 9.83，可用 ROUND 保留两位小数）。
-- TODO: 在下方编写你的 SQL
