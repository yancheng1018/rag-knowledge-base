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


def _message_transport(captured: dict, message: dict) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": message}]})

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
    # 用户行：[i] {filename}：{chunk_text}，不再带「第N块」标签
    assert "[1] a.txt：第 0 块文本" in user_content
    assert "[2] a.txt：第 1 块文本" in user_content
    assert "第0块：" not in user_content and "第 0 块：" not in user_content
    # system 含列举/排序规则
    system_content = messages[0]["content"]
    assert "列举/排序题" in system_content
    assert "沿用资料原文" in system_content
    assert "回目" in system_content
    assert "先写出每个事项对应的回目号" in system_content
    assert "按回目号从小到大" in system_content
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


def test_generate_payload_has_no_tools() -> None:
    captured: dict = {}

    _client(transport=_ok_transport(captured, "答案")).generate(_messages())

    assert "tools" not in captured["payload"]
    assert captured["payload"]["temperature"] == 0


def test_generate_default_qa_omits_response_format() -> None:
    captured: dict = {}

    _client(transport=_ok_transport(captured, "答案")).generate(_messages())

    # 默认问答路径 payload 不含 response_format
    assert "response_format" not in captured["payload"]


def test_generate_explicit_none_omits_response_format() -> None:
    captured: dict = {}

    _client(transport=_ok_transport(captured, "答案")).generate(
        _messages(), response_format=None
    )

    # None 等同默认：不下发该键
    assert "response_format" not in captured["payload"]


def test_generate_response_format_passed_through() -> None:
    captured: dict = {}

    result = _client(transport=_ok_transport(captured, '{"persons": []}')).generate(
        _messages(), response_format={"type": "json_object"}
    )

    assert result == '{"persons": []}'
    assert captured["payload"]["response_format"] == {"type": "json_object"}
    assert captured["payload"]["model"] == "test-model"
    assert captured["payload"]["messages"] == _messages()


def test_generate_with_tools_ok() -> None:
    captured: dict = {}
    tools = [{"type": "function", "function": {"name": "search"}}]
    message = {
        "role": "assistant",
        "content": "",
        "tool_calls": [
            {
                "id": "call_1",
                "type": "function",
                "function": {
                    "name": "search",
                    "arguments": '{"query": "三国"}',
                },
            }
        ],
    }

    reply = _client(
        transport=_message_transport(captured, message)
    ).generate_with_tools(_messages(), tools)

    assert reply.content == ""
    assert len(reply.tool_calls) == 1
    call = reply.tool_calls[0]
    assert call.id == "call_1"
    assert call.name == "search"
    assert call.arguments == {"query": "三国"}
    assert call.raw_arguments == '{"query": "三国"}'
    assert captured["payload"]["tools"] == tools
    assert captured["payload"]["model"] == "test-model"
    assert captured["payload"]["messages"] == _messages()
    assert captured["payload"]["temperature"] == 0


def test_generate_with_tools_content_and_dict_arguments() -> None:
    message = {
        "content": "我先查一下",
        "tool_calls": [{"function": {"name": "search", "arguments": {"query": "x"}}}],
    }

    reply = _client(transport=_message_transport({}, message)).generate_with_tools(
        _messages(), []
    )

    assert reply.content == "我先查一下"
    assert reply.tool_calls[0].id == "call_0"
    assert reply.tool_calls[0].arguments == {"query": "x"}
    assert reply.tool_calls[0].raw_arguments == '{"query": "x"}'


def test_generate_with_tools_bad_arguments_json_recoverable() -> None:
    message = {
        "content": "",
        "tool_calls": [{"function": {"name": "search", "arguments": "not-json"}}],
    }

    reply = _client(transport=_message_transport({}, message)).generate_with_tools(
        _messages(), []
    )

    assert reply.tool_calls[0].arguments is None
    assert reply.tool_calls[0].raw_arguments == "not-json"


def test_generate_with_tools_no_calls_empty_content_rejected() -> None:
    message = {"content": ""}

    with pytest.raises(GenerationError):
        _client(transport=_message_transport({}, message)).generate_with_tools(
            _messages(), []
        )


def test_generate_with_tools_malformed_tool_calls_rejected() -> None:
    message = {"content": "x", "tool_calls": "nope"}

    with pytest.raises(GenerationError):
        _client(transport=_message_transport({}, message)).generate_with_tools(
            _messages(), []
        )


def test_generate_with_tools_bad_function_rejected() -> None:
    message = {"content": "", "tool_calls": [{"function": {"name": ""}}]}

    with pytest.raises(GenerationError):
        _client(transport=_message_transport({}, message)).generate_with_tools(
            _messages(), []
        )
