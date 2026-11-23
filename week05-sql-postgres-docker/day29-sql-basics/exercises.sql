-- ============================================================================
-- Day 29 练习：SQL 基础（CRUD / WHERE / ORDER BY / LIMIT）
-- ============================================================================
-- 使用说明：
--   1. 本脚本同时兼容 SQLite 和 PostgreSQL。
--   2. 你可以直接复制到 https://sqliteonline.com/ 或使用本地 sqlite3 / psql 运行。
--   3. 先运行【初始化建表与测试数据】部分，再逐题补全下面的 TODO 查询。
--   4. 记住原则：先独立写出 SQL 并运行验证，再对照预期结果自检。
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

-- 练习 1（INSERT）：
-- 向 tasks 表插入 2 条新记录：
--   - id=11, title='配置 Docker Compose 环境', category='devops', status='todo', priority=3, est_hours=2.0, due_date='2026-12-27'
--   - id=12, title='补充 SQL 查询错题本', category='database', status='todo', priority=2, est_hours=1.0, due_date=NULL
-- 提示：显式写出列名，一次 INSERT 可同时插入多行 VALUES (...), (...);
-- TODO: 在下方编写你的 SQL


-- 练习 2（基础 SELECT + WHERE）：
-- 查询所有未完成（status 不是 'done' 且不是 'cancelled'）的任务，
-- 仅返回 id, title, status, priority 四列。
-- 提示：可以使用 NOT IN (...) 或 AND 组合条件。
-- TODO: 在下方编写你的 SQL


-- 练习 3（复合条件 + 括号优先级）：
-- 查询满足以下全部条件的任务：
--   1) category 为 'backend' 或 'database'
--   2) priority >= 2
--   3) status 为 'todo' 或 'in_progress'
-- 提示：混用 AND 和 OR 时务必使用括号，或优先使用 IN (...) 让语句更清晰。
-- TODO: 在下方编写你的 SQL


-- 练习 4（模糊查询 LIKE）：
-- 查询标题（title）中包含 'SQL' 或 'API' 的所有任务，返回 id, title, category。
-- 提示：使用 LIKE '%关键词%'；注意在 PostgreSQL 中 LIKE 区分大小写，不区分大小写可用 ILIKE。
-- TODO: 在下方编写你的 SQL


-- 练习 5（NULL 值判断）：
-- 查询所有没有设置截止日期（due_date 为空）的任务。
-- 提示：千万不要写 due_date = NULL！
-- TODO: 在下方编写你的 SQL


-- 练习 6（多字段排序 ORDER BY）：
-- 查询所有 status != 'cancelled' 的任务，
-- 要求：先按 priority 从高到低（DESC）排，同一优先级内按 est_hours 从小到大（ASC）排。
-- 返回 id, title, priority, est_hours。
-- TODO: 在下方编写你的 SQL


-- 练习 7（分页查询 LIMIT / OFFSET）：
-- 假设前端按每页 3 条展示全部任务（按 id 升序排列），
-- 请写出查询【第 2 页】数据的 SQL（应返回 id 为 4, 5, 6 的记录）。
-- 提示：第 N 页（从 1 开始）的 OFFSET = (N - 1) * page_size。
-- TODO: 在下方编写你的 SQL


-- 练习 8（去重 DISTINCT + 别名 AS）：
-- 1) 查询 tasks 表中所有不重复的 category。
-- 2) 查询所有任务的 id, title，并计算预计分钟数（est_hours * 60），起别名为 est_minutes。
-- TODO: 在下方编写你的 SQL


-- 练习 9（安全 UPDATE）：
-- 将 id = 4 的任务状态更新为 'done'，并把 est_hours 修改为 2.0。
-- 提示：养成好习惯——先写一条 SELECT 确认命中 id = 4，再执行 UPDATE，最后再 SELECT 验证。
-- TODO: 在下方编写你的 SQL


-- 练习 10（安全 DELETE）：
-- 删除所有 status = 'cancelled' 的任务。
-- 提示：同样先 SELECT 确认将要删除的记录（应只有 id = 9），再执行 DELETE。
-- TODO: 在下方编写你的 SQL
