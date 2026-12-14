r"""Day 18（第 3 周）综合验收脚本：对运行中的任务管理 FastAPI 服务执行真实 HTTP 端到端冒烟测试。

学习目标 / 业务背景：
    单元测试（`TestClient`）在进程内验证代码逻辑，而**线上/预发布冒烟验收脚本（Smoke Test）**
    则模拟真实外部客户端，通过真正的网络 HTTP 请求验证已启动的服务是否健康、OpenAPI 文档可用、
    鉴权与校验生效、完整 CRUD 生命周期正常且不会在服务端留下垃圾数据（自动清理临时任务）。

前置依赖与运行方式（Windows PowerShell）：
    1. 安装依赖：
       pip install requests fastapi uvicorn httpx
    2. 先在终端 A 启动你的任务管理 FastAPI 服务（例如 `../day17-fastapi-di-async/app.py`）：
       cd ..\day17-fastapi-di-async
       uvicorn app:app --host 127.0.0.1 --port 8000
    3. 再在终端 B（位于 `day18-pytest-api-testing` 目录）运行本验收脚本：
       python smoke_acceptance_exercise.py --base-url http://127.0.0.1:8000 --api-key dev-secret-key

任务清单：
    1. 实现 `check_health_and_openapi(session, base_url)`：检查 `/health` 与 `/openapi.json`。
    2. 实现 `check_auth_and_validation(session, base_url, api_key)`：验证 401 未鉴权拦截与 422 输入校验拦截。
    3. 实现 `check_full_crud_lifecycle(session, base_url, api_key)`：跑通 Create -> List -> Get -> Patch -> Delete -> 404 全流程并在 `finally` 清理数据。
    4. 实现 `check_async_endpoint(session, base_url, api_key)`：验证异步分析接口可用并在 `finally` 清理临时任务。

核心工具与函数参数速查（API Reference）：
    1. requests.Session()
       - 作用：复用底层 TCP 连接（HTTP Keep-Alive），比反复调用顶层 `requests.get/post` 更快更省资源；
         配合 `with requests.Session() as session:` 自动关闭连接池。
       - 常用方法（均建议显式传入 `timeout=5.0` 防止服务假死导致脚本永久卡住）：
         - `session.get(url, *, params=None, headers=None, timeout=5.0) -> requests.Response`
         - `session.post(url, *, json=None, headers=None, timeout=5.0) -> requests.Response`
         - `session.patch(url, *, json=None, headers=None, timeout=5.0) -> requests.Response`
         - `session.delete(url, *, headers=None, timeout=5.0) -> requests.Response`

    2. requests.Response 常用属性与方法
       - `resp.status_code: int`：实际 HTTP 状态码。
       - `resp.json() -> Any`：解析 JSON 响应体（用于提取新创建的 `task_id`、检查 OpenAPI `paths` 等）。
       - `resp.text: str`：响应原文，放到 `assert resp.status_code == 201, f"创建失败: {resp.status_code} {resp.text}"` 中极利于排错！

    3. argparse.ArgumentParser(description: str = ...)
       - `.add_argument(*names, default=..., help=...)`：注册命令行参数（`--base-url`、`--api-key`）。
       - `.parse_args() -> argparse.Namespace`：解析 `sys.argv` 并返回属性对象（`args.base_url`、`args.api_key`）。

    4. try ... finally 测试数据清理模式
       - 规范：冒烟脚本会在真实运行中的服务上创建测试任务；应先初始化 `created_id: int | None = None`，
         在 `finally:` 中判断 `if created_id is not None:` 尝试 `session.delete(...)` 清理，确保中途断言失败也不污染环境。

    5. raise SystemExit(1)
       - 作用：只要存在失败项就以非零退出码结束进程，方便接入 CI/CD（如 GitHub Actions）自动判定流水线失败。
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
    """检查 `/health` 与 `/openapi.json` 是否正常对外提供服务。

    Args:
        session (requests.Session): 复用的 HTTP 会话对象。
        base_url (str): 已去除末尾斜杠的服务根地址（如 `"http://127.0.0.1:8000"`）。

    Returns:
        str: 一条简短的成功摘要字符串（例如 `"health ok, openapi 包含 6 个路径"`）。

    Raises:
        AssertionError: 当状态码不是 200、健康状态非 `"ok"` 或 OpenAPI 缺少 `/api/v1/tasks` 路径时抛出。
        requests.RequestException: 当服务未启动或连接超时时抛出（外层 `run_smoke_suite` 会统一捕获并打印 `[FAIL]`）。

    实现步骤与边界条件:
        1. `GET {base_url}/health`（传入 `timeout=5`），断言 `status_code == 200` 且 `resp.json().get("status") == "ok"`。
        2. `GET {base_url}/openapi.json`（传入 `timeout=5`），断言 `status_code == 200`，
           取出 `paths = openapi_resp.json().get("paths", {})`，断言 `"/api/v1/tasks" in paths`。
        3. 返回包含 `len(paths)` 等信息的简短摘要字符串。
    """
    # TODO: 实现健康检查与 OpenAPI 文档检查
    raise NotImplementedError("请完成 check_health_and_openapi")


def check_auth_and_validation(
    session: requests.Session,
    base_url: str,
    api_key: str,
) -> str:
    """检查未认证拦截（401）与 Pydantic 输入校验拦截（422）。

    Args:
        session (requests.Session): 复用的 HTTP 会话对象。
        base_url (str): 服务根地址。
        api_key (str): 合法的 `X-API-Key` 认证密钥。

    Returns:
        str: 成功摘要字符串（例如 `"401 鉴权与 422 参数校验均生效"`）。

    Raises:
        AssertionError: 当未认证请求未返回 401 或非法请求体未返回 422 时抛出。

    实现步骤与边界条件:
        1. 不带 `X-API-Key` 发送 `POST {base_url}/api/v1/tasks`（传合法 JSON `{"title": "未鉴权测试"}`），断言 `status_code == 401`。
        2. 带上合法头 `headers={"X-API-Key": api_key}`，发送非法数据（如 `{"title": "   "}` 或 `{"title": "t", "priority": "invalid"}`），
           断言 `status_code == 422`。
        3. 返回成功摘要字符串。
    """
    # TODO: 实现鉴权与输入校验检查
    raise NotImplementedError("请完成 check_auth_and_validation")


def check_full_crud_lifecycle(
    session: requests.Session,
    base_url: str,
    api_key: str,
) -> str:
    """端到端跑通完整 CRUD 生命周期，并确保异常退出时也能清理临时数据。

    Args:
        session (requests.Session): 复用的 HTTP 会话对象。
        base_url (str): 服务根地址。
        api_key (str): 合法的 `X-API-Key` 认证密钥。

    Returns:
        str: 成功摘要字符串（例如 `f"task_id={task_id} 完整 CRUD 闭环通过"`）。

    Raises:
        AssertionError: 任一阶段的状态码或返回数据不符合预期时抛出。

    实现步骤与边界条件:
        先初始化 `headers = {"X-API-Key": api_key}`、`task_id: int | None = None`、`deleted = False`，放入 `try ... finally`：
        1. `POST {base_url}/api/v1/tasks` 创建新任务 -> 断言 `201`，记录 `task_id = resp.json()["id"]`。
        2. `GET {base_url}/api/v1/tasks?limit=100` 查询列表 -> 断言 `200`，且 `task_id` 出现在返回的 `items` 中。
        3. `GET {base_url}/api/v1/tasks/{task_id}` 查询单条 -> 断言 `200`，且 `title` 与创建时一致。
        4. `PATCH {base_url}/api/v1/tasks/{task_id}` 更新 `{"status": "done"}`（带 `headers`）-> 断言 `200` 且 `status == "done"`。
        5. `DELETE {base_url}/api/v1/tasks/{task_id}` 删除任务（带 `headers`）-> 断言 `204`，标记 `deleted = True`。
        6. 再次 `GET {base_url}/api/v1/tasks/{task_id}` -> 断言 `404`（确认彻底删除）。
        7. `finally:` 中如果 `task_id is not None and not deleted`，尝试调用 `session.delete(...)` 兜底清理。
    """
    # TODO: 实现完整 CRUD 冒烟验证
    raise NotImplementedError("请完成 check_full_crud_lifecycle")


def check_async_endpoint(
    session: requests.Session,
    base_url: str,
    api_key: str,
) -> str:
    """检查异步分析接口可用，并在 `finally` 中自动清理临时任务。

    Args:
        session (requests.Session): 复用的 HTTP 会话对象。
        base_url (str): 服务根地址。
        api_key (str): 合法的 `X-API-Key` 认证密钥。

    Returns:
        str: 成功摘要字符串（包含任务 ID 或响应状态说明）。

    Raises:
        AssertionError: 当创建临时任务不是 201 或异步分析接口不是 200 时抛出。

    实现步骤与边界条件:
        1. 创建一条临时任务（带 `headers={"X-API-Key": api_key}`），断言 `201` 并提取 `task_id`。
        2. 调用 `POST {base_url}/api/v1/tasks/{task_id}/analyze`（`params={"delay_seconds": 0.2}`，`timeout=5`），
           断言 `status_code == 200` 且返回 JSON 中 `task_id` 匹配。
        3. 在 `finally:` 块中无论成功与否都调用 `DELETE {base_url}/api/v1/tasks/{task_id}` 清理临时任务。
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
    parser = argparse.ArgumentParser(description="第 3 周任务管理 FastAPI 服务端到端验收脚本")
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
    print(f"开始对 {args.base_url} 执行第 3 周（Day 18）API 验收冒烟测试...\n")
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
