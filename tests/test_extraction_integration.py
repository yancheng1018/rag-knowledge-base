"""integration 冒烟：真实本地 Ollama 抽取小样本（§6 用例 28；CI 跳过）。"""

import pytest

from app.core.extraction import extract_entity_cards
from app.core.generation import build_generation_client

pytestmark = pytest.mark.integration


def test_real_llm_small_extraction():
    text = (
        "第一回 宴桃园豪杰三结义\n"
        "东汉末年，刘备字玄德，涿郡人。他与张飞、关羽相识后一见如故，"
        "在张飞庄后桃园中结为兄弟，誓言同心协力，救困扶危，上报国家。"
        "\n第二回 张翼德怒鞭督邮\n"
        "刘备因剿黄巾有功，被封为安喜县尉。督邮到县索贿，张飞大怒，"
        "将督邮揪出系于马桩之上痛鞭。刘备遂挂印弃官，携关羽、张飞他投。"
    )
    result = extract_entity_cards(text, build_generation_client())
    assert result.sections_total == 2
    assert result.cards
    assert any(c.type == "person" for c in result.cards)
