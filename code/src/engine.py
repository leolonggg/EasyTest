"""用例校验、HTTP 请求和断言。"""
import json
import time
from urllib.parse import urlsplit

import requests


def parse_object(raw, field):
    try:
        value = json.loads(raw)
        json.dumps(value, allow_nan=False).encode("utf-8")
    except (ValueError, RecursionError):
        raise ValueError(f"{field}不是合法 JSON，请使用双引号并检查格式。") from None
    if not isinstance(value, dict):
        raise ValueError(f"{field}应为 JSON 对象，例如 " + '{"id": "1001"}')
    return value


def validate(case):
    if not case["name"].strip():
        raise ValueError("请填写用例名称。")
    try:
        url = urlsplit(case["url"])
        if url.scheme not in ("http", "https") or not url.hostname or url.port == 0:
            raise ValueError
    except ValueError:
        raise ValueError("请输入完整的 HTTP 或 HTTPS 地址。") from None
    if case["method"] not in ("GET", "POST") or not 100 <= case["status"] <= 599:
        raise ValueError("请检查请求方法和预期状态码。")
    params = parse_object(case["params"] or "{}", "请求参数")
    if case["method"] == "GET" and any(isinstance(v, (list, dict)) or v is None
                                       for v in params.values()):
        raise ValueError("GET 参数值请使用字符串、数字或布尔值。")
    if case["expected"].startswith("{"):
        parse_object(case["expected"], "预期响应")
    return params


def check_response(expected, text):
    if not expected:
        return ""
    if not expected.startswith("{"):
        return "" if expected in text else f"响应未包含「{expected}」"
    try:
        actual = json.loads(text)
    except (ValueError, RecursionError):
        return "实际响应不是合法 JSON"
    if not isinstance(actual, dict):
        return "实际响应不是 JSON 对象"
    for key, value in json.loads(expected).items():
        if key not in actual:
            return f"响应缺少字段 {key}"
        want = json.dumps(value, ensure_ascii=False, sort_keys=True)
        got = json.dumps(actual[key], ensure_ascii=False, sort_keys=True)
        if want != got:
            return f"字段 {key} 预期 {want}，实际 {got[:150]}"
    return ""


def execute(case):
    """单条失败也返回结果，批量执行时可以继续下一条。"""
    start = time.perf_counter()
    result = dict(case, actual=None, response="", ms=None, error="")
    try:
        params = validate(case)
        options = {"params": params} if case["method"] == "GET" else {"json": params}
        response = requests.request(case["method"], case["url"], **options,
                                    timeout=5, allow_redirects=False)
        result["ms"] = round((time.perf_counter() - start) * 1000, 2)
        result["actual"] = response.status_code
        text = response.text
        result["response"] = text[:10000] + ("\n…（内容已截断）" if len(text) > 10000 else "")
        if case["status"] != response.status_code:
            result["error"] = f"状态码预期 {case['status']}，实际 {response.status_code}"
        else:
            result["error"] = check_response(case["expected"], text)
    except requests.Timeout:
        result["error"] = "连接或读取超时（5 秒）"
    except requests.ConnectionError:
        result["error"] = "无法连接，请检查接口地址和服务运行状态"
    except (requests.RequestException, ValueError, OverflowError) as exc:
        result["error"] = str(exc)
    result["passed"] = not result["error"]
    return result
