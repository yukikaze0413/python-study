-- ============================================================================
-- Day 30 练习：关系型数据库进阶（JOIN / GROUP BY / HAVING / 子查询）
-- ============================================================================
-- 使用说明：
--   1. 兼容 SQLite 与 PostgreSQL（如在 PostgreSQL 中运行可直接执行）。
--   2. 先运行【初始化多表与测试数据】，再逐题补全下方的 TODO 查询。
--   3. 注意：涉及多表查询时，养成给表起简短别名（u / p / t）并写全列前缀的好习惯。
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
-- 查询所有【已指派负责人】的任务，返回：
--   task_id, title, status, username（负责人用户名）
-- 思考：为什么 id=9 的任务不会出现在结果中？
-- TODO: 在下方编写你的 SQL


-- 练习 2（三表 INNER JOIN）：
-- 查询所有【已指派负责人】的任务，返回：
--   task_id, title, username（负责人）, project_name（所属项目名）, priority
-- 并按 priority 降序、task_id 升序排列。
-- TODO: 在下方编写你的 SQL


-- 练习 3（LEFT JOIN 保留未指派任务 / 保留全部用户）：
-- A) 查询【所有任务】（包含未指派负责人的 id=9），展示 task_id, title, username（未指派显示 NULL）。
-- B) 查询【所有用户】及其负责的任务标题（包含没有任何任务的 evan）。
-- TODO: 在下方编写你的 SQL


-- 练习 4（LEFT JOIN 找“无关联记录”）：
-- A) 找出目前没有任何任务的空闲用户（应返回 evan）。
-- B) 找出目前没有任何任务的项目（应返回 Docs Refactor）。
-- 提示：LEFT JOIN ... WHERE 右表.id IS NULL
-- TODO: 在下方编写你的 SQL


-- 练习 5（基础聚合 + GROUP BY）：
-- 按任务状态（status）分组，统计每种状态的：
--   - 任务数量（task_count）
--   - 总预估工时（total_hours）
--   - 平均预估工时（avg_hours，可用 ROUND(..., 2) 保留两位小数）
-- TODO: 在下方编写你的 SQL


-- 练习 6（LEFT JOIN + GROUP BY + COUNT 坑点检验）：
-- 统计【每一位用户】（包含 evan！）负责的任务数量和总预估工时：
--   返回：user_id, username, task_count, total_hours
-- 要求：
--   - evan 的 task_count 必须显示为 0（不是 1！）
--   - evan 的 total_hours 必须显示为 0（用 COALESCE 处理 NULL）
--   - 按 task_count 降序、user_id 升序排列。
-- TODO: 在下方编写你的 SQL


-- 练习 7（LEFT JOIN + ON 条件 vs WHERE 条件）：
-- 统计【每一位用户】已经完成（status = 'done'）的任务数量：
--   返回：user_id, username, done_count
-- 要求：没有已完成任务的用户也要出现在结果中，done_count 为 0。
-- 提示：status = 'done' 应该放在 ON 还是 WHERE？先想清楚再写！
-- TODO: 在下方编写你的 SQL


-- 练习 8（GROUP BY + HAVING 过滤分组）：
-- 统计每个项目的任务数量与总预估工时，
-- 仅保留【任务数量 >= 2 且总预估工时 > 6.0】的项目，按总工时降序排列。
-- 返回：project_id, project_name, task_count, total_hours
-- TODO: 在下方编写你的 SQL


-- 练习 9（WHERE 标量子查询）：
-- 查询所有预估工时（est_hours）严格大于【全表任务平均预估工时】的任务，
-- 返回：id, title, est_hours，按 est_hours 降序排列。
-- TODO: 在下方编写你的 SQL


-- 练习 10（IN 子查询 / 派生表）：
-- A) 使用 IN 子查询，找出所有至少负责了一个高优先级（priority = 3）任务的用户名（username）和部门（department）。
-- B) （进阶）使用派生表或 CTE（WITH ...），先算每个项目的总工时，再求所有“有任务的项目”的平均项目工时。
-- TODO: 在下方编写你的 SQL
