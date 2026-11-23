"""Day 78 练习脚手架：Redis 基础与缓存封装（Cache-Aside 模式）。

运行前准备：
1. 安装依赖：pip install redis
2. 启动本地 Redis（例如 Docker）：
   docker run -d --name study-redis -p 6379:6379 redis:7-alpine
3. 运行本脚本验证：
   python redis_cache.py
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

    要求：
    1. 去除 raw_key 首尾空白并转换为小写。
    2. 使用 SHA-256 计算十六进制摘要，截取前 16 位。
    3. 返回格式为 "{prefix}:{digest}"，例如 "agent:search:a1b2c3d4e5f60718"。
    """
    # TODO: 实现 Key 规范化与 SHA-256 哈希
    # 提示: normalized = raw_key.strip().lower()
    # 提示: hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
    raise NotImplementedError("请完成 build_cache_key 的实现")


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

        要求：
        - 调用 self._client.ping()，正常返回 True。
        - 捕获 redis.RedisError，不要让异常向外抛出，返回 False。
        """
        # TODO: 实现带异常捕获的健康检查
        raise NotImplementedError("请完成 health_check 的实现")

    def set_json(
        self,
        key: str,
        value: Any,
        ttl_seconds: int = 300,
        jitter_seconds: int = 0,
    ) -> bool:
        """将 Python 对象序列化为 JSON 并带 TTL 写入 Redis。

        要求：
        1. 若 ttl_seconds <= 0，抛出 ValueError("ttl_seconds 必须大于 0")。
        2. 计算最终过期时间：若 jitter_seconds > 0，则加上 random.randint(0, jitter_seconds)。
        3. 使用 json.dumps(..., ensure_ascii=False) 序列化。
        4. 使用 self._client.set(full_key, payload, ex=final_ttl) 原子写入。
        5. 捕获 redis.RedisError，打印告警并返回 False（优雅降级）。
        """
        # TODO: 实现带 TTL 抖动的 JSON 写入
        # 提示: full_key = self._namespaced_key(key)
        raise NotImplementedError("请完成 set_json 的实现")

    def get_json(self, key: str) -> Any | None:
        """读取并反序列化 JSON 缓存。

        要求：
        1. 若 Key 不存在，返回 None。
        2. 若读取成功，使用 json.loads() 解析并返回对象。
        3. 若发生 redis.RedisError 或 json.JSONDecodeError，打印告警并返回 None。
        """
        # TODO: 实现 JSON 缓存读取与安全降级
        raise NotImplementedError("请完成 get_json 的实现")

    def delete(self, key: str) -> bool:
        """删除指定缓存 Key，返回是否实际删除了键（删除数量 > 0）。"""
        # TODO: 调用 self._client.delete(full_key) 并捕获 redis.RedisError
        raise NotImplementedError("请完成 delete 的实现")

    def get_ttl(self, key: str) -> int:
        """返回指定 Key 的剩余生存时间（秒）。异常时返回 -2。"""
        # TODO: 调用 self._client.ttl(full_key) 并捕获 redis.RedisError
        raise NotImplementedError("请完成 get_ttl 的实现")

    def get_or_set(
        self,
        key: str,
        loader: Callable[[], T],
        ttl_seconds: int = 300,
        jitter_seconds: int = 0,
    ) -> T:
        """实现 Cache-Aside（旁路缓存）模式。

        流程：
        1. 先调用 self.get_json(key) 查询缓存。
        2. 若命中（返回值不为 None）：self.hits += 1，直接返回缓存值。
        3. 若未命中：self.misses += 1，调用 loader() 获取源数据。
        4. 调用 self.set_json(...) 回写缓存（即使写入失败也不影响返回源数据）。
        5. 返回源数据。
        """
        # TODO: 实现 Cache-Aside 读取、回源与写回逻辑
        raise NotImplementedError("请完成 get_or_set 的实现")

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
    cache = RedisCacheClient(redis_url=redis_url, namespace="day78_test")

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
    print("   故障降级验证通过！Day 78 练习全部达标。")


if __name__ == "__main__":
    main()
