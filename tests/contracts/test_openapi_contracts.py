"""OpenAPI 3.1 contract parity, RFC 9457 Problem Details, & root probe tests."""

from __future__ import annotations

from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from sentinel.api.app import create_app
from sentinel.shared.config import get_settings


def test_openapi_spec_routes_match_fastapi_runtime() -> None:
    spec_path = Path("docs/contracts/openapi.yaml")
    contract = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    app = create_app(get_settings())
    runtime = app.openapi()

    contract_ops: set[tuple[str, str]] = set()
    for path, methods in contract["paths"].items():
        for m in methods:
            if m.lower() in {"get", "post", "put", "patch", "delete"}:
                contract_ops.add((path, m.lower()))

    runtime_ops: set[tuple[str, str]] = set()
    for path, methods in runtime["paths"].items():
        for m in methods:
            if m.lower() in {"get", "post", "put", "patch", "delete"}:
                runtime_ops.add((path, m.lower()))

    missing = contract_ops - runtime_ops
    assert not missing, f"Runtime OpenAPI missing contract operations: {missing}"


def test_health_readyz_and_rfc9457_problem_details(api_client: TestClient) -> None:
    hz = api_client.get("/healthz")
    assert hz.status_code == 200
    assert hz.json()["status"] == "ok"

    rz = api_client.get("/readyz")
    assert rz.status_code == 200
    assert rz.json()["checks"]["postgres"] == "ready"

    unauth = api_client.get("/api/v1/calls")
    assert unauth.status_code == 401
    assert unauth.headers["content-type"].startswith("application/problem+json")
    body = unauth.json()
    for field in ("type", "title", "status", "detail", "instance", "trace_id"):
        assert field in body
