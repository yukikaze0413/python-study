"""Day 14（第 3 周）动手练习：使用 Python `requests` 探索 HTTP 请求、响应与健壮错误处理。

学习目标 / 业务背景：
    在自己编写 FastAPI 服务端之前，必须先从客户端视角透彻理解 HTTP 协议的关键要素：
    - URL 查询参数（Query Params）、请求头（Headers）、JSON 请求体（Body）；
    - HTTP 方法语义（GET / POST / PUT / PATCH / DELETE）；
    - 状态码分类（2xx / 3xx / 4xx / 5xx）与 `raise_for_status()` 行为；
    - 面向生产环境与 AI Agent 工具调用的健壮网络请求封装（超时、HTTP 错误、非 JSON 响应、断网容错）。

前置依赖与运行方式（Windows PowerShell，在 day14-http-rest-basics 目录执行）：
    1. 安装依赖（需联网访问 https://httpbin.org）：
       pip install requests
    2. 运行练习脚本：
       python exercise.py

任务清单：
    1. 实现 `inspect_get_request(...)`：发送 GET 请求，观察 URL 拼接、Query/Header 回显与毫秒级耗时。
    2. 实现 `send_json_mutation(...)`：发送 POST/PUT/PATCH/DELETE JSON 请求并检查响应类型与回显。
    3. 实现 `check_status_code(...)`：测试 2xx/4xx/5xx 端点并结构化捕获 `requests.HTTPError`。
    4. 实现 `safe_fetch_json(...)`：按异常层级有序捕获超时、HTTP 错误、JSON 解析失败及其他网络错误。

核心工具与函数参数速查（API Reference）：
    1. requests.get(url: str, params=None, *, headers=None, timeout=None, **kwargs) -> requests.Response
       - 参数：
         - `url`：目标完整 URL 字符串；
         - `params`：`dict[str, Any] | None`，自动 URL 编码并拼接为 `?k1=v1&k2=v2`；
         - `headers`：`dict[str, str] | None`，自定义请求头；
         - `timeout`：`float | tuple[float, float] | None`，超时秒数（生产环境永远要传，否则可能永久挂起！）。
       - 返回：`requests.Response` 实例。

    2. requests.request(method: str, url: str, *, params=None, data=None, json=None, headers=None, timeout=None) -> requests.Response
       - 参数：
         - `method`：HTTP 方法名（如 `"POST"`、`"PUT"`、`"PATCH"`、`"DELETE"`）；
         - `json`：自动序列化为 JSON 字符串并设置请求头 `Content-Type: application/json`；
         - `data`：默认按表单 `application/x-www-form-urlencoded` 编码，**发 JSON 接口请使用 `json=payload` 而非 `data=payload`**！
       - 返回：`requests.Response` 实例。

    3. requests.Response 常用属性与方法
       - `resp.status_code: int`：HTTP 状态码（如 200、404、500）。
       - `resp.ok: bool`：状态码 `< 400` 时为 `True`，`>= 400`（4xx/5xx）时为 `False`。
       - `resp.url: str`：拼接查询参数（及重定向）后的最终请求 URL。
       - `resp.headers: CaseInsensitiveDict`：不区分大小写的响应头字典（如 `resp.headers.get("Content-Type", "")`）。
       - `resp.elapsed: datetime.timedelta`：请求往返耗时；用 `round(resp.elapsed.total_seconds() * 1000, 2)` 换算为毫秒。
       - `resp.raise_for_status() -> None`：当状态码为 4xx/5xx 时抛出 `requests.HTTPError`；2xx/3xx 时无副作用。
       - `resp.json() -> Any`：将响应体解析为 Python 对象；若响应体为 HTML 或非法 JSON 则抛出 `requests.exceptions.JSONDecodeError`（同时是 `ValueError` 子类）。

    4. requests 异常继承体系（捕获顺序至关重要！）
       - `requests.RequestException`（所有 requests 异常的基类，必须放在最后一个 `except`）
         ├── `requests.HTTPError`（由 `raise_for_status()` 抛出，可通过 `exc.response.status_code` 读取状态码）
         ├── `requests.Timeout`（连接或读取超时，必须在 `RequestException` 之前捕获）
         ├── `requests.ConnectionError`（DNS 失败、拒绝连接等网络层错误）
         └── `requests.exceptions.JSONDecodeError`（继承自 `RequestException` 与 `ValueError`）
       - 坑点：如果把 `except requests.RequestException:` 写在最前面，会抢先吞掉 `Timeout` 与 `HTTPError` 导致无法区分错误原因！

    5. str.rstrip(chars: str | None = None) -> str / round(number: float, ndigits: int | None = None) -> float
       - `base_url.rstrip("/")`：去掉末尾多余斜杠，防止拼接出 `https://httpbin.org//get`。
       - `round(ms, 2)`：将耗时毫秒数四舍五入保留 2 位小数。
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
        base_url (str, optional): 目标服务根地址，默认 `"https://httpbin.org"`。
        params (dict[str, Any] | None, optional): 查询参数字典，例如 `{"page": 1, "status": "todo"}`。
        headers (dict[str, str] | None, optional): 自定义请求头字典，例如 `{"X-Client": "week03-lab"}`。
        timeout (float, optional): 请求超时时间（秒），默认 `10.0`。

    Returns:
        dict[str, Any]: 包含以下 5 个键的字典：
            - `"status_code"` (`int`): HTTP 状态码
            - `"request_url"` (`str`): 拼接查询参数后的最终请求 URL（`resp.url`）
            - `"received_args"` (`dict`): 服务端回显收到的查询参数（httpbin 响应中的 `"args"`）
            - `"received_headers"` (`dict`): 服务端回显收到的请求头（httpbin 响应中的 `"headers"`）
            - `"elapsed_ms"` (`float`): 本次请求耗时（毫秒，保留 2 位小数）

    Raises:
        requests.HTTPError: 当服务端返回 4xx / 5xx 状态码时由 `resp.raise_for_status()` 抛出。
        requests.RequestException: 当发生超时或网络连接故障时抛出。

    实现步骤与边界条件:
        1. 构造目标地址 `url = f"{base_url.rstrip('/')}/get"`，调用 `requests.get(url, params=params, headers=headers, timeout=timeout)`。
        2. 调用 `resp.raise_for_status()` 校验响应成功。
        3. 解析 `data = resp.json()`，用 `round(resp.elapsed.total_seconds() * 1000, 2)` 计算毫秒耗时。
        4. 返回包含上述 5 个键的字典（`data.get("args", {})` 与 `data.get("headers", {})`）。
    """
    # TODO: 使用 requests.get 请求 f"{base_url.rstrip('/')}/get"
    # 提示：
    # 1. 传入 params=params, headers=headers, timeout=timeout
    # 2. 调用 resp.raise_for_status() 检查响应是否成功
    # 3. 通过 resp.elapsed.total_seconds() * 1000 计算耗时毫秒数
    # 4. 使用 resp.json() 解析响应，读取 "args" 和 "headers"
    url = f"{base_url.rstrip('/')}/get"
    resp = requests.get(url, params=params, headers=headers, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    elapsed_ms = round(resp.elapsed.total_seconds() * 1000, 2)

    return {
        "status_code": resp.status_code,
        "request_url": resp.url,
        "received_args": data.get("args", {}),
        "received_headers": data.get("headers", {}),
        "elapsed_ms": elapsed_ms,
    }


def send_json_mutation(
    method: str,
    payload: dict[str, Any] | None = None,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """使用 POST / PUT / PATCH / DELETE 发送 JSON 数据并观察回显。

    Args:
        method (str): HTTP 方法（不区分大小写，允许带首尾空格），仅允许 POST、PUT、PATCH、DELETE。
        payload (dict[str, Any] | None, optional): 要发送的 JSON 数据字典（DELETE 时通常为 `None`）。
        base_url (str, optional): 目标服务根地址，默认 `"https://httpbin.org"`。
        timeout (float, optional): 请求超时时间（秒），默认 `10.0`。

    Returns:
        dict[str, Any]: 包含以下 4 个键的字典：
            - `"method"` (`str`): 标准化后的大写方法名（如 `"POST"`）
            - `"status_code"` (`int`): HTTP 状态码
            - `"content_type"` (`str`): 响应头中的 `Content-Type`（默认空字符串）
            - `"echoed_json"` (`Any`): 服务端解析到的 JSON 请求体（httpbin 响应中的 `"json"`）

    Raises:
        ValueError: 当 `method` 不在允许集合内时抛出（已在函数前部校验）。
        requests.HTTPError: 当服务端返回 4xx/5xx 时抛出。
        requests.RequestException: 当发生超时或网络错误时抛出。

    实现步骤与边界条件:
        1. 构造地址 `f"{base_url.rstrip('/')}/{normalized_method.lower()}"`。
        2. 调用 `requests.request(normalized_method, url, json=payload, timeout=timeout)`（注意使用 `json=` 而非 `data=`）。
        3. 调用 `resp.raise_for_status()`。
        4. 从 `resp.headers.get("Content-Type", "")` 与 `resp.json().get("json")` 提取字段并组装返回字典。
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
    url = f"{base_url.rstrip('/')}/{normalized_method.lower()}"
    resp = requests.request(
        normalized_method,
        url,
        json=payload,
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()

    return {
        "method": normalized_method,
        "status_code": resp.status_code,
        "content_type": resp.headers.get("Content-Type", ""),
        "echoed_json": data.get("json"),
    }



def check_status_code(
    code: int,
    base_url: str = DEFAULT_BASE_URL,
    timeout: float = 10.0,
) -> dict[str, Any]:
    """请求指定状态码端点，区分 2xx/3xx/4xx/5xx 并捕获 `HTTPError`。

    Args:
        code (int): 要测试的 HTTP 状态码，例如 `200`、`201`、`404`、`500`。
        base_url (str, optional): 目标服务根地址，默认 `"https://httpbin.org"`。
        timeout (float, optional): 请求超时时间（秒），默认 `10.0`。

    Returns:
        dict[str, Any]: 包含以下 4 个键的字典：
            - `"status_code"` (`int`): 实际返回的状态码
            - `"ok"` (`bool`): `resp.ok` 的值（`< 400` 为 `True`）
            - `"category"` (`str`): 状态码类别，例如 `"2xx"`、`"4xx"`、`"5xx"`
            - `"error_message"` (`str | None`): 若 `raise_for_status()` 触发 `HTTPError` 则为 `str(exc)`，否则为 `None`

    Raises:
        requests.RequestException: 仅在网络连接失败或超时等非状态码错误时抛出；
            `HTTPError` 必须在函数内部捕获并写入 `"error_message"`，不要向外抛出。

    实现步骤与边界条件:
        1. 发送 `resp = requests.get(f"{base_url.rstrip('/')}/status/{code}", timeout=timeout)`。
        2. 用 `f"{resp.status_code // 100}xx"` 计算 `category`。
        3. 初始化 `error_message = None`，在 `try` 中执行 `resp.raise_for_status()`，
           在 `except requests.HTTPError as exc:` 中赋值 `error_message = str(exc)`。
        4. 返回组装好的 4 键字典。
    """
    # TODO: 请求 f"{base_url.rstrip('/')}/status/{code}"
    # 提示：
    # 1. category 可以用 f"{resp.status_code // 100}xx" 计算
    # 2. 在 try 块中调用 resp.raise_for_status()，捕获 requests.HTTPError 记录 str(exc)
    # 3. 注意：本函数不要把 HTTPError 继续向外抛出，而是整理到返回字典中
    resp = requests.get(f"{base_url.rstrip('/')}/status/{code}", timeout=timeout)
    category = f"{resp.status_code//100}xx"
    error_message = None
    try:
        resp.raise_for_status()
    except requests.HTTPError as exc:
        error_message = str(exc)
    return {
        "status_code" : resp.status_code,
        "ok" : resp.ok,
        "category" : category,
        "error_message" :error_message
    }
    


def safe_fetch_json(url: str, timeout: float = 5.0) -> dict[str, Any]:
    """健壮地请求一个 URL 并尝试解析 JSON，永不因常见网络/解析错误崩溃。

    Args:
        url (str): 完整目标请求 URL。
        timeout (float, optional): 超时时间（秒），默认 `5.0`。

    Returns:
        dict[str, Any]: 统一结构的响应包装字典：
            - 成功时：`{"success": True, "status_code": int, "data": Any, "error": None}`
            - 失败时：`{"success": False, "status_code": int | None, "data": None, "error": str}`
              其中 `error` 应明确区分：请求超时、HTTP 错误、响应不是合法 JSON、其他网络请求异常。

    Raises:
        本函数承诺吞掉并结构化上述所有常见异常，正常情况下不向外抛出异常。

    实现步骤与边界条件:
        1. 在 `try` 中执行：`resp = requests.get(url, timeout=timeout)` -> `resp.raise_for_status()` -> `data = resp.json()`，
           成功后返回 `{"success": True, "status_code": resp.status_code, "data": data, "error": None}`。
        2. 按**从具体到抽象**的顺序编写 `except` 分支：
           - `except requests.Timeout as exc:` -> `status_code=None`，`error` 说明“请求超时”；
           - `except requests.HTTPError as exc:` -> `status_code = exc.response.status_code if exc.response is not None else None`，`error` 说明“HTTP 错误”；
           - `except ValueError as exc:`（注意 `requests.exceptions.JSONDecodeError` 也是 `ValueError` 子类，必须写在 `RequestException` 之前！）-> `status_code=resp.status_code`，`error` 说明“响应不是合法 JSON”；
           - `except requests.RequestException as exc:` -> `status_code=None`，`error` 说明“网络请求异常”。
    """
    # TODO: 依次捕获以下异常并返回统一格式字典：
    # 1. requests.Timeout -> error 中说明"请求超时"
    # 2. requests.HTTPError -> 记录 exc.response.status_code，error 中说明"HTTP 错误"
    # 3. ValueError (requests.exceptions.JSONDecodeError 是 ValueError 子类) -> 说明"响应不是合法 JSON"
    # 4. requests.RequestException -> 说明"网络请求异常"
    try:
        resp = requests.get(url, timeout = timeout)
        resp.raise_for_status()
        data = resp.json()
        return {"success": True, "status_code": resp.status_code, "data": data, "error": None}
    except requests.Timeout as exc:
        return {"success": False, "status_code": None, "data": None, "error": f"请求超时:{exc}"}
    except requests.HTTPError as exc:
        return {"success": False, "status_code": exc.response.status_code if exc.response is not None else None, "data": None, "error": f"HTTP错误:{exc}"}
    except ValueError as exc:
        return {"success": False, "status_code": resp.status_code, "data": None, "error": f"响应不是合法json:{exc}"}
    except requests.RequestException as exc:
        return {"success": False, "status_code": None, "data": None, "error": f"网络请求异常：{exc}"}


if __name__ == "__main__":
    print("=== 1. 测试 GET 请求与参数/Header 透传 ===")
    try:
        get_result = inspect_get_request(
            params={"topic": "http", "day": 14},
            headers={"X-Learner": "ai-agent-prep"},
        )
        print(get_result)
    except NotImplementedError as e:
        print(f"[待完成] {e}")

    print("\n=== 2. 测试 POST / PUT / PATCH / DELETE JSON 请求 ===")
    try:
        for http_method in ("POST", "PUT", "PATCH", "DELETE"):
            body = {"title": "完成 Day 14 练习", "done": False} if http_method != "DELETE" else None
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
