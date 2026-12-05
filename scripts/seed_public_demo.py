"""公开 demo 种子脚本（HTTP API，不直连 Qdrant）。

- 仅允许 `http://127.0.0.1:8001`（防误写私轨实例）
- 上传 corpus 三格式：sanguo.txt / sanguo.pdf / sanguo-entity-cards.md
- 目标已有文档且未给 --reset → 拒绝；--reset 必须同时给 --confirm-reset
- reset 先列出并逐个 DELETE，再重新 seed
- 记录每个文件耗时 / chunk_count / 按 --embedding-batch-size 估算的 embedding 批次数
- 最后 GET /api/documents 断言恰好 3 个文档且文件名符合预期
"""

from __future__ import annotations

import argparse
import math
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import httpx

ALLOWED_HOST = "127.0.0.1"
ALLOWED_PORT = 8001
DEFAULT_BASE_URL = "http://127.0.0.1:8001"
EXPECTED_FILENAMES = (
    "sanguo.txt",
    "sanguo.pdf",
    "sanguo-entity-cards.md",
)
CONTENT_TYPES = {
    ".txt": "text/plain",
    ".md": "text/plain",
    ".pdf": "application/pdf",
}


class TargetError(ValueError):
    """目标地址/重置前置条件不满足（拒绝执行）。"""


def validate_target_base_url(base_url: str) -> str:
    """只允许 http://127.0.0.1:8001（规范化后返回）。"""
    parts = urlsplit(base_url)
    try:
        port = parts.port
    except ValueError as exc:
        raise TargetError(f"目标端口非法: {base_url}") from exc
    if parts.scheme != "http":
        raise TargetError(f"只允许 http://127.0.0.1:8001，收到: {base_url}")
    if parts.hostname != ALLOWED_HOST or port != ALLOWED_PORT:
        raise TargetError(f"只允许 {ALLOWED_HOST}:{ALLOWED_PORT}，收到: {base_url}")
    if parts.username is not None or parts.password is not None:
        raise TargetError("目标地址不得带用户信息")
    if parts.path not in ("", "/") or parts.query or parts.fragment:
        raise TargetError(f"目标地址不得带路径/查询串: {base_url}")
    return DEFAULT_BASE_URL


def validate_reset_consent(reset: bool, confirm_reset: bool) -> None:
    """--reset 必须显式配 --confirm-reset。"""
    if reset and not confirm_reset:
        raise TargetError("--reset 必须同时给出 --confirm-reset")


def estimate_embedding_batches(chunk_count: int, batch_size: int) -> int:
    if batch_size < 1:
        raise ValueError("batch_size 必须 >= 1")
    if chunk_count <= 0:
        return 0
    return math.ceil(chunk_count / batch_size)


def seed_result_violations(
    items: list[dict], expected_filenames: tuple[str, ...]
) -> list[str]:
    """最终 GET 结果校验：数量与文件名集合必须与预期一致。"""
    violations: list[str] = []
    names = [str(item.get("filename", "")) for item in items]
    if len(items) != len(expected_filenames):
        violations.append(
            f"文档数量不符：期望 {len(expected_filenames)}，实际 {len(items)}"
        )
    missing = [name for name in expected_filenames if name not in names]
    if missing:
        violations.append("缺少文档：" + "、".join(missing))
    unexpected = [name for name in names if name not in expected_filenames]
    if unexpected:
        violations.append("多余文档：" + "、".join(unexpected))
    return violations


@dataclass
class FileSeedResult:
    filename: str
    duration_seconds: float
    chunk_count: int
    estimated_batches: int


def _list_documents(client: httpx.Client) -> list[dict]:
    resp = client.get("/api/documents")
    if resp.status_code != 200:
        raise TargetError(f"GET /api/documents 失败: HTTP {resp.status_code}")
    payload = resp.json()
    items = payload.get("items") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise TargetError("GET /api/documents 响应缺少 items 列表")
    return items


def run_seed(
    *,
    base_url: str,
    corpus_dir: Path,
    batch_size: int,
    reset: bool,
    confirm_reset: bool,
    timeout: float = 900.0,
) -> list[FileSeedResult]:
    base = validate_target_base_url(base_url)
    validate_reset_consent(reset, confirm_reset)

    missing = [name for name in EXPECTED_FILENAMES if not (corpus_dir / name).is_file()]
    if missing:
        raise TargetError("语料缺失：" + "、".join(missing))

    with httpx.Client(base_url=base, timeout=timeout) as client:
        items = _list_documents(client)
        if items and not reset:
            raise TargetError(
                f"目标已有 {len(items)} 个文档；如需重置请加 --reset --confirm-reset"
            )
        if items and reset:
            print(f"重置：列出并逐个删除 {len(items)} 个已有文档")
            for item in items:
                doc_id = item.get("doc_id", "")
                resp = client.delete(f"/api/documents/{doc_id}")
                if resp.status_code != 204:
                    raise TargetError(f"删除 {doc_id} 失败: HTTP {resp.status_code}")
            if _list_documents(client):
                raise TargetError("重置后仍有文档残留")

        results: list[FileSeedResult] = []
        for name in EXPECTED_FILENAMES:
            path = corpus_dir / name
            content = path.read_bytes()
            content_type = CONTENT_TYPES.get(path.suffix.lower(), "text/plain")
            started = time.perf_counter()
            resp = client.post(
                "/api/documents",
                files={"file": (name, content, content_type)},
            )
            duration = time.perf_counter() - started
            if resp.status_code != 201:
                raise TargetError(
                    f"上传 {name} 失败: HTTP {resp.status_code} {resp.text[:200]}"
                )
            record = resp.json()
            chunk_count = int(record.get("chunk_count", 0))
            if chunk_count <= 0:
                raise TargetError(f"上传 {name} 返回 chunk_count={chunk_count}")
            results.append(
                FileSeedResult(
                    filename=name,
                    duration_seconds=duration,
                    chunk_count=chunk_count,
                    estimated_batches=estimate_embedding_batches(
                        chunk_count, batch_size
                    ),
                )
            )

        violations = seed_result_violations(_list_documents(client), EXPECTED_FILENAMES)
        if violations:
            raise TargetError("最终校验失败：" + "；".join(violations))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="公开只读实例 seed（HTTP API）")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--corpus-dir", default=str(Path("corpus")))
    parser.add_argument("--embedding-batch-size", type=int, default=32)
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--confirm-reset", action="store_true")
    parser.add_argument("--timeout", type=float, default=900.0)
    args = parser.parse_args(argv)

    try:
        results = run_seed(
            base_url=args.base_url,
            corpus_dir=Path(args.corpus_dir),
            batch_size=args.embedding_batch_size,
            reset=args.reset,
            confirm_reset=args.confirm_reset,
            timeout=args.timeout,
        )
    except TargetError as exc:
        print(f"错误: {exc}")
        return 1
    except httpx.HTTPError as exc:
        print(f"错误: HTTP 请求失败: {exc}")
        return 1

    for result in results:
        print(
            f"- {result.filename}: {result.duration_seconds:.2f}s "
            f"chunk_count={result.chunk_count} "
            f"est_batches={result.estimated_batches}"
        )
    print(f"RESULT: docs={len(results)} seeded at {DEFAULT_BASE_URL}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
