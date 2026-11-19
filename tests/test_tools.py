"""tools 模块单元测试：Fake async client，无网络/无子进程。"""

from types import SimpleNamespace

import pytest
from mcp import StdioServerParameters
from mcp.shared.exceptions import MCPError
from mcp.types import CallToolResult, ListToolsResult, TextContent, Tool

from app.config import settings
from app.core.tools import (
    MCPToolClient,
    ToolError,
    ToolResult,
    ToolSpec,
    build_server_parameters,
    build_tool_client,
    format_tool_list,
    format_tool_result,
    parse_server_env,
)


class FakeAsyncClient:
    def __init__(
        self,
        *,
        pages: list[ListToolsResult] | None = None,
        result: object | None = None,
        list_error: Exception | None = None,
        call_error: Exception | None = None,
    ) -> None:
        self.pages = list(pages or [])
        self.result = result
        self.list_error = list_error
        self.call_error = call_error
        self.list_cursors: list[str | None] = []
        self.calls: list[tuple[str, dict | None, float | None]] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        return False

    async def list_tools(self, *, cursor: str | None = None):
        self.list_cursors.append(cursor)
        if self.list_error is not None:
            raise self.list_error
        return self.pages.pop(0)

    async def call_tool(
        self,
        name: str,
        arguments: dict | None = None,
        read_timeout_seconds: float | None = None,
    ):
        self.calls.append((name, arguments, read_timeout_seconds))
        if self.call_error is not None:
            raise self.call_error
        return self.result


def _client(**kwargs) -> tuple[MCPToolClient, FakeAsyncClient]:
    fake = FakeAsyncClient(**kwargs)
    client = MCPToolClient(
        server_params=StdioServerParameters(command="uvx", args=["fake"]),
        timeout=12.5,
        client_factory=lambda: fake,
    )
    return client, fake


def test_list_tools_follows_cursor_and_maps_specs():
    page1 = ListToolsResult(
        tools=[
            Tool(
                name="search",
                description="网页搜索",
                input_schema={"type": "object"},
            )
        ],
        next_cursor="c1",
    )
    page2 = ListToolsResult(
        tools=[Tool(name="fetch", description=None, input_schema={})],
        next_cursor=None,
    )
    client, fake = _client(pages=[page1, page2])

    tools = client.list_tools()

    assert [tool.name for tool in tools] == ["search", "fetch"]
    assert tools[0].description == "网页搜索"
    assert tools[0].input_schema == {"type": "object"}
    assert tools[1].description == ""
    assert fake.list_cursors == [None, "c1"]


def test_list_tools_rejects_repeated_cursor():
    page1 = ListToolsResult(tools=[], next_cursor="c1")
    page2 = ListToolsResult(tools=[], next_cursor="c1")
    client, _ = _client(pages=[page1, page2])

    with pytest.raises(ToolError, match="cursor"):
        client.list_tools()


def test_list_tools_wraps_protocol_error():
    error = MCPError(code=-32000, message="closed")
    client, _ = _client(list_error=error)

    with pytest.raises(ToolError) as exc_info:
        client.list_tools()

    assert exc_info.value.__cause__ is error


def test_call_tool_maps_result_and_passes_timeout():
    result = CallToolResult(
        content=[TextContent(type="text", text="结果 A")],
        structured_content={"answer": "A"},
        is_error=False,
    )
    client, fake = _client(result=result)

    out = client.call_tool("search", {"query": "q"})

    assert out == ToolResult(
        text="结果 A", structured_content={"answer": "A"}, is_error=False
    )
    assert fake.calls == [("search", {"query": "q"}, 12.5)]


def test_call_tool_returns_is_error_without_raising():
    result = CallToolResult(
        content=[TextContent(type="text", text="rate limited")],
        is_error=True,
    )
    client, _ = _client(result=result)

    out = client.call_tool("search", {})

    assert out.is_error is True
    assert out.text == "rate limited"


def test_call_tool_rejects_empty_result():
    result = CallToolResult(content=[], structured_content=None, is_error=False)
    client, _ = _client(result=result)

    with pytest.raises(ToolError, match="空结果"):
        client.call_tool("search", {})


def test_call_tool_placeholders_non_text_blocks():
    result = SimpleNamespace(
        content=[SimpleNamespace(type="image")],
        structured_content=None,
        is_error=False,
    )
    client, _ = _client(result=result)

    out = client.call_tool("search", {})

    assert out.text == "[image 内容已省略]"


@pytest.mark.parametrize(
    "error",
    [
        MCPError(code=-32001, message="timeout"),
        TimeoutError("timeout"),
        ExceptionGroup("group", [RuntimeError("boom")]),
    ],
)
def test_call_tool_wraps_errors(error):
    client, _ = _client(call_error=error)

    with pytest.raises(ToolError) as exc_info:
        client.call_tool("search", {})

    assert exc_info.value.__cause__ is error


def test_parse_server_env():
    assert parse_server_env("") == {}
    assert parse_server_env(" A=1, B=two=2 ") == {"A": "1", "B": "two=2"}

    with pytest.raises(ToolError):
        parse_server_env("A")


def test_build_server_parameters_splits_args_and_env():
    params = build_server_parameters(
        command="uvx",
        args='--with "duckduckgo-mcp-server[browser]" duckduckgo-mcp-server',
        env="DDG_REGION=cn-zh",
    )

    assert params.command == "uvx"
    assert params.args == [
        "--with",
        "duckduckgo-mcp-server[browser]",
        "duckduckgo-mcp-server",
    ]
    assert params.env == {"DDG_REGION": "cn-zh"}


def test_build_server_parameters_rejects_empty_command():
    with pytest.raises(ToolError):
        build_server_parameters(command=" ", args="", env="")


def test_build_tool_client_reads_settings(monkeypatch):
    monkeypatch.setattr(settings, "mcp_server_command", "npx")
    monkeypatch.setattr(settings, "mcp_server_args", "mcp-searxng")
    monkeypatch.setattr(settings, "mcp_server_env", "A=1")
    monkeypatch.setattr(settings, "mcp_tool_timeout_seconds", 9.0)

    client = build_tool_client()

    assert client.server_params.command == "npx"
    assert client.server_params.args == ["mcp-searxng"]
    assert client.server_params.env == {"A": "1"}
    assert client.timeout == 9.0


def test_format_tool_list_and_result():
    specs = [
        ToolSpec(name="search", description="网页搜索\n第二行", input_schema={}),
        ToolSpec(name="fetch", description="", input_schema={}),
    ]

    rendered_list = format_tool_list(specs)
    assert "- search: 网页搜索" in rendered_list
    assert "- fetch: (无描述)" in rendered_list

    result = ToolResult(text="结果", structured_content={"answer": "A"}, is_error=True)
    rendered_result = format_tool_result(result)
    assert "is_error=true" in rendered_result
    assert "结果" in rendered_result
    assert '"answer": "A"' in rendered_result
