"""Agent 模式真实闭环（Ollama + DuckDuckGo MCP）；AGENT_INTEGRATION=1 才运行。"""

import os

import pytest

from app.core.agent import run_agent_answer
from app.core.generation import build_generation_client
from app.core.tools import build_tool_client

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.environ.get("AGENT_INTEGRATION") != "1",
        reason="set AGENT_INTEGRATION=1 to run real Ollama + MCP agent test",
    ),
]

SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "search",
        "description": "搜索互联网获取最新信息",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
}


def test_generate_with_tools_real_ollama() -> None:
    generator = build_generation_client()

    reply = generator.generate_with_tools(
        [
            {
                "role": "system",
                "content": "需要最新外部信息时调用 search 工具。",
            },
            {
                "role": "user",
                "content": "帮我搜索 2026 年诺贝尔文学奖得主是谁。",
            },
        ],
        [SEARCH_TOOL],
    )

    assert reply.tool_calls
    call = reply.tool_calls[0]
    assert call.name == "search"
    assert call.arguments is not None
    assert isinstance(call.arguments.get("query"), str)
    assert call.arguments["query"].strip()


def test_agent_real_tool_loop_uses_search_and_cites_web() -> None:
    generator = build_generation_client()
    tool_client = build_tool_client()

    outcome = run_agent_answer(
        "请搜索 2026 年诺贝尔文学奖得主是谁，并给出网页来源。",
        [],
        generator=generator,
        tool_client=tool_client,
        allowlist={"search"},
    )

    assert outcome is not None
    assert outcome.answer
    assert outcome.sources
    assert all(source.url.startswith("http") for source in outcome.sources)
    assert "[W1]" in outcome.answer
