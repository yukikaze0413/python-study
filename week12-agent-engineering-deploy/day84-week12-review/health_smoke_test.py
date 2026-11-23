"""Day 84 练习脚手架：第 12 周端到端部署冒烟测试脚本（Smoke Test）。

支持测试本地 Docker Compose 或远端 Debian VPS 部署：
    python health_smoke_test.py --base-url http://127.0.0.1:8000
    python health_smoke_test.py --base-url http://<VPS_IP>:8000 --agent-endpoint /api/research

仅使用 Python 标准库（urllib.request）完成 HTTP 探测；若环境安装了 redis 且传入 --redis-url，
可额外执行 Redis 直连探针检查。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


@dataclass
class CheckResult:
    """单项冒烟测试结果。"""

    name: str
    status: str  # "PASS" | "FAIL" | "SKIP"
    latency_ms: float
    detail: str


def http_request_json(
    url: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    timeout: float = 10.0,
) -> tuple[int, str, float]:
    """发起轻量级 HTTP 请求，返回 (status_code, body_text, latency_ms)。

    注意：即使服务端返回 4xx/5xx（urllib 会抛 HTTPError），也应正常读取状态码与响应体返回，
    方便负向测试用例验证 422/400/403 行为。
    """
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json"}
    if data is not None:
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            elapsed_ms = (time.perf_counter() - start) * 1000
            return resp.status, body, elapsed_ms
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        elapsed_ms = (time.perf_counter() - start) * 1000
        return exc.code, body, elapsed_ms


def check_http_health(base_url: str, timeout: float = 5.0) -> CheckResult:
    """检查 1：验证 GET {base_url}/health 返回 200 且响应体为合法 JSON。

    要求：
    1. 调用 http_request_json(f"{base_url.rstrip('/')}/health", timeout=timeout)。
    2. 校验 status_code == 200 且可 json.loads(body)。
    3. 若 JSON 中包含 status 字段，建议检查其为 "ok" / "healthy"。
    4. 捕获网络异常（如 URLError / TimeoutError）并返回 status="FAIL"。
    """
    # TODO: 实现 /health 端点探测
    raise NotImplementedError("请完成 check_http_health 的实现")


def check_openapi_docs(base_url: str, timeout: float = 5.0) -> CheckResult:
    """检查 2：验证 GET {base_url}/openapi.json 可访问且包含至少 1 条 paths 路由。"""
    # TODO: 实现 OpenAPI 文档可达性检查
    raise NotImplementedError("请完成 check_openapi_docs 的实现")


def check_invalid_input_guard(
    base_url: str,
    agent_endpoint: str,
    timeout: float = 10.0,
) -> CheckResult:
    """检查 3（安全负向测试）：向 Agent 接口发送空/非法负载，确认不会触发 500 或泄露敏感堆栈。

    要求：
    1. 向 f"{base_url.rstrip('/')}{agent_endpoint}" 发送 POST {}（或 {"query": ""}）。
    2. 预期状态码属于 {400, 403, 422}（注意：若返回 404，请在 detail 提示检查 --agent-endpoint 路径）。
    3. 检查响应体中绝不包含 "Traceback" 或 "sk-"，否则判定 FAIL！
    """
    # TODO: 实现非法输入拦截与堆栈/密钥泄露检查
    raise NotImplementedError("请完成 check_invalid_input_guard 的实现")


def check_redis_roundtrip(redis_url: str | None) -> CheckResult:
    """检查 4（可选）：直连 Redis 验证 SETEX -> GET -> DELETE 完整缓存读写与 TTL。

    要求：
    1. 若 redis_url 为空，返回 status="SKIP"。
    2. 尝试动态导入 redis（若未安装则返回 status="SKIP" 并提示 pip install redis）。
    3. 写入键 "smoke_test:day84:probe"（TTL=10s），验证读回一致后立刻删除。
    4. 捕获异常并返回 status="FAIL"。
    """
    # TODO: 实现可选 Redis 往返探针检查
    raise NotImplementedError("请完成 check_redis_roundtrip 的实现")


def check_agent_smoke_task(
    base_url: str,
    agent_endpoint: str,
    timeout: float = 30.0,
) -> CheckResult:
    """检查 5（可选 --run-agent）：提交一条轻量级研究请求验证端到端 Agent 链路。

    提示：可根据你实际接口的请求体字段（例如 {"query": "..."} 或 {"topic": "..."}）调整 payload。
    """
    # TODO: 发送一条轻量级测试查询，验证返回 200/201/202 且响应体为非空 JSON
    raise NotImplementedError("请完成 check_agent_smoke_task 的实现")


def print_summary(results: list[CheckResult]) -> int:
    """打印对齐的验收结果表，并返回进程退出码（全部无 FAIL 返回 0，否则返回 1）。"""
    # TODO: 格式化输出每项的 [status] name (latency_ms) - detail
    # TODO: 统计 pass / fail / skip 数量，返回 0 或 1
    raise NotImplementedError("请完成 print_summary 的实现")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Week 12 部署端到端冒烟测试工具")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="目标服务地址，例如 http://127.0.0.1:8000 或 http://<VPS_IP>:8000",
    )
    parser.add_argument(
        "--agent-endpoint",
        default="/api/research",
        help="Agent 核心任务创建接口路径（请按你的实际路由修改）",
    )
    parser.add_argument(
        "--redis-url",
        default=None,
        help="可选：本地测试时传入 Redis 连接串，例如 redis://127.0.0.1:6379/0",
    )
    parser.add_argument(
        "--run-agent",
        action="store_true",
        help="是否执行真实 Agent 端到端查询（可能消耗少量 LLM Token）",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print(f"开始对 {args.base_url} 执行第 12 周部署冒烟测试...\n")

    results: list[CheckResult] = [
        check_http_health(args.base_url),
        check_openapi_docs(args.base_url),
        check_invalid_input_guard(args.base_url, args.agent_endpoint),
        check_redis_roundtrip(args.redis_url),
    ]

    if args.run_agent:
        results.append(check_agent_smoke_task(args.base_url, args.agent_endpoint))
    else:
        results.append(
            CheckResult(
                name="agent_smoke_task",
                status="SKIP",
                latency_ms=0.0,
                detail="未传 --run-agent，跳过真实 LLM 调用测试",
            )
        )

    exit_code = print_summary(results)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
