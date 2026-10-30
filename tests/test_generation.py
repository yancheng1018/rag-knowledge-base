"""generation 模块单元测试（§7 用例 1-8，MockTransport 假服务）。"""

import json

import httpx
import pytest
from conftest import _hit

from app.config import settings
from app.core.generation import (
    ANSWER_SYSTEM_PROMPT,
    GenerationError,
    OpenAICompatibleGenerationClient,
    build_answer_messages,
    build_generation_client,
)


def _messages() -> list[dict]:
    return [{"role": "user", "content": "问题"}]


def _client(**kwargs) -> OpenAICompatibleGenerationClient:
    kwargs.setdefault("base_url", "http://gen.test/v1")
    kwargs.setdefault("api_key", "sk-test")
    kwargs.setdefault("model", "test-model")
    return OpenAICompatibleGenerationClient(**kwargs)


def _ok_transport(captured: dict, content: str) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        captured["authorization"] = request.headers.get("Authorization")
        captured["payload"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": content}}]},
        )

    return httpx.MockTransport(handler)


def test_generate_ok_returns_content():
    captured: dict = {}

    result = _client(transport=_ok_transport(captured, "答案 A")).generate(_messages())

    assert result == "答案 A"
    # 请求 payload model/messages 透传
    assert captured["payload"]["model"] == "test-model"
    assert captured["payload"]["messages"] == _messages()
    # Authorization 头含 key
    assert captured["authorization"] == "Bearer sk-test"


def test_generate_empty_key_bare_bearer():
    captured: dict = {}

    result = _client(api_key="", transport=_ok_transport(captured, "答案")).generate(
        _messages()
    )

    assert result == "答案"
    # 空 key 发裸 "Bearer"（镜像 embedding 口径，无尾随空格）
    assert captured["authorization"] == "Bearer"


def test_generate_empty_content_rejected():
    transport = _ok_transport({}, content="")

    with pytest.raises(GenerationError):
        _client(transport=transport).generate(_messages())


def test_generate_http_error():
    transport = httpx.MockTransport(lambda request: httpx.Response(500, text="boom"))

    with pytest.raises(GenerationError) as exc_info:
        _client(transport=transport).generate(_messages())

    assert "HTTP 500" in str(exc_info.value)


def test_generate_transport_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    with pytest.raises(GenerationError) as exc_info:
        _client(transport=httpx.MockTransport(handler)).generate(_messages())

    # from 链保留原始异常
    assert isinstance(exc_info.value.__cause__, httpx.ConnectError)


@pytest.mark.parametrize(
    "raw_response",
    [
        httpx.Response(200, content=b"this is not json"),
        httpx.Response(200, json=[1, 2]),
        httpx.Response(200, json={"id": "x"}),
        httpx.Response(200, json={"choices": "nope"}),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": "oops"}]}),
        httpx.Response(200, json={"choices": [{"message": {"content": 123}}]}),
    ],
    ids=[
        "not-json",
        "top-not-dict",
        "choices-missing",
        "choices-not-list",
        "choices-empty",
        "message-not-dict",
        "content-not-str",
    ],
)
def test_generate_malformed_body(raw_response: httpx.Response):
    transport = httpx.MockTransport(lambda request: raw_response)

    with pytest.raises(GenerationError):
        _client(transport=transport).generate(_messages())


def test_build_answer_messages_structure():
    hits = [_hit(0), _hit(1)]

    messages = build_answer_messages("张三的职位是什么", hits)

    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == ANSWER_SYSTEM_PROMPT
    assert messages[1]["role"] == "user"
    user_content = messages[1]["content"]
    assert "张三的职位是什么" in user_content
    assert "[1]" in user_content and "[2]" in user_content
    assert "a.txt" in user_content
    assert "第 0 块文本" in user_content
    assert "第 1 块文本" in user_content
    # 编号序 = hits 序
    assert user_content.index("[1]") < user_content.index("[2]")


def test_build_generation_client_reads_settings(monkeypatch):
    monkeypatch.setattr(settings, "generation_base_url", "http://gen.local/v1")
    monkeypatch.setattr(settings, "generation_api_key", "sk-local")
    monkeypatch.setattr(settings, "generation_model", "local-model")
    monkeypatch.setattr(settings, "generation_timeout_seconds", 12.5)

    client = build_generation_client()

    assert client.base_url == "http://gen.local/v1"
    assert client.api_key == "sk-local"
    assert client.model == "local-model"
    assert client.timeout == 12.5
