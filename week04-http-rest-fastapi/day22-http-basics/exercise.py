"""Day 22 动手练习：使用 Python requests 探索 HTTP 请求与响应。

运行方式：
    python exercise.py

前置依赖：
    pip install requests
"""

from __future__ import annotations

from typing import Any

import requests

DEFAULT_BASE_URL = "https://httpbin.org"


def inspect_get_request(
    base_url: str = DEFAULT_BASE_URL,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """发送 GET 请求并返回关键响应信息。

    Args:
        base_url: 目标服务根地址（默认 https://httpbin.org）。
        params: 查询参数字典，例如 {"page": 1, "status": "todo"}。
        headers: 自定义请求头字典，例如 {"X-Client": "week04-lab"}。
        timeout: 请求超时时间（秒）。

    Returns:
        包含以下键的字典：
        - "status_code": int，HTTP 状态码
        - "request_url": str，拼接查询参数后的最终请求 URL
        - "received_args": dict，服务端回显收到的查询参数（httpbin 响应中的 "args"）
        - "received_headers": dict，服务端回显收到的请求头（httpbin 响应中的 "headers"）
        - "elapsed_ms": float，本次请求耗时（毫秒，保留 2 位小数）
    """
    # TODO: 使用 requests.get 请求 f"{base_url.rstrip('/')}/get"
    # 提示：
    # 1. 传入 params=params, headers=headers, timeout=timeout
    # 2. 调用 resp.raise_for_status() 检查响应是否成功
    # 3. 通过 resp.elapsed.total_seconds() * 1000 计算耗时毫秒数
    # 4. 使用 resp.json() 解析响应，读取 "args" 和 "headers"
    raise NotImplementedError("请完成 inspect_get_request 函数")


def send_json_mutation(
    method: str,
    payload: dict[str, Any] | None = None,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """使用 POST / PUT / PATCH / DELETE 发送 JSON 数据并观察回显。

    Args:
        method: HTTP 方法（不区分大小写），仅允许 POST、PUT、PATCH、DELETE。
        payload: 要发送的 JSON 数据字典（DELETE 时可为 None）。
        base_url: 目标服务根地址。
        timeout: 请求超时时间（秒）。

    Returns:
        包含以下键的字典：
        - "method": str，标准化后的大写方法名
        - "status_code": int，HTTP 状态码
        - "content_type": str，响应头中的 Content-Type
        - "echoed_json": Any，服务端解析到的 JSON 请求体（httpbin 响应中的 "json"）

    Raises:
        ValueError: 当 method 不在允许集合内时抛出。
    """
    allowed_methods = {"POST", "PUT", "PATCH", "DELETE"}
    normalized_method = method.upper().strip()
    if normalized_method not in allowed_methods:
        raise ValueError(f"不支持的 HTTP 方法: {method!r}，仅支持 {sorted(allowed_methods)}")

    # TODO: 使用 requests.request(...) 向 f"{base_url.rstrip('/')}/{normalized_method.lower()}" 发送请求
    # 提示：
    # 1. 发送 JSON 数据时使用 json=payload（不要用 data=payload）
    # 2. 调用 resp.raise_for_status()
    # 3. 从 resp.headers.get("Content-Type", "") 读取响应类型
    # 4. 从 resp.json().get("json") 获取服务端回显的 JSON 数据
    raise NotImplementedError("请完成 send_json_mutation 函数")


def check_status_code(
    code: int,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """请求指定状态码端点，区分 2xx/3xx/4xx/5xx 并捕获 HTTPError。

    Args:
        code: 要测试的 HTTP 状态码，例如 200、201、404、500。
        base_url: 目标服务根地址。
        timeout: 请求超时时间（秒）。

    Returns:
        包含以下键的字典：
        - "status_code": int，实际返回的状态码
        - "ok": bool，resp.ok 的值
        - "category": str，例如 "2xx"、"4xx"、"5xx"
        - "error_message": str | None，若触发 HTTPError 则记录错误信息，否则为 None
    """
    # TODO: 请求 f"{base_url.rstrip('/')}/status/{code}"
    # 提示：
    # 1. category 可以用 f"{resp.status_code // 100}xx" 计算
    # 2. 在 try 块中调用 resp.raise_for_status()，捕获 requests.HTTPError 记录 str(exc)
    # 3. 注意：本函数不要把 HTTPError 继续向外抛出，而是整理到返回字典中
    raise NotImplementedError("请完成 check_status_code 函数")


def safe_fetch_json(url: str, timeout: float = 5.0) -> dict[str, Any]:
    """健壮地请求一个 URL 并尝试解析 JSON，永不因常见网络/解析错误崩溃。

    Args:
        url: 完整请求 URL。
        timeout: 超时时间（秒）。

    Returns:
        统一结构的字典：
        - 成功时: {"success": True, "status_code": int, "data": Any, "error": None}
        - 失败时: {"success": False, "status_code": int | None, "data": None, "error": str}
          其中 error 应能清楚区分：超时、HTTP 状态码错误、JSON 解析失败、其他网络错误。
    """
    # TODO: 依次捕获以下异常并返回统一格式字典：
    # 1. requests.Timeout -> error 中说明"请求超时"
    # 2. requests.HTTPError -> 记录 exc.response.status_code，error 中说明"HTTP 错误"
    # 3. ValueError (requests.exceptions.JSONDecodeError 是 ValueError 子类) -> 说明"响应不是合法 JSON"
    # 4. requests.RequestException -> 说明"网络请求异常"
    raise NotImplementedError("请完成 safe_fetch_json 函数")


if __name__ == "__main__":
    print("=== 1. 测试 GET 请求与参数/Header 透传 ===")
    try:
        get_result = inspect_get_request(
            params={"topic": "http", "day": 22},
            headers={"X-Learner": "ai-agent-prep"},
        )
        print(get_result)
    except NotImplementedError as e:
        print(f"[待完成] {e}")

    print("\n=== 2. 测试 POST / PUT / PATCH / DELETE JSON 请求 ===")
    try:
        for http_method in ("POST", "PUT", "PATCH", "DELETE"):
            body = {"title": "完成 Day 22 练习", "done": False} if http_method != "DELETE" else None
            mutation_result = send_json_mutation(http_method, payload=body)
            print(mutation_result)
    except NotImplementedError as e:
        print(f"[待完成] {e}")

    print("\n=== 3. 测试不同 HTTP 状态码处理 ===")
    try:
        for status in (200, 201, 404, 500):
            print(check_status_code(status))
    except NotImplementedError as e:
        print(f"[待完成] {e}")

    print("\n=== 4. 测试健壮 JSON 获取（成功 / 非JSON / 404 / 超时） ===")
    try:
        print("正常 JSON:", safe_fetch_json(f"{DEFAULT_BASE_URL}/json"))
        print("非 JSON (HTML):", safe_fetch_json(f"{DEFAULT_BASE_URL}/html"))
        print("404 状态码:", safe_fetch_json(f"{DEFAULT_BASE_URL}/status/404"))
        print("触发超时:", safe_fetch_json(f"{DEFAULT_BASE_URL}/delay/3", timeout=0.5))
    except NotImplementedError as e:
        print(f"[待完成] {e}")
