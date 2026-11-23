-- ============================================================================
-- Day 31 练习：初始化任务管理数据库（PostgreSQL DDL）
-- ============================================================================
-- 目标：
--   在 PostgreSQL 的 tasks_db 数据库中创建 users 与 tasks 两张表，
--   使用合适的数据类型、主键、外键与业务约束，并插入测试数据验证约束生效。
--
-- 执行方式示例（假设使用名为 pg-study 的 Docker 容器）：
--   Get-Content .\init_tasks_db.sql | docker exec -i pg-study psql -U postgres -d tasks_db
-- ============================================================================

-- 清理旧表（注意删除顺序：先删有外键依赖的子表 tasks，再删父表 users）
DROP TABLE IF EXISTS tasks;
DROP TABLE IF EXISTS users;

-- ----------------------------------------------------------------------------
-- TODO 1: 创建 users 表
-- 要求字段与约束：
--   - id         : 自增主键 (INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY)
--   - username   : VARCHAR(50)，非空且唯一
--   - email      : VARCHAR(120)，非空且唯一
--   - is_active  : BOOLEAN，非空，默认值 TRUE
--   - created_at : TIMESTAMPTZ，非空，默认值 NOW()
-- ----------------------------------------------------------------------------
-- TODO: 在下方编写 CREATE TABLE users (...);


-- ----------------------------------------------------------------------------
-- TODO 2: 创建 tasks 表
-- 要求字段与约束：
--   - id          : 自增主键
--   - title       : VARCHAR(200)，非空，且添加 CHECK 约束确保去掉首尾空格后长度 > 0
--                   提示：CHECK (char_length(trim(title)) > 0)
--   - description : TEXT，允许为 NULL
--   - status      : VARCHAR(20)，非空，默认 'todo'，
--                   添加 CHECK 约束限制只能为 'todo', 'in_progress', 'done'
--   - priority    : INTEGER，非空，默认 2，
--                   添加 CHECK 约束限制在 1 到 3 之间 (BETWEEN 1 AND 3)
--   - user_id     : INTEGER，外键关联 users(id)，
--                   思考并显式指定 ON DELETE 策略（例如 ON DELETE CASCADE 或 ON DELETE SET NULL）
--   - created_at  : TIMESTAMPTZ，非空，默认 NOW()
--   - updated_at  : TIMESTAMPTZ，非空，默认 NOW()
-- ----------------------------------------------------------------------------
-- TODO: 在下方编写 CREATE TABLE tasks (...);


-- ----------------------------------------------------------------------------
-- TODO 3: 插入测试数据
-- 要求：
--   - 向 users 表插入至少 2 名用户（例如 alice, bob）
--   - 向 tasks 表插入至少 3 条任务，关联到上述用户
--   - 写一条 JOIN 查询语句验证插入结果
-- 提示：可以使用 RETURNING id 查看自增生成的主键。
-- ----------------------------------------------------------------------------
-- TODO: 在下方编写 INSERT 与 SELECT 验证语句


-- ----------------------------------------------------------------------------
-- TODO 4（手动负向测试 - 建议在 psql 交互命令行单独执行，不要让本脚本中断）：
--   1) 尝试插入 priority = 99 的任务，观察 CHECK 约束报错信息。
--   2) 尝试插入 user_id = 9999 的任务，观察 FOREIGN KEY 约束报错信息。
--   3) 尝试插入重复的 email，观察 UNIQUE 约束报错信息。
-- ----------------------------------------------------------------------------
