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


def test_seed_expected_documents_use_two_corpora() -> None:
    expected = seed_public_demo.EXPECTED_CORPUS
    assert len(expected) == 5
    assert set(expected) == {
        "sanguo.txt",
        "sanguo.pdf",
        "sanguo-entity-cards.md",
        "xiyouji.txt",
        "xiyouji.pdf",
    }
    for name in ("sanguo.txt", "sanguo.pdf", "sanguo-entity-cards.md"):
        assert expected[name] == "default"
    for name in ("xiyouji.txt", "xiyouji.pdf"):
        assert expected[name] == "xiyouji"


def test_seed_upload_omits_default_corpus_but_sends_xiyouji() -> None:
    # sanguo 三件省略 corpus 字段（后端缺省落 default）
    assert seed_public_demo.upload_corpus_for("sanguo.txt") is None
    assert seed_public_demo.upload_corpus_for("sanguo.pdf") is None
    assert seed_public_demo.upload_corpus_for("sanguo-entity-cards.md") is None
    # xiyouji 两件显式带 corpus=xiyouji
    assert seed_public_demo.upload_corpus_for("xiyouji.txt") == "xiyouji"
    assert seed_public_demo.upload_corpus_for("xiyouji.pdf") == "xiyouji"
    with pytest.raises(ValueError):
        seed_public_demo.upload_corpus_for("unknown.txt")


def test_seed_result_violations_flags_count_names_and_corpus() -> None:
    good = [
        {"filename": name, "corpus": corpus}
        for name, corpus in seed_public_demo.EXPECTED_CORPUS.items()
    ]
    assert seed_public_demo.seed_result_violations(good) == []
    # 数量不足
    assert seed_public_demo.seed_result_violations(good[:4])
    # 多余文档
    assert seed_public_demo.seed_result_violations(
        [*good, {"filename": "extra.txt", "corpus": "default"}]
    )
    # 旧六文件口径的 xiyouji 实体卡不再属于公开 demo
    assert seed_public_demo.seed_result_violations(
        [*good, {"filename": "xiyouji-entity-cards.md", "corpus": "xiyouji"}]
    )
    # 文件名不符
    wrong_name = [dict(item) for item in good]
    wrong_name[0]["filename"] = "z.txt"
    assert seed_public_demo.seed_result_violations(wrong_name)
    # corpus 标签不符（sanguo 误标为 xiyouji）
    wrong_corpus = [dict(item) for item in good]
    wrong_corpus[0]["corpus"] = "xiyouji"
    violations = seed_public_demo.seed_result_violations(wrong_corpus)
    assert any("corpus 不符" in violation for violation in violations)
    # corpus 缺失同样失败
    missing_corpus = [dict(item) for item in good]
    del missing_corpus[0]["corpus"]
    violations = seed_public_demo.seed_result_violations(missing_corpus)
    assert any("corpus 不符" in violation for violation in violations)


def test_redline_whitelist() -> None:
    whitelist = smoke_public_demo.PUBLIC_WHITELIST
    assert smoke_public_demo.check_filename_whitelist(list(whitelist), whitelist) == []
    violations = smoke_public_demo.check_filename_whitelist(
        [whitelist[0], "private.txt", "private.txt"], whitelist
    )
    assert violations == ["private.txt"]


def test_smoke_whitelist_covers_five_public_files() -> None:
    whitelist = smoke_public_demo.PUBLIC_WHITELIST
    assert len(whitelist) == 5
    assert set(whitelist) == set(seed_public_demo.EXPECTED_CORPUS)


def test_smoke_corpus_queries_carry_corpus_and_prefix() -> None:
    queries = {item.corpus: item for item in smoke_public_demo.CORPUS_QUERIES}
    assert set(queries) == {"default", "xiyouji"}
    assert queries["default"].filename_prefix == "sanguo"
    assert queries["xiyouji"].filename_prefix == "xiyouji"
    assert queries["default"].query.strip()
    assert queries["xiyouji"].query.strip()


def test_redline_cross_corpus_filename_fails() -> None:
    assert (
        smoke_public_demo.check_filename_prefix(["sanguo.txt", "sanguo.pdf"], "sanguo")
        == []
    )
    assert smoke_public_demo.check_filename_prefix(
        ["sanguo.txt", "xiyouji.txt", "xiyouji.txt"], "sanguo"
    ) == ["xiyouji.txt"]
    assert smoke_public_demo.check_filename_prefix(
        ["xiyouji.txt", "sanguo.txt"], "xiyouji"
    ) == ["sanguo.txt"]
    result = smoke_public_demo.evaluate_redline(
        filenames=["sanguo.txt", "xiyouji.txt"],
        chunk_texts=["公开文本"],
        private_keywords=["dummy-term"],
        required_prefix="sanguo",
    )
    assert result.ok is False
    assert any("文件名前缀不符" in violation for violation in result.violations)
    # 私轨关键词检查仍在，且不回显关键词原值
    assert "dummy-term" not in result.describe()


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
