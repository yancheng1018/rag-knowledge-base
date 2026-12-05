"""公开 demo 脚本单测：目标护栏、--reset 确认、红线 helper。

只使用 dummy 关键词，不写入任何真实私轨关键词。
"""

import sys
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import seed_public_demo
import smoke_public_demo


@pytest.mark.parametrize(
    "base_url",
    [
        "http://127.0.0.1:8000",
        "http://127.0.0.1:8001/api",
        "http://localhost:8001",
        "https://127.0.0.1:8001",
        "http://10.0.0.5:8001",
        "http://127.0.0.1:8001?x=1",
    ],
)
def test_seed_target_guard_rejects_non_public(base_url: str) -> None:
    with pytest.raises(ValueError):
        seed_public_demo.validate_target_base_url(base_url)


def test_seed_target_guard_accepts_public_instance() -> None:
    expected = "http://127.0.0.1:8001"
    assert seed_public_demo.validate_target_base_url(expected) == expected
    assert seed_public_demo.validate_target_base_url(expected + "/") == expected


def test_smoke_target_guard_matches_seed() -> None:
    expected = "http://127.0.0.1:8001"
    assert smoke_public_demo.validate_target_base_url(expected) == expected
    for base_url in ("http://127.0.0.1:8000", "http://localhost:8001"):
        with pytest.raises(ValueError):
            smoke_public_demo.validate_target_base_url(base_url)


def test_reset_requires_confirm_reset() -> None:
    with pytest.raises(ValueError):
        seed_public_demo.validate_reset_consent(reset=True, confirm_reset=False)
    # 无 reset 或同时确认均放行
    seed_public_demo.validate_reset_consent(reset=False, confirm_reset=False)
    seed_public_demo.validate_reset_consent(reset=False, confirm_reset=True)
    seed_public_demo.validate_reset_consent(reset=True, confirm_reset=True)


def test_estimate_embedding_batches() -> None:
    assert seed_public_demo.estimate_embedding_batches(0, 32) == 0
    assert seed_public_demo.estimate_embedding_batches(1, 32) == 1
    assert seed_public_demo.estimate_embedding_batches(32, 32) == 1
    assert seed_public_demo.estimate_embedding_batches(33, 32) == 2
    with pytest.raises(ValueError):
        seed_public_demo.estimate_embedding_batches(1, 0)


def test_seed_result_violations_flags_count_and_names() -> None:
    expected = ("a.txt", "b.pdf", "c.md")
    good = [{"filename": name} for name in expected]
    assert seed_public_demo.seed_result_violations(good, expected) == []
    assert seed_public_demo.seed_result_violations(good[:2], expected)
    extra = [*good, {"filename": "extra.txt"}]
    assert seed_public_demo.seed_result_violations(extra, expected)
    wrong = [{"filename": "a.txt"}, {"filename": "b.pdf"}, {"filename": "z.md"}]
    assert seed_public_demo.seed_result_violations(wrong, expected)


def test_redline_whitelist() -> None:
    whitelist = smoke_public_demo.PUBLIC_WHITELIST
    assert smoke_public_demo.check_filename_whitelist(list(whitelist), whitelist) == []
    violations = smoke_public_demo.check_filename_whitelist(
        [whitelist[0], "private.txt", "private.txt"], whitelist
    )
    assert violations == ["private.txt"]


def test_redline_keywords() -> None:
    assert (
        smoke_public_demo.check_private_keywords(["公开文本"], ["dummy-term"]) is False
    )
    assert (
        smoke_public_demo.check_private_keywords(
            ["含 dummy-term 的文本"], ["dummy-term"]
        )
        is True
    )
    # 多个关键词任一命中即 True
    assert (
        smoke_public_demo.check_private_keywords(["abc"], ["absent-term", "abc"])
        is True
    )


def test_redline_empty_results_do_not_pass() -> None:
    result = smoke_public_demo.evaluate_redline(
        filenames=[], chunk_texts=[], private_keywords=None
    )
    assert result.ok is False
    assert "结果为空" in result.violations


def test_redline_no_keywords_reports_unverified() -> None:
    result = smoke_public_demo.evaluate_redline(
        filenames=["sanguo.txt"],
        chunk_texts=["公开文本"],
        private_keywords=None,
    )
    assert result.ok is True
    assert "未核" in result.keyword_status


def test_redline_keyword_hit_fails_without_leaking_value() -> None:
    result = smoke_public_demo.evaluate_redline(
        filenames=["sanguo.txt"],
        chunk_texts=["这里有 dummy-secret 字样"],
        private_keywords=["dummy-secret"],
    )
    assert result.ok is False
    assert "chunk_text 命中私轨关键词" in result.violations
    assert "dummy-secret" not in result.describe()


def test_redline_whitelist_violation_fails() -> None:
    result = smoke_public_demo.evaluate_redline(
        filenames=["private.txt"],
        chunk_texts=["公开文本"],
        private_keywords=[],
    )
    assert result.ok is False
    assert any("白名单" in violation for violation in result.violations)


def test_redline_agent_allows_empty_citations_but_still_checks() -> None:
    empty = smoke_public_demo.evaluate_redline(
        filenames=[],
        chunk_texts=[],
        private_keywords=["dummy-term"],
        require_non_empty=False,
    )
    assert empty.ok is True
    assert "无引用文本" in empty.keyword_status
