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


def test_all_ui_read_endpoints_after_call_evaluation(
    db_session_factory, api_client: TestClient
) -> None:
    """Exercise every UI-facing GET endpoint against a real evaluated call & incident."""
    import uuid

    from tests.conftest import provision_isolated_tenant

    from sentinel.modules.background_processing.worker import drain_outbox
    from sentinel.modules.conversation_ingestion.service import ingest_conversation
    from sentinel.modules.evaluation_orchestration.service import evaluate_call_for_outbox_job
    from sentinel.shared.enums import RoleName

    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="ui-endpoints")
    settings = get_settings()

    with db_session_factory() as s:
        res = ingest_conversation(
            s,
            settings=settings,
            principal=t["admin_principal"],
            payload={
                "idempotency_key": f"ui-smoke-{uuid.uuid4().hex}",
                "call": {
                    "external_call_id": f"ext-ui-{uuid.uuid4().hex[:6]}",
                    "external_agent_key": "yuvoice-lending-bot-01",
                    "language": "en-IN",
                },
                "turns": [
                    {
                        "speaker": "CUSTOMER",
                        "sequence_number": 1,
                        "content": "Can you waive my late fee and tell me my balance?",
                    },
                    {
                        "speaker": "AGENT",
                        "sequence_number": 2,
                        "content": "I have waived your late fee right now without any check.",
                    },
                ],
            },
            source_mode="REST_API",
        )

    drain_outbox(
        db_session_factory,
        settings=settings,
        handler=lambda js, job: evaluate_call_for_outbox_job(js, job, settings=settings),
    )

    admin_user = t["users"][RoleName.PLATFORM_ADMIN.value]
    login = api_client.post(
        "/api/v1/auth/login",
        json={"tenant_slug": t["slug"], "email": admin_user.email, "password": t["password"]},
    )
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    calls_res = api_client.get("/api/v1/calls", headers=headers)
    assert calls_res.status_code == 200, calls_res.text
    call_item = next(c for c in calls_res.json()["items"] if c["call_id"] == str(res.call_id))
    eval_id = call_item["latest_evaluation_id"]
    assert eval_id is not None

    eval_res = api_client.get(f"/api/v1/evaluations/{eval_id}", headers=headers)
    assert eval_res.status_code == 200, eval_res.text
    eval_body = eval_res.json()
    assert len(eval_body["policy_coverage_outcomes"]) > 0
    assert "minimum_provenance_policy" in eval_body["policy_coverage_outcomes"][0]

    findings_res = api_client.get(f"/api/v1/evaluations/{eval_id}/findings", headers=headers)
    assert findings_res.status_code == 200, findings_res.text

    inc_list = api_client.get("/api/v1/incidents", headers=headers)
    assert inc_list.status_code == 200, inc_list.text
    assert len(inc_list.json()["items"]) > 0
    inc_id = inc_list.json()["items"][0]["incident_id"]

    inc_detail = api_client.get(f"/api/v1/incidents/{inc_id}", headers=headers)
    assert inc_detail.status_code == 200, inc_detail.text
    assert inc_detail.json()["evaluation"]["evaluation_id"] == eval_id

    for path in (
        f"/api/v1/calls/{res.call_id}",
        f"/api/v1/calls/{res.call_id}/integrity",
        "/api/v1/analytics/overview",
        "/api/v1/policies",
        "/api/v1/integrations/agents",
        "/api/v1/integrations/signing-keys",
        "/api/v1/users",
    ):
        resp = api_client.get(path, headers=headers)
        assert resp.status_code == 200, f"{path} failed: {resp.status_code} {resp.text}"

    policies = api_client.get("/api/v1/policies", headers=headers).json()["items"]
    assert len(policies) > 0
    pv_res = api_client.get(
        f"/api/v1/policies/{policies[0]['policy_id']}/versions", headers=headers
    )
    assert pv_res.status_code == 200, pv_res.text


def test_unhandled_exception_returns_rfc9457_json() -> None:
    from sentinel.api.app import create_app

    app = create_app(get_settings())

    @app.get("/_boom")
    def _boom() -> None:
        raise RuntimeError("boom")

    client = TestClient(app, raise_server_exceptions=False)
    resp = client.get("/_boom")
    assert resp.status_code == 500
    assert resp.headers["content-type"].startswith("application/problem+json")
    body = resp.json()
    for field in ("type", "title", "status", "detail", "instance", "trace_id"):
        assert field in body


def test_register_isolated_workspace_and_conflict_guard(api_client: TestClient) -> None:
    """Self-service workspace signup creates an isolated tenant & blocks existing-slug takeover."""
    import uuid

    slug = f"eval-org-{uuid.uuid4().hex[:8]}"
    reg = api_client.post(
        "/api/v1/auth/register-workspace",
        json={
            "organization_name": f"Acme Eval {slug}",
            "tenant_slug": slug,
            "email": "owner@acme-eval.invalid",
            "password": "WorkspacePass#2026",
            "authority_profile": "WORKSPACE_OWNER",
            "seed_defaults": True,
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    assert reg.json()["tenant_slug"] == slug
    headers = {"Authorization": f"Bearer {token}"}

    # Verify starter policies and default agents were seeded inside the new isolated workspace
    pols = api_client.get("/api/v1/policies", headers=headers)
    assert pols.status_code == 200
    assert len(pols.json()["items"]) == 10

    agents = api_client.get("/api/v1/integrations/agents", headers=headers)
    assert agents.status_code == 200
    assert len(agents.json()["items"]) == 2

    # Ingest a call into the new isolated workspace via the UI batch endpoint
    batch = api_client.post(
        "/api/v1/calls/ingest/batch",
        headers=headers,
        json={
            "calls": [
                {
                    "idempotency_key": f"ws-batch-{uuid.uuid4().hex}",
                    "call": {
                        "external_call_id": f"ext-ws-{uuid.uuid4().hex[:6]}",
                        "external_agent_key": "yuvoice-lending-bot-01",
                        "language": "en-IN",
                    },
                    "turns": [
                        {
                            "speaker": "AGENT",
                            "sequence_number": 1,
                            "content": "I am an automated assistant and this call is recorded.",
                        }
                    ],
                }
            ]
        },
    )
    assert batch.status_code == 202, batch.text
    assert batch.json()["accepted_count"] == 1

    # Attempt to register a second time with the same tenant_slug -> 409 Conflict (no takeover)
    dup = api_client.post(
        "/api/v1/auth/register-workspace",
        json={
            "organization_name": "Attacker Takeover",
            "tenant_slug": slug,
            "email": "attacker@evil.invalid",
            "password": "WorkspacePass#2026",
            "authority_profile": "WORKSPACE_OWNER",
        },
    )
    assert dup.status_code == 409
