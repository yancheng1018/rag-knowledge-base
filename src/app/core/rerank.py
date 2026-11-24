"""进程内 rerank 客户端：fastembed TextCrossEncoder（本地 ONNX，无外部服务）。

按输入序返分 → 客户端排序降序 + 截断 top_n，index 仍指输入下标（对齐旧协议）。
RerankError 是模块唯一失败出口（加载/推理/分数形状/非数值，镜像 EmbeddingError 契约）。
"""

import functools
import threading
from typing import Any, Protocol

from pydantic import BaseModel

from app.config import settings


class RerankError(RuntimeError):
    """rerank 调用失败（模型加载、推理异常、分数条数不符、分数非数值）。"""


class RerankResult(BaseModel):
    index: int  # 该文档在输入 documents 数组中的原位置
    score: float  # cross-encoder 分（越大越相关）


class RerankClient(Protocol):
    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]: ...


class FastEmbedRerankClient:
    """进程内 fastembed cross-encoder；模型懒加载 + 进程内单例 + 首次调用加锁。"""

    def __init__(self, *, model_name: str, encoder: Any | None = None) -> None:
        self.model_name = model_name
        self._encoder = encoder
        self._load_lock = threading.Lock()

    def _get_encoder(self) -> Any:
        """返回 encoder；encoder 为 None 时才首次 import/构造 fastembed（单例）。"""
        if self._encoder is None:
            with self._load_lock:
                # 双检：并发首调用只加载一次
                if self._encoder is None:
                    try:
                        from fastembed.rerank.cross_encoder import TextCrossEncoder

                        self._encoder = TextCrossEncoder(model_name=self.model_name)
                    except Exception as exc:  # 唯一失败出口
                        raise RerankError(
                            f"rerank 模型加载失败（{self.model_name}）: {exc!r}"
                        ) from exc
        return self._encoder

    def rerank(
        self, query: str, documents: list[str], top_n: int
    ) -> list[RerankResult]:
        """按 score 降序返回 ≤top_n 条；并列保输入序；空 documents 不加载模型。"""
        if not documents:
            return []
        encoder = self._get_encoder()
        try:
            scores = list(encoder.rerank(query, documents))
        except RerankError:
            raise
        except Exception as exc:  # 唯一失败出口
            raise RerankError(f"rerank 推理失败: {exc!r}") from exc
        if len(scores) != len(documents):
            raise RerankError(
                f"rerank 分数条数不符: {len(scores)}（documents 长度 {len(documents)}）"
            )
        for score in scores:
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                raise RerankError(f"rerank 分数非数值: {score!r}")
        # sorted 稳定：同分保输入序；index 为输入下标
        order = sorted(range(len(scores)), key=lambda i: -float(scores[i]))
        return [
            RerankResult(index=index, score=float(scores[index]))
            for index in order[:top_n]
        ]


@functools.lru_cache(maxsize=1)
def build_rerank_client() -> FastEmbedRerankClient:
    """读 app.config.settings 装配；模块内唯一允许触碰全局配置的位置。

    进程内单例：lru_cache(maxsize=1) 保证每进程只构造一次，后续请求依依赖复用它；
    settings.rerank_model 只在首次构造时读取。构造本身不加载模型（encoder 懒加载）。
    """
    return FastEmbedRerankClient(model_name=settings.rerank_model)
