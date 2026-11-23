-- ============================================================================
-- Day 93 练习：5 道 SQL 面试高频查询题（PostgreSQL 语法）
-- 场景：Research Agent 后端数据库（用户、研究任务、工具调用日志）
--
-- 使用方式：
-- 1. 可在本地 PostgreSQL / Docker PostgreSQL 中先执行建表与初始化数据。
-- 2. 在每道题的 TODO 处独立写出 SQL 查询并运行核对预期输出。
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
-- - 包含还没有创建过任何任务的用户（例如 diana，任务数为 0，总花费为 0.0000）。
-- - 返回列：username, task_count, total_cost
-- - 按 total_cost 降序排列。
-- 提示：LEFT JOIN + COUNT(t.id) + COALESCE(SUM(t.cost_usd), 0)
-- ============================================================================
-- TODO: 在下方写出题目 1 的 SQL



-- ============================================================================
-- 题目 2（LEFT JOIN 找缺失记录）：找出从未调用过任何工具的研究任务
-- 要求：
-- - 返回列：task_id, topic, status
-- - 预期命中测试数据中的任务 105 (FastAPI Async Pitfalls)。
-- 提示：research_tasks LEFT JOIN tool_calls ... WHERE tc.id IS NULL
-- ============================================================================
-- TODO: 在下方写出题目 2 的 SQL



-- ============================================================================
-- 题目 3（GROUP BY + HAVING + 条件聚合）：统计每种工具的调用次数、成功率和平均耗时
-- 要求：
-- - 返回列：tool_name, call_count, success_rate_pct (保留两位小数), avg_latency_ms (保留两位小数)
-- - 仅保留总调用次数 >= 2 的工具。
-- - 按 avg_latency_ms 升序排列。
-- 提示：在 PostgreSQL 中可用 AVG(CASE WHEN is_success THEN 100.0 ELSE 0.0 END) 或 FILTER
-- ============================================================================
-- TODO: 在下方写出题目 3 的 SQL



-- ============================================================================
-- 题目 4（窗口函数 Top-N）：查询每个用户消耗 Token 最多（total_tokens 最大）的那一条任务
-- 要求：
-- - 返回列：username, task_id, topic, total_tokens
-- - 仅包含有任务记录的用户；如果某用户有多条并列最大，任取最新一条即可。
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
-- 1) 在下方写出一条最合理的联合索引 CREATE INDEX 语句来优化该查询。
-- 2) 在注释中说明字段排列顺序的理由（最左前缀 + 等值列在前、排序列在后），
--    并写出查看执行计划的 EXPLAIN ANALYZE 语句。
-- ============================================================================
-- TODO: 写出 CREATE INDEX 语句及设计说明注释
