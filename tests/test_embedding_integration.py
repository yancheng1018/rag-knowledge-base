"""真实本地 Ollama API 集成测试（integration 标记，CI 跳过）。"""

import httpx
import pytest

from app.config import settings
from app.core.embedding import build_embedding_client

pytestmark = pytest.mark.integration


def test_embed_texts_real_ollama_api():
    try:
        httpx.get(settings.embedding_base_url + "/models", timeout=2)
    except httpx.ConnectError:
        pytest.skip("Ollama 未运行")

    client = build_embedding_client()
    result = client.embed_texts(["你好世界"])

    assert len(result) == 1
    assert len(result[0]) == settings.embedding_dimensions
    assert all(isinstance(v, float) for v in result[0])
