"""rerank 客户端单元测试（§6 用例表，全部 httpx.MockTransport，不发真网络）。"""

import json

import httpx
import pytest

from app.core.rerank import RerankError, TEIRerankClient


def _mock_transport(
    calls: list[httpx.Request], responses: list[httpx.Response]
) -> httpx.MockTransport:
    """calls 收集请求，responses 按调用次序返回。"""

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return responses[len(calls) - 1]

    return httpx.MockTransport(handler)


def _client(transport: httpx.BaseTransport) -> TEIRerankClient:
    return TEIRerankClient(base_url="http://test", transport=transport)


def test_rerank_ok_maps_results():
    calls: list[httpx.Request] = []
    body = [
        {"index": 2, "score": 0.9},
        {"index": 0, "score": 0.5},
        {"index": 1, "score": 0.1},
    ]
    client = _client(_mock_transport(calls, [httpx.Response(200, json=body)]))

    results = client.rerank("查询", ["甲", "乙", "丙"], top_n=3)

    # 逐条 index/score 对应；顺序 = 响应顺序（客户端不重排）
    assert [(r.index, r.score) for r in results] == [(2, 0.9), (0, 0.5), (1, 0.1)]


def test_rerank_request_payload_no_auth():
    calls: list[httpx.Request] = []
    client = _client(_mock_transport(calls, [httpx.Response(200, json=[])]))

    client.rerank("查询", ["甲"], top_n=1)

    assert len(calls) == 1
    request = calls[0]
    assert request.method == "POST"
    assert request.url.path == "/rerank"
    # TEI 契约无鉴权
    assert "authorization" not in request.headers
    body = json.loads(request.content)
    assert set(body) == {"query", "texts", "return_text", "truncate"}
    assert body["query"] == "查询"
    assert body["texts"] == ["甲"]
    assert body["return_text"] is False
    assert body["truncate"] is True


def test_rerank_top_n_truncation():
    calls: list[httpx.Request] = []
    body = [{"index": i, "score": 1.0 - i * 0.2} for i in range(5)]
    client = _client(_mock_transport(calls, [httpx.Response(200, json=body)]))

    results = client.rerank("查询", ["a", "b", "c", "d", "e"], top_n=2)

    # TEI 无 top_n 请求字段、返回全量，截断由客户端承担 → 响应前 2 条
    assert len(results) == 2
    assert [r.index for r in results] == [0, 1]


def test_rerank_http_424_error_body():
    calls: list[httpx.Request] = []
    resp = httpx.Response(
        424, json={"error": "Inference failed", "error_type": "backend"}
    )
    client = _client(_mock_transport(calls, [resp]))

    with pytest.raises(RerankError) as exc_info:
        client.rerank("查询", ["甲"], top_n=1)

    assert "Inference failed" in str(exc_info.value)
    assert "424" in str(exc_info.value)


def test_rerank_http_500_non_json():
    calls: list[httpx.Request] = []
    client = _client(
        _mock_transport(calls, [httpx.Response(500, text="internal error")])
    )

    with pytest.raises(RerankError) as exc_info:
        client.rerank("查询", ["甲"], top_n=1)

    assert "500" in str(exc_info.value)
    assert "internal error" in str(exc_info.value)


def test_rerank_transport_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    client = _client(httpx.MockTransport(handler))

    with pytest.raises(RerankError):
        client.rerank("查询", ["甲"], top_n=1)


def test_rerank_non_json_body():
    calls: list[httpx.Request] = []
    client = _client(
        _mock_transport(calls, [httpx.Response(200, text="<html>oops</html>")])
    )

    with pytest.raises(RerankError) as exc_info:
        client.rerank("查询", ["甲"], top_n=1)

    assert "非 JSON" in str(exc_info.value)


@pytest.mark.parametrize(
    "body",
    [
        {"results": [{"index": 0, "score": 0.5}]},
        ["不是对象"],
        [{"index": "0", "score": 0.5}],
        [{"index": 0, "score": "高"}],
        [{"index": 3, "score": 0.5}],
    ],
    ids=[
        "dict-wrapped",
        "element-not-dict",
        "index-not-int",
        "score-not-number",
        "index-out-of-range",
    ],
)
def test_rerank_bad_structure(body):
    calls: list[httpx.Request] = []
    client = _client(_mock_transport(calls, [httpx.Response(200, json=body)]))

    with pytest.raises(RerankError):
        client.rerank("查询", ["甲", "乙", "丙"], top_n=3)
