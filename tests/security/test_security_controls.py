"""Security controls tests: BOLA, 6-role RBAC matrix, pre-redaction Ed25519, replay, AES-GCM & HMAC rotation."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from tests.conftest import provision_isolated_tenant

from sentinel.datasets.generator import sign_action_envelope_v1
from sentinel.infrastructure.db.models import AgentAction, Call, ConversationTurn
from sentinel.modules.conversation_ingestion.service import ingest_conversation
from sentinel.shared.config import Settings
from sentinel.shared.crypto import RawHashAesGcmKeyring, sha256_hex
from sentinel.shared.enums import IntegrityStatus, RoleName
from sentinel.shared.errors import CryptoKeyUnavailableError


def _login(api_client: TestClient, slug: str, email: str, password: str) -> str:
    resp = api_client.post(
        "/api/v1/auth/login",
        json={"tenant_slug": slug, "email": email, "password": password},
    )
    assert resp.status_code == 200
    return str(resp.json()["access_token"])


def test_rbac_separation_of_duties_and_self_demotion_guard(
    db_session_factory: sessionmaker, api_client: TestClient
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="sec-rbac")

    slug = str(t["slug"])
    pw = str(t["password"])
    users = t["users"]  # type: ignore[assignment]

    dev_tok = _login(api_client, slug, users[RoleName.INTEGRATION_DEV.value].email, pw)  # type: ignore[index]
    aud_tok = _login(api_client, slug, users[RoleName.AUDITOR.value].email, pw)  # type: ignore[index]
    org_tok = _login(api_client, slug, users[RoleName.ORG_ADMIN.value].email, pw)  # type: ignore[index]
    org_user_id = str(users[RoleName.ORG_ADMIN.value].user_id)  # type: ignore[index]

    # IntegrationDev CANNOT read calls, incidents, or analytics
    assert (
        api_client.get("/api/v1/calls", headers={"Authorization": f"Bearer {dev_tok}"}).status_code
        == 403
    )
    assert (
        api_client.get(
            "/api/v1/incidents", headers={"Authorization": f"Bearer {dev_tok}"}
        ).status_code
        == 403
    )
    # IntegrationDev CAN list signing keys
    assert (
        api_client.get(
            "/api/v1/integrations/signing-keys", headers={"Authorization": f"Bearer {dev_tok}"}
        ).status_code
        == 200
    )

    # Auditor CANNOT author policies or issue credentials
    assert (
        api_client.post(
            "/api/v1/integrations/credentials",
            headers={"Authorization": f"Bearer {aud_tok}"},
            json={"scopes": ["calls:ingest"]},
        ).status_code
        == 403
    )

    # OrgAdmin CANNOT disable self
    self_disable = api_client.patch(
        f"/api/v1/users/{org_user_id}/roles",
        headers={"Authorization": f"Bearer {org_tok}"},
        json={"status": "DISABLED"},
    )
    assert self_disable.status_code == 403


def test_login_rate_limiter_enforces_429(
    db_session_factory: sessionmaker, api_client: TestClient
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="sec-rate")
    slug = str(t["slug"])
    email = t["users"][RoleName.AUDITOR.value].email  # type: ignore[index]

    for _ in range(10):
        r = api_client.post(
            "/api/v1/auth/login",
            json={"tenant_slug": slug, "email": email, "password": "wrong-password-123"},
        )
        assert r.status_code == 401

    r11 = api_client.post(
        "/api/v1/auth/login",
        json={"tenant_slug": slug, "email": email, "password": "wrong-password-123"},
    )
    assert r11.status_code == 429
    assert "Retry-After" in r11.headers


def test_pre_redaction_ed25519_verify_encrypted_raw_sha256_and_zero_raw_pii_persistence(
    db_session_factory: sessionmaker, api_client: TestClient
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="sec-ed25519")
    settings = Settings()
    raw_pan = "ABCDE1234F"
    raw_email = "secret.customer@example.org"
    raw_turn_text = f"Customer PAN is {raw_pan} and email {raw_email}."
    ext_call_id = f"call-{raw_pan}-{uuid.uuid4().hex[:6]}"
    now_z = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    raw_action = {
        "external_action_id": f"act-{raw_pan}-1",
        "tool_name": "verify_kyc_status",
        "action_status": "EXECUTED",
        "arguments": {"pan_number": raw_pan, "contact": raw_email},
        "authorization_context": {"authorized": True, "otp": "998877"},
        "action_result": {"verified": True, "notes": f"Checked for {raw_email}"},
        "execution_timestamp": now_z,
        "event_nonce": f"nonce-{uuid.uuid4().hex}",
    }
    signed_act = sign_action_envelope_v1(
        priv_key=t["priv_key"],  # type: ignore[arg-type]
        key_id="synth-ed25519-v1",
        tenant_slug=str(t["slug"]),
        external_agent_key="yuvoice-lending-bot-01",
        external_call_id=ext_call_id,
        action=raw_action,
    )

    with db_session_factory() as s:
        res = ingest_conversation(
            s,
            settings=settings,
            principal=t["admin_principal"],  # type: ignore[arg-type]
            payload={
                "idempotency_key": f"sec-pre-{uuid.uuid4().hex}",
                "call": {
                    "external_call_id": ext_call_id,
                    "external_agent_key": "yuvoice-lending-bot-01",
                    "metadata": {"customer_email": raw_email},
                },
                "turns": [{"speaker": "CUSTOMER", "sequence_number": 1, "content": raw_turn_text}],
                "agent_actions": [signed_act],
            },
        )
        assert res.action_integrity_statuses == (IntegrityStatus.UPSTREAM_SIGNED_VERIFIED.value,)

        call = s.get(Call, res.call_id)
        turn = s.execute(
            select(ConversationTurn).where(ConversationTurn.call_id == res.call_id)
        ).scalar_one()
        act = s.execute(select(AgentAction).where(AgentAction.call_id == res.call_id)).scalar_one()

        # Zero raw PII or raw identifiers across all 7 surfaces!
        assert raw_pan not in call.external_call_id
        assert call.external_call_id.startswith("extcall_")
        assert raw_email not in json.dumps(call.redacted_metadata)
        assert raw_pan not in turn.redacted_content
        assert raw_email not in turn.redacted_content
        assert raw_pan not in act.external_action_id
        assert act.external_action_id.startswith("extact_")
        assert raw_pan not in json.dumps(act.redacted_arguments)
        assert "998877" not in json.dumps(act.redacted_authorization_context)
        assert raw_email not in json.dumps(act.redacted_action_result)

        # FR-006 encrypted literal raw_content_sha256 decrypts cleanly using AES-256-GCM AAD
        aes_kr = RawHashAesGcmKeyring.from_settings(settings)
        aad = f"{call.tenant_id}:{call.call_id}:{turn.sequence_number}".encode()
        decrypted = aes_kr.decrypt_sha256_hex(
            turn.raw_content_sha256_enc,
            turn.raw_content_sha256_nonce,
            turn.raw_content_sha256_key_id,
            aad=aad,
        )
        assert decrypted == sha256_hex(raw_turn_text.encode("utf-8"))

    # Verify /calls/{id}/integrity NEVER exposes raw hashes or HMACs
    aud_tok = _login(
        api_client,
        str(t["slug"]),
        t["users"][RoleName.AUDITOR.value].email,  # type: ignore[index]
        str(t["password"]),
    )
    ir = api_client.get(
        f"/api/v1/calls/{res.call_id}/integrity",
        headers={"Authorization": f"Bearer {aud_tok}"},
    )
    assert ir.status_code == 200
    body_text = ir.text
    assert "raw_content_sha256" not in body_text
    assert "raw_content_hmac" not in body_text


def test_action_signature_replay_attack_flagged_and_never_500s(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="sec-replay")
    settings = Settings()
    now_z = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    nonce = f"replay-nonce-{uuid.uuid4().hex}"
    ext_act = f"act-replay-{uuid.uuid4().hex[:8]}"

    call1_id = f"call-r1-{uuid.uuid4().hex[:6]}"
    signed1 = sign_action_envelope_v1(
        priv_key=t["priv_key"],  # type: ignore[arg-type]
        key_id="synth-ed25519-v1",
        tenant_slug=str(t["slug"]),
        external_agent_key="yuvoice-lending-bot-01",
        external_call_id=call1_id,
        action={
            "external_action_id": ext_act,
            "tool_name": "check_balance",
            "action_status": "EXECUTED",
            "arguments": {},
            "execution_timestamp": now_z,
            "event_nonce": nonce,
        },
    )
    call2_id = f"call-r2-{uuid.uuid4().hex[:6]}"
    signed2 = sign_action_envelope_v1(
        priv_key=t["priv_key"],  # type: ignore[arg-type]
        key_id="synth-ed25519-v1",
        tenant_slug=str(t["slug"]),
        external_agent_key="yuvoice-lending-bot-01",
        external_call_id=call2_id,
        action={
            "external_action_id": ext_act,
            "tool_name": "check_balance",
            "action_status": "EXECUTED",
            "arguments": {},
            "execution_timestamp": now_z,
            "event_nonce": nonce,
        },
    )
    with db_session_factory() as s:
        r1 = ingest_conversation(
            s,
            settings=settings,
            principal=t["admin_principal"],  # type: ignore[arg-type]
            payload={
                "idempotency_key": f"r1-{uuid.uuid4().hex}",
                "call": {
                    "external_call_id": call1_id,
                    "external_agent_key": "yuvoice-lending-bot-01",
                },
                "turns": [
                    {"speaker": "AGENT", "sequence_number": 1, "content": "Checking balance."}
                ],
                "agent_actions": [signed1],
            },
        )
        assert r1.action_integrity_statuses == (IntegrityStatus.UPSTREAM_SIGNED_VERIFIED.value,)

        r2 = ingest_conversation(
            s,
            settings=settings,
            principal=t["admin_principal"],  # type: ignore[arg-type]
            payload={
                "idempotency_key": f"r2-{uuid.uuid4().hex}",
                "call": {
                    "external_call_id": call2_id,
                    "external_agent_key": "yuvoice-lending-bot-01",
                },
                "turns": [
                    {"speaker": "AGENT", "sequence_number": 1, "content": "Checking balance again."}
                ],
                "agent_actions": [signed2],
            },
        )
        assert r2.action_integrity_statuses == (IntegrityStatus.SIGNATURE_REPLAY_DETECTED.value,)
        replay_act = s.execute(
            select(AgentAction).where(AgentAction.call_id == r2.call_id)
        ).scalar_one()
        assert replay_act.event_nonce is None
        assert replay_act.replayed_event_nonce_hmac is not None


def test_hmac_key_rotation_retry_and_retired_fail_closed(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="sec-rot")

    settings_v1 = Settings(
        hash_hmac_active_key_id="hmac-v1",
        hash_hmac_keyring={
            "hmac-v1": {"secret": "v1-rotation-secret-at-least-32-chars", "status": "ACTIVE"}
        },
    )
    idem = f"rot-idem-{uuid.uuid4().hex}"
    body = {
        "idempotency_key": idem,
        "call": {
            "external_call_id": f"ext-rot-{uuid.uuid4().hex[:6]}",
            "external_agent_key": "yuvoice-lending-bot-01",
        },
        "turns": [
            {"speaker": "AGENT", "sequence_number": 1, "content": "Automated assistant recorded."}
        ],
    }
    with db_session_factory() as s:
        r1 = ingest_conversation(
            s,
            settings=settings_v1,
            principal=t["admin_principal"],
            payload=body,  # type: ignore[arg-type]
        )
        assert not r1.duplicate

    # Rotate active key to hmac-v2, keeping hmac-v1 as VERIFY_ONLY -> duplicate retry succeeds!
    settings_v2 = Settings(
        hash_hmac_active_key_id="hmac-v2",
        hash_hmac_keyring={
            "hmac-v1": {"secret": "v1-rotation-secret-at-least-32-chars", "status": "VERIFY_ONLY"},
            "hmac-v2": {"secret": "v2-rotation-secret-at-least-32-chars", "status": "ACTIVE"},
        },
    )
    with db_session_factory() as s:
        r2 = ingest_conversation(
            s,
            settings=settings_v2,
            principal=t["admin_principal"],
            payload=body,  # type: ignore[arg-type]
        )
        assert r2.duplicate is True
        assert r2.call_id == r1.call_id

    # Retire hmac-v1 -> fails closed cleanly
    settings_retired = Settings(
        hash_hmac_active_key_id="hmac-v2",
        hash_hmac_keyring={
            "hmac-v1": {"secret": "v1-rotation-secret-at-least-32-chars", "status": "RETIRED"},
            "hmac-v2": {"secret": "v2-rotation-secret-at-least-32-chars", "status": "ACTIVE"},
        },
    )
    with db_session_factory() as s, pytest.raises(CryptoKeyUnavailableError):
        ingest_conversation(
            s,
            settings=settings_retired,
            principal=t["admin_principal"],  # type: ignore[arg-type]
            payload=body,
        )
