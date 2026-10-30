"""OpenAI 兼容生成客户端（同步 httpx）+ 问答提示词构建。"""

from typing import Protocol

import httpx

from app.config import settings
from app.core.storage import SearchHit


class GenerationError(RuntimeError):
    """生成调用失败（HTTP 非 200、传输错误、响应结构不符、内容为空）。"""


class GenerationClient(Protocol):
    def generate(self, messages: list[dict]) -> str: ...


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

    def generate(self, messages: list[dict]) -> str:
        """chat 补全；任何失败统一 GenerationError，成功返回非空 content。"""
        # 空 key 时发裸 "Bearer"：f"Bearer {''}" 产生尾随空格 "Bearer "，
        # 被 h11 在客户端发送侧拒绝（LocalProtocolError），请求到不了服务端。
        auth_header = f"Bearer {self.api_key}" if self.api_key else "Bearer"
        # D6：最小 payload，上下文/截断控制留给供方默认
        payload = {"model": self.model, "messages": messages}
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
        content = message.get("content")
        if not isinstance(content, str):
            raise GenerationError(f"content 非 str: {content!r}")
        if not content:  # D8：空答案显式失败，不静默透传
            raise GenerationError("生成内容为空")
        return content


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
)


def build_answer_messages(query: str, hits: list[SearchHit]) -> list[dict]:
    """纯函数：query + 检索命中 → chat messages；编号 [i] 与 hits 序一一对应。

    契约：hits 由端点保证非空（0 命中短路在前），本函数不对空 hits 设防。
    """
    lines = [f"【问题】{query}", "", "【编号资料】"]
    for i, h in enumerate(hits, start=1):
        lines.append(f"[{i}] {h.filename} 第{h.chunk_index}块：{h.chunk_text}")
    lines.append("请依据以上资料回答，并标注引用编号。")
    return [
        {"role": "system", "content": ANSWER_SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(lines)},
    ]
