-- ============================================================================
-- Day 64（第 13 周）动手练习：5 道 SQL 面试高频查询题（PostgreSQL 语法）
-- 业务场景：Research Agent 后端数据库（用户、研究任务、工具调用日志）
--
-- 运行方式（Windows PowerShell / PostgreSQL）：
-- 1. 本地 psql 执行建表与测试数据：
--    psql -U postgres -d postgres -f .\sql_interview_drills.sql
-- 2. 若使用 Docker 运行 PostgreSQL（假设容器名为 pg-dev）：
--    Get-Content .\sql_interview_drills.sql -Raw | docker exec -i pg-dev psql -U postgres -d postgres
-- 3. 也可直接将建表语句粘贴到 DBeaver / DataGrip / pgAdmin 中执行，再逐题在 TODO 处编写查询并核对输出。
--
-- 数据集总览（3 张表主外键关系）：
--   users (4 行): 1=alice(pro), 2=bob(free), 3=charlie(pro), 4=diana(free，故意无任何任务！)
--   research_tasks (6 行):
--     - alice:   101(completed, 12000 tok, 0.0480), 102(completed, 8500 tok, 0.0340), 103(failed, 3000 tok, 0.0120)
--     - bob:     104(completed, 15000 tok, 0.0600), 105(running,   2000 tok, 0.0080，故意无任何工具调用！)
--     - charlie: 106(completed, 20000 tok, 0.0800)
--   tool_calls (9 行):
--     - rag_search: 4 次调用，4 次成功；latency: 180, 150, 210, 190
--     - web_search: 3 次调用，1 次成功；latency: 420, 510, 900
--     - mcp_arxiv:  2 次调用，2 次成功；latency: 650, 730
--
-- 核心 SQL 语法与内置函数参数速查（PostgreSQL API Reference）：
--   1. LEFT JOIN table_b b ON a.id = b.a_id
--      - 作用: 保留左表所有行，右表无匹配时右表各列填充 NULL。
--      - 高频陷阱: 若在 WHERE 中对右表列做非空过滤（如 `WHERE b.status = 'completed'`），
--        会把 LEFT JOIN 隐式退化为 INNER JOIN！过滤右表条件应放在 ON 子句中；
--        反之，查找左表“缺失关联记录（反连接 Anti-Join）”则应写成 `WHERE b.id IS NULL`。
--
--   2. COUNT(*) vs COUNT(expr)
--      - `COUNT(*)`: 统计分组内的总行数（**包含右表全 NULL 的行**，因此 LEFT JOIN 后无匹配用户会被错算成 1！）。
--      - `COUNT(col)`: 仅统计 `col IS NOT NULL` 的行数；统计 0 关联必须用 `COUNT(t.id)`！
--
--   3. COALESCE(val1, val2, ...) -> 第一个非 NULL 值
--      - 参数说明: 接收任意个同类型（或可隐式转换）表达式。
--      - 典型用途: `COALESCE(SUM(t.cost_usd), 0)`，将无匹配行聚合产生的 NULL 转为 `0`（或 `0.0000`）。
--
--   4. SUM(expr) / AVG(expr) / ROUND(v NUMERIC, s INT) -> NUMERIC
--      - 参数说明: `ROUND(v, 2)` 保留 2 位小数。
--      - PostgreSQL 专属坑点: `ROUND(double precision, integer)` 在 PostgreSQL 中**不存在**会直接报函数签名错误！
--        必须确保第一个参数为 `NUMERIC` 类型（例如 `ROUND(AVG(latency_ms)::NUMERIC, 2)` 或
--        `ROUND(CAST(expr AS NUMERIC), 2)`；`100.0` 字面量本身默认是 `NUMERIC`）。
--
--   5. 条件聚合：CASE WHEN cond THEN a ELSE b END  /  PostgreSQL FILTER 子句
--      - 通用标准写法: `AVG(CASE WHEN is_success THEN 100.0 ELSE 0.0 END)`
--      - PostgreSQL 简洁写法: `100.0 * COUNT(*) FILTER (WHERE is_success) / COUNT(*)`
--      - 注意整数除法坑: `COUNT(...) / COUNT(*)` 在两边都是整数时 PostgreSQL 会执行整除截断为 0！
--        务必先乘以 `100.0`（NUMERIC）再除以总数。
--
--   6. GROUP BY ... HAVING condition
--      - 执行顺序: FROM/JOIN -> WHERE（分组前行过滤）-> GROUP BY -> 聚合计算 -> HAVING（分组后过滤）-> SELECT -> ORDER BY -> LIMIT。
--      - 约束: PostgreSQL 严格要求 SELECT 中所有非聚合列都必须出现在 GROUP BY（或函数依赖于主键）中；
--        WHERE 中不能使用聚合函数（如 `COUNT(*) >= 2` 必须放在 HAVING 中）。
--
--   7. CTE（公共表表达式）与窗口函数：
--      WITH cte_name AS (SELECT ...) SELECT ... FROM cte_name WHERE ...
--      - `ROW_NUMBER() OVER (PARTITION BY p_col ORDER BY o_col1 DESC, o_col2 DESC)`
--        * `PARTITION BY`: 按分组列划分窗口（不折叠行数，区别于 GROUP BY）。
--        * `ORDER BY`: 决定组内排名；加第二排序列（如 `created_at DESC`）确保并列时结果确定。
--        * 对比: `ROW_NUMBER()`（1,2,3 唯一编号）vs `RANK()`（1,1,3 跳号）vs `DENSE_RANK()`（1,1,2 不跳号）。
--      - 约束: 窗口函数不能直接出现在同一层 SELECT 的 WHERE 中，需外层套 CTE 或子查询过滤 `rn = 1`。
--
--   8. 联合索引与执行计划诊断：
--      - 建索引: `CREATE INDEX idx_name ON table_name (col1, col2, col3 DESC);`
--      - 看执行计划: `EXPLAIN (ANALYZE, BUFFERS) SELECT ...;`
--        * 关键参数: `ANALYZE` 会实际执行并返回真实耗时与行数；`BUFFERS` 显示共享缓存命中与磁盘读取块数。
--        * 核心原则: 最左前缀匹配；等值条件列（`=`）放前面，范围/排序列（`>` / `ORDER BY`）放后面，
--          以消除额外的内存/磁盘排序（Sort）开销。
-- ============================================================================

-- ---------------------------
-- 0. 建表与测试数据（可重复执行）
-- ---------------------------
DROP TABLE IF EXISTS tool_calls;
DROP TABLE IF EXISTS research_tasks;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    plan VARCHAR(20) NOT NULL DEFAULT 'free', -- 'free' | 'pro'
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE research_tasks (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(id),
    topic TEXT NOT NULL,
    status VARCHAR(20) NOT NULL, -- 'pending' | 'running' | 'completed' | 'failed'
    total_tokens INT NOT NULL DEFAULT 0,
    cost_usd NUMERIC(10, 4) NOT NULL DEFAULT 0.0000,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE tool_calls (
    id SERIAL PRIMARY KEY,
    task_id INT NOT NULL REFERENCES research_tasks(id),
    tool_name VARCHAR(50) NOT NULL, -- 'web_search' | 'rag_search' | 'mcp_arxiv'
    latency_ms INT NOT NULL,
    is_success BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL
);

INSERT INTO users (id, username, plan, created_at) VALUES
(1, 'alice', 'pro', '2027-01-10 09:00:00'),
(2, 'bob', 'free', '2027-01-12 10:00:00'),
(3, 'charlie', 'pro', '2027-01-15 11:00:00'),
(4, 'diana', 'free', '2027-01-20 12:00:00');

INSERT INTO research_tasks (id, user_id, topic, status, total_tokens, cost_usd, created_at) VALUES
(101, 1, 'EEG Semantic Decoding', 'completed', 12000, 0.0480, '2027-02-01 10:00:00'),
(102, 1, 'LangGraph Checkpointer', 'completed', 8500, 0.0340, '2027-02-02 14:00:00'),
(103, 1, 'MCP Protocol Survey', 'failed', 3000, 0.0120, '2027-02-03 16:00:00'),
(104, 2, 'RAG Reranking Methods', 'completed', 15000, 0.0600, '2027-02-04 09:30:00'),
(105, 2, 'FastAPI Async Pitfalls', 'running', 2000, 0.0080, '2027-02-05 11:20:00'),
(106, 3, 'Agent Evaluation Metrics', 'completed', 20000, 0.0800, '2027-02-06 15:10:00');

INSERT INTO tool_calls (task_id, tool_name, latency_ms, is_success, created_at) VALUES
(101, 'web_search', 420, TRUE, '2027-02-01 10:00:10'),
(101, 'rag_search', 180, TRUE, '2027-02-01 10:00:15'),
(101, 'mcp_arxiv', 650, TRUE, '2027-02-01 10:00:20'),
(102, 'rag_search', 150, TRUE, '2027-02-02 14:00:05'),
(102, 'web_search', 510, FALSE, '2027-02-02 14:00:12'),
(103, 'web_search', 900, FALSE, '2027-02-03 16:00:05'),
(104, 'rag_search', 210, TRUE, '2027-02-04 09:30:10'),
(104, 'mcp_arxiv', 730, TRUE, '2027-02-04 09:30:18'),
(106, 'rag_search', 190, TRUE, '2027-02-06 15:10:08');


-- ============================================================================
-- 题目 1（基础 JOIN + 聚合）：统计每个用户的总任务数与总花费（cost_usd）
-- 要求：
-- - 必须包含还没有创建过任何任务的用户（例如 diana，任务数为 0，总花费为 0.0000）。
-- - 返回列（严格匹配列名）：username, task_count, total_cost
-- - 排序规则：按 total_cost 降序排列（若花费相同可再按 username 升序保证确定性）。
-- - 边界与 NULL 处理：
--   * 切勿使用 COUNT(*)（否则 diana 会被误统计为 1 条任务），应使用 COUNT(t.id)。
--   * 无任务用户的 SUM(t.cost_usd) 为 NULL，必须用 COALESCE(..., 0) 转为 0。
-- - 预期验证：共返回 4 行；alice(3, 0.0940)、charlie(1, 0.0800)、bob(2, 0.0680)、diana(0, 0.0000)。
-- 提示：LEFT JOIN + COUNT(t.id) + COALESCE(SUM(t.cost_usd), 0)
-- ============================================================================
-- TODO: 在下方写出题目 1 的 SQL



-- ============================================================================
-- 题目 2（LEFT JOIN 找缺失记录 / Anti-Join）：找出从未调用过任何工具的研究任务
-- 要求：
-- - 返回列（严格匹配列名）：task_id, topic, status（注意将 research_tasks.id 别名为 task_id）
-- - 排序规则：按 task_id 升序排列。
-- - 边界与 NULL 处理：
--   * 使用 research_tasks LEFT JOIN tool_calls ON ... 后，用 WHERE tc.id IS NULL 筛选无匹配记录；
--   * 也可思考 NOT EXISTS 写法并与 LEFT JOIN ... IS NULL 的语义及 NULL 安全性（对比 NOT IN）作比较。
-- - 预期验证：仅命中 1 行 —— 任务 105 (FastAPI Async Pitfalls, running)。
-- 提示：research_tasks LEFT JOIN tool_calls ... WHERE tc.id IS NULL
-- ============================================================================
-- TODO: 在下方写出题目 2 的 SQL



-- ============================================================================
-- 题目 3（GROUP BY + HAVING + 条件聚合）：统计每种工具的调用次数、成功率和平均耗时
-- 要求：
-- - 返回列（严格匹配列名）：
--   tool_name, call_count, success_rate_pct (百分比，保留两位小数), avg_latency_ms (保留两位小数)
-- - 分组过滤：仅保留总调用次数 >= 2 的工具（必须在 HAVING 中过滤）。
-- - 排序规则：按 avg_latency_ms 升序排列。
-- - 边界与类型陷阱：
--   * 避免整数除法（例如先乘以 100.0 再除）；
--   * PostgreSQL 中 ROUND(..., 2) 的第一个参数必须为 NUMERIC，必要时显式 `::NUMERIC`。
-- - 预期验证：返回 3 行，顺序为 rag_search (4, 100.00, 182.50)、web_search (3, 33.33, 610.00)、mcp_arxiv (2, 100.00, 690.00)。
-- 提示：在 PostgreSQL 中可用 AVG(CASE WHEN is_success THEN 100.0 ELSE 0.0 END) 或 FILTER
-- ============================================================================
-- TODO: 在下方写出题目 3 的 SQL



-- ============================================================================
-- 题目 4（窗口函数 Top-N）：查询每个用户消耗 Token 最多（total_tokens 最大）的那一条任务
-- 要求：
-- - 返回列（严格匹配列名）：username, task_id, topic, total_tokens
-- - 过滤与并列处理：
--   * 仅包含有任务记录的用户（因此 diana 不应出现在结果中，可用 INNER JOIN）。
--   * 如果某用户有多条任务并列最大 total_tokens，严格只返回 1 条（取 created_at 最新的一条）。
-- - 排序规则：可按 total_tokens DESC 或 username ASC 输出。
-- - 边界与语法注意：窗口函数不能直接放在 WHERE 条件里，必须通过 CTE（WITH）或子查询在外层过滤 rn = 1。
-- - 预期验证：共返回 3 行 —— charlie(106, 20000)、bob(104, 15000)、alice(101, 12000)。
-- 提示：使用 CTE + ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY total_tokens DESC, created_at DESC)
-- ============================================================================
-- TODO: 在下方写出题目 4 的 SQL



-- ============================================================================
-- 题目 5（索引设计与执行计划思考题）
-- 业务高频查询：
--   SELECT id, topic, status, created_at
--   FROM research_tasks
--   WHERE user_id = 1 AND status = 'completed'
--   ORDER BY created_at DESC
--   LIMIT 20;
--
-- 任务：
-- 1) 在下方写出一条最合理的联合索引 CREATE INDEX 语句来优化该查询（思考高区分度列与等值/排序列顺序）。
-- 2) 在注释中说明字段排列顺序的理由（最左前缀原则 + 等值过滤列在前、排序列在后 + 消除 Sort 节点；
--    并思考 user_id 与 status 谁放最左更有区分度），同时写出查看真实执行计划与缓存命中的 EXPLAIN (ANALYZE, BUFFERS) 语句。
-- 3) 进阶思考（写在注释中）：当数据量仅 6 行时 PostgreSQL 仍可能选择 Seq Scan，为什么？
--    若想做到 Index Only Scan（覆盖索引免回表），PostgreSQL 还可以怎么写（提示：INCLUDE 子句）？
-- ============================================================================
-- TODO: 写出 CREATE INDEX 语句、EXPLAIN ANALYZE 语句及设计说明注释
