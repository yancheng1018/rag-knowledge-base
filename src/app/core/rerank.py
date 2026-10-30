"""TEI（text-embeddings-inference）rerank 客户端：同步 httpx，POST {base_url}/rerank。"""

from typing import Protocol

import httpx
from pydantic import BaseModel

from app.config import settings


class RerankError(RuntimeError):
    """rerank 调用失败（HTTP 非 200、传输错误、响应结构不符、index 非法）。"""


class RerankResult(BaseModel):
    index: int  # 该文档在输入 texts 数组中的原位置
    score: float  # TEI score（raw_scores=false 时为归一化分，越大越相关）


class RerankClient(Protocol):
    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]: ...


class TEIRerankClient:
    def __init__(
        self,
        *,
        base_url: str,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self.transport = transport

    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]:
        """查询与文档重排；任何失败统一 RerankError，结果按 TEI 返回序（score 降序）。"""
        # TEI 契约：无鉴权头、无 model 字段（模型由容器启动参数承载）；payload 恒 4 字段。
        # return_text=False：不回显原文（编排层已有）；truncate=True：超长文档交服务端
        # 截断，避免 TEI 缺省 false 时 422 Tokenization error 中断链路。
        payload = {
            "query": query,
            "texts": documents,
            "return_text": False,
            "truncate": True,
        }
        with httpx.Client(
            base_url=self.base_url, timeout=self.timeout, transport=self.transport
        ) as client:
            try:
                resp = client.post("/rerank", json=payload)
            except httpx.HTTPError as exc:
                raise RerankError(f"rerank 请求失败: {exc!r}") from exc
            if resp.status_code != 200:
                try:
                    err_body = resp.json()
                except ValueError:
                    err_body = None
                error = err_body.get("error") if isinstance(err_body, dict) else None
                raise RerankError(
                    f"rerank HTTP {resp.status_code}: {error or resp.text[:200]}"
                )
            try:
                body = resp.json()
            except ValueError as exc:
                raise RerankError("响应体非 JSON") from exc
            # TEI 响应顶层为裸数组 [{index, score}]，区别于 Cohere 风格 {results: [...]}
            if not isinstance(body, list):
                raise RerankError("响应体顶层非数组")
            results: list[RerankResult] = []
            for item in body:
                if not isinstance(item, dict):
                    raise RerankError(f"响应元素非对象: {item!r}")
                index = item.get("index")
                score = item.get("score")
                if not isinstance(index, int):
                    raise RerankError(f"响应元素 index 缺失/非 int: {item!r}")
                if not isinstance(score, (int, float)):
                    raise RerankError(f"响应元素 score 缺失/非数值: {item!r}")
                if not 0 <= index < len(documents):
                    raise RerankError(
                        f"响应 index 越界: {index}（documents 长度 {len(documents)}）"
                    )
                results.append(RerankResult(index=index, score=float(score)))
        # TEI 无 top_n 请求字段、恒返回全量，截断由客户端承担（协议语义：≤top_n 条）
        return results[:top_n]


def build_rerank_client() -> TEIRerankClient:
    """读 app.config.settings 装配；模块内唯一允许触碰全局配置的位置。"""
    return TEIRerankClient(
        base_url=settings.rerank_base_url,
        timeout=settings.rerank_timeout_seconds,
    )
