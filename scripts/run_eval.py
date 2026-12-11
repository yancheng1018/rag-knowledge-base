"""eval-10q 只读评测 CLI：对公开只读实例跑 10 题检索 + rag 答案并落记录。

- 目标仅限 loopback（127.0.0.1 / localhost / ::1），防误打私轨或外网。
- 只发只读请求：GET /health、GET /api/documents、POST /api/search、
  POST /api/answers(mode=rag)；不 POST/DELETE 文档。
- preflight 校验 required_docs 在库（默认三国三件套）；--corpus 提供时同时校验
  这些文档的 corpus 标签等于该值；不满足即失败退出。
- --required-docs 显式提供时，search 命中/answers 引用中的文件名只要有一个不在
  清单内即失败（多作品隔离断言）。
- 逐题顺序执行，任一题非 200 立即失败（fail fast），不跳过、不重试到通过。
- 产物：Markdown 记录（--out）与原始 JSON（--raw-out，默认 data/eval/，gitignore）。
- --verify 校验现有记录/原始 JSON：hash 与评测集一致、10 题、指标齐全。
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from eval_metrics import (
    EvalSetError,
    aggregate,
    build_question_record,
    load_eval_set,
    render_markdown,
    sha256_file,
    verify_record,
)

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_EVAL_SET = "corpus/eval/sanguo-10q.json"
DEFAULT_OUT = "docs/context/eval-record-sanguo-10q.md"
DEFAULT_RAW_OUT = "data/eval/sanguo-10q.json"
LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")
REQUIRED_DOCS = ("sanguo.txt", "sanguo.pdf", "sanguo-entity-cards.md")


class TargetError(ValueError):
    """目标地址不是 loopback（拒绝执行）。"""


class EvalError(RuntimeError):
    """评测执行失败（预检/HTTP/响应结构）。"""


def parse_required_docs(raw: str | None) -> tuple[str, ...]:
    """解析 --required-docs（逗号分隔）；缺省沿用 REQUIRED_DOCS。"""
    if raw is None:
        return REQUIRED_DOCS
    names = tuple(part.strip() for part in raw.split(",") if part.strip())
    if not names:
        raise ValueError("--required-docs 不能为空（逗号分隔的文件名）")
    return names


def validate_base_url(base_url: str) -> str:
    """只允许 http://<loopback>:<port>；返回规范化地址。"""
    parts = urlsplit(base_url)
    try:
        host = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise TargetError(f"目标端口非法：{base_url}") from exc
    if parts.scheme != "http":
        raise TargetError(f"只允许 http + loopback，收到：{base_url}")
    if host not in LOOPBACK_HOSTS:
        raise TargetError(f"只允许 loopback 目标，收到：{base_url}")
    if port is None:
        raise TargetError(f"目标地址必须显式带端口：{base_url}")
    if parts.username is not None or parts.password is not None:
        raise TargetError("目标地址不得带用户信息")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise TargetError(f"目标地址不得带路径/查询串：{base_url}")
    display_host = f"[{host}]" if ":" in host else host
    return f"http://{display_host}:{port}"


def collect_environment() -> dict:
    """客户端侧环境快照（模型名/分块参数/平台），不含任何密钥。"""
    from app.config import settings

    return {
        "platform": platform.platform(),
        "python": sys.version.split()[0],
        "embedding_model": settings.embedding_model,
        "generation_model": settings.generation_model,
        "generation_timeout_seconds": settings.generation_timeout_seconds,
        "rerank_enabled": settings.rerank_enabled,
        "rerank_model": settings.rerank_model,
        "chunk_size": settings.chunk_size,
        "chunk_overlap": settings.chunk_overlap,
        "retrieval_candidates": settings.retrieval_candidates,
        "alias_table_path": settings.alias_table_path,
    }


def _request_json(
    client: httpx.Client, method: str, path: str, *, label: str, json_body=None
) -> dict:
    try:
        response = client.request(method, path, json=json_body)
    except httpx.HTTPError as exc:
        raise EvalError(f"{label} {method} {path} 请求失败：{exc}") from exc
    if response.status_code != 200:
        raise EvalError(
            f"{label} {method} {path} 返回 HTTP {response.status_code}："
            f"{response.text[:200]}"
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise EvalError(f"{label} {method} {path} 响应不是 JSON") from exc
    if not isinstance(payload, dict):
        raise EvalError(f"{label} {method} {path} 响应顶层不是对象")
    return payload


def _preflight(
    client: httpx.Client,
    *,
    required_docs: tuple[str, ...],
    corpus: str | None,
) -> list[dict]:
    health = _request_json(client, "GET", "/health", label="preflight")
    if health.get("status") != "ok":
        raise EvalError(f"preflight /health 状态异常：{health!r}")
    documents_payload = _request_json(
        client, "GET", "/api/documents", label="preflight"
    )
    items = documents_payload.get("items")
    if not isinstance(items, list):
        raise EvalError("preflight /api/documents 响应缺少 items 列表")
    by_name = {
        item.get("filename"): item
        for item in items
        if isinstance(item, dict) and item.get("filename") in required_docs
    }
    missing = [name for name in required_docs if name not in by_name]
    if missing:
        raise EvalError("preflight 缺少 required_docs：" + "、".join(missing))
    if corpus is not None:
        mismatched = [
            f"{name}（corpus={by_name[name].get('corpus')!r}）"
            for name in required_docs
            if by_name[name].get("corpus") != corpus
        ]
        if mismatched:
            raise EvalError(
                f"preflight required_docs 的 corpus 标签不等于 {corpus}："
                + "、".join(mismatched)
            )
    return [
        {
            "filename": item.get("filename"),
            "chunk_count": item.get("chunk_count"),
            "total_chars": item.get("total_chars"),
            "corpus": item.get("corpus"),
        }
        for item in items
        if isinstance(item, dict) and item.get("filename") in required_docs
    ]


def _ensure_within_required(
    label: str,
    source: str,
    filenames: list,
    required_docs: tuple[str, ...] | None,
) -> None:
    """显式提供 required_docs 时，命中/引用文件名越界即失败。"""
    if required_docs is None:
        return
    allowed = set(required_docs)
    offending = sorted({str(name) for name in filenames if name not in allowed})
    if offending:
        raise EvalError(
            f"{label} {source} 命中 required_docs 之外的文件：" + "、".join(offending)
        )


def _question_result(
    client: httpx.Client,
    question: dict,
    *,
    top_k: int,
    answer_top_k: int,
    corpus: str | None = None,
    required_docs: tuple[str, ...] | None = None,
) -> dict:
    label = f"[{question['id']}]"
    search_body = {"query": question["query"], "top_k": top_k}
    answer_body = {
        "query": question["query"],
        "top_k": answer_top_k,
        "mode": "rag",
    }
    if corpus is not None:
        search_body["corpus"] = corpus
        answer_body["corpus"] = corpus
    search_payload = _request_json(
        client,
        "POST",
        "/api/search",
        label=label,
        json_body=search_body,
    )
    hits = search_payload.get("results")
    if not isinstance(hits, list):
        raise EvalError(f"{label} /api/search 响应缺少 results 列表")
    _ensure_within_required(
        label,
        "/api/search results",
        [hit.get("filename") for hit in hits if isinstance(hit, dict)],
        required_docs,
    )
    answer_payload = _request_json(
        client,
        "POST",
        "/api/answers",
        label=label,
        json_body=answer_body,
    )
    if not isinstance(answer_payload.get("answer"), str) or not isinstance(
        answer_payload.get("citations"), list
    ):
        raise EvalError(f"{label} /api/answers 响应缺少 answer/citations")
    _ensure_within_required(
        label,
        "/api/answers citations",
        [
            citation.get("filename")
            for citation in answer_payload["citations"]
            if isinstance(citation, dict)
        ],
        required_docs,
    )
    return build_question_record(question, hits, answer_payload)


def build_reproduce_command(
    *,
    base_url: str,
    eval_set: str,
    out: str,
    raw_out: str,
    top_k: int,
    answer_top_k: int,
    timeout: float,
    corpus: str | None = None,
    required_docs: tuple[str, ...] | None = None,
) -> str:
    command = (
        "uv run python scripts/run_eval.py "
        f"--base-url {base_url} --eval-set {Path(eval_set).as_posix()} "
        f"--out {Path(out).as_posix()} --raw-out {Path(raw_out).as_posix()} "
        f"--top-k {top_k} --answer-top-k {answer_top_k} --timeout {timeout:g}"
    )
    if corpus is not None:
        command += f" --corpus {corpus}"
    if required_docs is not None:
        command += f" --required-docs {','.join(required_docs)}"
    return command


def collect_eval(
    *,
    base_url: str,
    eval_set_path: str,
    eval_set: dict,
    top_k: int,
    answer_top_k: int,
    timeout: float,
    reproduce_command: str,
    corpus: str | None = None,
    required_docs: tuple[str, ...] = REQUIRED_DOCS,
    boundary_docs: tuple[str, ...] | None = None,
) -> dict:
    timeout_config = httpx.Timeout(timeout, connect=10.0)
    with httpx.Client(base_url=base_url, timeout=timeout_config) as client:
        documents = _preflight(client, required_docs=required_docs, corpus=corpus)
        question_records = [
            _question_result(
                client,
                question,
                top_k=top_k,
                answer_top_k=answer_top_k,
                corpus=corpus,
                required_docs=boundary_docs,
            )
            for question in eval_set["questions"]
        ]
    return {
        "eval_set": Path(eval_set_path).as_posix(),
        "eval_set_sha256": sha256_file(eval_set_path),
        "generated_at": datetime.now(UTC).isoformat(),
        "base_url": base_url,
        "reproduce_command": reproduce_command,
        "environment": collect_environment(),
        "documents": documents,
        "questions": question_records,
        "metrics": aggregate([record["scores"] for record in question_records]),
    }


def _write_outputs(record: dict, out: str, raw_out: str) -> None:
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_markdown(record), encoding="utf-8")
    raw_path = Path(raw_out)
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _verify(args: argparse.Namespace) -> int:
    violations: list[str] = []
    record_path = Path(args.out)
    raw_path = Path(args.raw_out)
    if not record_path.is_file():
        violations.append(f"记录不存在：{record_path}")
    if not raw_path.is_file():
        violations.append(f"原始 JSON 不存在：{raw_path}")
    if violations:
        for violation in violations:
            print(f"[verify] {violation}", file=sys.stderr)
        return 1
    try:
        record = json.loads(raw_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        violations.append(f"原始 JSON 读取失败：{raw_path}（{exc}）")
        record = None
    if record is not None:
        violations.extend(verify_record(record, eval_set_path=args.eval_set))
        markdown = record_path.read_text(encoding="utf-8")
        stored_hash = record.get("eval_set_sha256")
        if stored_hash and stored_hash not in markdown:
            violations.append("Markdown 记录未包含 eval_set_sha256")
    if violations:
        for violation in violations:
            print(f"[verify] {violation}", file=sys.stderr)
        return 1
    print(f"[verify] 通过：{raw_path}（hash 一致、10 题、指标齐全）")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="eval-10q 只读评测（loopback 公开实例）"
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--eval-set", default=DEFAULT_EVAL_SET)
    parser.add_argument("--out", default=DEFAULT_OUT)
    parser.add_argument("--raw-out", default=DEFAULT_RAW_OUT)
    parser.add_argument("--top-k", type=int, default=10)
    parser.add_argument("--answer-top-k", type=int, default=5)
    parser.add_argument("--timeout", type=float, default=180.0)
    parser.add_argument(
        "--corpus",
        default=None,
        help="按作品标签过滤检索/问答；缺省不传 corpus、不校验标签",
    )
    parser.add_argument(
        "--required-docs",
        default=None,
        help=(
            "逗号分隔的必需文件名（默认三国三件套）；显式提供时，"
            "命中/引用文件名越界即失败"
        ),
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="只校验现有记录/原始 JSON，不发起评测请求",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        base_url = validate_base_url(args.base_url)
    except TargetError as exc:
        print(f"[eval] {exc}", file=sys.stderr)
        return 2
    if args.top_k < 1 or args.answer_top_k < 1 or args.timeout <= 0:
        print(
            "[eval] --top-k/--answer-top-k 必须 ≥1，--timeout 必须 >0",
            file=sys.stderr,
        )
        return 2
    corpus = args.corpus.strip() if args.corpus is not None else None
    if corpus is not None and not corpus:
        print("[eval] --corpus 不能为空", file=sys.stderr)
        return 2
    try:
        required_docs = parse_required_docs(args.required_docs)
    except ValueError as exc:
        print(f"[eval] {exc}", file=sys.stderr)
        return 2
    # 越界断言只在显式提供 --required-docs 时启用，缺省三国行为不变
    boundary_docs = required_docs if args.required_docs is not None else None
    try:
        eval_set = load_eval_set(args.eval_set)
    except EvalSetError as exc:
        print(f"[eval] {exc}", file=sys.stderr)
        return 2

    if args.verify:
        return _verify(args)

    command = build_reproduce_command(
        base_url=base_url,
        eval_set=args.eval_set,
        out=args.out,
        raw_out=args.raw_out,
        top_k=args.top_k,
        answer_top_k=args.answer_top_k,
        timeout=args.timeout,
        corpus=corpus,
        required_docs=boundary_docs,
    )
    try:
        record = collect_eval(
            base_url=base_url,
            eval_set_path=args.eval_set,
            eval_set=eval_set,
            top_k=args.top_k,
            answer_top_k=args.answer_top_k,
            timeout=args.timeout,
            reproduce_command=command,
            corpus=corpus,
            required_docs=required_docs,
            boundary_docs=boundary_docs,
        )
    except EvalError as exc:
        print(f"[eval] 失败（未跳过、未重试）：{exc}", file=sys.stderr)
        return 1

    _write_outputs(record, args.out, args.raw_out)
    overall = record["metrics"]["overall"]
    print(
        f"[eval] 完成 {overall['questions']} 题；"
        f"recall@5={overall['recall@5']:.3f} "
        f"mrr@10={overall['mrr@10']:.3f} "
        f"answer_ok={overall['answer_ok_rate']:.3f}；"
        f"记录 {args.out}，原始 JSON {args.raw_out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
