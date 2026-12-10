"""answers 端点单元测试（§7 用例 9-17，fake 依赖注入）。"""

import pytest
from conftest import (
    FakeEmbedder,
    FakeGenerator,
    FakeReranker,
    FakeStore,
    FakeToolClient,
    _hit,
    ddg_result,
    search_spec,
)
from fastapi.testclient import TestClient

from app.api.answers import (
    NO_CONTEXT_ANSWER,
    get_generation_client,
    get_tool_client,
)
from app.api.documents import get_embedding_client, get_store
from app.api.search import get_rerank_client
from app.config import settings
from app.core.embedding import EmbeddingError
from app.core.generation import GenerationError, GenerationReply, ToolCall
from app.core.rerank import RerankError, RerankResult
from app.core.storage import StorageError
from app.core.tools import ToolError
from app.main import app

CITATION_FIELDS = {
    "doc_id",
    "filename",
    "chunk_index",
    "chunk_text",
    "char_start",
    "char_end",
}


def _tool_call() -> ToolCall:
    return ToolCall(
        id="c1",
        name="search",
        arguments={"query": "三国演义"},
        raw_arguments='{"query": "三国演义"}',
    )


@pytest.fixture
def tool_client():
    return FakeToolClient([search_spec()])


@pytest.fixture
def api(tool_client):
    embedder = FakeEmbedder()
    store = FakeStore([_hit(0), _hit(1)])
    reranker = FakeReranker(
        [RerankResult(index=1, score=0.9), RerankResult(index=0, score=0.5)]
    )
    generator = FakeGenerator()
    app.dependency_overrides[get_embedding_client] = lambda: embedder
    app.dependency_overrides[get_store] = lambda: store
    app.dependency_overrides[get_rerank_client] = lambda: reranker
    app.dependency_overrides[get_generation_client] = lambda: generator
    app.dependency_overrides[get_tool_client] = lambda: tool_client
    with TestClient(app) as client:
        yield client, embedder, store, reranker, generator
    app.dependency_overrides.clear()


def test_answer_ok_with_citations(api):
    client, _, _, _, generator = api

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["query"] == "你好"
    assert body["answer"] == generator.answer
    assert len(body["citations"]) == 2
    for item in body["citations"]:
        # Citation 字段集恰为 6，无 score（D5）
        assert set(item) == CITATION_FIELDS
    # citations 顺序 = 检索序（fixture rerank 序：hit1 → hit0）
    assert body["citations"][0]["doc_id"] == "doc1"
    assert body["citations"][1]["doc_id"] == "doc0"


def test_answer_empty_hits_short_circuits(api):
    client, _, store, _, generator = api
    store.hits = []

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == NO_CONTEXT_ANSWER
    assert body["citations"] == []
    # 0 命中短路：LLM 未被调（D3）
    assert generator.calls == []


def test_answer_embedding_error_502(api):
    client, embedder, _, _, _ = api
    embedder.error = EmbeddingError("boom")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "embedding 服务调用失败"


def test_answer_rerank_error_502(api):
    client, _, _, reranker, _ = api
    reranker.error = RerankError("tei down")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "rerank 服务调用失败"


def test_answer_storage_error_503(api):
    client, _, store, _, _ = api
    store.error = StorageError("qdrant down")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 503
    assert resp.json()["detail"] == "存储服务暂不可用"


def test_answer_generation_error_502(api):
    client, _, _, _, generator = api
    generator.error = GenerationError("llm down")

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "生成服务调用失败"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"query": ""},
        {"query": "你好", "top_k": 0},
        {"query": "你好", "top_k": 101},
    ],
    ids=["missing-query", "empty-query", "top-k-zero", "top-k-over-100"],
)
def test_answer_validation_422(api, payload):
    client, *_ = api

    resp = client.post("/api/answers", json=payload)

    assert resp.status_code == 422


def test_answer_top_k_override_passes_context(api):
    client, _, store, reranker, generator = api
    store.hits = [_hit(i) for i in range(5)]
    reranker.results = [RerankResult(index=i, score=0.9 - i * 0.1) for i in range(5)]

    resp = client.post("/api/answers", json={"query": "你好", "top_k": 3})

    assert resp.status_code == 200
    # 开 dedup：rerank 全部候选（top_n=limit），top_k 在去重/配额后截断
    assert reranker.calls[0]["top_n"] == settings.retrieval_candidates
    assert len(resp.json()["citations"]) == 3
    user_content = generator.calls[0][1]["content"]
    assert "你好" in user_content
    # 送入生成的恰为 top_k=3 块资料（chunk_text 原文保留）
    for i in range(3):
        assert f"第 {i} 块文本" in user_content
        assert f"第{i}块：" not in user_content
        assert f"第 {i} 块：" not in user_content
    assert "第 3 块文本" not in user_content
    assert "第 4 块文本" not in user_content


def test_answer_default_top_k_from_settings(api):
    client, _, store, reranker, _ = api
    store.hits = [_hit(i) for i in range(10)]
    reranker.results = [RerankResult(index=i, score=0.9 - i * 0.05) for i in range(10)]

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    # 缺省 top_k 取 settings.retrieval_top_k：最终 citations 数即该值
    assert len(resp.json()["citations"]) == settings.retrieval_top_k


def test_answers_endpoint_expands_query(api, monkeypatch):
    client, embedder, _, _, _ = api
    monkeypatch.setattr(
        "app.api.answers.get_alias_table", lambda corpus=None: {"卧龙": "诸葛亮"}
    )

    resp = client.post("/api/answers", json={"query": "卧龙是谁"})

    assert resp.status_code == 200
    # fake embedder 捕获到展开后的检索串（canonical 追加句尾）
    assert embedder.calls[0] == ["卧龙是谁 诸葛亮"]
    # 响应 query 字段仍为原始问句
    assert resp.json()["query"] == "卧龙是谁"


def test_answers_passes_subqueries_to_retrieval(api, monkeypatch):
    client, *_ = api
    captured: dict = {}

    def fake_retrieve(query, **kwargs):
        captured["query"] = query
        captured["kwargs"] = kwargs
        return [_hit(0)]

    monkeypatch.setattr("app.api.answers.retrieve", fake_retrieve)
    monkeypatch.setattr(
        "app.api.answers.get_alias_table", lambda corpus=None: {"玄德": "刘备"}
    )

    resp = client.post("/api/answers", json={"query": "列举：玄德、关羽、张飞"})

    assert resp.status_code == 200
    # 响应 query 仍为原文
    assert resp.json()["query"] == "列举：玄德、关羽、张飞"
    # 枚举子查询逐项展开后传入 retrieve
    assert captured["kwargs"]["subqueries"] == ["玄德 刘备", "关羽", "张飞"]


def test_answers_no_subqueries_without_enumeration(api, monkeypatch):
    client, *_ = api
    captured: dict = {}

    def fake_retrieve(query, **kwargs):
        captured["kwargs"] = kwargs
        return [_hit(0)]

    monkeypatch.setattr("app.api.answers.retrieve", fake_retrieve)

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    assert captured["kwargs"]["subqueries"] == []


def test_answers_passes_corpus_to_retrieval(api):
    client, _, store, _, _ = api

    resp = client.post("/api/answers", json={"query": "你好", "corpus": "  alpha  "})

    assert resp.status_code == 200
    assert store.hybrid_calls[-1][3] == "alpha"


def test_answers_blank_corpus_becomes_none(api):
    client, _, store, _, _ = api
    for payload in ({"query": "你好"}, {"query": "你好", "corpus": "   "}):
        resp = client.post("/api/answers", json=payload)
        assert resp.status_code == 200
        assert store.hybrid_calls[-1][3] is None


def test_answers_corpus_stripped_over_64_422(api):
    client, _, store, _, _ = api

    resp = client.post("/api/answers", json={"query": "你好", "corpus": " " + "x" * 65})

    assert resp.status_code == 422
    assert store.hybrid_calls == []


def test_answer_rag_mode_external_sources_empty(api, tool_client):
    client, *_ = api

    resp = client.post("/api/answers", json={"query": "你好"})

    assert resp.status_code == 200
    assert resp.json()["external_sources"] == []
    # RAG 默认路径不触达工具发现
    assert tool_client.list_calls == 0


def test_answer_agent_mode_uses_tool(api, tool_client):
    client, _, _, _, generator = api
    tool_client.results = [ddg_result()]
    generator.tool_replies = [
        GenerationReply(content="", tool_calls=[_tool_call()]),
        GenerationReply(content="答案 [1][W1]", tool_calls=[]),
    ]

    resp = client.post("/api/answers", json={"query": "你好", "mode": "agent"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == "答案 [1][W1]"
    assert len(body["citations"]) == 2
    for item in body["citations"]:
        assert set(item) == CITATION_FIELDS
    assert len(body["external_sources"]) == 2
    assert body["external_sources"][0] == {
        "tool": "search",
        "title": "三国演义 - 维基百科",
        "url": "https://zh.wikipedia.org/wiki/三国演义",
        "snippet": "《三国演义》是元末明初的长篇小说。",
    }
    assert tool_client.calls == [("search", {"query": "三国演义"})]


def test_answer_agent_mode_no_hits_uses_external(api, tool_client):
    client, _, store, _, generator = api
    store.hits = []
    tool_client.results = [ddg_result()]
    generator.tool_replies = [
        GenerationReply(content="", tool_calls=[_tool_call()]),
        GenerationReply(content="外部答案 [W1]", tool_calls=[]),
    ]

    resp = client.post("/api/answers", json={"query": "外部问题", "mode": "agent"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == "外部答案 [W1]"
    assert body["citations"] == []
    assert len(body["external_sources"]) == 2


def test_answer_agent_mode_no_hits_tool_failure_returns_no_context(api, tool_client):
    client, _, store, _, generator = api
    store.hits = []
    tool_client.call_error = ToolError("mcp down")
    generator.tool_replies = [
        GenerationReply(content="", tool_calls=[_tool_call()]),
        GenerationReply(content="无法回答", tool_calls=[]),
    ]

    resp = client.post("/api/answers", json={"query": "外部问题", "mode": "agent"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["answer"] == NO_CONTEXT_ANSWER
    assert body["citations"] == []
    assert body["external_sources"] == []


def test_answer_agent_mode_generation_error_502(api):
    client, _, _, _, generator = api
    generator.error = GenerationError("llm down")

    resp = client.post("/api/answers", json={"query": "你好", "mode": "agent"})

    assert resp.status_code == 502
    assert resp.json()["detail"] == "生成服务调用失败"


@pytest.mark.parametrize("mode", ["bogus", "RAG", ""])
def test_answer_invalid_mode_422(api, mode):
    client, *_ = api

    resp = client.post("/api/answers", json={"query": "你好", "mode": mode})

    assert resp.status_code == 422
