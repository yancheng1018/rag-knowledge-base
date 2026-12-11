"""公开只读实例冒烟（应用面，不做 Qdrant 直写检查）。

覆盖：health / documents 白名单 / search+answers 双作品隔离 / 写删 403 /
/docs + /openapi.json + /documents.html 404。

护栏：
- 默认且只允许 `http://127.0.0.1:8001`；写/删 403 探测前再次校验目标
- 红线 helper：空结果不算通过、文件名白名单、chunk_text 不含私轨关键词
- 双作品隔离：sanguo 查询带 corpus=default、xiyouji 查询带 corpus=xiyouji，
  结果文件名前缀不得串作品
- --private-keywords 可选；未提供则关键词项标「未核」；关键词原值不打印
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx

ALLOWED_HOST = "127.0.0.1"
ALLOWED_PORT = 8001
DEFAULT_BASE_URL = "http://127.0.0.1:8001"
PUBLIC_WHITELIST = (
    "sanguo.txt",
    "sanguo.pdf",
    "sanguo-entity-cards.md",
    "xiyouji.txt",
    "xiyouji.pdf",
)
KEYWORD_UNVERIFIED = "未核（未提供 --private-keywords）"


@dataclass(frozen=True)
class CorpusQuery:
    corpus: str
    query: str
    filename_prefix: str


CORPUS_QUERIES = (
    CorpusQuery(corpus="default", query="诸葛亮是谁", filename_prefix="sanguo"),
    CorpusQuery(corpus="xiyouji", query="孫悟空是誰", filename_prefix="xiyouji"),
)


class TargetError(ValueError):
    """目标地址不是公开只读实例（拒绝执行）。"""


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


def parse_private_keywords(raw: str | None) -> list[str]:
    if not raw:
        return []
    keywords: list[str] = []
    for token in raw.split(","):
        keyword = token.strip()
        if keyword and keyword not in keywords:
            keywords.append(keyword)
    return keywords


def check_filename_whitelist(
    filenames: list[str], whitelist: tuple[str, ...]
) -> list[str]:
    """返回不在白名单内的文件名（去重保序）。"""
    allowed = set(whitelist)
    violations: list[str] = []
    for name in filenames:
        if name not in allowed and name not in violations:
            violations.append(name)
    return violations


def check_filename_prefix(filenames: list[str], prefix: str) -> list[str]:
    """返回不以 prefix 开头的文件名（去重保序）——用于双作品隔离。"""
    violations: list[str] = []
    for name in filenames:
        if not name.startswith(prefix) and name not in violations:
            violations.append(name)
    return violations


def check_private_keywords(chunk_texts: list[str], private_keywords: list[str]) -> bool:
    """任一 chunk_text 命中任一关键词即 True（不返回/打印关键词原值）。"""
    return any(
        keyword and keyword in text
        for keyword in private_keywords
        for text in chunk_texts
    )


@dataclass
class RedlineResult:
    ok: bool
    violations: list[str]
    keyword_status: str

    def describe(self) -> str:
        parts = [f"关键词={self.keyword_status}"]
        if self.violations:
            parts.append("违规=" + "；".join(self.violations))
        return "；".join(parts)


def evaluate_redline(
    *,
    filenames: list[str],
    chunk_texts: list[str],
    whitelist: tuple[str, ...] = PUBLIC_WHITELIST,
    private_keywords: list[str] | None = None,
    require_non_empty: bool = True,
    required_prefix: str | None = None,
) -> RedlineResult:
    """红线判定：空结果、白名单外文件名、语料前缀越界、关键词命中任一即不通过。"""
    violations: list[str] = []
    if require_non_empty and not filenames:
        violations.append("结果为空")
    for name in check_filename_whitelist(filenames, whitelist):
        violations.append(f"文件名不在公开白名单: {name}")
    if required_prefix is not None:
        for name in check_filename_prefix(filenames, required_prefix):
            violations.append(f"文件名前缀不符 {required_prefix}: {name}")

    keyword_status = KEYWORD_UNVERIFIED
    if private_keywords:
        if chunk_texts:
            if check_private_keywords(chunk_texts, private_keywords):
                violations.append("chunk_text 命中私轨关键词")
                keyword_status = "已核（命中）"
            else:
                keyword_status = "已核（未命中）"
        else:
            keyword_status = "未核（无引用文本）"
    return RedlineResult(
        ok=not violations,
        violations=violations,
        keyword_status=keyword_status,
    )


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


def _dict_list(payload: object, key: str) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    raw = payload.get(key)
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def _search_check(
    client: httpx.Client,
    corpus_query: CorpusQuery,
    private_keywords: list[str],
) -> CheckResult:
    name = f"search[{corpus_query.corpus}]"
    try:
        resp = client.post(
            "/api/search",
            json={
                "query": corpus_query.query,
                "top_k": 5,
                "corpus": corpus_query.corpus,
            },
        )
        results = _dict_list(resp.json(), "results")
        redline = evaluate_redline(
            filenames=[str(item.get("filename", "")) for item in results],
            chunk_texts=[str(item.get("chunk_text", "")) for item in results],
            private_keywords=private_keywords,
            required_prefix=corpus_query.filename_prefix,
        )
        ok = resp.status_code == 200 and redline.ok
        return CheckResult(
            name,
            ok,
            f"HTTP {resp.status_code}; {len(results)} 条；{redline.describe()}",
        )
    except (httpx.HTTPError, ValueError) as exc:
        return CheckResult(name, False, f"请求失败: {exc}")


def _answers_check(
    client: httpx.Client,
    corpus_query: CorpusQuery,
    *,
    mode: str,
    private_keywords: list[str],
) -> CheckResult:
    name = f"answers-{mode}[{corpus_query.corpus}]"
    try:
        resp = client.post(
            "/api/answers",
            json={
                "query": corpus_query.query,
                "mode": mode,
                "corpus": corpus_query.corpus,
            },
        )
        payload = resp.json() if resp.status_code == 200 else {}
        answer = str(payload.get("answer", "")) if isinstance(payload, dict) else ""
        citations = _dict_list(payload, "citations")
        redline = evaluate_redline(
            filenames=[str(item.get("filename", "")) for item in citations],
            chunk_texts=[str(item.get("chunk_text", "")) for item in citations],
            private_keywords=private_keywords,
            require_non_empty=mode == "rag",
            required_prefix=corpus_query.filename_prefix,
        )
        ok = resp.status_code == 200 and bool(answer.strip()) and redline.ok
        return CheckResult(
            name,
            ok,
            f"HTTP {resp.status_code}; answer={'非空' if answer.strip() else '空'}; "
            f"{redline.describe()}",
        )
    except (httpx.HTTPError, ValueError) as exc:
        return CheckResult(name, False, f"请求失败: {exc}")


def run_smoke(
    *,
    base_url: str,
    private_keywords: list[str],
    timeout: float = 300.0,
) -> list[CheckResult]:
    base = validate_target_base_url(base_url)
    checks: list[CheckResult] = []
    doc_items: list[dict] = []
    timeout_config = httpx.Timeout(timeout, connect=10.0)

    with httpx.Client(base_url=base, timeout=timeout_config) as client:
        # 1. health
        try:
            resp = client.get("/health")
            ok = resp.status_code == 200 and resp.json() == {"status": "ok"}
            checks.append(CheckResult("health", ok, f"HTTP {resp.status_code}"))
        except (httpx.HTTPError, ValueError) as exc:
            checks.append(CheckResult("health", False, f"请求失败: {exc}"))

        # 2. documents 白名单
        try:
            resp = client.get("/api/documents")
            doc_items = _dict_list(resp.json(), "items")
            names = [str(item.get("filename", "")) for item in doc_items]
            redline = evaluate_redline(
                filenames=names,
                chunk_texts=[],
                private_keywords=None,
            )
            ok = resp.status_code == 200 and redline.ok
            checks.append(
                CheckResult(
                    "documents",
                    ok,
                    f"HTTP {resp.status_code}; {len(doc_items)} 个文档；{redline.describe()}",
                )
            )
        except (httpx.HTTPError, ValueError) as exc:
            checks.append(CheckResult("documents", False, f"请求失败: {exc}"))

        # 3-8. search / answers(rag+agent)：两作品各带 corpus，断言文件名前缀不串
        for corpus_query in CORPUS_QUERIES:
            checks.append(_search_check(client, corpus_query, private_keywords))
            checks.append(
                _answers_check(
                    client,
                    corpus_query,
                    mode="rag",
                    private_keywords=private_keywords,
                )
            )
            checks.append(
                _answers_check(
                    client,
                    corpus_query,
                    mode="agent",
                    private_keywords=private_keywords,
                )
            )

        # 9. 写 403（探测前再次校验目标，防误写）
        try:
            validate_target_base_url(base)
            resp = client.post(
                "/api/documents",
                files={"file": ("smoke-probe.txt", b"smoke probe", "text/plain")},
            )
            checks.append(
                CheckResult(
                    "write-403", resp.status_code == 403, f"HTTP {resp.status_code}"
                )
            )
        except ValueError as exc:
            checks.append(
                CheckResult("write-403", False, f"目标校验失败，拒绝写入探测: {exc}")
            )
        except httpx.HTTPError as exc:
            checks.append(CheckResult("write-403", False, f"请求失败: {exc}"))

        # 10. 删 403（同样先校验目标）
        try:
            validate_target_base_url(base)
            if not doc_items:
                checks.append(CheckResult("delete-403", False, "无文档可删，无法探测"))
            else:
                doc_id = str(doc_items[0].get("doc_id", ""))
                resp = client.delete(f"/api/documents/{doc_id}")
                checks.append(
                    CheckResult(
                        "delete-403",
                        resp.status_code == 403,
                        f"HTTP {resp.status_code}",
                    )
                )
        except ValueError as exc:
            checks.append(
                CheckResult("delete-403", False, f"目标校验失败，拒绝删除探测: {exc}")
            )
        except httpx.HTTPError as exc:
            checks.append(CheckResult("delete-403", False, f"请求失败: {exc}"))

        # 11. 文档/页面关闭
        for path in ("/docs", "/redoc", "/openapi.json", "/documents.html"):
            try:
                resp = client.get(path)
                checks.append(
                    CheckResult(
                        f"closed {path}",
                        resp.status_code == 404,
                        f"HTTP {resp.status_code}",
                    )
                )
            except httpx.HTTPError as exc:
                checks.append(CheckResult(f"closed {path}", False, f"请求失败: {exc}"))

    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="公开只读实例冒烟（应用面）")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument(
        "--private-keywords",
        default=None,
        help="逗号分隔私轨关键词；不给则关键词项标「未核」。原值不打印。",
    )
    parser.add_argument("--timeout", type=float, default=300.0)
    args = parser.parse_args(argv)

    try:
        checks = run_smoke(
            base_url=args.base_url,
            private_keywords=parse_private_keywords(args.private_keywords),
            timeout=args.timeout,
        )
    except TargetError as exc:
        print(f"错误: {exc}")
        return 1

    for check in checks:
        mark = "PASS" if check.ok else "FAIL"
        print(f"[{mark}] {check.name}: {check.detail}")

    passed = sum(1 for check in checks if check.ok)
    status = "pass" if passed == len(checks) else "fail"
    print(f"RESULT: {status} ({passed}/{len(checks)})")
    return 0 if status == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
