# Day 55｜2 月 9 日：限流、超时与指数退避重试机制

> **所属周**：第 12 周 · Agent 工程化与部署
> **日期**：2027 年 2 月 10 日（周三）
> **当天应掌握**：
> - 理解并实现基础的限流（Rate Limiting）、超时（Timeout）和指数退避重试（Exponential Backoff Retry）。
> - 能准确区分"可重试异常"和"不可重试异常"，避免盲目重试引发雪崩。
> - 能为 Agent 工具与 LLM 调用增加弹性保护，避免单点接口异常导致整个系统崩溃。

---

## 今日时间表

| 时间段 | 学习内容 | 产出目标 |
|---|---|---|
| 09:00–10:00 | Rate Limiting（令牌桶/滑动窗口）、Timeout、Retry 基本概念与故障分类 | 建立服务弹性（Resilience）设计思维 |
| 10:15–12:15 | API 限流实现、重试策略、指数退避 + Jitter、`asyncio.wait_for` 与 `tenacity` | 掌握手写与工程库两种实现方式 |
| 14:00–14:45 | 完成 `resilience.py`：实现限流器、超时+指数退避重试装饰器并包裹 Agent 工具 | 所有 TODO 与故障注入测试通过 |
| 14:45–15:15 | 模拟 429、503、超时、400 认证错误等异常场景，验证恢复与降级行为 | 完成 `notes.md` 与 Git Commit |

---

## 一、核心知识精讲

### 1. 为什么 Agent 系统比普通 CRUD 更怕外部异常？

一次 Research Agent 执行可能需要连续调用 **10–20 次外部接口**（LLM、Embedding、搜索 API、网页抓取、MCP 工具）。假设单次调用成功率为 95%，连续 15 次不加容错时整条链路全部成功的概率只剩 `0.95^15 ≈ 46%`！

工程上最基础的三道防线是：**限流（Rate Limit）+ 超时（Timeout）+ 重试（Retry）**。

### 2. Rate Limiting（限流）：控制请求速率

昨天学的 `Semaphore` 限制的是**同一时刻在飞的并发数**（例如最多 3 个）；而 **Rate Limiter** 限制的是**单位时间内的调用次数**（例如每秒 5 次 / 每分钟 60 次），两者常配合使用。

两种面试必考的经典限流算法：

1. **滑动窗口（Sliding Window Log）**：
   - 维护一个记录近期请求时间戳的队列（`collections.deque`）。
   - 每次新请求到来时，把早于 `now - window_seconds` 的旧时间戳弹出；若剩余数量 `< max_requests`，则放行并压入当前时间戳，否则拒绝或等待。
   - *优点*：精度高，没有固定窗口临界点"双倍突刺"问题。
2. **令牌桶（Token Bucket）**：
   - 桶容量为 `capacity`，以恒定速率 `refill_rate`（个/秒）往桶里补充令牌。
   - 每次请求消耗 1 个令牌；桶空时要么拒绝，要么等待下一个令牌生成。
   - *优点*：允许一定程度的短时突发流量（Burst），同时把长期平均速率稳稳压在 `refill_rate` 以内，且内存占用是 $O(1)$。

> **生产提示**：单进程测试可用内存限流器；多进程/多实例部署时（如 Uvicorn 多 Worker），则用 Day 78 学的 **Redis**（`INCR + EXPIRE` 或 `ZSET` 滑动窗口）做分布式限流。

### 3. Timeout（超时）：绝不无限死等

没有超时的网络请求是线上事故第一大元凶——上游服务器如果建立连接后一直不回包，你的协程/工作线程就会永久挂起，直到整个 FastAPI 失去响应。

- **HTTP 客户端层**：始终显式设置超时，例如 `httpx.Timeout(connect=3.0, read=15.0, write=10.0, pool=5.0)`。
- **协程执行层**：使用 `asyncio.wait_for(coro, timeout=5.0)`，超时后会抛出 `asyncio.TimeoutError`（Python 3.11+ 中等价于内置 `TimeoutError`）。

```python
import asyncio


async def slow_tool() -> str:
    await asyncio.sleep(10)
    return "done"


async def safe_call() -> str:
    try:
        return await asyncio.wait_for(slow_tool(), timeout=1.5)
    except TimeoutError:
        return "工具调用超时，已降级返回空结果"
```

### 4. Retry（重试）与指数退避（Exponential Backoff + Jitter）

#### 第一铁律：不是所有错都能重试！

| 异常 / HTTP 状态码 | 是否应该重试？ | 原因 |
|---|---|---|
| `429 Too Many Requests` | **应该重试**（优先尊重 `Retry-After` 头） | 暂时触发速率限制，等一会儿会恢复 |
| `500 / 502 / 503 / 504` | **应该重试** | 上游短暂过载或重启 |
| `TimeoutError` / `ConnectionError` | **应该重试** | 网络瞬时抖动 |
| `400 Bad Request` | **不要重试** | 请求参数本身错了，重试 100 次也一样错 |
| `401 Unauthorized` / `403 Forbidden` | **不要重试** | API Key 无效或无权限，重试只会浪费配额 |
| `404 Not Found` | **不要重试** | 资源不存在 |

#### 第二铁律：指数退避 + 随机抖动（Jitter）

不要用固定间隔疯狂重试（如每隔 0.1s 重试），否则上游刚恢复就会被海量客户端同时打挂（**惊群效应 / Thundering Herd**）。

标准等待公式：

$$\text{delay} = \min(\text{max\_delay},\ \text{base\_delay} \times 2^{\text{attempt}}) + \text{random.uniform}(0, \text{jitter})$$

例如 `base_delay = 0.5s`，第 1、2、3 次失败后的基础等待依次为 `0.5s -> 1.0s -> 2.0s`（叠加少量随机抖动），既给上游喘息空间，又错开并发重试峰值。

#### 生产级常用库：`tenacity`（了解并对比）

手写装饰器能帮你彻底理解原理；实际项目中也常用 `tenacity` 库快速声明重试策略：

```python
# pip install tenacity
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential_jitter


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential_jitter(initial=0.5, max=8.0),
    retry=retry_if_exception_type((TimeoutError, ConnectionError)),
    reraise=True,
)
async def call_external_api() -> str:
    ...
```

#### 第三铁律：关注幂等性（Idempotency）

- **读操作**（搜索、RAG 检索、查数据库）：天然幂等，安全重试。
- **写操作**（发邮件、扣费、创建外部工单）：重试可能导致重复执行！写操作工具必须带幂等键或谨慎设置 `max_retries=0`。

---

## 二、动手练习说明

打开本目录下的脚手架文件：[resilience.py](./resilience.py)。

### 任务要求

你需要补全 `resilience.py` 中的所有 `# TODO`，构建一套可复用的异步弹性工具集：

1. **`SlidingWindowRateLimiter`**：
   - 使用 `collections.deque[float]` 记录窗口内请求的时间戳（使用 `time.monotonic()`，避免系统时钟回拨问题）。
   - 实现 `allow() -> bool`：清理过期时间戳；未达上限则记录本次时间戳并返回 `True`，否则返回 `False`。
   - 实现 `acquire() -> None`（异步等待模式）：若窗口已满，计算距离最早那条记录过期的剩余时间 `wait_time`，`await asyncio.sleep(wait_time)` 后再重试，直到成功放行。
2. **`TokenBucketRateLimiter`**：
   - 维护 `capacity`（桶容量）、`refill_rate`（每秒补充令牌数）、`tokens` 和 `last_refill` 时间戳。
   - 实现 `_refill()` 按流逝时间补充令牌（不超过 `capacity`）。
   - 实现 `try_acquire(cost=1.0) -> bool`：先 `_refill()`，若 `tokens >= cost` 则扣减并返回 `True`，否则返回 `False`。
3. **`async_retry_with_timeout(...)` 装饰器**：
   - 参数：`max_attempts`、`timeout_seconds`、`base_delay`、`max_delay`、`jitter`、`retryable_exceptions`。
   - 每次尝试使用 `asyncio.wait_for(func(*args, **kwargs), timeout=timeout_seconds)` 包裹。
   - 仅当捕获到 `retryable_exceptions`（包含 `TimeoutError`）且尚未达到最大尝试次数时，计算指数退避 + 随机抖动时间并 `await asyncio.sleep(sleep_time)`。
   - 遇到非可重试异常（如 `NonRetryableToolError` / 400 / 401）时**立刻向上抛出，绝不重试**！
   - 超过 `max_attempts` 后抛出最后一次异常。
4. **`ResilientToolExecutor.execute(query)`**：
   - 将限流器（`acquire()`）、带超时和重试的底层工具调用组合在一起，在所有重试仍失败时返回清晰的降级结果字典（`{"ok": False, "fallback": True, "error": ...}`），确保调用方 Agent 不会崩溃。

### 运行验证

```bash
python resilience.py
```

脚本内置 5 组故障注入测试：
1. 滑动窗口限流准确性与自动恢复测试；
2. 令牌桶突发容量与速率补充测试；
3. 瞬时故障（前 2 次报 429/503，第 3 次成功）自动指数退避恢复测试；
4. 不可重试错误（401 鉴权失败）**立即失败且只调用 1 次**测试；
5. 超时故障 + 全部重试耗尽后的优雅降级测试。

---

## 三、常见坑与排错指南

1. **用 `time.time()` 做限流/耗时计算，遇到系统校时出现负时间**
   - *解决*：所有时长、退避、限流窗口一律使用单调时钟 **`time.monotonic()`** 或 `time.perf_counter()`。
2. **重试次数 × 超时时间太长，拖垮上游网关**
   - *案例*：单次超时 30s、重试 5 次，最坏一次工具调用会卡住 `30 × 5 + 退避 > 160s`，远超前端或 Nginx 的 60s 超时！
   - *原则*：按总预算倒推单次超时与最大重试次数（如单次 `8s`、最多 `3` 次，总上限约 25–30s）。
3. **捕获 `except Exception:` 盲目重试所有错误**
   - *后果*：API Key 填错（401）或代码 `KeyError` 也被傻傻重试 3 次，拖慢响应且刷爆错误日志。
   - *解决*：明确定义自定义异常层级（`RetryableToolError` vs `NonRetryableToolError`），只重试白名单异常。
4. **重试装饰器放在限流器外层 vs 内层顺序搞反**
   - *思考*：如果重试时不再过限流器，瞬时重试流量可能会击穿上游 429 配额；通常每次真正发出外部请求前都应经过限流器。

---

## 四、自测问答（不看资料能讲出来才算过）

1. 令牌桶（Token Bucket）和滑动窗口（Sliding Window）限流的核心区别是什么？各自适合什么场景？
2. 为什么指数退避（Exponential Backoff）通常还要加上随机抖动（Jitter）？
3. 当 LLM API 返回 400、401、429、503、TimeoutError 时，分别应该怎么处理？
4. 为什么对"发邮件 / 写数据库扣款"这类非幂等工具不能随意加自动重试？
5. 如果 Agent 里的某个搜索工具连续重试 3 次依然超时，系统应该直接 500 崩溃，还是怎么向 LangGraph/用户返回？

---

## 五、延伸阅读

- AWS 架构博客：Timeouts, retries, and backoff with jitter（经典必读）：https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/
- Tenacity 官方文档：https://tenacity.readthedocs.io/
- OpenAI API 限流与退避官方指南：https://platform.openai.com/docs/guides/rate-limits
- FastAPI 限流生态 SlowAPI：https://slowapi.readthedocs.io/
