"""真实 fastembed rerank 集成测试（integration 标记，CI 跳过；需模型已缓存或可下载）。"""

import pytest

from app.core.rerank import build_rerank_client

pytestmark = pytest.mark.integration


def test_rerank_real_model_reorders_relevant_document():
    """3 文档、相关项居中：top_n=2 时相关项升至第一且 score 降序。"""
    documents = [
        "曹操字孟德，沛国谯人，东汉末年丞相，后封魏王。",
        "诸葛亮字孔明，号卧龙，蜀汉丞相，以智谋著称。",
        "孙权字仲谋，吴郡富春人，东吴开国皇帝。",
    ]
    client = build_rerank_client()

    results = client.rerank("诸葛亮的字是什么？", documents, top_n=2)

    assert len(results) == 2
    assert results[0].index == 1
    scores = [r.score for r in results]
    assert scores == sorted(scores, reverse=True)
