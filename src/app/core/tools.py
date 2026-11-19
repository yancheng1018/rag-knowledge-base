"""MCP 工具客户端：同步 ToolClient Protocol + mcp SDK stdio 适配器。"""

import asyncio
import json
import shlex
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from mcp import Client, StdioServerParameters

from app.config import settings


class ToolError(RuntimeError):
    """MCP 工具失败（协议/传输/超时/空结果/配置解析）。"""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass(frozen=True)
class ToolResult:
    text: str
    structured_content: dict[str, Any] | None
    is_error: bool


class ToolClient(Protocol):
    def list_tools(self) -> list[ToolSpec]: ...

    def call_tool(self, name: str, arguments: dict[str, Any]) -> ToolResult: ...


def parse_server_env(raw: str) -> dict[str, str]:
    """解析逗号分隔的 KEY=VALUE；畸形条目抛 ToolError。"""
    env: dict[str, str] = {}
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        key, sep, value = item.partition("=")
        key = key.strip()
        if not sep or not key:
            raise ToolError(f"MCP_SERVER_ENV 格式错误（应为 KEY=VALUE）: {item!r}")
        env[key] = value.strip()
    return env


def build_server_parameters(
    *, command: str, args: str, env: str
) -> StdioServerParameters:
    """命令/参数/env 串 → SDK StdioServerParameters；解析失败抛 ToolError。"""
    command = command.strip()
    if not command:
        raise ToolError("MCP_SERVER_COMMAND 不能为空")
    try:
        parsed_args = shlex.split(args)
    except ValueError as exc:
        raise ToolError(f"MCP_SERVER_ARGS 解析失败: {exc}") from exc
    return StdioServerParameters(
        command=command,
        args=parsed_args,
        env=parse_server_env(env),
    )


def _tool_spec(tool: Any) -> ToolSpec:
    schema = getattr(tool, "input_schema", None)
    return ToolSpec(
        name=tool.name,
        description=getattr(tool, "description", None) or "",
        input_schema=schema if isinstance(schema, dict) else {},
    )


def _content_text(block: Any) -> str:
    block_type = getattr(block, "type", "")
    if block_type == "text":
        text = getattr(block, "text", "")
        return text if isinstance(text, str) else ""
    if block_type:
        return f"[{block_type} 内容已省略]"
    return ""


def _tool_result(result: Any) -> ToolResult:
    texts = [
        text
        for block in (getattr(result, "content", None) or [])
        if (text := _content_text(block))
    ]
    structured = getattr(result, "structured_content", None)
    if not isinstance(structured, dict):
        structured = None
    is_error = bool(getattr(result, "is_error", False))
    text = "\n".join(texts).strip()
    if not is_error and not text and structured is None:
        raise ToolError("MCP 工具返回空结果")
    return ToolResult(text=text, structured_content=structured, is_error=is_error)


class MCPToolClient:
    """每次 list/call 用 asyncio.run 建连；仅可从同步上下文调用。"""

    def __init__(
        self,
        *,
        server_params: StdioServerParameters,
        timeout: float = 60.0,
        client_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.server_params = server_params
        self.timeout = timeout
        self._client_factory = client_factory or self._default_client_factory

    def _default_client_factory(self) -> Client:
        return Client(self.server_params, read_timeout_seconds=self.timeout)

    def list_tools(self) -> list[ToolSpec]:
        try:
            return asyncio.run(self._list_tools())
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(f"MCP 工具发现失败: {exc!r}") from exc

    async def _list_tools(self) -> list[ToolSpec]:
        async with self._client_factory() as client:
            specs: list[ToolSpec] = []
            cursor: str | None = None
            seen: set[str] = set()
            while True:
                page = await client.list_tools(cursor=cursor)
                specs.extend(
                    _tool_spec(tool) for tool in (getattr(page, "tools", None) or [])
                )
                cursor = getattr(page, "next_cursor", None)
                if not cursor:
                    break
                if cursor in seen:
                    raise ToolError(f"MCP 工具分页 cursor 重复: {cursor!r}")
                seen.add(cursor)
            return specs

    def call_tool(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        try:
            return asyncio.run(self._call_tool(name, arguments))
        except ToolError:
            raise
        except Exception as exc:
            raise ToolError(f"MCP 工具调用失败: {exc!r}") from exc

    async def _call_tool(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        async with self._client_factory() as client:
            result = await client.call_tool(
                name, arguments, read_timeout_seconds=self.timeout
            )
        return _tool_result(result)


def build_tool_client() -> MCPToolClient:
    """读 app.config.settings 装配；模块内唯一允许触碰全局配置的位置。"""
    return MCPToolClient(
        server_params=build_server_parameters(
            command=settings.mcp_server_command,
            args=settings.mcp_server_args,
            env=settings.mcp_server_env,
        ),
        timeout=settings.mcp_tool_timeout_seconds,
    )


def format_tool_list(tools: list[ToolSpec]) -> str:
    if not tools:
        return "(无工具)"
    lines = []
    for tool in tools:
        description = tool.description.strip()
        first_line = description.splitlines()[0] if description else "(无描述)"
        lines.append(f"- {tool.name}: {first_line}")
    return "\n".join(lines)


def format_tool_result(result: ToolResult) -> str:
    lines = [f"is_error={str(result.is_error).lower()}"]
    if result.text:
        lines.append(result.text)
    if result.structured_content is not None:
        lines.append(
            json.dumps(result.structured_content, ensure_ascii=False, indent=2)
        )
    return "\n".join(lines)
