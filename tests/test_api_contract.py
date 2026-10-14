"""Contract tests: lock the MVP API contract (project-b-spec.md contract table)."""

EXPECTED_ROUTES = {
    ("GET", "/health"),
    ("POST", "/api/documents"),
    ("GET", "/api/documents"),
    ("GET", "/api/documents/{doc_id}"),
    ("DELETE", "/api/documents/{doc_id}"),
    ("POST", "/api/search"),
    ("POST", "/api/answers"),
}

STUB_ENDPOINTS = [
    ("post", "/api/documents"),
    ("get", "/api/documents"),
    ("get", "/api/documents/some-id"),
    ("delete", "/api/documents/some-id"),
    ("post", "/api/search"),
    ("post", "/api/answers"),
]


FASTAPI_DEFAULT_PATHS = {"/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"}


def _registered_routes(application) -> set[tuple[str, str]]:
    """Walk app routes, recursing into _IncludedRouter (FastAPI >= 0.143)."""
    routes: set[tuple[str, str]] = set()
    for route in application.routes:
        if type(route).__name__ == "_IncludedRouter":
            prefix = route.include_context.prefix
            for sub in route.original_router.routes:
                for method in sub.methods:
                    if method != "HEAD":
                        routes.add((method, prefix + sub.path))
            continue
        for method in getattr(route, "methods", set()):
            if method != "HEAD" and route.path not in FASTAPI_DEFAULT_PATHS:
                routes.add((method, route.path))
    return routes


def test_route_set_matches_contract(application) -> None:
    assert _registered_routes(application) == EXPECTED_ROUTES


def test_stub_endpoints_return_501(client) -> None:
    for method, path in STUB_ENDPOINTS:
        resp = client.request(method, path)
        assert resp.status_code == 501, f"{method.upper()} {path} -> {resp.status_code}"
        assert resp.json() == {"detail": "Not implemented"}
