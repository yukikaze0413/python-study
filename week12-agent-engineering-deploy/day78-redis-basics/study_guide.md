# Day 78｜2 月 8 日：Redis 基础

> **所属周**：第 12 周 · Agent 工程化与部署
> **日期**：2027 年 2 月 8 日（周一）
> **当天应掌握**：
> - 能连接 Redis（本地 Docker 容器或本地服务）。
> - 理解 Redis 核心概念、常见数据结构与 TTL 过期机制。
> - 能使用 Python `redis` 客户端完成读写、JSON 序列化与基础缓存封装。

---

## 今日时间表

| 时间段 | 学习内容 | 产出目标 |
|---|---|---|
| 09:00–10:00 | Redis 基本概念、Key-Value 模型、常用数据结构（String/Hash/List/Set/ZSet） | 理解为什么用 Redis、和 PostgreSQL 的分工 |
| 10:15–12:15 | 安装/启动 Redis（推荐 Docker）、使用 `redis-py` 连接、读写、设置 TTL、序列化 | 跑通客户端连接与基本 CRUD + TTL 实验 |
| 14:00–14:45 | 完成 `redis_cache.py` 缓存封装练习（Cache-Aside 模式 + Key 命名规范） | 所有 TODO 通过运行测试 |
| 14:45–15:15 | 总结 Redis 在 Agent 系统中的典型使用场景并记录笔记 | 完成 `notes.md` 与 Git Commit |

---

## 一、核心知识精讲

### 1. 什么是 Redis？它和 PostgreSQL 有什么区别？

**Redis（Remote Dictionary Server）** 是一个基于**内存**的高性能键值（Key-Value）存储系统。

在你的 Research Agent 架构中，PostgreSQL 和 Redis 不是替代关系，而是黄金搭档：

| 维度 | PostgreSQL | Redis |
|---|---|---|
| 存储介质 | 磁盘为主（配合缓冲池） | 内存为主（可选 RDB/AOF 持久化） |
| 读写延迟 | 毫秒级（ms） | 亚毫秒级（< 1ms） |
| 数据模型 | 关系表、强 Schema、复杂 JOIN/事务 | Key-Value 及多种内存数据结构 |
| 过期淘汰 | 需定时清理任务 | 原生支持每个 Key 独立的 **TTL** 自动过期 |
| Agent 项目分工 | 持久保存研究任务、报告、用户记录、向量索引 | 缓存搜索结果/Embedding、短期会话状态、限流计数器、任务状态热点缓存 |

> **关键认知**：不要把"不能丢的核心业务数据"只放在 Redis 里；把 Redis 当作**加速层**和**临时状态层**，即使 Redis 重启或清空，系统依然能从 PostgreSQL 或源接口恢复。

### 2. Redis 五大基础数据结构及 Agent 场景

1. **String（字符串）**：最常用。可存普通文本、JSON 序列化字符串、整数计数器（`INCR` / `DECR`）。
   - *场景*：缓存某条检索查询的 JSON 结果、记录某用户分钟级请求计数（限流）。
2. **Hash（哈希表）**：`key -> {field: value}`，类似 Python `dict`。
   - *场景*：存储任务实时进度（`task:123` -> `{status: "searching", step: "2/5", tokens: "1840"}`），可单独更新某个字段而不用覆盖整个对象。
3. **List（双向链表）**：支持左右推入/弹出（`LPUSH`/`RPUSH`/`LPOP`/`RPOP`）和按区间读取（`LRANGE`）。
   - *场景*：保存最近 N 条对话消息（配合 `LTRIM` 保留最近 20 条）、轻量级异步任务队列。
4. **Set（无序集合）**：元素自动去重，支持交集/并集/差集。
   - *场景*：记录某次调研中已经抓取过的 URL 集合（去重，避免 Agent 重复爬同一网页）。
5. **Sorted Set / ZSet（有序集合）**：每个成员带有一个 `score`（浮点数），按分数自动排序。
   - *场景*：滑动窗口限流（以时间戳作为 score）、热门搜索词排行榜、按优先级排序的待抓队列。

### 3. 快速启动本地 Redis（推荐 Docker）

```bash
# 启动一个本地开发用 Redis 7 容器（映射 6379 端口）
docker run -d --name study-redis -p 6379:6379 redis:7-alpine

# 进入容器内的 redis-cli 测试
docker exec -it study-redis redis-cli ping
# 返回 PONG 即表示正常
```

### 4. Redis Python Client（`redis-py`）基础用法

先安装依赖：

```bash
pip install redis
```

下面是一个概念演示片段（注意连接池、`decode_responses=True`、TTL 和 JSON 序列化）：

```python
import json
import redis

# 1. 创建客户端（默认底层自带连接池 ConnectionPool）
# decode_responses=True 会自动将 Redis 返回的 bytes 解码为 str
client = redis.Redis(
    host="127.0.0.1",
    port=6379,
    db=0,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)

# 2. 健康检查
assert client.ping() is True

# 3. 写入字符串并设置过期时间（TTL = 60 秒）
# 推荐使用 set(..., ex=60) 原子完成写入+过期，而不是先 set 再 expire
client.set("agent:demo:greeting", "hello redis", ex=60)
print("读取值:", client.get("agent:demo:greeting"))
print("剩余 TTL(秒):", client.ttl("agent:demo:greeting"))

# 4. 存取复杂 Python 对象（dict/list）需要先 JSON 序列化
payload = {"query": "EEG decoding", "hits": 5, "cached": True}
client.set("agent:demo:search:1", json.dumps(payload, ensure_ascii=False), ex=120)

raw = client.get("agent:demo:search:1")
if raw is not None:
    restored = json.loads(raw)
    print("反序列化结果:", restored)

# 5. Hash 与自增计数器演示
client.hset("agent:task:42", mapping={"status": "running", "step": "search"})
print("Hash 状态:", client.hgetall("agent:task:42"))

count = client.incr("agent:rate:user_1")
if count == 1:
    client.expire("agent:rate:user_1", 60)
print("当前窗口请求数:", count)
```

> **提示**：如果你在 FastAPI 异步路由中使用 Redis，`redis-py` 自带官方异步模块 `import redis.asyncio as aioredis`，API 几乎一致（只需加 `await`）。今天先用同步客户端彻底掌握核心语义，明天结合 `asyncio` 再过渡到异步会非常轻松。

### 5. Key 命名规范与缓存模式（Cache-Aside）

**Key 命名约定**（用冒号 `:` 分层，便于管理与排查）：

```text
<项目名>:<模块>:<业务含义>:<唯一标识>
例如：
research_agent:search_cache:a1b2c3d4
research_agent:session:usr_001:history
research_agent:ratelimit:tool_web_search:usr_001
```

对于长文本查询（例如整段中文问题），不要直接拼进 Key，应该做 **规范化 + SHA-256 哈希**（如 `hashlib.sha256(normalized_query.encode()).hexdigest()[:16]`），既避免空格/特殊字符问题，又控制 Key 长度。

**Cache-Aside（旁路缓存）标准读取流程**：

1. 根据输入构造缓存 Key。
2. 先查 Redis：`get(key)`。
3. **命中（Cache Hit）**：反序列化并直接返回，省去昂贵的外部 API/LLM/数据库调用。
4. **未命中（Cache Miss）**：执行原始函数（如调用搜索引擎或 RAG 检索），拿到结果后写回 Redis 并附带 **TTL**，再返回结果。

### 6. 缓存三大经典问题（面试高频，先建立概念）

- **缓存穿透**：大量请求查询根本不存在的数据，每次都绕过缓存打到数据库/外部 API。
  - *基础对策*：对合法但查无结果的查询也缓存一个短 TTL 的空值（如 `{"results": []}`，TTL=60s），并在入口做参数校验。
- **缓存击穿**：某个超级热点 Key 突然过期，瞬间大量并发请求同时回源。
  - *基础对策*：热点数据适当延长 TTL，或在回源处加互斥锁/请求合并。
- **缓存雪崩**：大量 Key 在同一秒集中过期，导致后端瞬间被打爆。
  - *基础对策*：给 TTL 加上随机抖动（Jitter），例如 `ttl + random.randint(0, 30)`。

---

## 二、动手练习说明

打开本目录下的脚手架文件：[redis_cache.py](./redis_cache.py)。

### 任务要求

你需要补全 `RedisCacheClient` 类和辅助函数中的所有 `# TODO`，实现一个可直接复用于 Research Agent 的轻量级缓存封装器：

1. **`build_cache_key(prefix, raw_key)`**：
   - 将 `raw_key` 去首尾空白并转小写后，计算 SHA-256 摘要前 16 位，返回 `f"{prefix}:{digest}"`。
2. **`RedisCacheClient.health_check()`**：
   - 调用 `ping()` 检查连接；如果捕获到 `redis.RedisError`，不要崩溃，而是返回 `False`。
3. **`RedisCacheClient.set_json(key, value, ttl_seconds, jitter_seconds=0)`**：
   - 将 Python 对象序列化为 JSON 字符串并写入 Redis，带过期时间 `ttl_seconds`。
   - 如果 `jitter_seconds > 0`，在基础 TTL 上增加 `random.randint(0, jitter_seconds)`，防止缓存雪崩。
   - 若 `ttl_seconds <= 0`，抛出 `ValueError`。
4. **`RedisCacheClient.get_json(key)`**：
   - 读取并反序列化 JSON；Key 不存在时返回 `None`；遇到 JSON 解析异常或 Redis 异常时做安全降级（打印/记录告警并返回 `None`）。
5. **`RedisCacheClient.delete(key)` 与 `get_ttl(key)`**：
   - 删除指定 Key 并返回是否删除成功（`bool`）；返回 Key 的剩余 TTL（秒）。
6. **`RedisCacheClient.get_or_set(key, loader, ttl_seconds)`**：
   - 实现标准 **Cache-Aside** 逻辑：先查缓存；命中则直接返回且不调用 `loader`；未命中则调用 `loader()` 获取结果、写入缓存并返回。
   - 统计 `hits` 和 `misses` 计数，便于观测缓存命中率！

### 边界条件与运行验证

- 确保本地 Redis 已运行（或通过环境变量 `REDIS_URL` 指定连接地址，例如 `redis://127.0.0.1:6379/0`）。
- 运行脚本：
  ```bash
  python redis_cache.py
  ```
- 验收效果：
  - 第一次调用 `get_or_set` 触发 `loader`（模拟 0.5s 搜索耗时），`misses == 1`。
  - 第二次相同查询直接命中缓存（耗时 < 10ms），`hits == 1`。
  - 等待 TTL 过期后再次查询，重新触发 `loader`。
  - 当传入一个不可达端口（如 `6399`）时，`health_check()` 返回 `False`，`get_json()` 优雅降级返回 `None` 而不抛出未捕获异常。

---

## 三、常见坑与排错指南

1. **`redis.exceptions.ConnectionError: Error 10061 / Connection refused`**
   - *原因*：本地没有启动 Redis 服务，或者端口不是 6379。
   - *排查*：执行 `docker ps` 确认容器是否在运行；确认 `-p 6379:6379` 已映射。
2. **读出来是 `b'{"a": 1}'`（bytes）而不是 `str`**
   - *原因*：初始化 `redis.Redis(...)` 时忘了传 `decode_responses=True`。
   - *解决*：在客户端初始化时统一开启 `decode_responses=True`，或在调用 `json.loads()` 前显式 `.decode("utf-8")`。
3. **写缓存忘了设 TTL，导致内存持续上涨**
   - *原因*：只写了 `client.set(k, v)` 没传 `ex=`。
   - *原则*：**所有缓存类 Key 必须有明确 TTL**，绝不让临时缓存无限常驻内存。
4. **`TypeError: Object of type datetime / BaseModel is not JSON serializable`**
   - *原因*：`json.dumps()` 默认不支持 `datetime` 或 Pydantic 模型。
   - *解决*：Pydantic v2 先调用 `.model_dump(mode="json")`；普通对象在 `json.dumps(..., default=str)` 中处理。
5. **在 Redis 宕机时导致整个 Agent 接口 500 崩溃**
   - *原因*：业务代码直接调用 `redis_client.get()` 且没有捕获 `redis.RedisError`。
   - *原则*：**缓存层故障应当降级（Fail Open）**，捕获 `RedisError` 记录日志并回源执行，不能因为缓存挂了让主业务不可用。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 在 Research Agent 项目中，哪些数据适合存 PostgreSQL，哪些适合存 Redis？请各举至少 2 个例子。
2. 为什么推荐用 `set(key, val, ex=60)` 而不是先 `set(key, val)` 再单独调用 `expire(key, 60)`？
3. 什么是 Cache-Aside（旁路缓存）模式？如果业务数据更新了，缓存里的旧数据怎么处理？
4. 缓存穿透、缓存击穿、缓存雪崩分别指什么？为什么给 TTL 加随机抖动可以缓解缓存雪崩？
5. 如果生产环境 Redis 突然短暂断连，你的缓存工具类应该怎么表现？

---

## 五、延伸阅读

- Redis 官方数据类型指南：https://redis.io/docs/latest/develop/data-types/
- `redis-py` 官方文档（连接池、超时与异步客户端）：https://redis.readthedocs.io/en/stable/connections.html
- Redis 缓存最佳实践（Key 过期与淘汰策略 `maxmemory-policy`）：https://redis.io/docs/latest/develop/reference/eviction/
