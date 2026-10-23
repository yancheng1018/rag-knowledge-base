"""embedding 客户端单元测试（§6 用例表，全部 httpx.MockTransport，不发真网络）。"""

import json

import httpx
import pytest

from app.config import settings
from app.core.embedding import (
    EmbeddingError,
    OpenAICompatibleEmbeddingClient,
    build_embedding_client,
)


def _mock_transport(
    calls: list[httpx.Request], responses: list[httpx.Response]
) -> httpx.MockTransport:
    """calls 收集请求，responses 按调用次序返回。"""

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return responses[len(calls) - 1]

    return httpx.MockTransport(handler)


def _embed_response(vectors: list[list[float]], order: list[int] | None = None) -> dict:
    """OpenAI 形态响应；order 非 None 时按其顺序排放 data（index 字段保持原值）。"""
    items = [
        {"index": i, "object": "embedding", "embedding": v}
        for i, v in enumerate(vectors)
    ]
    if order is not None:
        items = [items[i] for i in order]
    return {
        "data": items,
        "model": "qwen3-embedding:0.6b",
        "object": "list",
        "usage": {"prompt_tokens": 1, "total_tokens": 1},
    }


def _make_client(
    transport: httpx.BaseTransport, **overrides: object
) -> OpenAICompatibleEmbeddingClient:
    """模块级默认构造（Q2-A）：dimensions=1024 恒发；用例另有注明者经 overrides 覆盖。"""
    params: dict = {
        "base_url": "http://test",
        "api_key": "test-key",
        "model": "qwen3-embedding:0.6b",
        "dimensions": 1024,
        "batch_size": 32,
    }
    params.update(overrides)
    return OpenAICompatibleEmbeddingClient(transport=transport, **params)


def test_embed_texts_empty_input_no_http_call():
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("不应发出 HTTP 请求")

    client = OpenAICompatibleEmbeddingClient(
        base_url="http://test",
        api_key="test-key",
        model="qwen3-embedding:0.6b",
        dimensions=1024,
        batch_size=32,
        transport=httpx.MockTransport(handler),
    )
    assert client.embed_texts([]) == []
    assert calls == []


def test_embed_texts_single_batch_request_and_result():
    calls: list[httpx.Request] = []
    vectors = [[0.1, 0.2], [0.3, 0.4]]
    transport = _mock_transport(
        calls, [httpx.Response(200, json=_embed_response(vectors))]
    )
    client = _make_client(transport, batch_size=4)

    result = client.embed_texts(["你好", "世界"])

    assert len(calls) == 1
    request = calls[0]
    assert request.method == "POST"
    assert request.url.path == "/embeddings"
    assert request.headers["Authorization"] == "Bearer test-key"
    body = json.loads(request.content)
    assert body["model"] == "qwen3-embedding:0.6b"
    assert body["input"] == ["你好", "世界"]
    assert body["dimensions"] == 1024
    assert result == vectors


def test_embed_texts_batches_multiple_requests():
    calls: list[httpx.Request] = []
    transport = _mock_transport(
        calls,
        [
            httpx.Response(200, json=_embed_response([[0.1], [0.2]])),
            httpx.Response(200, json=_embed_response([[0.3]])),
        ],
    )
    client = _make_client(transport, batch_size=2)

    result = client.embed_texts(["a", "b", "c"])

    assert len(calls) == 2
    assert json.loads(calls[0].content)["input"] == ["a", "b"]
    assert json.loads(calls[1].content)["input"] == ["c"]
    assert result == [[0.1], [0.2], [0.3]]


def test_embed_texts_reassembles_by_index():
    calls: list[httpx.Request] = []
    vectors = [[1.0, 1.0], [0.0, 0.0]]
    transport = _mock_transport(
        calls,
        [httpx.Response(200, json=_embed_response(vectors, order=[1, 0]))],
    )
    client = _make_client(transport)

    result = client.embed_texts(["x", "y"])

    assert result[0] == vectors[0]


def test_embed_texts_http_error_raises():
    calls: list[httpx.Request] = []
    transport = _mock_transport(calls, [httpx.Response(401, text="unauthorized")])
    client = _make_client(transport)

    with pytest.raises(EmbeddingError) as exc_info:
        client.embed_texts(["hello"])

    assert "401" in str(exc_info.value)


def test_embed_texts_transport_error_raises():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    client = _make_client(httpx.MockTransport(handler))

    with pytest.raises(EmbeddingError):
        client.embed_texts(["hello"])


def test_embed_texts_malformed_response_raises():
    # ① 200 响应体为非 JSON 文本（不经 _embed_response）
    calls_1: list[httpx.Request] = []
    client_1 = _make_client(
        _mock_transport(
            calls_1, [httpx.Response(200, text="<html>gateway error</html>")]
        )
    )
    with pytest.raises(EmbeddingError):
        client_1.embed_texts(["hello"])

    # ② 200 缺 "data" 键（此组无需 dimensions）
    calls_2: list[httpx.Request] = []
    body = _embed_response([[0.1]])
    del body["data"]
    client_2 = _make_client(
        _mock_transport(calls_2, [httpx.Response(200, json=body)]), dimensions=None
    )
    with pytest.raises(EmbeddingError):
        client_2.embed_texts(["hello"])

    # ③ data 条数 != 批大小
    calls_3: list[httpx.Request] = []
    client_3 = _make_client(
        _mock_transport(calls_3, [httpx.Response(200, json=_embed_response([[0.1]]))])
    )
    with pytest.raises(EmbeddingError):
        client_3.embed_texts(["hello", "world"])

    # ④ data[0]["index"] 为字符串 "0"
    calls_4: list[httpx.Request] = []
    bad = _embed_response([[0.1]])
    bad["data"][0]["index"] = "0"
    client_4 = _make_client(_mock_transport(calls_4, [httpx.Response(200, json=bad)]))
    with pytest.raises(EmbeddingError):
        client_4.embed_texts(["hello"])

    # ⑤ 200 + 合法 JSON 但顶层非 dict
    calls_5: list[httpx.Request] = []
    client_5 = _make_client(
        _mock_transport(calls_5, [httpx.Response(200, json=["not", "an", "object"])])
    )
    with pytest.raises(EmbeddingError):
        client_5.embed_texts(["hello"])


def test_embed_texts_empty_key_sends_bare_bearer():
    calls: list[httpx.Request] = []
    transport = _mock_transport(
        calls, [httpx.Response(200, json=_embed_response([[0.1]]))]
    )
    client = _make_client(transport, api_key="")

    client.embed_texts(["hello"])

    assert calls[0].headers["Authorization"] == "Bearer"


def test_build_embedding_client_from_settings(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "embedding_model", "test-model")
    monkeypatch.setattr(settings, "embedding_dimensions", 512)
    monkeypatch.setattr(settings, "embedding_base_url", "http://stub:1234/v1")

    client = build_embedding_client()

    assert client.model == "test-model"
    assert client.dimensions == 512
    assert client.base_url == "http://stub:1234/v1"
