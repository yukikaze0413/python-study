"""Day 28 验收脚本：对运行中的任务管理 FastAPI 服务执行端到端冒烟测试。

使用步骤：
    1. 先在另一个终端启动你的任务管理 FastAPI 服务（例如 day26-fastapi-di-async/app.py）：
       uvicorn app:app --host 127.0.0.1 --port 8000
    2. 再在当前目录运行本验收脚本：
       python exercise.py --base-url http://127.0.0.1:8000 --api-key dev-secret-key
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass

import requests


@dataclass
class CheckResult:
    """单项冒烟检查结果。"""

    name: str
    passed: bool
    detail: str


def check_health_and_openapi(session: requests.Session, base_url: str) -> str:
    """检查 /health 与 /openapi.json 是否正常对外提供服务。

    TODO 要求：
    1. GET {base_url}/health，断言 status_code == 200，且响应 JSON 中 status == "ok"。
    2. GET {base_url}/openapi.json，断言 status_code == 200，且 paths 中包含 "/api/v1/tasks"。
    3. 返回一条简短的成功摘要字符串（例如包含路由数量）。
    """
    # TODO: 实现健康检查与 OpenAPI 文档检查
    raise NotImplementedError("请完成 check_health_and_openapi")


def check_auth_and_validation(
    session: requests.Session,
    base_url: str,
    api_key: str,
) -> str:
    """检查未认证拦截（401）与 Pydantic 输入校验拦截（422）。

    TODO 要求：
    1. 不带 X-API-Key 发送 POST {base_url}/api/v1/tasks，断言返回 401。
    2. 带上合法 X-API-Key，发送非法数据（例如 {"title": "   "} 或非法 priority），断言返回 422。
    3. 返回成功摘要字符串。
    """
    # TODO: 实现鉴权与输入校验检查
    raise NotImplementedError("请完成 check_auth_and_validation")


def check_full_crud_lifecycle(
    session: requests.Session,
    base_url: str,
    api_key: str,
) -> str:
    """端到端跑通完整 CRUD 生命周期并清理测试数据。

    TODO 要求：
    1. POST /api/v1/tasks 创建一条新任务 -> 断言 201，记录 task_id。
    2. GET /api/v1/tasks 查询列表 -> 断言 200，且创建的 task_id 出现在 items 中。
    3. GET /api/v1/tasks/{task_id} 查询单条 -> 断言 200，title 匹配。
    4. PATCH /api/v1/tasks/{task_id} 将 status 更新为 "done" -> 断言 200，status == "done"。
    5. DELETE /api/v1/tasks/{task_id} 删除任务 -> 断言 204。
    6. 再次 GET /api/v1/tasks/{task_id} -> 断言 404。
    提示：可使用 try ... finally 确保中途断言失败时也能尝试清理刚创建的 task_id。
    """
    # TODO: 实现完整 CRUD 冒烟验证
    raise NotImplementedError("请完成 check_full_crud_lifecycle")


def check_async_endpoint(
    session: requests.Session,
    base_url: str,
    api_key: str,
) -> str:
    """检查异步分析接口可用并在结束后清理临时任务。

    TODO 要求：
    1. 创建一条临时任务获取 task_id。
    2. 调用 POST /api/v1/tasks/{task_id}/analyze?delay_seconds=0.2 -> 断言 200。
    3. 在 finally 中调用 DELETE /api/v1/tasks/{task_id} 清理临时任务。
    4. 返回成功摘要字符串。
    """
    # TODO: 实现异步接口冒烟验证
    raise NotImplementedError("请完成 check_async_endpoint")


def run_smoke_suite(base_url: str, api_key: str) -> list[CheckResult]:
    """依次执行所有验收检查并汇总结果。"""
    normalized_url = base_url.rstrip("/")
    results: list[CheckResult] = []

    with requests.Session() as session:
        checks: list[tuple[str, Callable[[], str]]] = [
            ("1. 健康检查与 OpenAPI 文档", lambda: check_health_and_openapi(session, normalized_url)),
            ("2. 鉴权 (401) 与 Pydantic 校验 (422)", lambda: check_auth_and_validation(session, normalized_url, api_key)),
            ("3. 完整 CRUD 生命周期", lambda: check_full_crud_lifecycle(session, normalized_url, api_key)),
            ("4. 异步接口可用性", lambda: check_async_endpoint(session, normalized_url, api_key)),
        ]

        for name, check_fn in checks:
            try:
                detail = check_fn()
                results.append(CheckResult(name=name, passed=True, detail=detail))
            except Exception as exc:
                results.append(CheckResult(name=name, passed=False, detail=f"{type(exc).__name__}: {exc}"))

    return results


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="第 4 周任务管理 FastAPI 服务端到端验收脚本")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000",
        help="运行中的 FastAPI 服务根地址（默认 http://127.0.0.1:8000）",
    )
    parser.add_argument(
        "--api-key",
        default="dev-secret-key",
        help="写操作所需的 X-API-Key（默认 dev-secret-key）",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    print(f"开始对 {args.base_url} 执行第 4 周 API 验收冒烟测试...\n")
    summary = run_smoke_suite(base_url=args.base_url, api_key=args.api_key)

    passed_count = 0
    for item in summary:
        tag = "[PASS]" if item.passed else "[FAIL]"
        if item.passed:
            passed_count += 1
        print(f"{tag} {item.name} -> {item.detail}")

    print(f"\n验收结果：{passed_count}/{len(summary)} 项通过。")
    if passed_count != len(summary):
        raise SystemExit(1)
