"""agent 模块单元测试：工具构造/参数清洗/来源解析/循环/降级。"""

from conftest import (
    FakeGenerator,
    FakeToolClient,
    _hit,
    ddg_result,
    search_spec,
)

from app.core.agent import (
    AGENT_SYSTEM_PROMPT,
    MAX_SOURCES,
    AgentSource,
    build_agent_messages,
    build_tool_schemas,
    format_tool_message,
    parse_allowlist,
    parse_sources,
    run_agent_answer,
    sanitize_arguments,
)
from app.core.generation import GenerationReply, ToolCall
from app.core.tools import ToolError, ToolResult, ToolSpec


def _tool_call(
    name: str = "search",
    arguments: dict | None = None,
    call_id: str = "c1",
    raw: str | None = None,
) -> ToolCall:
    arguments = {"query": "三国演义"} if arguments is None else arguments
    raw = '{"query": "三国演义"}' if raw is None else raw
    return ToolCall(id=call_id, name=name, arguments=arguments, raw_arguments=raw)


def test_parse_allowlist() -> None:
    assert parse_allowlist(" search, fetch_content ,,") == {
        "search",
        "fetch_content",
    }
    assert parse_allowlist("") == set()


def test_build_agent_messages_structure() -> None:
    messages = build_agent_messages("谁推荐的诸葛亮", [_hit(0)])

    assert messages[0]["role"] == "system"
    assert messages[0]["content"] == AGENT_SYSTEM_PROMPT
    user_content = messages[1]["content"]
    assert "[1]" in user_content
    # 用户行：[i] {filename}：{chunk_text}，不再带「第N块」标签
    assert "[1] a.txt：第 0 块文本" in user_content
    assert "第0块：" not in user_content and "第 0 块：" not in user_content
    assert "[W#]" in user_content
    # system 含列举/排序规则
    system_content = messages[0]["content"]
    assert "列举/排序题" in system_content
    assert "沿用资料原文" in system_content
    assert "回目" in system_content
    assert "先写出每个事项对应的回目号" in system_content
    assert "按回目号从小到大" in system_content


def test_build_agent_messages_without_hits() -> None:
    messages = build_agent_messages("外部问题", [])

    assert "（无）" in messages[1]["content"]


def test_build_tool_schemas_filters_and_fills() -> None:
    specs = [
        search_spec(),
        ToolSpec(name="fetch_content", description="抓网页", input_schema={}),
    ]

    schemas = build_tool_schemas(specs, {"search"})

    assert len(schemas) == 1
    assert schemas[0]["type"] == "function"
    assert schemas[0]["function"]["name"] == "search"
    assert schemas[0]["function"]["parameters"] == search_spec().input_schema

    empty = build_tool_schemas(
        [ToolSpec(name="x", description="", input_schema={})], {"x"}
    )
    assert empty[0]["function"]["parameters"] == {
        "type": "object",
        "properties": {},
    }


def test_sanitize_arguments_clamps_and_drops_unknown() -> None:
    clean = sanitize_arguments(
        {"query": "  三国  ", "max_results": 99, "backend": "html"}, search_spec()
    )

    assert clean == {"query": "三国", "max_results": MAX_SOURCES}


def test_sanitize_arguments_rejects_missing_or_bad_query() -> None:
    spec = search_spec()

    assert sanitize_arguments({}, spec) is None
    assert sanitize_arguments({"query": "   "}, spec) is None
    assert sanitize_arguments({"query": 123}, spec) is None


def test_parse_sources_ddg_format() -> None:
    sources = parse_sources(ddg_result(), "search")

    assert len(sources) == 2
    assert sources[0] == AgentSource(
        tool="search",
        title="三国演义 - 维基百科",
        url="https://zh.wikipedia.org/wiki/三国演义",
        snippet="《三国演义》是元末明初的长篇小说。",
    )
    assert sources[1].url == "https://tv.cctv.com/example.shtml"


def test_parse_sources_ddg_without_domain_suffix() -> None:
    text = (
        "Found 1 search results:\n\n"
        "1. Nobel Prize in Literature 2026 - NobelPrize.org\n"
        "   URL: https://www.nobelprize.org/prizes/literature/2026/summary/\n"
        "   Summary: The Nobel Prize in Literature 2026 was awarded.\n"
    )
    result = ToolResult(text=text, structured_content={"result": text}, is_error=False)

    sources = parse_sources(result, "search")

    assert len(sources) == 1
    assert sources[0].title == "Nobel Prize in Literature 2026 - NobelPrize.org"
    assert (
        sources[0].url == "https://www.nobelprize.org/prizes/literature/2026/summary/"
    )


def test_parse_sources_fallback_generic() -> None:
    result = ToolResult(
        text="freeform external text",
        structured_content=None,
        is_error=False,
    )

    sources = parse_sources(result, "search")

    assert len(sources) == 1
    assert sources[0].title == "外部搜索结果"
    assert sources[0].url == ""
    assert sources[0].snippet == "freeform external text"


def test_format_tool_message_marks_untrusted() -> None:
    message = format_tool_message(
        [(1, AgentSource("search", "标题", "https://x.test", "摘要"))]
    )

    assert "不可信" in message
    assert "<external_data>" in message
    assert "[W1] 标题" in message
    assert "URL: https://x.test" in message


def test_run_agent_no_tools_with_hits_falls_back_to_generate() -> None:
    generator = FakeGenerator(answer="答案 [1]")

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=None,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer == "答案 [1]"
    assert outcome.sources == []
    assert generator.calls
    assert generator.tool_calls == []


def test_run_agent_no_tools_no_hits_returns_none() -> None:
    outcome = run_agent_answer(
        "问题",
        [],
        generator=FakeGenerator(),
        tool_client=None,
        allowlist={"search"},
    )

    assert outcome is None


def test_run_agent_list_tools_error_falls_back() -> None:
    tool_client = FakeToolClient([search_spec()], list_error=ToolError("mcp down"))
    generator = FakeGenerator(answer="答案")

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer == "答案"
    assert outcome.sources == []
    assert generator.calls


def test_run_agent_single_call_then_answer() -> None:
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply(content="", tool_calls=[_tool_call()]),
            GenerationReply(content="答案 [1][W1]", tool_calls=[]),
        ]
    )
    tool_client = FakeToolClient([search_spec()], results=[ddg_result()])

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer == "答案 [1][W1]"
    assert len(outcome.sources) == 2
    assert tool_client.calls == [("search", {"query": "三国演义"})]
    assert tool_client.list_calls == 1
    second_messages, second_tools = generator.tool_calls[1]
    assert second_tools[0]["function"]["name"] == "search"
    assert any(
        m.get("role") == "tool" and "[W1]" in m.get("content", "")
        for m in second_messages
    )


def test_run_agent_max_calls_forces_final_without_tools() -> None:
    generator = FakeGenerator(
        answer="最终答案",
        tool_replies=[
            GenerationReply("", [_tool_call(call_id="c1")]),
            GenerationReply("", [_tool_call(call_id="c2")]),
            GenerationReply("", [_tool_call(call_id="c3")]),
        ],
    )
    tool_client = FakeToolClient([search_spec()], results=[ddg_result(), ddg_result()])

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer == "最终答案"
    assert len(tool_client.calls) == 2
    assert len(generator.tool_calls) == 2
    assert len(generator.calls) == 1
    # 两轮结果 URL 相同 → 去重后仍 2 条
    assert len(outcome.sources) == 2


def test_run_agent_tool_error_degrades() -> None:
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply("", [_tool_call()]),
            GenerationReply("仅依据知识库 [1]", []),
        ]
    )
    tool_client = FakeToolClient([search_spec()], call_error=ToolError("mcp down"))

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer == "仅依据知识库 [1]"
    assert outcome.sources == []
    tool_messages = [m for m in generator.tool_calls[1][0] if m.get("role") == "tool"]
    assert "外部检索不可用" in tool_messages[0]["content"]


def test_run_agent_is_error_result_degrades() -> None:
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply("", [_tool_call()]),
            GenerationReply("仅依据知识库 [1]", []),
        ]
    )
    tool_client = FakeToolClient(
        [search_spec()],
        results=[
            ToolResult(text="rate limited", structured_content=None, is_error=True)
        ],
    )

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.sources == []
    tool_messages = [m for m in generator.tool_calls[1][0] if m.get("role") == "tool"]
    assert "rate limited" in tool_messages[0]["content"]


def test_run_agent_unknown_tool_rejected() -> None:
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply("", [_tool_call(name="fetch_content")]),
            GenerationReply("ok", []),
        ]
    )
    tool_client = FakeToolClient([search_spec()])

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert tool_client.calls == []
    tool_messages = [m for m in generator.tool_calls[1][0] if m.get("role") == "tool"]
    assert "不在允许列表" in tool_messages[0]["content"]


def test_run_agent_bad_arguments_rejected() -> None:
    call = ToolCall(
        id="c1",
        name="search",
        arguments=None,
        raw_arguments="not-json",
    )
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply("", [call]),
            GenerationReply("ok", []),
        ]
    )
    tool_client = FakeToolClient([search_spec()])

    outcome = run_agent_answer(
        "问题",
        [_hit(0)],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert tool_client.calls == []
    tool_messages = [m for m in generator.tool_calls[1][0] if m.get("role") == "tool"]
    assert "参数" in tool_messages[0]["content"]


def test_run_agent_no_hits_no_sources_returns_none() -> None:
    generator = FakeGenerator(tool_replies=[GenerationReply("无法回答", tool_calls=[])])
    tool_client = FakeToolClient([search_spec()])

    outcome = run_agent_answer(
        "问题",
        [],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is None


def test_run_agent_no_hits_tool_success_returns_sources() -> None:
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply("", [_tool_call()]),
            GenerationReply("外部答案 [W1]", []),
        ]
    )
    tool_client = FakeToolClient([search_spec()], results=[ddg_result()])

    outcome = run_agent_answer(
        "问题",
        [],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer == "外部答案 [W1]"
    assert len(outcome.sources) == 2


def test_run_agent_dedup_and_cap_sources() -> None:
    items = []
    for i in range(1, 8):
        url = "https://dup.test/1" if i in (2, 3) else f"https://x.test/{i}"
        items.append(f"{i}. 标题{i} (x.test)\n   URL: {url}\n   Summary: 摘要{i}\n")
    text = "Found 7 search results:\n\n" + "\n".join(items)
    result = ToolResult(text=text, structured_content={"result": text}, is_error=False)
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply("", [_tool_call()]),
            GenerationReply("答案", []),
        ]
    )
    tool_client = FakeToolClient([search_spec()], results=[result])

    outcome = run_agent_answer(
        "问题",
        [],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert len(outcome.sources) == MAX_SOURCES
    urls = [s.url for s in outcome.sources]
    assert len(urls) == len(set(urls))


def test_run_agent_nudges_tool_intent_without_calls() -> None:
    generator = FakeGenerator(
        tool_replies=[
            GenerationReply("我将调用外部搜索来获取答案。", []),
            GenerationReply("", [_tool_call()]),
            GenerationReply("答案 [W1]", []),
        ]
    )
    tool_client = FakeToolClient([search_spec()], results=[ddg_result()])

    outcome = run_agent_answer(
        "问题",
        [],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer == "答案 [W1]"
    assert len(tool_client.calls) == 1
    assert len(generator.tool_calls) == 3
    second_messages = generator.tool_calls[1][0]
    assert any("不要只在正文" in m.get("content", "") for m in second_messages)
