"""eval-10q 评测纯函数：评测集加载/校验、空白归一、锚命中、rank、事实判定、
聚合指标、Markdown 记录渲染、原始记录校验。

约束：
- 只做纯计算，不发起网络请求、不读写服务；run_eval.py 负责 HTTP。
- 评测集 schema：恰好 10 题，detail/alias/cross_chapter/confusable/temporal 各 2，
  id 唯一，必填字段齐全；ordered_facts 的每组必须对应 expected_facts 中的一组。
- 锚匹配与事实匹配均先做空白归一（含全角空格/换行），避免分块与答案排版差异。
- 指标口径：recall@k=主锚首次命中名次 ≤k；MRR@10=命中名次 ≤10 时取 1/rank；
  answer_ok=事实组全覆盖 + 有序事实首现顺序正确 + citations 非空 + 非 NO_CONTEXT；
  citation_evidence=任一引用块含主锚或任一 expected_fact 变体（normalize 后）；
  context_fact_coverage=引用块覆盖的 expected_fact 组数/总组数（无引用=0）；
  failure_layer=按 召回→上下文→生成 漏斗取第一个失败层（全过=None；
  引用问题见 citation_evidence_rate 与失败理由，不单列层）。
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

CATEGORIES = ("detail", "alias", "cross_chapter", "confusable", "temporal")
EXPECTED_QUESTION_COUNT = 10
EXPECTED_PER_CATEGORY = 2
K_VALUES = (1, 3, 5, 10)
MRR_K = 10
NO_CONTEXT_ANSWER = "知识库中没有找到与问题相关的资料。"
FAILURE_LAYERS = ("recall", "context", "generation")

REQUIRED_QUESTION_FIELDS = (
    "id",
    "category",
    "query",
    "source_chapters",
    "evidence_anchor",
    "supporting_anchors",
    "expected_facts",
    "ordered_facts",
    "reference_answer",
    "notes",
)

_WS_RE = re.compile(r"\s+")


class EvalSetError(ValueError):
    """评测集文件/内容不合法（拒绝评测）。"""


def normalize_ws(value: str) -> str:
    """折叠全部空白（含全角空格/换行/制表）为单空格并去首尾。"""
    return _WS_RE.sub(" ", value).strip()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _is_non_empty_str(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _normalized_group(group: list[str]) -> tuple[str, ...]:
    return tuple(sorted(normalize_ws(variant) for variant in group))


def _validate_string_list(
    value: object, *, field: str, label: str, violations: list[str]
) -> None:
    if not isinstance(value, list) or not value:
        violations.append(f"{label}.{field} 必须是非空字符串列表")
        return
    for index, item in enumerate(value):
        if not _is_non_empty_str(item):
            violations.append(f"{label}.{field}[{index}] 必须是非空字符串")


def _validate_fact_groups(
    value: object,
    *,
    field: str,
    label: str,
    violations: list[str],
    allow_empty: bool = False,
) -> None:
    if not isinstance(value, list):
        violations.append(f"{label}.{field} 必须是组列表")
        return
    if not allow_empty and not value:
        violations.append(f"{label}.{field} 必须是非空组列表")
        return
    for index, group in enumerate(value):
        if not isinstance(group, list) or not group:
            violations.append(f"{label}.{field}[{index}] 必须是非空字符串列表")
            continue
        variants: list[str] = []
        for item in group:
            if not _is_non_empty_str(item):
                violations.append(f"{label}.{field}[{index}] 含非空字符串以外的变体")
                continue
            variants.append(normalize_ws(item))
        if len(set(variants)) != len(variants):
            violations.append(f"{label}.{field}[{index}] 变体重复")


def _validate_question(
    question: object, index: int, seen_ids: set[str], violations: list[str]
) -> None:
    label = f"questions[{index}]"
    if not isinstance(question, dict):
        violations.append(f"{label} 必须是对象")
        return
    missing = [field for field in REQUIRED_QUESTION_FIELDS if field not in question]
    if missing:
        violations.append(f"{label} 缺少字段：" + "、".join(missing))
        return

    question_id = question["id"]
    if not _is_non_empty_str(question_id):
        violations.append(f"{label}.id 必须是非空字符串")
    elif question_id in seen_ids:
        violations.append(f"{label}.id 重复：{question_id}")
    else:
        seen_ids.add(question_id)

    category = question["category"]
    if category not in CATEGORIES:
        violations.append(f"{label}.category 非法：{category!r}")
    if not _is_non_empty_str(question["query"]):
        violations.append(f"{label}.query 必须是非空字符串")
    _validate_string_list(
        question["source_chapters"],
        field="source_chapters",
        label=label,
        violations=violations,
    )
    if not _is_non_empty_str(question["evidence_anchor"]):
        violations.append(f"{label}.evidence_anchor 必须是非空字符串")
    if not isinstance(question["supporting_anchors"], list):
        violations.append(f"{label}.supporting_anchors 必须是列表")
    else:
        for anchor_index, anchor in enumerate(question["supporting_anchors"]):
            if not _is_non_empty_str(anchor):
                violations.append(
                    f"{label}.supporting_anchors[{anchor_index}] 必须是非空字符串"
                )
    _validate_fact_groups(
        question["expected_facts"],
        field="expected_facts",
        label=label,
        violations=violations,
    )
    _validate_fact_groups(
        question["ordered_facts"],
        field="ordered_facts",
        label=label,
        violations=violations,
        allow_empty=True,
    )
    if not _is_non_empty_str(question["reference_answer"]):
        violations.append(f"{label}.reference_answer 必须是非空字符串")
    if not isinstance(question["notes"], str):
        violations.append(f"{label}.notes 必须是字符串")

    # ordered_facts 每组必须是 expected_facts 中某组的变体集合（顺序无关）
    if isinstance(question["expected_facts"], list) and isinstance(
        question["ordered_facts"], list
    ):
        expected_groups = {
            _normalized_group(group)
            for group in question["expected_facts"]
            if isinstance(group, list) and group
        }
        for order_index, group in enumerate(question["ordered_facts"]):
            if not isinstance(group, list) or not group:
                continue
            if _normalized_group(group) not in expected_groups:
                violations.append(
                    f"{label}.ordered_facts[{order_index}] 未对应 expected_facts 组"
                )


def validate_eval_set(data: object) -> list[str]:
    """校验评测集结构，返回违规列表（空列表=通过）。"""
    violations: list[str] = []
    if not isinstance(data, dict):
        return ["评测集顶层必须是对象"]
    if not _is_non_empty_str(data.get("name")):
        violations.append("name 必须是非空字符串")
    questions = data.get("questions")
    if not isinstance(questions, list):
        return [*violations, "questions 必须是列表"]
    if len(questions) != EXPECTED_QUESTION_COUNT:
        violations.append(
            f"题目数量必须是 {EXPECTED_QUESTION_COUNT}，实际 {len(questions)}"
        )

    seen_ids: set[str] = set()
    category_counts = {category: 0 for category in CATEGORIES}
    for index, question in enumerate(questions):
        _validate_question(question, index, seen_ids, violations)
        if isinstance(question, dict):
            category = question.get("category")
            if category in category_counts:
                category_counts[category] += 1

    for category in CATEGORIES:
        if category_counts[category] != EXPECTED_PER_CATEGORY:
            violations.append(
                f"category={category} 必须有 {EXPECTED_PER_CATEGORY} 题，"
                f"实际 {category_counts[category]}"
            )
    return violations


def load_eval_set(path: str | Path) -> dict:
    """读取并校验评测集；读取失败/结构不合法抛 EvalSetError。"""
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise EvalSetError(f"评测集读取失败：{path}（{exc}）") from exc
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise EvalSetError(f"评测集 JSON 解析失败：{path}（{exc}）") from exc
    violations = validate_eval_set(data)
    if violations:
        raise EvalSetError("评测集不合法：" + "；".join(violations))
    return data


def anchor_present(anchor: str, text: str) -> bool:
    """锚串是否出现在文本中（双方空白归一后子串匹配）。"""
    normalized_anchor = normalize_ws(anchor)
    return bool(normalized_anchor) and normalized_anchor in normalize_ws(text)


def anchor_chunk_indexes(anchor: str, hits: list[dict]) -> list[int]:
    """返回含该锚的 hit 名次（1 起，保持 hits 顺序）。"""
    return [
        rank
        for rank, hit in enumerate(hits, start=1)
        if anchor_present(anchor, str(hit.get("chunk_text", "")))
    ]


def rank_of_anchor(anchor: str, hits: list[dict]) -> int | None:
    """主锚首次命中的名次（1 起）；未命中返回 None。"""
    indexes = anchor_chunk_indexes(anchor, hits)
    return indexes[0] if indexes else None


def anchor_coverage(anchors: list[str], hits: list[dict]) -> dict[str, bool]:
    """支撑锚命中情况（只报覆盖，不参与 answer_ok）。"""
    return {
        anchor: any(
            anchor_present(anchor, str(hit.get("chunk_text", ""))) for hit in hits
        )
        for anchor in anchors
    }


def _first_occurrence(group: list[str], answer: str) -> int | None:
    normalized_answer = normalize_ws(answer)
    positions = [
        position
        for variant in group
        if (position := normalized_answer.find(normalize_ws(variant))) != -1
    ]
    return min(positions) if positions else None


def ordered_facts_ok(ordered_facts: list[list[str]], answer: str) -> bool:
    """各组按首现位置严格递增（无有序事实=True；缺任一组=False）。"""
    previous = -1
    for group in ordered_facts:
        position = _first_occurrence(group, answer)
        if position is None or position <= previous:
            return False
        previous = position
    return True


def fact_groups_status(expected_facts: list[list[str]], answer: str) -> list[dict]:
    """逐事实组判定：任一变体出现即覆盖。"""
    normalized_answer = normalize_ws(answer)
    status: list[dict] = []
    for group in expected_facts:
        covered = any(
            normalize_ws(variant) in normalized_answer
            for variant in group
            if normalize_ws(variant)
        )
        status.append({"variants": list(group), "covered": covered})
    return status


def context_fact_coverage(
    question_or_expected_facts: dict | list[list[str]],
    citations: list[dict],
) -> float:
    """expected_fact 组在引用块中的覆盖率（任一变体出现即覆盖该组）。

    question_or_expected_facts 可为题目对象或 expected_facts 组列表。
    无 citations 或没有可匹配的事实组时返回 0。
    """
    if isinstance(question_or_expected_facts, dict):
        groups = question_or_expected_facts.get("expected_facts", [])
    else:
        groups = question_or_expected_facts
    if not isinstance(groups, list) or not groups:
        return 0.0
    texts = [
        normalize_ws(str(citation.get("chunk_text", "")))
        for citation in citations
        if isinstance(citation, dict)
    ]
    if not texts:
        return 0.0
    covered = 0
    for group in groups:
        if not isinstance(group, list):
            continue
        variants = [normalize_ws(variant) for variant in group]
        if any(
            variant and any(variant in text for text in texts) for variant in variants
        ):
            covered += 1
    return covered / len(groups)


def failure_layer(scores: dict) -> str | None:
    """按 召回→上下文→生成 漏斗返回第一个失败层；全过返回 None。

    引用问题不单列层：citation_evidence_rate 与 _failure_reasons 已覆盖，
    且 context_fact_coverage==1 时 citation_evidence 必为真，单列层不可达。
    """
    if scores.get("primary_rank") is None or not scores.get("recall@10"):
        return "recall"
    if float(scores.get("context_fact_coverage", 0.0)) < 1.0:
        return "context"
    if (
        scores.get("answer_empty")
        or scores.get("no_context")
        or float(scores.get("fact_coverage", 0.0)) < 1.0
        or not scores.get("ordered_ok", False)
    ):
        return "generation"
    return None


def _citations_have_evidence(question: dict, citations: list[dict]) -> bool:
    """引用块是否包含主锚或任一 expected_fact 变体（normalize 后）。"""
    texts = [str(citation.get("chunk_text", "")) for citation in citations]
    if any(anchor_present(question["evidence_anchor"], text) for text in texts):
        return True
    for group in question["expected_facts"]:
        for variant in group:
            if any(anchor_present(variant, text) for text in texts):
                return True
    return False


def score_question(question: dict, hits: list[dict], answer: dict) -> dict:
    """单题评分。hits=检索结果（顺序即名次），answer={"text","citations"}。"""
    primary_rank = rank_of_anchor(question["evidence_anchor"], hits)
    recall = {
        f"recall@{k}": primary_rank is not None and primary_rank <= k for k in K_VALUES
    }
    reciprocal_rank = (
        1.0 / primary_rank
        if primary_rank is not None and primary_rank <= MRR_K
        else 0.0
    )
    answer_text = str(answer.get("text", ""))
    citations = [
        citation
        for citation in answer.get("citations", [])
        if isinstance(citation, dict)
    ]
    groups = fact_groups_status(question["expected_facts"], answer_text)
    covered = sum(1 for group in groups if group["covered"])
    fact_coverage = covered / len(groups) if groups else 0.0
    ordered_ok = ordered_facts_ok(question["ordered_facts"], answer_text)
    no_context = normalize_ws(answer_text) == normalize_ws(NO_CONTEXT_ANSWER)
    answer_empty = not answer_text.strip()
    citation_evidence = _citations_have_evidence(question, citations)
    answer_ok = (
        covered == len(groups)
        and bool(groups)
        and ordered_ok
        and bool(citations)
        and not no_context
        and not answer_empty
    )
    scores = {
        "id": question["id"],
        "category": question["category"],
        "primary_rank": primary_rank,
        **recall,
        "reciprocal_rank": reciprocal_rank,
        "supporting_anchors": anchor_coverage(question["supporting_anchors"], hits),
        "fact_groups": groups,
        "fact_coverage": fact_coverage,
        "context_fact_coverage": context_fact_coverage(question, citations),
        "ordered_ok": ordered_ok,
        "citation_count": len(citations),
        "citation_evidence": citation_evidence,
        "no_context": no_context,
        "answer_empty": answer_empty,
        "answer_ok": answer_ok,
        "failure_layer": None,
    }
    scores["failure_layer"] = failure_layer(scores)
    return scores


def build_question_record(
    question: dict, search_hits: list[dict], answer_payload: dict
) -> dict:
    """把一题的检索/答案响应整理为原始记录条目（含 scores）。"""
    hits = []
    for rank, hit in enumerate(search_hits, start=1):
        hits.append(
            {
                "rank": rank,
                "score": hit.get("score"),
                "filename": hit.get("filename"),
                "chunk_index": hit.get("chunk_index"),
                "char_start": hit.get("char_start"),
                "char_end": hit.get("char_end"),
                "chunk_text": str(hit.get("chunk_text", "")),
            }
        )
    citations = [
        {
            "filename": citation.get("filename"),
            "chunk_index": citation.get("chunk_index"),
            "char_start": citation.get("char_start"),
            "char_end": citation.get("char_end"),
            "chunk_text": str(citation.get("chunk_text", "")),
        }
        for citation in answer_payload.get("citations", [])
        if isinstance(citation, dict)
    ]
    answer_text = str(answer_payload.get("answer", ""))
    return {
        "id": question["id"],
        "category": question["category"],
        "query": question["query"],
        "search": {"hits": hits},
        "answer": {"text": answer_text, "citations": citations},
        "scores": score_question(
            question, hits, {"text": answer_text, "citations": citations}
        ),
    }


METRIC_KEYS = (
    "recall@1",
    "recall@3",
    "recall@5",
    "recall@10",
    "mrr@10",
    "answer_ok_rate",
    "citation_evidence_rate",
    "avg_fact_coverage",
    "avg_context_fact_coverage",
)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _rate(values: list[bool]) -> float:
    return sum(1 for value in values if value) / len(values) if values else 0.0


def _summarize(scores: list[dict]) -> dict:
    return {
        "questions": len(scores),
        "recall@1": _rate([bool(s["recall@1"]) for s in scores]),
        "recall@3": _rate([bool(s["recall@3"]) for s in scores]),
        "recall@5": _rate([bool(s["recall@5"]) for s in scores]),
        "recall@10": _rate([bool(s["recall@10"]) for s in scores]),
        "mrr@10": _mean([float(s["reciprocal_rank"]) for s in scores]),
        "answer_ok_rate": _rate([bool(s["answer_ok"]) for s in scores]),
        "citation_evidence_rate": _rate([bool(s["citation_evidence"]) for s in scores]),
        "avg_fact_coverage": _mean([float(s["fact_coverage"]) for s in scores]),
        "avg_context_fact_coverage": _mean(
            [float(s["context_fact_coverage"]) for s in scores]
        ),
    }


def aggregate(scores: list[dict]) -> dict:
    """聚合单题 scores：overall + by_category（rate/MRR/覆盖均值）。"""
    by_category: dict[str, dict] = {}
    for category in sorted({s["category"] for s in scores}):
        by_category[category] = _summarize(
            [s for s in scores if s["category"] == category]
        )
    return {"overall": _summarize(scores), "by_category": by_category}


def _failure_reasons(scores: dict) -> list[str]:
    reasons: list[str] = []
    if scores.get("primary_rank") is None:
        reasons.append("主锚未命中")
    if not scores.get("fact_groups") or not all(
        group["covered"] for group in scores["fact_groups"]
    ):
        covered = sum(1 for group in scores.get("fact_groups", []) if group["covered"])
        total = len(scores.get("fact_groups", []))
        reasons.append(f"事实缺失（{covered}/{total} 组）")
    if not scores.get("ordered_ok", False):
        reasons.append("有序事实顺序不符")
    if scores.get("answer_empty"):
        reasons.append("答案为空")
    if scores.get("no_context"):
        reasons.append("NO_CONTEXT")
    if scores.get("citation_count", 0) == 0:
        reasons.append("无引用")
    elif not scores.get("citation_evidence"):
        reasons.append("引用无证据")
    return reasons


def _inline_text(value: object) -> str:
    """把任意换行（CRLF/CR/LF）压成单个空格，避免 Markdown 行内断行。"""
    return str(value).replace("\r\n", "\n").replace("\r", "\n").replace("\n", " ")


def _cell(value: object) -> str:
    return _inline_text(value).replace("|", "\\|")


def _fmt_metric(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _metrics_table(summary: dict) -> list[str]:
    lines = ["| 指标 | 值 |", "|---|---|", f"| 题数 | {summary['questions']} |"]
    labels = {
        "recall@1": "recall@1",
        "recall@3": "recall@3",
        "recall@5": "recall@5",
        "recall@10": "recall@10",
        "mrr@10": "MRR@10",
        "answer_ok_rate": "答案 ok 率",
        "citation_evidence_rate": "引用证据率",
        "avg_fact_coverage": "平均事实覆盖",
        "avg_context_fact_coverage": "平均上下文覆盖",
    }
    for key in METRIC_KEYS:
        lines.append(f"| {labels[key]} | {_fmt_metric(summary[key])} |")
    return lines


def render_markdown(record: dict) -> str:
    """把原始记录渲染为可读 Markdown（hash/环境/文档/指标/逐题/失败/复现）。"""
    questions = record.get("questions", [])
    metrics = record.get("metrics", {})
    overall = metrics.get("overall", {})
    by_category = metrics.get("by_category", {})
    lines: list[str] = []
    name = record.get("eval_set", "").replace("\\", "/").rsplit("/", 1)[-1]
    name = name.removesuffix(".json")
    lines.append(f"# 评测记录 · {_cell(name or 'eval')}")
    lines.append("")
    lines.append(
        f"- 评测集：`{record.get('eval_set', '')}`"
        f"（sha256 `{record.get('eval_set_sha256', '')}`）"
    )
    lines.append(f"- 生成时间：{record.get('generated_at', '')}")
    lines.append(f"- 服务：`{record.get('base_url', '')}`")
    lines.append("")
    lines.append("## 复现命令")
    lines.append("")
    lines.append("```bash")
    lines.append(str(record.get("reproduce_command", "")))
    lines.append("```")
    lines.append("")
    lines.append("## 环境")
    lines.append("")
    lines.append("| 项 | 值 |")
    lines.append("|---|---|")
    for key, value in record.get("environment", {}).items():
        lines.append(f"| {_cell(key)} | {_cell(value)} |")
    lines.append("")
    lines.append("## 文档")
    lines.append("")
    lines.append("| 文件名 | chunk 数 | 字符数 | 语料 |")
    lines.append("|---|---|---|---|")
    for document in record.get("documents", []):
        lines.append(
            "| {filename} | {chunk_count} | {total_chars} | {corpus} |".format(
                filename=_cell(document.get("filename", "")),
                chunk_count=_cell(document.get("chunk_count", "")),
                total_chars=_cell(document.get("total_chars", "")),
                corpus=_cell(document.get("corpus", "")),
            )
        )
    lines.append("")
    lines.append("## 指标")
    lines.append("")
    lines.append("### 总体")
    lines.append("")
    lines.extend(_metrics_table(overall))
    lines.append("")
    lines.append("### 分类")
    lines.append("")
    lines.append(
        "| 类别 | 题数 | recall@1 | recall@3 | recall@5 | recall@10 "
        "| MRR@10 | 答案 ok 率 | 引用证据率 | 平均事实覆盖 | 上下文覆盖 |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for category in sorted(by_category):
        summary = by_category[category]
        lines.append(
            f"| {_cell(category)} | {summary.get('questions', 0)} "
            f"| {_fmt_metric(summary.get('recall@1', 0.0))} "
            f"| {_fmt_metric(summary.get('recall@3', 0.0))} "
            f"| {_fmt_metric(summary.get('recall@5', 0.0))} "
            f"| {_fmt_metric(summary.get('recall@10', 0.0))} "
            f"| {_fmt_metric(summary.get('mrr@10', 0.0))} "
            f"| {_fmt_metric(summary.get('answer_ok_rate', 0.0))} "
            f"| {_fmt_metric(summary.get('citation_evidence_rate', 0.0))} "
            f"| {_fmt_metric(summary.get('avg_fact_coverage', 0.0))} "
            f"| {_fmt_metric(summary.get('avg_context_fact_coverage', 0.0))} |"
        )
    lines.append("")
    lines.append("## 失败项")
    lines.append("")
    failures = []
    for question in questions:
        scores = question.get("scores", {})
        reasons = _failure_reasons(scores)
        if reasons:
            failures.append(
                (question.get("id", ""), scores.get("failure_layer"), reasons)
            )
    if failures:
        for question_id, layer, reasons in failures:
            layer_text = layer or "未判定"
            lines.append(
                f"- `{question_id}`：{'；'.join(reasons)}（失败层：{layer_text}）"
            )
    else:
        lines.append("无")
    lines.append("")
    lines.append("## 逐题结果")
    lines.append("")
    for index, question in enumerate(questions, start=1):
        scores = question.get("scores", {})
        answer = question.get("answer", {})
        lines.append(
            f"### {index}. {_cell(question.get('id', ''))}"
            f"（{_cell(question.get('category', ''))}）"
        )
        lines.append("")
        lines.append(f"- query：{_cell(question.get('query', ''))}")
        primary_rank = scores.get("primary_rank")
        rank_text = str(primary_rank) if primary_rank is not None else "未命中"
        lines.append(f"- 主锚名次：{rank_text}")
        lines.append(
            "- recall："
            + " ".join(
                f"@{k}={'✅' if scores.get(f'recall@{k}') else '❌'}" for k in K_VALUES
            )
        )
        lines.append(f"- MRR：{_fmt_metric(scores.get('reciprocal_rank', 0.0))}")
        covered = sum(1 for group in scores.get("fact_groups", []) if group["covered"])
        total = len(scores.get("fact_groups", []))
        lines.append(f"- 事实覆盖：{covered}/{total}")
        lines.append(
            f"- 上下文覆盖：{_fmt_metric(scores.get('context_fact_coverage', 0.0))}"
        )
        lines.append(f"- 有序事实：{'✅' if scores.get('ordered_ok') else '❌'}")
        lines.append(
            f"- 引用：{scores.get('citation_count', 0)} 条；"
            f"引用证据：{'有' if scores.get('citation_evidence') else '无'}"
        )
        lines.append(f"- 答案 ok：{'✅' if scores.get('answer_ok') else '❌'}")
        reasons = _failure_reasons(scores)
        lines.append("- 失败标记：" + ("；".join(reasons) if reasons else "无"))
        lines.append(f"- 失败层：{scores.get('failure_layer') or '无'}")
        lines.append("")
        answer_text = _inline_text(answer.get("text", "")).strip()
        lines.append(f"- 答案：{answer_text if answer_text else '（空）'}")
        citations = answer.get("citations", [])
        if citations:
            lines.append("- 引用列表：")
            for citation_index, citation in enumerate(citations, start=1):
                snippet = _inline_text(citation.get("chunk_text", ""))
                if len(snippet) > 160:
                    snippet = snippet[:160] + "…"
                lines.append(
                    f"  {citation_index}. "
                    f"{_cell(citation.get('filename', ''))}"
                    f"#{_cell(citation.get('chunk_index', ''))}：{_cell(snippet)}"
                )
        else:
            lines.append("- 引用列表：无")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def verify_record(record: object, *, eval_set_path: str | Path) -> list[str]:
    """校验原始记录：hash 与文件一致、含指标/10 题、字段齐全。"""
    violations: list[str] = []
    if not isinstance(record, dict):
        return ["原始记录顶层必须是对象"]

    stored_hash = record.get("eval_set_sha256")
    if not _is_non_empty_str(stored_hash) or not re.fullmatch(
        r"[0-9a-f]{64}", str(stored_hash)
    ):
        violations.append("eval_set_sha256 缺失或格式非法")
    try:
        actual_hash = sha256_file(eval_set_path)
    except OSError as exc:
        violations.append(f"评测集文件不可读：{eval_set_path}（{exc}）")
        actual_hash = None
    if actual_hash is not None and stored_hash != actual_hash:
        violations.append(
            f"eval_set_sha256 与文件不一致：记录 {stored_hash} / 文件 {actual_hash}"
        )

    try:
        eval_set = load_eval_set(eval_set_path)
        expected_ids = [question["id"] for question in eval_set["questions"]]
    except EvalSetError as exc:
        violations.append(str(exc))
        expected_ids = []

    for field in ("generated_at", "base_url", "eval_set"):
        if not _is_non_empty_str(record.get(field)):
            violations.append(f"记录缺少 {field}")
    if not isinstance(record.get("environment"), dict) or not record["environment"]:
        violations.append("记录缺少 environment（非空对象）")
    documents = record.get("documents")
    if not isinstance(documents, list) or not documents:
        violations.append("记录缺少 documents（非空列表）")

    questions = record.get("questions")
    if not isinstance(questions, list):
        violations.append("记录缺少 questions 列表")
        questions = []
    if len(questions) != EXPECTED_QUESTION_COUNT:
        violations.append(
            f"questions 必须是 {EXPECTED_QUESTION_COUNT} 条，实际 {len(questions)}"
        )
    ids = [question.get("id") for question in questions if isinstance(question, dict)]
    if len(ids) != len(questions) or any(not _is_non_empty_str(qid) for qid in ids):
        violations.append("questions 含非对象或缺少 id 的条目")
    if len(set(ids)) != len(ids):
        violations.append("questions 的 id 不唯一")
    if expected_ids and set(ids) != set(expected_ids):
        violations.append("questions 的 id 与评测集不一致")

    required_score_keys = (
        "primary_rank",
        *(f"recall@{k}" for k in K_VALUES),
        "reciprocal_rank",
        "fact_coverage",
        "context_fact_coverage",
        "ordered_ok",
        "citation_evidence",
        "answer_ok",
        "failure_layer",
    )
    for question in questions:
        if not isinstance(question, dict):
            continue
        label = f"questions[{question.get('id', '?')}]"
        search = question.get("search")
        if not isinstance(search, dict) or not isinstance(search.get("hits"), list):
            violations.append(f"{label}.search.hits 缺失")
        answer = question.get("answer")
        if not isinstance(answer, dict) or not isinstance(answer.get("text"), str):
            violations.append(f"{label}.answer.text 缺失")
        scores = question.get("scores")
        if not isinstance(scores, dict):
            violations.append(f"{label}.scores 缺失")
            continue
        for key in required_score_keys:
            if key not in scores:
                violations.append(f"{label}.scores 缺少 {key}")

    metrics = record.get("metrics")
    if not isinstance(metrics, dict):
        violations.append("记录缺少 metrics")
    else:
        overall = metrics.get("overall")
        if not isinstance(overall, dict):
            violations.append("metrics.overall 缺失")
        else:
            for key in ("questions", *METRIC_KEYS):
                if key not in overall:
                    violations.append(f"metrics.overall 缺少 {key}")
        if not isinstance(metrics.get("by_category"), dict):
            violations.append("metrics.by_category 缺失")
    return violations
