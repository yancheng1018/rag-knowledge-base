"""OpenAI 兼容生成客户端（同步 httpx）+ 问答提示词构建。"""

import json
from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from app.config import settings
from app.core.storage import SearchHit


class GenerationError(RuntimeError):
    """生成调用失败（HTTP 非 200、传输错误、响应结构不符、内容为空）。"""


@dataclass(frozen=True)
class ToolCall:
    """模型发起的一次工具调用；arguments=None 表示参数 JSON 不可解析。"""

    id: str
    name: str
    arguments: dict[str, Any] | None
    raw_arguments: str


@dataclass(frozen=True)
class GenerationReply:
    """带工具能力的生成结果；content 可为空（当 tool_calls 非空时）。"""

    content: str
    tool_calls: list[ToolCall]


class GenerationClient(Protocol):
    def generate(
        self, messages: list[dict], response_format: dict | None = None
    ) -> str: ...

    def generate_with_tools(
        self, messages: list[dict], tools: list[dict]
    ) -> GenerationReply: ...


def _parse_tool_call(index: int, item: Any) -> ToolCall:
    """解析单条 OpenAI tool_call；结构不符抛 GenerationError，参数坏 JSON 可恢复。"""
    if not isinstance(item, dict):
        raise GenerationError(f"tool_calls[{index}] 非对象: {item!r}")
    function = item.get("function")
    if not isinstance(function, dict):
        raise GenerationError(f"tool_calls[{index}].function 缺失/非对象: {function!r}")
    name = function.get("name")
    if not isinstance(name, str) or not name:
        raise GenerationError(f"tool_calls[{index}].function.name 非空 str: {name!r}")
    raw = function.get("arguments")
    if isinstance(raw, str):
        raw_text = raw
    elif isinstance(raw, dict):
        raw_text = json.dumps(raw, ensure_ascii=False)
    else:
        raw_text = "{}"
    arguments: dict[str, Any] | None = None
    if isinstance(raw, dict):
        arguments = raw
    elif isinstance(raw, str):
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        if isinstance(parsed, dict):
            arguments = parsed
    call_id = item.get("id")
    if not isinstance(call_id, str) or not call_id:
        call_id = f"call_{index}"
    return ToolCall(id=call_id, name=name, arguments=arguments, raw_arguments=raw_text)


class OpenAICompatibleGenerationClient:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self.transport = transport

    def _post_chat(self, payload: dict) -> dict:
        """POST /chat/completions 并返回 choices[0].message；失败统一 GenerationError。"""
        # 空 key 时发裸 "Bearer"：f"Bearer {''}" 产生尾随空格 "Bearer "，
        # 被 h11 在客户端发送侧拒绝（LocalProtocolError），请求到不了服务端。
        auth_header = f"Bearer {self.api_key}" if self.api_key else "Bearer"
        with httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": auth_header},
            timeout=self.timeout,
            transport=self.transport,
        ) as client:
            try:
                resp = client.post("/chat/completions", json=payload)
            except httpx.HTTPError as exc:
                raise GenerationError(f"生成请求失败: {exc!r}") from exc
        if resp.status_code != 200:
            raise GenerationError(f"生成 HTTP {resp.status_code}: {resp.text[:200]}")
        try:
            body = resp.json()
        except ValueError as exc:
            raise GenerationError("响应体非 JSON") from exc
        if not isinstance(body, dict):
            raise GenerationError(f"响应体顶层非对象: {body!r}")
        choices = body.get("choices")
        if not isinstance(choices, list) or not choices:
            raise GenerationError(f"响应 choices 缺失/非 list/为空: {choices!r}")
        first = choices[0]
        if not isinstance(first, dict):
            raise GenerationError(f"choices[0] 非对象: {first!r}")
        message = first.get("message")
        if not isinstance(message, dict):
            raise GenerationError(f"message 缺失/非对象: {message!r}")
        return message

    def generate(
        self, messages: list[dict], response_format: dict | None = None
    ) -> str:
        """chat 补全；任何失败统一 GenerationError，成功返回非空 content。

        response_format 为 None 时不下发该键（默认问答路径 payload 不变）；
        非空时原样透传（如 {"type": "json_object"}）。
        """
        # temperature=0 固定事实型问答输出（可复现），max_tokens/上下文留给供方默认
        payload: dict = {"model": self.model, "messages": messages, "temperature": 0}
        if response_format is not None:
            payload["response_format"] = response_format
        message = self._post_chat(payload)
        content = message.get("content")
        if not isinstance(content, str):
            raise GenerationError(f"content 非 str: {content!r}")
        if not content:  # D8：空答案显式失败，不静默透传
            raise GenerationError("生成内容为空")
        return content

    def generate_with_tools(
        self, messages: list[dict], tools: list[dict]
    ) -> GenerationReply:
        """带 tools 的 chat 补全；允许 content 为空但必须有 tool_calls。"""
        message = self._post_chat(
            {
                "model": self.model,
                "messages": messages,
                "tools": tools,
                "temperature": 0,
            }
        )
        content = message.get("content")
        if content is None:
            content = ""
        if not isinstance(content, str):
            raise GenerationError(f"content 非 str: {content!r}")
        raw_calls = message.get("tool_calls")
        if raw_calls is None:
            raw_calls = []
        if not isinstance(raw_calls, list):
            raise GenerationError(f"tool_calls 非 list: {raw_calls!r}")
        tool_calls = [
            _parse_tool_call(index, item) for index, item in enumerate(raw_calls)
        ]
        if not tool_calls and not content:
            raise GenerationError("生成内容为空")
        return GenerationReply(content=content, tool_calls=tool_calls)


def build_generation_client() -> OpenAICompatibleGenerationClient:
    """读 app.config.settings 装配；模块内唯一允许触碰全局配置的位置。"""
    return OpenAICompatibleGenerationClient(
        base_url=settings.generation_base_url,
        api_key=settings.generation_api_key,
        model=settings.generation_model,
        timeout=settings.generation_timeout_seconds,
    )


ANSWER_SYSTEM_PROMPT = (
    "你是知识库问答助手。仅依据用户提供的编号资料回答问题，"
    "引用资料时在相应句末标注编号（如 [1]）；资料不足以回答时，"
    "明确说明知识库中没有足够信息，不要编造。"
    "列举/排序题：逐项回答，人名地名沿用资料原文；"
    "排序按回目或同一回内叙事先后，不得依据资料编号、块号或提问中的列举顺序。"
    "排序前先写出每个事项对应的回目号，再按回目号从小到大排列（同一回内的按叙事先后）。"
)


def build_answer_messages(query: str, hits: list[SearchHit]) -> list[dict]:
    """纯函数：query + 检索命中 → chat messages；编号 [i] 与 hits 序一一对应。

    契约：hits 由端点保证非空（0 命中短路在前），本函数不对空 hits 设防。
    """
    lines = [f"【问题】{query}", "", "【编号资料】"]
    for i, h in enumerate(hits, start=1):
        lines.append(f"[{i}] {h.filename}：{h.chunk_text}")
    lines.append("请依据以上资料回答，并标注引用编号。")
    return [
        {"role": "system", "content": ANSWER_SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(lines)},
    ]
