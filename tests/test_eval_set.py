"""评测集（corpus/eval/sanguo-10q.json）形状/锚/章节/别名校验。"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import eval_metrics
import run_eval

from app.core.chunking import chunk_text_structure_aware
from app.core.query_expansion import expand_query, load_alias_groups

EVAL_SET_PATH = ROOT / "corpus" / "eval" / "sanguo-10q.json"
CORPUS_PATH = ROOT / "corpus" / "sanguo.txt"
ALIAS_PATH = ROOT / "corpus" / "sanguo-aliases.json"
CHUNK_SIZE = 800
CHUNK_OVERLAP = 120


@pytest.fixture(scope="module")
def corpus_text() -> str:
    return CORPUS_PATH.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def chunks(corpus_text: str) -> list:
    return chunk_text_structure_aware(
        corpus_text, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP
    )


@pytest.fixture(scope="module")
def eval_set() -> dict:
    return eval_metrics.load_eval_set(EVAL_SET_PATH)


@pytest.fixture(scope="module")
def alias_map() -> dict[str, str]:
    groups = load_alias_groups(str(ALIAS_PATH))
    assert "default" in groups
    return groups["default"]


def _chunks_with(anchor: str, chunks: list) -> list:
    return [
        chunk for chunk in chunks if eval_metrics.anchor_present(anchor, chunk.text)
    ]


class TestShape:
    def test_schema_passes(self, eval_set: dict) -> None:
        assert eval_metrics.validate_eval_set(eval_set) == []

    def test_ten_questions_each_category_twice(self, eval_set: dict) -> None:
        questions = eval_set["questions"]
        assert len(questions) == 10
        counts = Counter(question["category"] for question in questions)
        assert dict(counts) == {
            "detail": 2,
            "alias": 2,
            "cross_chapter": 2,
            "confusable": 2,
            "temporal": 2,
        }

    def test_ids_unique(self, eval_set: dict) -> None:
        ids = [question["id"] for question in eval_set["questions"]]
        assert len(ids) == len(set(ids)) == 10

    def test_reference_answers_non_empty(self, eval_set: dict) -> None:
        for question in eval_set["questions"]:
            assert question["reference_answer"].strip(), question["id"]

    def test_expected_facts_present(self, eval_set: dict) -> None:
        for question in eval_set["questions"]:
            assert question["expected_facts"], question["id"]
            for group in question["expected_facts"]:
                assert group, question["id"]
                assert all(variant.strip() for variant in group), question["id"]

    def test_temporal_questions_are_ordered(self, eval_set: dict) -> None:
        temporal = [
            question
            for question in eval_set["questions"]
            if question["category"] == "temporal"
        ]
        assert len(temporal) == 2
        for question in temporal:
            assert question["ordered_facts"], question["id"]
            assert len(question["ordered_facts"]) >= 2


class TestAnchors:
    def test_primary_anchor_in_one_to_three_chunks(
        self, eval_set: dict, chunks: list
    ) -> None:
        for question in eval_set["questions"]:
            matched = _chunks_with(question["evidence_anchor"], chunks)
            assert 1 <= len(matched) <= 3, (
                f"{question['id']} 主锚命中 {len(matched)} 个 chunk"
            )

    def test_supporting_anchors_resolvable(self, eval_set: dict, chunks: list) -> None:
        for question in eval_set["questions"]:
            for anchor in question["supporting_anchors"]:
                assert _chunks_with(anchor, chunks), (
                    f"{question['id']} 支撑锚未命中：{anchor}"
                )

    def test_source_chapters_exist(self, eval_set: dict, corpus_text: str) -> None:
        for question in eval_set["questions"]:
            assert question["source_chapters"], question["id"]
            for chapter in question["source_chapters"]:
                assert chapter in corpus_text, f"{question['id']} 章节不存在：{chapter}"


class TestAliases:
    def test_alias_table_maps_targets(self, alias_map: dict[str, str]) -> None:
        assert alias_map.get("卧龙") == "諸葛亮"
        assert alias_map.get("公瑾") == "周瑜"

    def test_alias_questions_expand_to_canonical(
        self, eval_set: dict, alias_map: dict[str, str]
    ) -> None:
        by_id = {question["id"]: question for question in eval_set["questions"]}
        wolong = expand_query(by_id["sanguo-03-alias-wolong"]["query"], alias_map)
        gongjin = expand_query(by_id["sanguo-04-alias-gongjin"]["query"], alias_map)
        assert "諸葛亮" in wolong
        assert "周瑜" in gongjin
        assert wolong != by_id["sanguo-03-alias-wolong"]["query"]
        assert gongjin != by_id["sanguo-04-alias-gongjin"]["query"]

    def test_non_alias_question_only_expands_known_alias(
        self, eval_set: dict, alias_map: dict[str, str]
    ) -> None:
        by_id = {question["id"]: question for question in eval_set["questions"]}
        question = by_id["sanguo-02-detail-bowangpo"]
        # 题干含「诸葛亮」，最终表将其归一为繁体 canonical，故只追加该 canonical
        assert (
            expand_query(question["query"], alias_map) == f"{question['query']} 諸葛亮"
        )


class TestRequiredDocs:
    def test_three_public_documents(self) -> None:
        assert len(run_eval.REQUIRED_DOCS) == 3
        assert run_eval.REQUIRED_DOCS == (
            "sanguo.txt",
            "sanguo.pdf",
            "sanguo-entity-cards.md",
        )
