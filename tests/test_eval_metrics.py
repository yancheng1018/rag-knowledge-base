"""eval-10q 指标纯函数与 CLI 护栏单测（无外部服务）。"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import eval_metrics
import run_eval

CATEGORIES = eval_metrics.CATEGORIES


def _question(qid: str, category: str = "detail") -> dict:
    return {
        "id": qid,
        "category": category,
        "query": "测试问题？",
        "source_chapters": ["第一回 测试"],
        "evidence_anchor": "测试锚",
        "supporting_anchors": [],
        "expected_facts": [["甲"]],
        "ordered_facts": [],
        "reference_answer": "参考答案。",
        "notes": "",
    }


def _eval_set() -> dict:
    questions = [
        _question(f"q-{category}-{index}", category)
        for category in CATEGORIES
        for index in (1, 2)
    ]
    return {"name": "synthetic-10q", "questions": questions}


def _record_for(eval_set: dict, eval_set_path: Path) -> dict:
    questions = []
    for index, question in enumerate(eval_set["questions"]):
        if index % 2 == 0:
            hits = [
                {"chunk_text": "无关文本", "score": 0.4},
                {"chunk_text": "测试锚 甲", "score": 0.9},
            ]
            answer = {
                "answer": "甲",
                "citations": [
                    {
                        "filename": "sanguo.txt",
                        "chunk_index": index,
                        "char_start": 0,
                        "char_end": 10,
                        "chunk_text": "测试锚 甲",
                    }
                ],
            }
        else:
            hits = [{"chunk_text": "无关文本", "score": 0.4}]
            answer = {"answer": "无关答案", "citations": []}
        questions.append(eval_metrics.build_question_record(question, hits, answer))
    return {
        "eval_set": eval_set_path.as_posix(),
        "eval_set_sha256": eval_metrics.sha256_file(eval_set_path),
        "generated_at": "2026-12-06T00:00:00+00:00",
        "base_url": "http://127.0.0.1:8001",
        "reproduce_command": (
            "uv run python scripts/run_eval.py --base-url http://127.0.0.1:8001"
        ),
        "environment": {"generation_model": "qwen2.5"},
        "documents": [
            {
                "filename": "sanguo.txt",
                "chunk_count": 10,
                "total_chars": 100,
                "corpus": "default",
            }
        ],
        "questions": questions,
        "metrics": eval_metrics.aggregate(
            [question["scores"] for question in questions]
        ),
    }


class TestValidateEvalSet:
    def test_valid_set_passes(self) -> None:
        assert eval_metrics.validate_eval_set(_eval_set()) == []

    def test_rejects_non_object(self) -> None:
        assert eval_metrics.validate_eval_set([]) == ["评测集顶层必须是对象"]

    def test_rejects_missing_field(self) -> None:
        data = _eval_set()
        del data["questions"][0]["notes"]
        violations = eval_metrics.validate_eval_set(data)
        assert any("notes" in violation for violation in violations)

    def test_rejects_duplicate_id(self) -> None:
        data = _eval_set()
        data["questions"][1]["id"] = data["questions"][0]["id"]
        violations = eval_metrics.validate_eval_set(data)
        assert any("id 重复" in violation for violation in violations)

    def test_rejects_wrong_count(self) -> None:
        data = _eval_set()
        data["questions"].pop()
        assert any(
            "题目数量" in violation
            for violation in eval_metrics.validate_eval_set(data)
        )

    def test_rejects_wrong_category_distribution(self) -> None:
        data = _eval_set()
        data["questions"][0]["category"] = "alias"
        violations = eval_metrics.validate_eval_set(data)
        assert any("category=detail" in violation for violation in violations)
        assert any("category=alias" in violation for violation in violations)

    def test_rejects_empty_expected_facts(self) -> None:
        data = _eval_set()
        data["questions"][0]["expected_facts"] = []
        assert any(
            "expected_facts" in violation
            for violation in eval_metrics.validate_eval_set(data)
        )

    def test_rejects_empty_variant_group(self) -> None:
        data = _eval_set()
        data["questions"][0]["expected_facts"] = [[]]
        assert any(
            "expected_facts[0]" in violation
            for violation in eval_metrics.validate_eval_set(data)
        )

    def test_rejects_ordered_group_not_in_expected(self) -> None:
        data = _eval_set()
        data["questions"][0]["ordered_facts"] = [["乙"]]
        assert any(
            "ordered_facts[0]" in violation
            for violation in eval_metrics.validate_eval_set(data)
        )

    def test_rejects_empty_reference_answer(self) -> None:
        data = _eval_set()
        data["questions"][0]["reference_answer"] = "  "
        assert any(
            "reference_answer" in violation
            for violation in eval_metrics.validate_eval_set(data)
        )

    def test_load_rejects_bad_json(self, tmp_path: Path) -> None:
        path = tmp_path / "bad.json"
        path.write_text("{not json", encoding="utf-8")
        with pytest.raises(eval_metrics.EvalSetError):
            eval_metrics.load_eval_set(path)

    def test_load_rejects_missing_file(self, tmp_path: Path) -> None:
        with pytest.raises(eval_metrics.EvalSetError):
            eval_metrics.load_eval_set(tmp_path / "absent.json")

    def test_load_rejects_invalid_schema(self, tmp_path: Path) -> None:
        path = tmp_path / "invalid.json"
        path.write_text(json.dumps({"name": "x", "questions": []}), encoding="utf-8")
        with pytest.raises(eval_metrics.EvalSetError):
            eval_metrics.load_eval_set(path)


class TestNormalize:
    def test_collapses_whitespace(self) -> None:
        assert eval_metrics.normalize_ws("  张 绣\n\t\u3000曹操 ") == "张 绣 曹操"

    def test_empty(self) -> None:
        assert eval_metrics.normalize_ws("\n \t") == ""


class TestAnchorAndRank:
    def test_anchor_present_normalizes(self) -> None:
        assert eval_metrics.anchor_present("曹 昂", "曹\n昂")
        assert not eval_metrics.anchor_present("曹操", "曹 操")

    def test_rank_second_hit(self) -> None:
        hits = [{"chunk_text": "无关"}, {"chunk_text": "这里有張繡出现"}]
        assert eval_metrics.rank_of_anchor("張繡", hits) == 2
        # 空白归一后仍命中
        assert eval_metrics.rank_of_anchor("張繡", [{"chunk_text": "  張繡 \n"}]) == 1

    def test_rank_miss_returns_none(self) -> None:
        assert eval_metrics.rank_of_anchor("曹操", [{"chunk_text": "无关"}]) is None

    def test_anchor_coverage(self) -> None:
        hits = [{"chunk_text": "黃承彥"}, {"chunk_text": "无关"}]
        assert eval_metrics.anchor_coverage(["黃承彥", "只欠東風"], hits) == {
            "黃承彥": True,
            "只欠東風": False,
        }

    def test_anchor_chunk_indexes(self) -> None:
        hits = [{"chunk_text": "锚"}, {"chunk_text": "无关"}, {"chunk_text": "锚"}]
        assert eval_metrics.anchor_chunk_indexes("锚", hits) == [1, 3]


class TestScoreQuestion:
    def test_rank_two_metrics(self) -> None:
        question = _question("q1")
        question["evidence_anchor"] = "锚"
        hits = [{"chunk_text": "无关"}, {"chunk_text": "锚"}]
        scores = eval_metrics.score_question(
            question, hits, {"text": "甲", "citations": [{"chunk_text": "锚甲"}]}
        )
        assert scores["primary_rank"] == 2
        assert scores["recall@1"] is False
        assert scores["recall@3"] is True
        assert scores["recall@5"] is True
        assert scores["recall@10"] is True
        assert scores["reciprocal_rank"] == pytest.approx(0.5)
        assert scores["answer_ok"] is True

    def test_miss_all_zero(self) -> None:
        question = _question("q1")
        scores = eval_metrics.score_question(
            question,
            [{"chunk_text": "无关"}],
            {"text": "甲", "citations": [{"chunk_text": "无关"}]},
        )
        assert scores["primary_rank"] is None
        assert scores["recall@1"] is False
        assert scores["recall@10"] is False
        assert scores["reciprocal_rank"] == 0.0

    def test_fact_variants_cover_both_scripts(self) -> None:
        question = _question("q1")
        question["expected_facts"] = [["張繡", "张绣"], ["典韋", "典韦"]]
        citations = [{"chunk_text": "张绣与典韦"}]
        simplified = eval_metrics.score_question(
            question,
            [{"chunk_text": "x"}],
            {"text": "张绣和典韦", "citations": citations},
        )
        assert simplified["fact_coverage"] == 1.0
        assert simplified["answer_ok"] is True
        traditional = eval_metrics.score_question(
            question,
            [{"chunk_text": "x"}],
            {"text": "張繡、典韋", "citations": citations},
        )
        assert traditional["fact_coverage"] == 1.0

    def test_missing_fact_group_not_ok(self) -> None:
        question = _question("q1")
        question["expected_facts"] = [["張繡", "张绣"], ["典韋", "典韦"]]
        scores = eval_metrics.score_question(
            question,
            [{"chunk_text": "x"}],
            {"text": "张绣", "citations": [{"chunk_text": "张绣"}]},
        )
        assert scores["fact_coverage"] == pytest.approx(0.5)
        assert scores["answer_ok"] is False

    def test_ordered_facts_wrong_order_not_ok(self) -> None:
        question = _question("q1")
        question["expected_facts"] = [["官渡"], ["赤壁"]]
        question["ordered_facts"] = [["官渡"], ["赤壁"]]
        citations = [{"chunk_text": "官渡 赤壁"}]
        wrong = eval_metrics.score_question(
            question,
            [{"chunk_text": "x"}],
            {"text": "赤壁在前，官渡在后", "citations": citations},
        )
        assert wrong["ordered_ok"] is False
        assert wrong["answer_ok"] is False
        right = eval_metrics.score_question(
            question,
            [{"chunk_text": "x"}],
            {"text": "官渡在前，赤壁在后", "citations": citations},
        )
        assert right["ordered_ok"] is True
        assert right["answer_ok"] is True

    def test_ordered_facts_missing_group_not_ok(self) -> None:
        question = _question("q1")
        question["expected_facts"] = [["官渡"], ["赤壁"]]
        question["ordered_facts"] = [["官渡"], ["赤壁"]]
        scores = eval_metrics.score_question(
            question,
            [{"chunk_text": "x"}],
            {"text": "官渡", "citations": [{"chunk_text": "官渡"}]},
        )
        assert scores["ordered_ok"] is False
        assert scores["answer_ok"] is False

    def test_empty_ordered_facts_ok(self) -> None:
        assert eval_metrics.ordered_facts_ok([], "任意答案") is True

    def test_no_citations_not_ok(self) -> None:
        question = _question("q1")
        scores = eval_metrics.score_question(
            question, [{"chunk_text": "锚"}], {"text": "甲", "citations": []}
        )
        assert scores["citation_count"] == 0
        assert scores["answer_ok"] is False

    def test_no_context_not_ok(self) -> None:
        question = _question("q1")
        scores = eval_metrics.score_question(
            question,
            [{"chunk_text": "锚"}],
            {
                "text": eval_metrics.NO_CONTEXT_ANSWER,
                "citations": [{"chunk_text": "锚"}],
            },
        )
        assert scores["no_context"] is True
        assert scores["answer_ok"] is False

    def test_empty_answer_not_ok(self) -> None:
        question = _question("q1")
        scores = eval_metrics.score_question(
            question, [{"chunk_text": "锚"}], {"text": "   ", "citations": []}
        )
        assert scores["answer_empty"] is True
        assert scores["answer_ok"] is False

    def test_no_context_constant_matches_app(self) -> None:
        from app.api.answers import NO_CONTEXT_ANSWER

        assert eval_metrics.NO_CONTEXT_ANSWER == NO_CONTEXT_ANSWER

    def test_context_fact_coverage_field_from_citations(self) -> None:
        question = _question("q1")
        question["evidence_anchor"] = "锚"
        question["expected_facts"] = [["張繡", "张绣"], ["典韋", "典韦"]]
        scores = eval_metrics.score_question(
            question,
            [{"chunk_text": "锚"}],
            {
                "text": "张绣",
                "citations": [{"chunk_text": "张绣"}, {"chunk_text": "典韦"}],
            },
        )
        assert scores["context_fact_coverage"] == 1.0
        assert scores["failure_layer"] == "generation"


class TestContextFactCoverage:
    def test_accepts_question_object(self) -> None:
        question = _question("q1")
        assert (
            eval_metrics.context_fact_coverage(question, [{"chunk_text": "甲"}]) == 1.0
        )

    def test_accepts_group_list(self) -> None:
        groups = [["張繡", "张绣"], ["典韋", "典韦"]]
        assert (
            eval_metrics.context_fact_coverage(groups, [{"chunk_text": "张绣与典韦"}])
            == 1.0
        )

    def test_full_coverage_across_multiple_citations(self) -> None:
        groups = [["張繡"], ["典韋"]]
        citations = [
            {"chunk_text": "无关"},
            {"chunk_text": "張繡"},
            {"chunk_text": "典韋"},
        ]
        assert eval_metrics.context_fact_coverage(groups, citations) == 1.0

    def test_variant_and_whitespace_normalized(self) -> None:
        groups = [["張\n繡"]]
        assert (
            eval_metrics.context_fact_coverage(groups, [{"chunk_text": "張   繡"}])
            == 1.0
        )

    def test_missing_group_partial(self) -> None:
        groups = [["張繡"], ["典韋"]]
        assert eval_metrics.context_fact_coverage(
            groups, [{"chunk_text": "張繡"}]
        ) == pytest.approx(0.5)

    def test_no_citations_is_zero(self) -> None:
        assert eval_metrics.context_fact_coverage([["張繡"]], []) == 0.0

    def test_no_groups_is_zero(self) -> None:
        assert eval_metrics.context_fact_coverage([], [{"chunk_text": "張繡"}]) == 0.0


class TestFailureLayer:
    def _score(
        self,
        *,
        hits: int,
        facts: list[list[str]],
        answer: str,
        citations: list[dict],
    ) -> dict:
        question = _question("q1")
        question["evidence_anchor"] = "锚"
        question["expected_facts"] = facts
        return eval_metrics.score_question(
            question,
            [{"chunk_text": "锚"} for _ in range(hits)],
            {"text": answer, "citations": citations},
        )

    def test_recall_layer_when_anchor_missing(self) -> None:
        question = _question("q1")
        scores = eval_metrics.score_question(
            question,
            [{"chunk_text": "无关"}],
            {"text": "甲", "citations": [{"chunk_text": "甲"}]},
        )
        assert scores["failure_layer"] == "recall"

    def test_recall_layer_when_rank_beyond_ten(self) -> None:
        question = _question("q1")
        question["evidence_anchor"] = "锚"
        hits = [{"chunk_text": "无关"} for _ in range(10)] + [{"chunk_text": "锚"}]
        scores = eval_metrics.score_question(
            question, hits, {"text": "甲", "citations": [{"chunk_text": "甲"}]}
        )
        assert scores["recall@10"] is False
        assert scores["failure_layer"] == "recall"

    def test_context_layer_before_generation(self) -> None:
        scores = self._score(
            hits=1,
            facts=[["甲"], ["乙"]],
            answer="甲 乙",
            citations=[{"chunk_text": "甲"}],
        )
        assert scores["fact_coverage"] == 1.0
        assert scores["context_fact_coverage"] == pytest.approx(0.5)
        assert scores["failure_layer"] == "context"

    def test_generation_layer_missing_fact(self) -> None:
        scores = self._score(
            hits=1,
            facts=[["甲"], ["乙"]],
            answer="甲",
            citations=[{"chunk_text": "甲 乙"}],
        )
        assert scores["context_fact_coverage"] == 1.0
        assert scores["failure_layer"] == "generation"

    def test_generation_layer_empty_answer(self) -> None:
        scores = self._score(
            hits=1,
            facts=[["甲"]],
            answer="   ",
            citations=[{"chunk_text": "甲"}],
        )
        assert scores["context_fact_coverage"] == 1.0
        assert scores["failure_layer"] == "generation"

    def test_no_citations_falls_to_context_layer(self) -> None:
        scores = self._score(
            hits=1,
            facts=[["甲"]],
            answer="甲",
            citations=[],
        )
        assert scores["context_fact_coverage"] == 0.0
        assert scores["failure_layer"] == "context"
        assert "无引用" in eval_metrics._failure_reasons(scores)

    def test_all_pass_is_none(self) -> None:
        scores = self._score(
            hits=1,
            facts=[["甲"]],
            answer="甲",
            citations=[{"chunk_text": "甲"}],
        )
        assert scores["failure_layer"] is None
        assert scores["answer_ok"] is True


class TestAggregate:
    def _scored(self, qid: str, category: str, *, rank: int) -> dict:
        question = _question(qid, category)
        question["evidence_anchor"] = "锚"
        hits = [{"chunk_text": "无关"} for _ in range(rank - 1)] + [
            {"chunk_text": "锚"}
        ]
        return eval_metrics.score_question(
            question, hits, {"text": "甲", "citations": [{"chunk_text": "锚甲"}]}
        )

    def test_overall_and_by_category(self) -> None:
        scores = [
            self._scored("a", "detail", rank=1),
            self._scored("b", "detail", rank=3),
            self._scored("c", "alias", rank=11),
        ]
        metrics = eval_metrics.aggregate(scores)
        overall = metrics["overall"]
        assert overall["questions"] == 3
        assert overall["recall@1"] == pytest.approx(1 / 3)
        assert overall["recall@3"] == pytest.approx(2 / 3)
        assert overall["recall@5"] == pytest.approx(2 / 3)
        assert overall["recall@10"] == pytest.approx(2 / 3)
        assert overall["mrr@10"] == pytest.approx((1 + 1 / 3 + 0) / 3)
        assert overall["answer_ok_rate"] == pytest.approx(1.0)
        assert overall["citation_evidence_rate"] == pytest.approx(1.0)
        assert overall["avg_fact_coverage"] == pytest.approx(1.0)
        assert overall["avg_context_fact_coverage"] == pytest.approx(1.0)
        assert set(metrics["by_category"]) == {"alias", "detail"}
        assert metrics["by_category"]["detail"]["questions"] == 2
        assert metrics["by_category"]["detail"]["recall@3"] == pytest.approx(1.0)
        assert metrics["by_category"]["alias"]["recall@1"] == pytest.approx(0.0)

    def test_ten_question_context_average(self) -> None:
        scores = []
        for index in range(10):
            question = _question(f"q{index}")
            question["evidence_anchor"] = "锚"
            question["expected_facts"] = [["甲"], ["乙"]]
            citations = [{"chunk_text": "甲 乙"}]
            if index % 2:
                citations = [{"chunk_text": "甲"}]
            scores.append(
                eval_metrics.score_question(
                    question,
                    [{"chunk_text": "锚"}],
                    {"text": "甲 乙", "citations": citations},
                )
            )
        overall = eval_metrics.aggregate(scores)["overall"]
        assert overall["questions"] == 10
        assert overall["avg_context_fact_coverage"] == pytest.approx(0.75)

    def test_metric_keys_keep_existing_metrics(self) -> None:
        assert set(eval_metrics.METRIC_KEYS) == {
            "recall@1",
            "recall@3",
            "recall@5",
            "recall@10",
            "mrr@10",
            "answer_ok_rate",
            "citation_evidence_rate",
            "avg_fact_coverage",
            "avg_context_fact_coverage",
        }


class TestRenderMarkdown:
    def _render(self, tmp_path: Path) -> tuple[str, dict]:
        eval_set = _eval_set()
        eval_set_path = tmp_path / "eval.json"
        eval_set_path.write_text(
            json.dumps(eval_set, ensure_ascii=False), encoding="utf-8"
        )
        record = _record_for(eval_set, eval_set_path)
        return eval_metrics.render_markdown(record), record

    def test_sections_and_ten_questions(self, tmp_path: Path) -> None:
        markdown, record = self._render(tmp_path)
        assert record["eval_set_sha256"] in markdown
        assert "qwen2.5" in markdown
        assert "sanguo.txt" in markdown
        assert "| recall@5 |" in markdown
        assert "MRR@10" in markdown
        assert len(re.findall(r"^### \d+\. ", markdown, re.MULTILINE)) == 10
        for question in record["questions"]:
            assert question["id"] in markdown

    def test_answers_citations_and_failures(self, tmp_path: Path) -> None:
        markdown, _ = self._render(tmp_path)
        assert "测试锚 甲" in markdown
        assert "sanguo.txt#0" in markdown
        assert "- `q-detail-2`：主锚未命中" in markdown
        assert "失败标记：主锚未命中" in markdown
        assert "答案 ok：❌" in markdown
        assert "uv run python scripts/run_eval.py" in markdown

    def test_no_private_track_terms(self, tmp_path: Path) -> None:
        markdown, _ = self._render(tmp_path)
        assert "私轨" not in markdown
        assert "data/qdrant-storage" not in markdown

    def test_context_coverage_and_failure_layer_rendered(self, tmp_path: Path) -> None:
        markdown, _ = self._render(tmp_path)
        assert "| 平均上下文覆盖 |" in markdown
        assert "| 平均事实覆盖 | 上下文覆盖 |" in markdown
        assert "- 上下文覆盖：1.000" in markdown
        assert "- 上下文覆盖：0.000" in markdown
        assert "- 失败层：无" in markdown
        assert "- 失败层：recall" in markdown
        assert re.search(r"- `q-detail-2`：.*（失败层：recall）", markdown)

    def test_crlf_is_flattened_in_inline_fields(self, tmp_path: Path) -> None:
        _, record = self._render(tmp_path)
        first = record["questions"][0]
        first["answer"]["text"] = "第一行\r\n第二行"
        first["answer"]["citations"][0]["chunk_text"] = "## 事件\r\n- **出场**\r - 甲"
        markdown = eval_metrics.render_markdown(record)
        assert "\r" not in markdown
        assert "- 答案：第一行 第二行" in markdown
        assert "sanguo.txt#0：## 事件 - **出场**" in markdown


class TestVerifyRecord:
    def _build(self, tmp_path: Path) -> tuple[dict, Path]:
        eval_set = _eval_set()
        path = tmp_path / "eval.json"
        path.write_text(json.dumps(eval_set, ensure_ascii=False), encoding="utf-8")
        return _record_for(eval_set, path), path

    def test_good_record_passes(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        assert eval_metrics.verify_record(record, eval_set_path=path) == []

    def test_hash_mismatch_flagged(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        record["eval_set_sha256"] = "b" * 64
        violations = eval_metrics.verify_record(record, eval_set_path=path)
        assert any("不一致" in violation for violation in violations)

    def test_wrong_question_count_flagged(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        record["questions"].pop()
        violations = eval_metrics.verify_record(record, eval_set_path=path)
        assert any("必须是 10 条" in violation for violation in violations)

    def test_missing_metrics_flagged(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        del record["metrics"]
        violations = eval_metrics.verify_record(record, eval_set_path=path)
        assert any("metrics" in violation for violation in violations)

    def test_missing_environment_flagged(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        record["environment"] = {}
        violations = eval_metrics.verify_record(record, eval_set_path=path)
        assert any("environment" in violation for violation in violations)

    def test_missing_context_coverage_flagged(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        del record["questions"][0]["scores"]["context_fact_coverage"]
        violations = eval_metrics.verify_record(record, eval_set_path=path)
        assert any("context_fact_coverage" in violation for violation in violations)

    def test_missing_failure_layer_flagged(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        del record["questions"][0]["scores"]["failure_layer"]
        violations = eval_metrics.verify_record(record, eval_set_path=path)
        assert any("failure_layer" in violation for violation in violations)

    def test_missing_avg_context_metric_flagged(self, tmp_path: Path) -> None:
        record, path = self._build(tmp_path)
        del record["metrics"]["overall"]["avg_context_fact_coverage"]
        violations = eval_metrics.verify_record(record, eval_set_path=path)
        assert any("avg_context_fact_coverage" in violation for violation in violations)


class TestCliGuard:
    @pytest.mark.parametrize(
        "base_url",
        [
            "http://127.0.0.1:8000",
            "http://localhost:8001",
            "http://[::1]:8001",
        ],
    )
    def test_accepts_loopback(self, base_url: str) -> None:
        assert run_eval.validate_base_url(base_url) == base_url

    @pytest.mark.parametrize(
        "base_url",
        [
            "https://127.0.0.1:8001",
            "http://10.0.0.5:8001",
            "http://example.com:8001",
            "http://127.0.0.1:8001/api",
            "http://127.0.0.1:8001?x=1",
            "http://user:pass@127.0.0.1:8001",
            "http://127.0.0.1",
        ],
    )
    def test_rejects_non_loopback_or_path(self, base_url: str) -> None:
        with pytest.raises(run_eval.TargetError):
            run_eval.validate_base_url(base_url)

    def test_main_rejects_non_loopback(self) -> None:
        assert run_eval.main(["--base-url", "http://10.0.0.5:8001"]) == 2

    def test_main_rejects_invalid_eval_set_without_network(
        self, tmp_path: Path
    ) -> None:
        missing = tmp_path / "absent.json"
        code = run_eval.main(
            [
                "--base-url",
                "http://127.0.0.1:9",
                "--eval-set",
                str(missing),
            ]
        )
        assert code == 2

    def test_required_docs_are_public_triplet(self) -> None:
        assert run_eval.REQUIRED_DOCS == (
            "sanguo.txt",
            "sanguo.pdf",
            "sanguo-entity-cards.md",
        )


class _FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.status_code = 200
        self._payload = payload
        self.text = json.dumps(payload, ensure_ascii=False)

    def json(self) -> dict:
        return self._payload


class _FakeClient:
    def __init__(self, *responses: dict) -> None:
        self._responses = list(responses)
        self.requests: list[dict] = []

    def request(self, method: str, path: str, json=None) -> _FakeResponse:
        self.requests.append({"method": method, "path": path, "json": json})
        if not self._responses:
            raise AssertionError(f"unexpected request: {method} {path}")
        return _FakeResponse(self._responses.pop(0))


def _documents(*names: str, corpus: str | None = "default") -> dict:
    return {
        "items": [
            {
                "filename": name,
                "chunk_count": 1,
                "total_chars": 10,
                "corpus": corpus,
            }
            for name in names
        ]
    }


def _search_payload(*filenames: str) -> dict:
    return {
        "query": "测试问题？",
        "results": [
            {
                "filename": name,
                "chunk_index": index,
                "chunk_text": "测试锚 甲",
                "char_start": 0,
                "char_end": 10,
                "score": 0.9,
            }
            for index, name in enumerate(filenames)
        ],
    }


def _answer_payload(*filenames: str, answer: str = "甲") -> dict:
    return {
        "answer": answer,
        "citations": [
            {
                "filename": name,
                "chunk_index": index,
                "chunk_text": "测试锚 甲",
                "char_start": 0,
                "char_end": 10,
            }
            for index, name in enumerate(filenames)
        ],
    }


class TestParseRequiredDocs:
    def test_defaults_to_sanguo_triplet(self) -> None:
        assert run_eval.parse_required_docs(None) == run_eval.REQUIRED_DOCS

    def test_splits_and_strips_commas(self) -> None:
        assert run_eval.parse_required_docs(
            " xiyouji.txt, xiyouji.pdf ,xiyouji-entity-cards.md,"
        ) == ("xiyouji.txt", "xiyouji.pdf", "xiyouji-entity-cards.md")

    def test_rejects_blank_list(self) -> None:
        with pytest.raises(ValueError):
            run_eval.parse_required_docs(" , ")


class TestPreflightMultiCorpus:
    def test_default_behavior_has_no_corpus_label_check(self) -> None:
        client = _FakeClient(
            {"status": "ok"},
            _documents(*run_eval.REQUIRED_DOCS, corpus="anything"),
        )
        rows = run_eval._preflight(
            client, required_docs=run_eval.REQUIRED_DOCS, corpus=None
        )
        assert [row["filename"] for row in rows] == list(run_eval.REQUIRED_DOCS)

    def test_rejects_missing_required_docs(self) -> None:
        client = _FakeClient({"status": "ok"}, _documents("xiyouji.txt"))
        with pytest.raises(run_eval.EvalError) as excinfo:
            run_eval._preflight(
                client,
                required_docs=("xiyouji.txt", "xiyouji.pdf"),
                corpus="xiyouji",
            )
        message = str(excinfo.value)
        assert "缺少 required_docs" in message
        assert "xiyouji.pdf" in message

    def test_accepts_required_docs_with_matching_corpus(self) -> None:
        client = _FakeClient(
            {"status": "ok"},
            _documents("xiyouji.txt", "xiyouji.pdf", corpus="xiyouji"),
        )
        rows = run_eval._preflight(
            client,
            required_docs=("xiyouji.txt", "xiyouji.pdf"),
            corpus="xiyouji",
        )
        assert [row["corpus"] for row in rows] == ["xiyouji", "xiyouji"]

    def test_rejects_corpus_label_mismatch(self) -> None:
        documents = _documents("xiyouji.txt", "xiyouji.pdf", corpus="xiyouji")
        documents["items"].append(
            {
                "filename": "sanguo-entity-cards.md",
                "chunk_count": 1,
                "total_chars": 10,
                "corpus": "default",
            }
        )
        client = _FakeClient({"status": "ok"}, documents)
        with pytest.raises(run_eval.EvalError) as excinfo:
            run_eval._preflight(
                client,
                required_docs=(
                    "xiyouji.txt",
                    "xiyouji.pdf",
                    "sanguo-entity-cards.md",
                ),
                corpus="xiyouji",
            )
        message = str(excinfo.value)
        assert "corpus 标签不等于 xiyouji" in message
        assert "sanguo-entity-cards.md" in message


class TestQuestionResultMultiCorpus:
    def test_forwards_corpus_to_search_and_answers(self) -> None:
        client = _FakeClient(
            _search_payload("xiyouji.txt"), _answer_payload("xiyouji.txt")
        )
        run_eval._question_result(
            client,
            _question("q-1"),
            top_k=10,
            answer_top_k=5,
            corpus="xiyouji",
        )
        assert client.requests[0]["path"] == "/api/search"
        assert client.requests[0]["json"] == {
            "query": "测试问题？",
            "top_k": 10,
            "corpus": "xiyouji",
        }
        assert client.requests[1]["path"] == "/api/answers"
        assert client.requests[1]["json"] == {
            "query": "测试问题？",
            "top_k": 5,
            "mode": "rag",
            "corpus": "xiyouji",
        }

    def test_default_request_bodies_unchanged_without_corpus(self) -> None:
        client = _FakeClient(
            _search_payload("sanguo.txt"), _answer_payload("sanguo.txt")
        )
        run_eval._question_result(
            client,
            _question("q-1"),
            top_k=10,
            answer_top_k=5,
        )
        assert client.requests[0]["json"] == {"query": "测试问题？", "top_k": 10}
        assert client.requests[1]["json"] == {
            "query": "测试问题？",
            "top_k": 5,
            "mode": "rag",
        }

    def test_rejects_search_hit_outside_required_docs(self) -> None:
        client = _FakeClient(
            _search_payload("xiyouji.txt", "sanguo.txt"),
            _answer_payload("xiyouji.txt"),
        )
        with pytest.raises(run_eval.EvalError) as excinfo:
            run_eval._question_result(
                client,
                _question("q-1"),
                top_k=10,
                answer_top_k=5,
                corpus="xiyouji",
                required_docs=("xiyouji.txt",),
            )
        message = str(excinfo.value)
        assert "q-1" in message
        assert "/api/search results" in message
        assert "sanguo.txt" in message

    def test_rejects_citation_outside_required_docs(self) -> None:
        client = _FakeClient(
            _search_payload("xiyouji.txt"), _answer_payload("sanguo.txt")
        )
        with pytest.raises(run_eval.EvalError) as excinfo:
            run_eval._question_result(
                client,
                _question("q-1"),
                top_k=10,
                answer_top_k=5,
                corpus="xiyouji",
                required_docs=("xiyouji.txt",),
            )
        message = str(excinfo.value)
        assert "q-1" in message
        assert "/api/answers citations" in message
        assert "sanguo.txt" in message

    def test_accepts_hits_and_citations_within_required_docs(self) -> None:
        client = _FakeClient(
            _search_payload("xiyouji.txt"), _answer_payload("xiyouji.txt")
        )
        record = run_eval._question_result(
            client,
            _question("q-1"),
            top_k=10,
            answer_top_k=5,
            corpus="xiyouji",
            required_docs=("xiyouji.txt",),
        )
        assert record["search"]["hits"][0]["filename"] == "xiyouji.txt"
        assert record["answer"]["citations"][0]["filename"] == "xiyouji.txt"


class TestMultiCorpusCli:
    def test_parser_accepts_corpus_and_required_docs(self) -> None:
        args = run_eval.build_parser().parse_args(
            ["--corpus", "xiyouji", "--required-docs", "a.txt,b.txt"]
        )
        assert args.corpus == "xiyouji"
        assert args.required_docs == "a.txt,b.txt"

    def test_reproduce_command_includes_multi_corpus_flags(self) -> None:
        command = run_eval.build_reproduce_command(
            base_url="http://127.0.0.1:8001",
            eval_set="corpus/eval/xiyouji-10q.json",
            out="docs/context/eval-record-xiyouji-10q.md",
            raw_out="data/eval/xiyouji-10q.json",
            top_k=10,
            answer_top_k=5,
            timeout=360,
            corpus="xiyouji",
            required_docs=("xiyouji.txt", "xiyouji.pdf"),
        )
        assert "--corpus xiyouji" in command
        assert "--required-docs xiyouji.txt,xiyouji.pdf" in command

    def test_reproduce_command_default_unchanged(self) -> None:
        command = run_eval.build_reproduce_command(
            base_url="http://127.0.0.1:8001",
            eval_set="corpus/eval/sanguo-10q.json",
            out="docs/context/eval-record-sanguo-10q.md",
            raw_out="data/eval/sanguo-10q.json",
            top_k=10,
            answer_top_k=5,
            timeout=180,
        )
        assert "--corpus" not in command
        assert "--required-docs" not in command

    def test_main_rejects_blank_corpus_without_network(self) -> None:
        assert (
            run_eval.main(
                [
                    "--base-url",
                    "http://127.0.0.1:9",
                    "--eval-set",
                    "absent.json",
                    "--corpus",
                    "  ",
                ]
            )
            == 2
        )

    def test_main_rejects_blank_required_docs_without_network(self) -> None:
        assert (
            run_eval.main(
                [
                    "--base-url",
                    "http://127.0.0.1:9",
                    "--eval-set",
                    "absent.json",
                    "--required-docs",
                    " , ",
                ]
            )
            == 2
        )

    def test_main_forwards_corpus_and_required_docs(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        captured: dict = {}
        monkeypatch.setattr(run_eval, "load_eval_set", lambda path: {"questions": []})

        def fake_collect(**kwargs) -> dict:
            captured.update(kwargs)
            return {
                "metrics": {
                    "overall": {
                        "questions": 0,
                        "recall@5": 0.0,
                        "mrr@10": 0.0,
                        "answer_ok_rate": 0.0,
                    }
                }
            }

        monkeypatch.setattr(run_eval, "collect_eval", fake_collect)
        monkeypatch.setattr(
            run_eval, "_write_outputs", lambda record, out, raw_out: None
        )
        code = run_eval.main(
            [
                "--base-url",
                "http://127.0.0.1:8001",
                "--corpus",
                "xiyouji",
                "--required-docs",
                "xiyouji.txt,xiyouji.pdf",
            ]
        )
        assert code == 0
        assert captured["corpus"] == "xiyouji"
        assert captured["required_docs"] == ("xiyouji.txt", "xiyouji.pdf")
        assert captured["boundary_docs"] == ("xiyouji.txt", "xiyouji.pdf")
        assert "--corpus xiyouji" in captured["reproduce_command"]
        assert (
            "--required-docs xiyouji.txt,xiyouji.pdf" in captured["reproduce_command"]
        )

    def test_main_default_required_docs_boundary_not_enforced(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        captured: dict = {}
        monkeypatch.setattr(run_eval, "load_eval_set", lambda path: {"questions": []})

        def fake_collect(**kwargs) -> dict:
            captured.update(kwargs)
            return {
                "metrics": {
                    "overall": {
                        "questions": 0,
                        "recall@5": 0.0,
                        "mrr@10": 0.0,
                        "answer_ok_rate": 0.0,
                    }
                }
            }

        monkeypatch.setattr(run_eval, "collect_eval", fake_collect)
        monkeypatch.setattr(
            run_eval, "_write_outputs", lambda record, out, raw_out: None
        )
        code = run_eval.main(["--base-url", "http://127.0.0.1:8001"])
        assert code == 0
        assert captured["corpus"] is None
        assert captured["required_docs"] == run_eval.REQUIRED_DOCS
        assert captured["boundary_docs"] is None
        assert "--corpus" not in captured["reproduce_command"]
        assert "--required-docs" not in captured["reproduce_command"]
