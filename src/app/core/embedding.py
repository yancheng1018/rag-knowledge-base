"""OpenAI 兼容 embedding 客户端（同步 httpx）。"""

from collections.abc import Iterator
from typing import Protocol

import httpx

from app.config import settings


class EmbeddingError(RuntimeError):
    """embedding 调用失败（HTTP 非 200、连接/超时等传输错误、响应结构不符、条数不符）。"""


class EmbeddingClient(Protocol):
    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...


def _batched(texts: list[str], batch_size: int) -> Iterator[list[str]]:
    """按 batch_size 切批，不足一批为末批。"""
    for start in range(0, len(texts), batch_size):
        yield list(texts[start : start + batch_size])


class OpenAICompatibleEmbeddingClient:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        dimensions: int | None = None,
        batch_size: int = 32,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self.dimensions = dimensions
        self.batch_size = batch_size
        self.timeout = timeout
        self.transport = transport

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """批量向量化；任何失败统一 EmbeddingError，向量按输入顺序返回。"""
        if not texts:
            return []

        vectors: list[list[float]] = []
        # 空 key 时发裸 "Bearer"：f"Bearer {''}" 产生尾随空格 "Bearer "，
        # 被 h11 在客户端发送侧拒绝（LocalProtocolError），请求到不了服务端。
        auth_header = f"Bearer {self.api_key}" if self.api_key else "Bearer"
        with httpx.Client(
            base_url=self.base_url,
            headers={"Authorization": auth_header},
            timeout=self.timeout,
            transport=self.transport,
        ) as client:
            for batch in _batched(texts, self.batch_size):
                payload: dict = {"model": self.model, "input": list(batch)}
                if self.dimensions is not None:
                    payload["dimensions"] = self.dimensions
                try:
                    resp = client.post("/embeddings", json=payload)
                except httpx.HTTPError as exc:
                    raise EmbeddingError(f"embedding 请求失败: {exc!r}") from exc
                if resp.status_code != 200:
                    raise EmbeddingError(
                        f"embedding HTTP {resp.status_code}: {resp.text[:200]}"
                    )
                try:
                    body = resp.json()
                except ValueError as exc:
                    raise EmbeddingError("响应体非 JSON") from exc
                if not isinstance(body, dict):
                    raise EmbeddingError(f"响应体顶层非对象: {body!r}")
                data = body.get("data")
                if not isinstance(data, list) or len(data) != len(batch):
                    raise EmbeddingError(
                        f"响应 data 缺失/非 list/条数不符: 期望 {len(batch)} 条，"
                        f"实际 {data!r}"
                    )
                for item in data:
                    if (
                        not isinstance(item, dict)
                        or "index" not in item
                        or not isinstance(item["index"], int)
                        or "embedding" not in item
                        or not isinstance(item["embedding"], list)
                    ):
                        raise EmbeddingError(f"响应 data 元素结构不符: {item!r}")
                indexes = {item["index"] for item in data}
                if indexes != set(range(len(batch))):
                    raise EmbeddingError(
                        f"响应 index 集合非 0..{len(batch) - 1} 置换: {sorted(indexes)}"
                    )
                by_index = {item["index"]: item["embedding"] for item in data}
                vectors.extend(by_index[i] for i in range(len(batch)))
        return vectors


def build_embedding_client() -> OpenAICompatibleEmbeddingClient:
    """读 app.config.settings 装配；模块内唯一允许触碰全局配置的位置。"""
    return OpenAICompatibleEmbeddingClient(
        base_url=settings.embedding_base_url,
        api_key=settings.embedding_api_key,
        model=settings.embedding_model,
        dimensions=settings.embedding_dimensions,
        batch_size=settings.embedding_batch_size,
        timeout=settings.embedding_timeout_seconds,
    )
