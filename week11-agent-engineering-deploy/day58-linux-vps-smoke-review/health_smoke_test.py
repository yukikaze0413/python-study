r"""Day 58（第 11 周）动手练习：第 11 周端到端部署冒烟测试脚本（Smoke Test）。

学习目标 / 业务背景：
    容器显示 `Up` 并不等于服务真正可用。每次完成本地 Docker Compose 启动或 Debian VPS
    上线部署后，都需要一套**零重依赖、可一键运行且返回明确退出码（0/1）**的端到端冒烟测试
    （Smoke Test）工具，在几秒内快速验证：
    1. `/health` 健康端点返回 200 且为合法 JSON；
    2. `/openapi.json` 接口文档可访问且包含业务路由；
    3. 非法输入安全负向测试（确认返回 400/403/422 且绝不 500、绝不泄露 `Traceback` 或 `sk-` 密钥）；
    4. 可选直连 Redis 验证 `SETEX -> GET -> DELETE` 完整读写往返；
    5. 可选 `--run-agent` 提交轻量级查询验证真实 Agent 端到端链路。

前置依赖与运行方式：
    - 核心 HTTP 探测仅需 Python 标准库（Python 3.10+，`urllib.request` / `argparse` / `json`）。
    - 若使用 `--redis-url` 探测 Redis，需安装：`pip install redis`。
    - Windows PowerShell 运行示例：
      ```powershell
      cd "d:\python study\week11-agent-engineering-deploy\day58-linux-vps-smoke-review"
      python health_smoke_test.py --base-url http://127.0.0.1:8000
      python health_smoke_test.py --base-url http://127.0.0.1:8000 --redis-url redis://127.0.0.1:6379/0
      python health_smoke_test.py --base-url http://<VPS_IP>:8000 --agent-endpoint /api/research --run-agent
      ```

任务清单（按推荐实现顺序）：
    1. `check_http_health(base_url, timeout=5.0)`：探测 `/health` 端点状态码与 JSON 格式。
    2. `check_openapi_docs(base_url, timeout=5.0)`：探测 `/openapi.json` 是否可达且含 `paths` 路由。
    3. `check_invalid_input_guard(base_url, agent_endpoint, timeout=10.0)`：负向输入测试与堆栈/密钥泄露检查。
    4. `check_redis_roundtrip(redis_url)`：可选 Redis `SETEX -> GET -> DELETE` 探针检查。
    5. `check_agent_smoke_task(base_url, agent_endpoint, timeout=30.0)`：可选真实 Agent 轻量请求冒烟验证。
    6. `print_summary(results)`：打印对齐的验收结果总表并返回 CI/脚本退出码（`0` 或 `1`）。

核心工具与函数参数速查（API Reference）：
    1. `http_request_json(url, method="GET", payload=None, timeout=10.0) -> tuple[int, str, float]`（本文件内置封装）
       - 返回：`(status_code, body_text, latency_ms)`；**即使服务端返回 4xx / 5xx 也会正常返回状态码与响应体**（不会抛 `HTTPError`），
         非常适合检查 400 / 403 / 422 负向响应。
       - 异常：当发生 DNS 失败、连接被拒（ConnectionRefusedError）、超时等网络层故障时，仍会抛出 `urllib.error.URLError` 或 `TimeoutError`（`OSError` 子类），
         调用方必须在各 `check_*` 函数内 `try ... except Exception` 捕获并转为 `CheckResult(status="FAIL", ...)`！
    2. `urllib.request.Request(url, data=None, headers={}, method=None)` 与 `urllib.request.urlopen(req, timeout=...)`
       - 注意：`data` 必须是 `bytes`（`json.dumps(payload).encode("utf-8")`）；`urllib.error.HTTPError` 既是异常也是类文件响应对象（可调用 `exc.code` 和 `exc.read()`）。
    3. `json.loads(s: str) -> Any`
       - 异常：若服务端返回 HTML 错误页（如 Nginx 502 Bad Gateway）而非 JSON，会抛 `json.JSONDecodeError`，应捕获并返回 `FAIL`。
    4. `redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=2.0, socket_timeout=2.0)`（可选动态导入）
       - 常用方法：`client.setex(name: str, time: int, value: str)`（原子写入带秒级 TTL 的键值）、`client.get(name)`、`client.delete(name)`。
       - 技巧：在函数内部使用 `try: import redis except ImportError:` 实现零强依赖动态导入，未安装时优雅返回 `SKIP`。
    5. `argparse.ArgumentParser(description=...)` 与 `parser.add_argument(...)`
       - `action="store_true"`：布尔开关参数（不传为 `False`，传入 `--run-agent` 为 `True`）。
    6. `sys.exit(status: int)`
       - 约定：`0` 表示全部通过（无 `FAIL`，允许 `SKIP`），非 `0`（如 `1`）表示存在失败项，便于 CI/CD 或部署脚本感知失败。
    7. `str.rstrip("/")` 与路径拼接
       - 技巧：拼接 URL 时统一 `f"{base_url.rstrip('/')}/{agent_endpoint.lstrip('/')}"` 可避免出现双斜杠 `//` 或漏斜杠。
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
    """检查 1：验证 `GET {base_url}/health` 返回 HTTP 200 且响应体为合法 JSON。

    Args:
        base_url (str): 目标服务根地址（如 `"http://127.0.0.1:8000"`，末尾有无 `/` 均需兼容）。
        timeout (float, optional): 请求超时时间（秒），默认 `5.0`。

    Returns:
        CheckResult: `name="http_health"` 的单项探测结果（`PASS` 或 `FAIL`）。

    Raises:
        无（网络异常、超时、非 JSON 响应均须内部捕获并封装为 `status="FAIL"`）。

    实现步骤与边界条件:
        1. 构造 URL `f"{base_url.rstrip('/')}/health"`，调用 `http_request_json(url, timeout=timeout)`。
        2. 校验 `status_code == 200`；解析 `data = json.loads(body)`。
        3. 若 `isinstance(data, dict)` 且包含 `"status"` 字段，检查 `str(data["status"]).lower() in {"ok", "healthy"}`。
        4. 捕获 `(urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError)`，返回 `CheckResult(..., status="FAIL", detail=...)`。
    """
    # TODO: 实现 /health 端点探测
    raise NotImplementedError("请在 Day 58 练习中完成 check_http_health 的实现")


def check_openapi_docs(base_url: str, timeout: float = 5.0) -> CheckResult:
    """检查 2：验证 `GET {base_url}/openapi.json` 可访问且包含至少 1 条 API 路由。

    Args:
        base_url (str): 目标服务根地址。
        timeout (float, optional): 请求超时时间（秒），默认 `5.0`。

    Returns:
        CheckResult: `name="openapi_docs"` 的单项探测结果（在 `detail` 中展示识别到的路由数量）。

    Raises:
        无（内部捕获网络与 JSON 解析异常并返回 `FAIL`）。

    实现步骤与边界条件:
        1. 请求 `f"{base_url.rstrip('/')}/openapi.json"`。
        2. 校验 `status_code == 200` 并解析 JSON 为 `dict`。
        3. 检查 `paths = data.get("paths")` 为非空 `dict`（`len(paths) >= 1`），满足则返回 `PASS`，否则返回 `FAIL`。
    """
    # TODO: 实现 OpenAPI 文档可达性检查
    raise NotImplementedError("请在 Day 58 练习中完成 check_openapi_docs 的实现")


def check_invalid_input_guard(
    base_url: str,
    agent_endpoint: str,
    timeout: float = 10.0,
) -> CheckResult:
    """检查 3（安全负向测试）：向 Agent 接口发送空/非法负载，确认不会触发 500 或泄露敏感堆栈/密钥。

    Args:
        base_url (str): 目标服务根地址。
        agent_endpoint (str): Agent 任务接口相对路径（如 `"/api/research"`）。
        timeout (float, optional): 请求超时时间（秒），默认 `10.0`。

    Returns:
        CheckResult: `name="invalid_input_guard"` 的检查结果（`PASS` 或 `FAIL`）。

    Raises:
        无（捕获连接/超时异常并返回 `FAIL`）。

    实现步骤与边界条件:
        1. 构造 URL `f"{base_url.rstrip('/')}/{agent_endpoint.lstrip('/')}"`，发送 `POST` 请求，payload 为 `{}`（或 `{"query": ""}`）。
        2. 优先检查敏感信息泄露：若 `"Traceback"`（忽略大小写）或 `"sk-"` 出现在响应体 `body` 中，立即返回 `FAIL`！
        3. 校验状态码：
           - 属于 `{400, 403, 422}` -> 返回 `PASS`（说明 Pydantic / 安全守卫正确拦截非法输入）；
           - 等于 `404` -> 返回 `FAIL`，并在 `detail` 中明确提示“请检查 `--agent-endpoint` 路径是否正确”；
           - 其他（特别是 `500` 或 `200` 放行空请求）-> 返回 `FAIL` 并附状态码与响应片段。
    """
    # TODO: 实现非法输入拦截与堆栈/密钥泄露检查
    raise NotImplementedError("请在 Day 58 练习中完成 check_invalid_input_guard 的实现")


def check_redis_roundtrip(redis_url: str | None) -> CheckResult:
    """检查 4（可选）：直连 Redis 验证 `SETEX -> GET -> DELETE` 完整缓存读写往返与清理。

    Args:
        redis_url (str | None): Redis 连接串（如 `"redis://127.0.0.1:6379/0"`）；为 `None` 或空串时跳过本项检查。

    Returns:
        CheckResult: `name="redis_roundtrip"` 的检查结果（`PASS`、`FAIL` 或 `SKIP`）。

    Raises:
        无（内部捕获 `ImportError` 返回 `SKIP`，捕获连接/读写异常返回 `FAIL`）。

    实现步骤与边界条件:
        1. 若 `not redis_url`，返回 `CheckResult("redis_roundtrip", "SKIP", 0.0, "未提供 --redis-url，跳过 Redis 直连探测")`。
        2. 在函数内尝试 `import redis`；若抛出 `ImportError`，返回 `status="SKIP"` 并提示 `pip install redis`。
        3. 使用 `t0 = time.perf_counter()` 计时，创建客户端 `redis.Redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=2.0, socket_timeout=2.0)`：
           - 写入临时探针键 `probe_key = "smoke_test:day58:probe"`，值如 `"ok"`，TTL `10` 秒（`client.setex(probe_key, 10, "ok")`）；
           - 读回 `val = client.get(probe_key)` 校验 `val == "ok"`；
           - 立刻调用 `client.delete(probe_key)` 清理现场（即使校验失败也建议在 `finally` 清理）。
        4. 捕获异常返回 `status="FAIL"` 及错误说明。
    """
    # TODO: 实现可选 Redis 往返探针检查
    raise NotImplementedError("请在 Day 58 练习中完成 check_redis_roundtrip 的实现")


def check_agent_smoke_task(
    base_url: str,
    agent_endpoint: str,
    timeout: float = 30.0,
) -> CheckResult:
    """检查 5（可选 `--run-agent`）：提交一条轻量级研究请求，验证端到端 Agent 业务链路。

    Args:
        base_url (str): 目标服务根地址。
        agent_endpoint (str): Agent 接口相对路径（如 `"/api/research"`）。
        timeout (float, optional): 真实 LLM 调用超时上限（秒），默认 `30.0`。

    Returns:
        CheckResult: `name="agent_smoke_task"` 的检查结果（`PASS` 或 `FAIL`）。

    Raises:
        无（内部捕获网络/超时/JSON 异常并返回 `FAIL`）。

    实现步骤与边界条件:
        1. 构造轻量测试负载（可按你实际接口字段调整，例如 `{"query": "请用两句话简介 EEG Semantic Decoding"}`）。
        2. 调用 `http_request_json(url, method="POST", payload=payload, timeout=timeout)`。
        3. 校验 `status_code in {200, 201, 202}`，且 `json.loads(body)` 成功且为非空对象；同时确认未泄露 `"Traceback"` / `"sk-"`。
        4. 返回含实际耗时 `latency_ms` 的 `CheckResult`。
    """
    # TODO: 发送一条轻量级测试查询，验证返回 200/201/202 且响应体为非空 JSON
    raise NotImplementedError("请在 Day 58 练习中完成 check_agent_smoke_task 的实现")


def print_summary(results: list[CheckResult]) -> int:
    """打印对齐的验收结果总表，并返回进程退出码（无 FAIL 返回 0，否则返回 1）。

    Args:
        results (list[CheckResult]): 全部冒烟检查项的结果列表。

    Returns:
        int: 全部检查项均无 `"FAIL"`（仅含 `"PASS"` / `"SKIP"`）时返回 `0`；只要有至少 1 项 `"FAIL"` 则返回 `1`。

    Raises:
        无。

    实现步骤与边界条件:
        1. 遍历 `results` 对齐打印每条结果，例如：
           `f"[{r.status:<4}] {r.name:<22} ({r.latency_ms:6.1f} ms) - {r.detail}"`。
        2. 分别统计 `pass_cnt`、`fail_cnt`、`skip_cnt`，打印底部分隔线与总计行。
        3. 返回 `0 if fail_cnt == 0 else 1`。
    """
    # TODO: 格式化输出每项的 [status] name (latency_ms) - detail
    # TODO: 统计 pass / fail / skip 数量，返回 0 或 1
    raise NotImplementedError("请在 Day 58 练习中完成 print_summary 的实现")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Week 11 部署端到端冒烟测试工具（Day 58）")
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
    print(f"开始对 {args.base_url} 执行第 11 周部署冒烟测试...\n")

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
