"""fastembed rerank 客户端单元测试（fake encoder，全部离线，不下载/不加载模型）。"""

import pytest

from app.core.rerank import FastEmbedRerankClient, RerankError, build_rerank_client


class FakeEncoder:
    """按输入序返分；可注入异常；记录调用。"""

    def __init__(self, scores=None, error=None):
        self.scores = scores if scores is not None else []
        self.error = error
        self.calls: list[tuple[str, list[str]]] = []

    def rerank(self, query, documents, batch_size=64):
        self.calls.append((query, list(documents)))
        if self.error is not None:
            raise self.error
        return iter(self.scores)


def _client(encoder: FakeEncoder) -> FastEmbedRerankClient:
    return FastEmbedRerankClient(model_name="fake-model", encoder=encoder)


def test_rerank_sorts_desc_and_truncates():
    client = _client(FakeEncoder(scores=[0.1, 0.9, 0.5]))

    results = client.rerank("查询", ["甲", "乙", "丙"], top_n=2)

    assert [(r.index, r.score) for r in results] == [(1, 0.9), (2, 0.5)]
    assert len(results) == 2


def test_rerank_ties_keep_input_order():
    client = _client(FakeEncoder(scores=[0.5, 0.5, 0.5]))

    results = client.rerank("查询", ["甲", "乙", "丙"], top_n=3)

    assert [r.index for r in results] == [0, 1, 2]


def test_rerank_empty_documents_skips_encoder():
    encoder = FakeEncoder(scores=[0.9])
    client = _client(encoder)

    assert client.rerank("查询", [], top_n=5) == []
    assert encoder.calls == []


def test_rerank_empty_documents_does_not_load_model():
    # 未注入 encoder：空 documents 必须直接短路，不触达 fastembed 加载
    client = FastEmbedRerankClient(model_name="never-loaded")

    assert client.rerank("查询", [], top_n=5) == []
    assert client._encoder is None


def test_rerank_encoder_error_wrapped():
    client = _client(FakeEncoder(error=RuntimeError("onnx boom")))

    with pytest.raises(RerankError) as exc_info:
        client.rerank("查询", ["甲"], top_n=1)

    assert "onnx boom" in str(exc_info.value)


def test_rerank_score_count_mismatch():
    client = _client(FakeEncoder(scores=[0.1, 0.2]))

    with pytest.raises(RerankError) as exc_info:
        client.rerank("查询", ["甲", "乙", "丙"], top_n=3)

    assert "条数" in str(exc_info.value)


@pytest.mark.parametrize(
    "scores", [[0.5, "高", 0.2], [0.5, None, 0.2], [0.5, True, 0.2]]
)
def test_rerank_non_numeric_score(scores):
    client = _client(FakeEncoder(scores=scores))

    with pytest.raises(RerankError):
        client.rerank("查询", ["甲", "乙", "丙"], top_n=3)


def test_build_rerank_client_is_process_singleton():
    # 工厂是进程内单例：多次调用返回同一客户端，且构造不加载模型
    build_rerank_client.cache_clear()

    first = build_rerank_client()
    second = build_rerank_client()

    assert first is second
    assert first._encoder is None
