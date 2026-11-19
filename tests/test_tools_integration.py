"""真实 DuckDuckGo MCP stdio 集成测试（integration 标记；默认 skip）。

运行：MCP_INTEGRATION=1 uv run pytest -m integration tests/test_tools_integration.py -q
"""

import os
import shutil

import pytest

from app.core.tools import build_tool_client

pytestmark = pytest.mark.integration


def test_real_ddg_search_roundtrip():
    if os.environ.get("MCP_INTEGRATION") != "1":
        pytest.skip("set MCP_INTEGRATION=1 to run real MCP stdio test")
    if shutil.which("uvx") is None:
        pytest.skip("uvx not available on PATH")

    client = build_tool_client()

    tools = client.list_tools()
    assert any(tool.name == "search" for tool in tools)

    result = client.call_tool("search", {"query": "三国演义", "max_results": 3})
    assert not result.is_error, result.text
    assert result.text.strip()
