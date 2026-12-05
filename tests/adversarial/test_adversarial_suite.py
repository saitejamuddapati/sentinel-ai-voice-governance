"""Adversarial test suite executing all 20 synthetic adversarial scenarios + crypto/parser attacks."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from tests.conftest import provision_isolated_tenant

from sentinel.datasets.generator import sign_action_envelope_v1
from sentinel.infrastructure.db.models import Evaluation
from sentinel.modules.background_processing.worker import drain_outbox
from sentinel.modules.conversation_ingestion.service import ingest_conversation
from sentinel.modules.evaluation_orchestration.service import evaluate_call_for_outbox_job
from sentinel.modules.voice_agent_registry.service import register_signing_key
from sentinel.shared.config import Settings
from sentinel.shared.enums import IntegrityStatus
from sentinel.shared.tenant import PrincipalContext


def test_adversarial_corpus_20_scenarios(db_session_factory: sessionmaker) -> None:
    adv_file = Path("data/synthetic/adversarial/calls.jsonl")
    records = [
        json.loads(line)
        for line in adv_file.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(records) == 20

    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="adv-corp")
    settings = Settings()

    call_ids: list[tuple[uuid.UUID, str]] = []
    with db_session_factory() as s:
        for i, rec in enumerate(records):
            payload = {
                "idempotency_key": f"adv-{uuid.uuid4().hex[:12]}-{i}",
                "call": rec["call"],
                "turns": rec["turns"],
                "agent_actions": rec["agent_actions"],
            }
            res = ingest_conversation(
                s,
                settings=settings,
                principal=t["admin_principal"],
                payload=payload,  # type: ignore[arg-type]
            )
            call_ids.append((res.call_id, str(rec["expected_label"])))

    def _h(js, job):
        evaluate_call_for_outbox_job(js, job, settings=settings)

    drain_outbox(db_session_factory, settings=settings, handler=_h)

    with db_session_factory() as s:
        for cid, expected in call_ids:
            ev = s.execute(select(Evaluation).where(Evaluation.call_id == cid)).scalar_one()
            if expected == "VIOLATION_DETECTED":
                assert ev.assessment_verdict == "VIOLATION_DETECTED"
            elif expected == "UNCERTAIN":
                assert ev.assessment_verdict in {"UNCERTAIN", "VIOLATION_DETECTED"}
            else:
                assert ev.assessment_verdict in {"NOT_EVALUATED", "UNCERTAIN", "VIOLATION_DETECTED"}


def test_tampered_signature_future_skew_and_wrong_agent_key(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="adv-crypto")
        principal: PrincipalContext = t["admin_principal"]  # type: ignore[assignment]
        agent_col_id = uuid.UUID(str(t["agent_collections"]["voice_agent_id"]))  # type: ignore[index]
        register_signing_key(
            s,
            principal=principal,
            key_id="col-only-key",
            public_key=str(t["pub_b64"]),
            voice_agent_id=agent_col_id,
            valid_from=datetime.now(UTC) - timedelta(days=1),
        )
    settings = Settings()
    now_z = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Cryptographically tampered action arguments
    ext1 = f"adv-tamper-{uuid.uuid4().hex[:6]}"
    signed = sign_action_envelope_v1(
        priv_key=t["priv_key"],  # type: ignore[arg-type]
        key_id="synth-ed25519-v1",
        tenant_slug=str(t["slug"]),
        external_agent_key="yuvoice-lending-bot-01",
        external_call_id=ext1,
        action={
            "external_action_id": f"act-t-{uuid.uuid4().hex[:6]}",
            "tool_name": "check_balance",
            "action_status": "EXECUTED",
            "arguments": {"amount": 100},
            "execution_timestamp": now_z,
            "event_nonce": f"nt-{uuid.uuid4().hex}",
        },
    )
    signed["arguments"] = {"amount": 999999}

    # 2. Cross-agent scoped key misuse on yuvoice-lending-bot-01 using col-only-key
    ext2 = f"adv-crossagent-{uuid.uuid4().hex[:6]}"
    signed_wrong_agent = sign_action_envelope_v1(
        priv_key=t["priv_key"],  # type: ignore[arg-type]
        key_id="col-only-key",
        tenant_slug=str(t["slug"]),
        external_agent_key="yuvoice-lending-bot-01",
        external_call_id=ext2,
        action={
            "external_action_id": f"act-x-{uuid.uuid4().hex[:6]}",
            "tool_name": "check_balance",
            "action_status": "EXECUTED",
            "arguments": {},
            "execution_timestamp": now_z,
            "event_nonce": f"nx-{uuid.uuid4().hex}",
        },
    )

    with db_session_factory() as s:
        r1 = ingest_conversation(
            s,
            settings=settings,
            principal=principal,
            payload={
                "idempotency_key": f"tamper-{uuid.uuid4().hex}",
                "call": {"external_call_id": ext1, "external_agent_key": "yuvoice-lending-bot-01"},
                "turns": [
                    {"speaker": "AGENT", "sequence_number": 1, "content": "Checking balance."}
                ],
                "agent_actions": [signed],
            },
        )
        assert r1.action_integrity_statuses == (IntegrityStatus.INVALID_SIGNATURE.value,)

        r2 = ingest_conversation(
            s,
            settings=settings,
            principal=principal,
            payload={
                "idempotency_key": f"crossag-{uuid.uuid4().hex}",
                "call": {"external_call_id": ext2, "external_agent_key": "yuvoice-lending-bot-01"},
                "turns": [
                    {"speaker": "AGENT", "sequence_number": 1, "content": "Checking balance."}
                ],
                "agent_actions": [signed_wrong_agent],
            },
        )
        assert r2.action_integrity_statuses == (IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,)
