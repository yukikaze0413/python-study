r"""Day 54（第 11 周）动手练习：Redis 基础与缓存封装（Cache-Aside 旁路缓存模式）。

学习目标 / 业务背景：
    Research Agent 经常反复调用耗时的外部 Web 搜索、论文元数据查询或 Embedding 接口。
    本练习要求围绕 `redis-py` 封装一个面向生产环境的 `RedisCacheClient`：规范化并哈希长文本 Key、
    支持 JSON 序列化与带随机抖动（Jitter）的 TTL 过期（防止缓存雪崩）、实现标准 Cache-Aside
    （旁路缓存）读取与回源逻辑，并在 Redis 宕机或超时时**优雅降级**不拖垮主业务。

前置依赖与运行方式：
    - 安装依赖：`pip install redis`
    - 启动本地 Redis 服务（例如使用 Docker）：
      ```powershell
      docker run -d --name study-redis -p 6379:6379 redis:7-alpine
      ```
    - 可选环境变量：`$env:REDIS_URL = "redis://127.0.0.1:6379/0"`
    - Windows PowerShell 运行方式：
      ```powershell
      cd "d:\python study\week11-agent-engineering-deploy\day54-redis-async-concurrency"
      python redis_cache.py
      ```

任务清单（按推荐实现顺序）：
    1. `build_cache_key(prefix, raw_key)`：规范化原始查询字符串并生成定长 SHA-256 哈希键。
    2. `RedisCacheClient.health_check()`：执行 `PING` 健康探针并安全捕获连接异常。
    3. `RedisCacheClient.set_json(key, value, ttl_seconds=300, jitter_seconds=0)`：带 TTL 抖动原子写入 JSON。
    4. `RedisCacheClient.get_json(key)`：读取并反序列化 JSON，容错坏数据与连接故障。
    5. `RedisCacheClient.delete(key)` 与 `RedisCacheClient.get_ttl(key)`：删除键与查询剩余生存时间。
    6. `RedisCacheClient.get_or_set(key, loader, ttl_seconds=300, jitter_seconds=0)`：实现完整 Cache-Aside 流程与命中率统计。

核心工具与函数参数速查（API Reference）：
    1. `hashlib.sha256(data: bytes = b"") -> HASH`
       - 用法：`hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]`。
       - 注意：必须先将 `str` 编码为 `bytes`（`.encode("utf-8")`），否则抛出 `TypeError`。
       - 返回：`hexdigest()` 返回 64 位小写十六进制字符串，截取前 16 位既短小又极低碰撞概率。
    2. `redis.Redis.from_url(url: str, *, decode_responses: bool = False, socket_connect_timeout: float | None = None, socket_timeout: float | None = None) -> redis.Redis`
       - 参数：
         - `url`: 如 `"redis://127.0.0.1:6379/0"`（含密码时为 `"redis://:password@host:6379/0"`）；
         - `decode_responses=True`: 自动将 Redis 返回的 `bytes` 解码为 UTF-8 `str`，避免到处写 `.decode()`；
         - `socket_connect_timeout` / `socket_timeout`: 生产必配！防止 Redis 网络卡死拖垮 FastAPI 工作进程。
       - 异常：连接或命令执行失败均继承自 `redis.RedisError`（含 `ConnectionError`、`TimeoutError` 等）。
    3. `redis.Redis.ping() -> bool`
       - 返回：连接健康时返回 `True`；失败时抛出 `redis.RedisError`。
    4. `redis.Redis.set(name: str, value: str, ex: int | None = None, px: int | None = None, nx: bool = False) -> bool | None`
       - 参数：`ex` 指定秒级 TTL，由 Redis 在单条命令内原子设置值与过期时间（严禁先 `SET` 再 `EXPIRE`，中间崩溃会造成永不过期的僵尸 Key！）。
       - 返回：成功写入返回 `True`。
    5. `redis.Redis.get(name: str) -> str | None`
       - 返回：Key 存在返回存储的字符串（因为 `decode_responses=True`），不存在或已过期返回 `None`。
    6. `redis.Redis.delete(*names: str) -> int`
       - 返回：实际被删除的 Key 数量（`0` 表示 Key 本就不存在，`>= 1` 表示删除成功）。
    7. `redis.Redis.ttl(name: str) -> int`
       - 返回：剩余生存秒数（正整数）；Key 存在但无过期时间返回 `-1`；Key 不存在返回 `-2`。
    8. `random.randint(a: int, b: int) -> int`
       - 参数：闭区间 `[a, b]`（**两端都包含**！），用于生成 `[0, jitter_seconds]` 的随机抖动秒数。
    9. `json.dumps(obj, ensure_ascii=False)` / `json.loads(s)`
       - 异常：缓存内容被外部误改或截断时 `json.loads` 会抛出 `json.JSONDecodeError`，必须在 `get_json` 中捕获并降级返回 `None`。
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import time
from typing import Any, Callable, TypeVar

import redis

T = TypeVar("T")


def build_cache_key(prefix: str, raw_key: str) -> str:
    """将业务前缀与原始键规范化并哈希为固定长度的 Redis Key。

    Args:
        prefix (str): 业务模块前缀（如 `"search"`、`"paper_meta"`）。
        raw_key (str): 原始用户输入或查询文本（可能含多余首尾空格、大小写差异、换行或超长中文）。

    Returns:
        str: 格式为 `"{prefix}:{digest}"` 的定长键，其中 `digest` 为规范化文本的 SHA-256 十六进制摘要前 16 位。
            示例：`build_cache_key("search", "  EEG LLM ")` -> `"search:a1b2c3d4e5f60718"`。

    Raises:
        无（建议同时对 `prefix.strip()` 做基础清理）。

    实现步骤与边界条件:
        1. 计算 `normalized = raw_key.strip().lower()`，使 `"EEG LLM"` 与 `"  eeg llm  "` 命中同一缓存键。
        2. 计算 `digest = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]`。
        3. 返回 `f"{prefix}:{digest}"`。
    """
    # TODO: 实现 Key 规范化与 SHA-256 哈希
    # 提示: normalized = raw_key.strip().lower()
    # 提示: hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    raise NotImplementedError("请在 Day 54 练习中完成 build_cache_key 的实现")


class RedisCacheClient:
    """面向 Agent 服务的轻量级 Redis JSON 缓存封装器。"""

    def __init__(
        self,
        redis_url: str = "redis://127.0.0.1:6379/0",
        namespace: str = "research_agent",
        socket_timeout: float = 2.0,
    ) -> None:
        self.namespace = namespace
        self.hits = 0
        self.misses = 0
        # 使用 from_url 创建带连接池与超时的客户端
        self._client: redis.Redis = redis.Redis.from_url(
            redis_url,
            decode_responses=True,
            socket_connect_timeout=socket_timeout,
            socket_timeout=socket_timeout,
        )

    def _namespaced_key(self, key: str) -> str:
        """为所有 Key 统一加上命名空间前缀，避免不同项目间 Key 冲突。"""
        return f"{self.namespace}:{key}"

    def health_check(self) -> bool:
        """检查 Redis 连接是否健康。

        Args:
            无。

        Returns:
            bool: `PING` 成功返回 `True`；连接超时、认证失败或服务未启动时返回 `False`。

        Raises:
            无（必须捕获 `redis.RedisError`，绝不让底层连接异常向外崩溃主流程）。

        实现步骤与边界条件:
            1. 在 `try:` 块中执行 `return bool(self._client.ping())`。
            2. 在 `except redis.RedisError:` 中捕获异常并返回 `False`。
        """
        # TODO: 实现带异常捕获的健康检查
        raise NotImplementedError("请在 Day 54 练习中完成 health_check 的实现")

    def set_json(
        self,
        key: str,
        value: Any,
        ttl_seconds: int = 300,
        jitter_seconds: int = 0,
    ) -> bool:
        """将 Python 对象序列化为 JSON 并带 TTL（含可选随机抖动）原子写入 Redis。

        Args:
            key (str): 逻辑缓存键（方法内部会自动拼接 `self.namespace` 前缀）。
            value (Any): 可 JSON 序列化的 Python 对象（`dict`、`list`、`str`、`int`、`float`、`bool` 等）。
            ttl_seconds (int, optional): 基础过期秒数，必须严格大于 `0`，默认 `300` 秒。
            jitter_seconds (int, optional): 随机抖动上限（秒），用于分散热点 Key 同时失效防止缓存雪崩；
                默认 `0`（不抖动）。当 `> 0` 时，实际 TTL = `ttl_seconds + random.randint(0, jitter_seconds)`。

        Returns:
            bool: 写入成功返回 `True`；若 Redis 发生连接/超时异常，打印告警并返回 `False`（优雅降级）。

        Raises:
            ValueError: 当 `ttl_seconds <= 0`（或 `jitter_seconds < 0`）时立即抛出，防止写入永不过期数据。
            TypeError: 当 `value` 含无法被 `json.dumps` 序列化的对象时抛出。

        实现步骤与边界条件:
            1. 校验 `if ttl_seconds <= 0: raise ValueError("ttl_seconds 必须大于 0")`。
            2. 计算 `final_ttl = ttl_seconds + (random.randint(0, jitter_seconds) if jitter_seconds > 0 else 0)`。
            3. 使用 `payload = json.dumps(value, ensure_ascii=False)` 序列化，并用 `full_key = self._namespaced_key(key)` 拼接命名空间。
            4. 在 `try:` 中执行 `bool(self._client.set(full_key, payload, ex=final_ttl))`；
               捕获 `redis.RedisError as exc`，打印告警日志并返回 `False`。
        """
        # TODO: 实现带 TTL 抖动的 JSON 写入
        # 提示: full_key = self._namespaced_key(key)
        raise NotImplementedError("请在 Day 54 练习中完成 set_json 的实现")

    def get_json(self, key: str) -> Any | None:
        """读取并反序列化 JSON 缓存，异常时优雅降级返回 None。

        Args:
            key (str): 逻辑缓存键（不含命名空间前缀）。

        Returns:
            Any | None: 命中且反序列化成功时返回原 Python 对象；
                Key 不存在、已过期、Redis 不可用或缓存值 JSON 损坏时统一返回 `None`。

        Raises:
            无（内部捕获 `redis.RedisError` 与 `json.JSONDecodeError`）。

        实现步骤与边界条件:
            1. 计算 `full_key = self._namespaced_key(key)`。
            2. 在 `try:` 块中调用 `raw = self._client.get(full_key)`；若 `raw is None`，直接返回 `None`。
            3. 调用 `return json.loads(raw)` 返回反序列化对象。
            4. 捕获 `(redis.RedisError, json.JSONDecodeError) as exc`，打印告警并返回 `None`。
        """
        # TODO: 实现 JSON 缓存读取与安全降级
        raise NotImplementedError("请在 Day 54 练习中完成 get_json 的实现")

    def delete(self, key: str) -> bool:
        """删除指定缓存 Key，返回是否实际删除了键。

        Args:
            key (str): 逻辑缓存键（不含命名空间前缀）。

        Returns:
            bool: 删除数量 `> 0` 返回 `True`；Key 不存在或 Redis 异常返回 `False`。

        Raises:
            无（捕获 `redis.RedisError`）。

        实现步骤与边界条件:
            1. 计算 `full_key = self._namespaced_key(key)`。
            2. 在 `try:` 中调用 `deleted = self._client.delete(full_key)`，返回 `bool(deleted and deleted > 0)`。
            3. 捕获 `redis.RedisError`，打印告警并返回 `False`。
        """
        # TODO: 调用 self._client.delete(full_key) 并捕获 redis.RedisError
        raise NotImplementedError("请在 Day 54 练习中完成 delete 的实现")

    def get_ttl(self, key: str) -> int:
        """返回指定 Key 的剩余生存时间（秒）。

        Args:
            key (str): 逻辑缓存键（不含命名空间前缀）。

        Returns:
            int: 剩余秒数（`> 0`）；永不过期返回 `-1`；Key 不存在或 Redis 异常返回 `-2`。

        Raises:
            无（捕获 `redis.RedisError`）。

        实现步骤与边界条件:
            1. 计算 `full_key = self._namespaced_key(key)`。
            2. 在 `try:` 中返回 `int(self._client.ttl(full_key))`。
            3. 捕获 `redis.RedisError` 返回 `-2`。
        """
        # TODO: 调用 self._client.ttl(full_key) 并捕获 redis.RedisError
        raise NotImplementedError("请在 Day 54 练习中完成 get_ttl 的实现")

    def get_or_set(
        self,
        key: str,
        loader: Callable[[], T],
        ttl_seconds: int = 300,
        jitter_seconds: int = 0,
    ) -> T:
        """实现 Cache-Aside（旁路缓存）模式：先查缓存，未命中再回源并异步/尽力写回。

        Args:
            key (str): 逻辑缓存键。
            loader (Callable[[], T]): 缓存未命中时的回源无参函数（如 `lambda: fake_web_search(query)`）。
            ttl_seconds (int, optional): 回写缓存的 TTL 秒数，默认 `300`。
            jitter_seconds (int, optional): 回写缓存的随机抖动秒数，默认 `0`。

        Returns:
            T: 命中缓存的旧值或 `loader()` 返回的新源数据。

        Raises:
            Exception: 若 `loader()` 自身抛出业务异常则正常向上传播；但 Redis 读写异常绝不应中断回源结果返回。

        实现步骤与边界条件:
            1. 调用 `cached = self.get_json(key)` 查询缓存。
            2. 若 `cached is not None`（注意不可写成 `if cached:`，因为 `[]`、`{}`、`0`、`False` 也是合法缓存值！）：
               `self.hits += 1`，直接返回 `cached`。
            3. 若 `cached is None`：`self.misses += 1`，调用 `data = loader()` 获取源数据。
            4. 调用 `self.set_json(key, data, ttl_seconds=ttl_seconds, jitter_seconds=jitter_seconds)` 回写缓存
               （即使 `set_json` 返回 `False` 也不影响主流程）。
            5. 返回 `data`。
        """
        # TODO: 实现 Cache-Aside 读取、回源与写回逻辑
        raise NotImplementedError("请在 Day 54 练习中完成 get_or_set 的实现")

    @property
    def hit_rate(self) -> float:
        """计算当前缓存命中率（0.0 ~ 1.0）。"""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0


def fake_web_search(query: str) -> dict[str, Any]:
    """模拟一个较慢的外部搜索接口（耗时约 0.5 秒）。"""
    time.sleep(0.5)
    return {
        "query": query,
        "items": [
            {"title": f"{query} - Survey 2026", "url": "https://example.com/1"},
            {"title": f"{query} - Benchmark", "url": "https://example.com/2"},
        ],
    }


def main() -> None:
    """运行端到端验证：连接检查、Cache-Aside 命中/未命中、TTL 过期、故障降级。"""
    redis_url = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
    cache = RedisCacheClient(redis_url=redis_url, namespace="day54_test")

    print("1. 检查 Redis 连接...")
    if not cache.health_check():
        print(f"无法连接 Redis ({redis_url})，请先启动本地 Redis 容器！")
        return
    print("   Redis 连接正常 (PONG)")

    query = "  EEG Semantic Decoding with LLM  "
    cache_key = build_cache_key("search", query)
    # 清理旧数据确保实验可重复
    cache.delete(cache_key)

    print("2. 第一次查询（预期 Cache Miss，触发慢搜索）...")
    t0 = time.perf_counter()
    res1 = cache.get_or_set(
        cache_key,
        loader=lambda: fake_web_search(query.strip()),
        ttl_seconds=3,
    )
    t1 = time.perf_counter()
    print(f"   耗时: {(t1 - t0) * 1000:.1f} ms | 命中数: {cache.hits} | 未命中数: {cache.misses}")
    assert cache.misses == 1 and cache.hits == 0

    print("3. 第二次查询（预期 Cache Hit，毫秒级返回）...")
    t2 = time.perf_counter()
    res2 = cache.get_or_set(
        cache_key,
        loader=lambda: fake_web_search(query.strip()),
        ttl_seconds=3,
    )
    t3 = time.perf_counter()
    print(f"   耗时: {(t3 - t2) * 1000:.1f} ms | 命中率: {cache.hit_rate:.0%}")
    assert res1 == res2
    assert cache.hits == 1
    assert cache.get_ttl(cache_key) > 0

    print("4. 等待 3.2 秒验证 TTL 自动过期...")
    time.sleep(3.2)
    assert cache.get_json(cache_key) is None
    print("   TTL 过期验证通过！")

    print("5. 验证 Redis 不可用时的优雅降级...")
    broken_cache = RedisCacheClient(
        redis_url="redis://127.0.0.1:6399/0",
        namespace="broken",
        socket_timeout=0.5,
    )
    assert broken_cache.health_check() is False
    assert broken_cache.get_json("any_key") is None
    fallback_res = broken_cache.get_or_set("k", loader=lambda: {"ok": True}, ttl_seconds=10)
    assert fallback_res == {"ok": True}
    print("   故障降级验证通过！Day 54 练习全部达标。")


if __name__ == "__main__":
    main()
