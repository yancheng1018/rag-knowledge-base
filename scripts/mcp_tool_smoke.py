"""MCP 工具 smoke：列工具 + 单次调用（默认 DuckDuckGo search）。

用法：uv run python scripts/mcp_tool_smoke.py --query "三国演义" [--tool search] [--max-results 5]
"""

import argparse
import sys
from typing import Any

from app.core.tools import (
    ToolClient,
    ToolError,
    build_tool_client,
    format_tool_list,
    format_tool_result,
)


def run(
    client: ToolClient,
    *,
    query: str,
    tool: str,
    max_results: int,
) -> int:
    try:
        tools = client.list_tools()
    except ToolError as exc:
        print(f"工具发现失败: {exc}")
        return 1

    print("工具清单：")
    print(format_tool_list(tools))

    arguments: dict[str, Any] = {"query": query}
    if tool == "search":
        arguments["max_results"] = max_results
    try:
        result = client.call_tool(tool, arguments)
    except ToolError as exc:
        print(f"工具调用失败: {exc}")
        return 1

    print(f"\n调用 {tool}：")
    print(format_tool_result(result))
    if result.is_error or not (result.text or result.structured_content is not None):
        return 1
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="MCP 工具 smoke")
    parser.add_argument("--query", required=True, help="搜索词")
    parser.add_argument("--tool", default="search", help="工具名（默认 search）")
    parser.add_argument("--max-results", type=int, default=5, help="结果数（默认 5）")
    args = parser.parse_args()

    try:
        client = build_tool_client()
    except ToolError as exc:
        print(f"客户端装配失败: {exc}")
        sys.exit(1)

    sys.exit(
        run(
            client,
            query=args.query,
            tool=args.tool,
            max_results=args.max_results,
        )
    )


if __name__ == "__main__":
    main()
