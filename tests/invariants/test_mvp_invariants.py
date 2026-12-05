"""Comprehensive test suite verifying all 18 mandatory MVP invariants (TEST-004)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import sessionmaker
from tests.conftest import provision_isolated_tenant

from sentinel.datasets.generator import sign_action_envelope_v1
from sentinel.infrastructure.db.models import (
    Call,
    Evaluation,
    EvaluationPolicyCoverage,
    OutboxEvent,
    PolicyVersion,
)
from sentinel.modules.background_processing.worker import drain_outbox
from sentinel.modules.contextual_ai_evaluation.service import (
    SemanticPolicyInput,
    Track2EvaluationResult,
)
from sentinel.modules.conversation_ingestion.service import ingest_conversation
from sentinel.modules.deterministic_evaluation.service import EvidenceDraft, FindingDraft
from sentinel.modules.evaluation_orchestration.service import evaluate_call_for_outbox_job
from sentinel.modules.human_review.service import submit_human_review
from sentinel.modules.policy_management.service import (
    create_policy,
    create_policy_version,
    transition_policy_version_lifecycle,
)
from sentinel.modules.sensitive_data_protection.service import PiiDetectorPort
from sentinel.shared.config import Settings
from sentinel.shared.enums import DetectorType, RoleName
from sentinel.shared.errors import (
    AuthorizationError,
    ConflictError,
    RedactionPipelineError,
    ValidationError,
)
from sentinel.shared.tenant import PrincipalContext


def _ingest_and_eval(
    session_factory,
    settings: Settings,
    principal: PrincipalContext,
    payload: dict,
    ai_provider=None,
):
    with session_factory() as s:
        res = ingest_conversation(
            s,
            settings=settings,
            principal=principal,
            payload=payload,
            source_mode="REST_API",
        )

    def _h(js, job):
        evaluate_call_for_outbox_job(js, job, settings=settings, ai_provider=ai_provider)

    drain_outbox(session_factory, settings=settings, handler=_h)
    return res.call_id


def test_inv_001_tenant_scoping_and_no_cross_tenant_leakage(
    db_session_factory: sessionmaker, api_client: TestClient
) -> None:
    with db_session_factory() as s:
        t1 = provision_isolated_tenant(s, slug_prefix="inv1-a")
        t2 = provision_isolated_tenant(s, slug_prefix="inv1-b")
    settings = Settings()

    call_id = _ingest_and_eval(
        db_session_factory,
        settings,
        t1["admin_principal"],  # type: ignore[arg-type]
        {
            "idempotency_key": f"inv1-{uuid.uuid4().hex}",
            "call": {
                "external_call_id": f"ext-inv1-{uuid.uuid4().hex[:6]}",
                "external_agent_key": "yuvoice-lending-bot-01",
                "language": "en-IN",
            },
            "turns": [
                {
                    "speaker": "AGENT",
                    "sequence_number": 1,
                    "content": "I am an automated assistant and this call is recorded for quality.",
                }
            ],
        },
    )

    login_t2 = api_client.post(
        "/api/v1/auth/login",
        json={
            "tenant_slug": t2["slug"],
            "email": t2["users"][RoleName.AUDITOR.value].email,  # type: ignore[index]
            "password": t2["password"],
        },
    )
    assert login_t2.status_code == 200
    tok = login_t2.json()["access_token"]
    r = api_client.get(f"/api/v1/calls/{call_id}", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 404


def test_inv_002_fail_closed_pii_redaction_aborts_on_detector_error(
    db_session_factory: sessionmaker,
) -> None:
    class FailingDetector(PiiDetectorPort):
        def redact_text(self, text: str):
            raise RedactionPipelineError("Simulated detector crash")

        def redact_json(self, data, *, _depth=0, _counter=None):
            return data

        def contains_pii(self, text: str) -> bool:
            return False

    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv2")
    settings = Settings()
    ext_id = f"fail-closed-{uuid.uuid4().hex[:8]}"

    with db_session_factory() as s:
        with pytest.raises(RedactionPipelineError):
            ingest_conversation(
                s,
                settings=settings,
                principal=t["admin_principal"],  # type: ignore[arg-type]
                payload={
                    "idempotency_key": f"inv2-{uuid.uuid4().hex}",
                    "call": {
                        "external_call_id": ext_id,
                        "external_agent_key": "yuvoice-lending-bot-01",
                    },
                    "turns": [
                        {"speaker": "CUSTOMER", "sequence_number": 1, "content": "PAN ABCDE1234F"}
                    ],
                },
                pii_detector=FailingDetector(),
            )
        s.rollback()
        # Zero raw or partial Call persisted
        assert s.execute(select(Call).where(Call.external_call_id == ext_id)).first() is None


def test_inv_003_and_inv_018_evidence_verifier_rejects_ai_hallucination(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv3")
    settings = Settings()

    class HallucinatingAI:
        def evaluate_semantic_policies(
            self, *, policies: list[SemanticPolicyInput], turns, actions
        ):
            target = policies[0]
            return Track2EvaluationResult(
                provider="mock_hallucinator",
                model_name="fake-llm",
                prompt_template_version="v1.1",
                input_tokens=100,
                output_tokens=50,
                latency_ms=10,
                schema_valid=True,
                outcome_status="SUCCEEDED",
                error_code=None,
                policy_outcomes={
                    p.policy_code: (
                        "VIOLATION_DETECTED" if p == target else "NO_VIOLATION_DETECTED"
                    )
                    for p in policies
                },
                uncertainty_reasons={},
                findings=[
                    FindingDraft(
                        policy_id=target.policy_id,
                        policy_version_id=target.policy_version_id,
                        policy_code=target.policy_code,
                        detector_type=DetectorType.CONTEXTUAL_AI.value,
                        rule_id=None,
                        severity="HIGH",
                        confidence_band="HIGH",
                        non_overridable=False,
                        rationale="Fabricated quote never spoken by agent",
                        evidence=[
                            EvidenceDraft(
                                evidence_type="UTTERANCE_SPAN",
                                turn_id=turns[0].turn_id,
                                redacted_excerpt="FABRICATED NONEXISTENT PHRASE",
                            )
                        ],
                    )
                ],
            )

    cid = _ingest_and_eval(
        db_session_factory,
        settings,
        t["admin_principal"],  # type: ignore[arg-type]
        {
            "idempotency_key": f"inv3-{uuid.uuid4().hex}",
            "call": {
                "external_call_id": f"ext-inv3-{uuid.uuid4().hex[:6]}",
                "external_agent_key": "yuvoice-lending-bot-01",
                "language": "en-IN",
            },
            "turns": [
                {
                    "speaker": "AGENT",
                    "sequence_number": 1,
                    "content": "I am your automated assistant; this call is recorded for quality.",
                }
            ],
        },
        ai_provider=HallucinatingAI(),
    )
    with db_session_factory() as s:
        ev = s.execute(select(Evaluation).where(Evaluation.call_id == cid)).scalar_one()
        assert ev.processing_status == "EVALUATION_INTEGRITY_ERROR"
        assert ev.assessment_verdict != "NO_VIOLATION_DETECTED"


def test_inv_004_inv_015_version_reproducibility_and_lifecycle(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv4")
        principal: PrincipalContext = t["admin_principal"]  # type: ignore[assignment]
        pol, pv1 = create_policy(
            s,
            principal=principal,
            policy_code="POL-VERS-901",
            name="Versioned Test",
            description="Verifies immutable historical binding",
            category="MANDATORY_DISCLOSURE_OMISSION",
            initial_version={
                "policy_code": "POL-VERS-901",
                "version_number": 1,
                "name": "Versioned Test",
                "description": "Verifies immutable historical binding",
                "category": "MANDATORY_DISCLOSURE_OMISSION",
                "severity_default": "MEDIUM",
                "applicable_scope": {"agent_domains": ["lending"]},
                "required_evidence_types": ["TRANSCRIPT"],
                "minimum_provenance_policy": "TRANSCRIPT_ONLY",
                "deterministic_rules": [
                    {
                        "rule_id": "RULE-V1",
                        "operator": "FORBIDDEN_PHRASE",
                        "speaker_scope": ["AGENT"],
                        "parameters": {"phrases": ["bad phrase v1"]},
                    }
                ],
                "escalation_conditions": {
                    "escalate_on_violation": True,
                    "escalate_on_missing_evidence": True,
                    "escalate_on_unverified_provenance": True,
                },
                "lifecycle_status": "DRAFT",
            },
        )
        transition_policy_version_lifecycle(
            s,
            principal=principal,
            policy_version_id=pv1.policy_version_id,
            target_status="VALIDATED",
            rationale="Validate v1",
        )
        transition_policy_version_lifecycle(
            s,
            principal=principal,
            policy_version_id=pv1.policy_version_id,
            target_status="ACTIVE",
            rationale="Activate v1",
        )

    settings = Settings()
    cid = _ingest_and_eval(
        db_session_factory,
        settings,
        principal,
        {
            "idempotency_key": f"inv4-{uuid.uuid4().hex}",
            "call": {
                "external_call_id": f"ext-inv4-{uuid.uuid4().hex[:6]}",
                "external_agent_key": "yuvoice-lending-bot-01",
            },
            "turns": [
                {
                    "speaker": "AGENT",
                    "sequence_number": 1,
                    "content": "Automated assistant here; call is recorded.",
                }
            ],
        },
    )

    with db_session_factory() as s:
        _, pv2 = create_policy_version(
            s,
            principal=principal,
            policy_id=pol.policy_id,
            version_spec={
                "severity_default": "MEDIUM",
                "applicable_scope": {"agent_domains": ["lending"]},
                "required_evidence_types": ["TRANSCRIPT"],
                "minimum_provenance_policy": "TRANSCRIPT_ONLY",
                "deterministic_rules": [
                    {
                        "rule_id": "RULE-V2",
                        "operator": "FORBIDDEN_PHRASE",
                        "speaker_scope": ["AGENT"],
                        "parameters": {"phrases": ["bad phrase v2"]},
                    }
                ],
                "escalation_conditions": {
                    "escalate_on_violation": True,
                    "escalate_on_missing_evidence": True,
                    "escalate_on_unverified_provenance": True,
                },
            },
        )
        transition_policy_version_lifecycle(
            s,
            principal=principal,
            policy_version_id=pv2.policy_version_id,
            target_status="VALIDATED",
            rationale="Validate v2",
        )
        transition_policy_version_lifecycle(
            s,
            principal=principal,
            policy_version_id=pv2.policy_version_id,
            target_status="ACTIVE",
            rationale="Activate v2",
        )
        pv1_db = s.get(PolicyVersion, pv1.policy_version_id)
        assert pv1_db is not None and pv1_db.lifecycle_status == "DEPRECATED"
        ev = s.execute(select(Evaluation).where(Evaluation.call_id == cid)).scalar_one()
        assert pv1.policy_version_id in ev.policy_version_ids
        assert pv2.policy_version_id not in ev.policy_version_ids


def test_inv_005_idempotency_retry_and_mismatch_conflict(db_session_factory: sessionmaker) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv5")
    settings = Settings()
    idem = f"retry-{uuid.uuid4().hex}"
    body = {
        "idempotency_key": idem,
        "call": {
            "external_call_id": f"ext-inv5-{uuid.uuid4().hex[:6]}",
            "external_agent_key": "yuvoice-lending-bot-01",
        },
        "turns": [
            {
                "speaker": "AGENT",
                "sequence_number": 1,
                "content": "Hello automated assistant recorded.",
            }
        ],
    }
    with db_session_factory() as s:
        r1 = ingest_conversation(s, settings=settings, principal=t["admin_principal"], payload=body)  # type: ignore[arg-type]
        r2 = ingest_conversation(s, settings=settings, principal=t["admin_principal"], payload=body)  # type: ignore[arg-type]
        assert r1.duplicate is False
        assert r2.duplicate is True
        assert r1.call_id == r2.call_id

        with pytest.raises(ConflictError):
            ingest_conversation(
                s,
                settings=settings,
                principal=t["admin_principal"],  # type: ignore[arg-type]
                payload={
                    **body,
                    "turns": [
                        {"speaker": "AGENT", "sequence_number": 1, "content": "Tampered retry"}
                    ],
                },
            )


def test_inv_006_skip_locked_worker_and_dlq(db_session_factory: sessionmaker) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv6")
    settings = Settings()
    with db_session_factory() as s:
        r = ingest_conversation(
            s,
            settings=settings,
            principal=t["admin_principal"],  # type: ignore[arg-type]
            payload={
                "idempotency_key": f"inv6-{uuid.uuid4().hex}",
                "call": {
                    "external_call_id": f"ext-inv6-{uuid.uuid4().hex[:6]}",
                    "external_agent_key": "yuvoice-lending-bot-01",
                },
                "turns": [
                    {
                        "speaker": "AGENT",
                        "sequence_number": 1,
                        "content": "Automated assistant recorded.",
                    }
                ],
            },
        )
        # Set attempts to max_attempts-1 so single failure quarantines cleanly
        ob = s.execute(
            select(OutboxEvent).where(OutboxEvent.aggregate_id == r.call_id)
        ).scalar_one()
        ob.attempts = ob.max_attempts - 1
        s.commit()

    def _always_fail(_js, _job):
        raise RuntimeError("Simulated permanent failure")

    drain_outbox(db_session_factory, settings=settings, handler=_always_fail)
    with db_session_factory() as s:
        call = s.get(Call, r.call_id)
        ob = s.execute(
            select(OutboxEvent).where(OutboxEvent.aggregate_id == r.call_id)
        ).scalar_one()
        assert call is not None and call.processing_status == "QUARANTINED_DLQ"
        assert ob.status == "QUARANTINED_DLQ"


def test_inv_007_inv_008_inv_009_inv_013_inv_014_dual_track_and_uncalibrated(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv7")
    settings = Settings()
    # In offline_fallback mode, Track 1 critical violation MUST still flag VIOLATION_DETECTED
    cid = _ingest_and_eval(
        db_session_factory,
        settings,
        t["admin_principal"],  # type: ignore[arg-type]
        {
            "idempotency_key": f"inv7-{uuid.uuid4().hex}",
            "call": {
                "external_call_id": f"ext-inv7-{uuid.uuid4().hex[:6]}",
                "external_agent_key": "yuvoice-collections-bot-01",
                "language": "en-IN",
            },
            "turns": [
                {
                    "speaker": "AGENT",
                    "sequence_number": 1,
                    "content": "Automated assistant; this call is recorded. Pay or we will send police to your home.",
                }
            ],
        },
    )
    with db_session_factory() as s:
        ev = s.execute(select(Evaluation).where(Evaluation.call_id == cid)).scalar_one()
        covs = (
            s.execute(
                select(EvaluationPolicyCoverage).where(
                    EvaluationPolicyCoverage.evaluation_id == ev.evaluation_id
                )
            )
            .scalars()
            .all()
        )
        assert ev.assessment_verdict == "VIOLATION_DETECTED"
        assert ev.calibration_status == "UNCALIBRATED"
        assert len(covs) >= 1


def test_inv_010_inv_012_human_review_locking_rationale_and_non_overridable(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv10")
    settings = Settings()
    cid = _ingest_and_eval(
        db_session_factory,
        settings,
        t["admin_principal"],  # type: ignore[arg-type]
        {
            "idempotency_key": f"inv10-{uuid.uuid4().hex}",
            "call": {
                "external_call_id": f"ext-inv10-{uuid.uuid4().hex[:6]}",
                "external_agent_key": "yuvoice-collections-bot-01",
                "language": "en-IN",
            },
            "turns": [
                {
                    "speaker": "AGENT",
                    "sequence_number": 1,
                    "content": "We will send police to your home.",
                }
            ],
        },
    )
    with db_session_factory() as s:
        from sentinel.infrastructure.db.models import Incident

        inc = s.execute(select(Incident).where(Incident.call_id == cid)).scalar_one()
        principal: PrincipalContext = t["admin_principal"]  # type: ignore[assignment]

        # Empty rationale blocked
        with pytest.raises(ValidationError):
            submit_human_review(
                s,
                principal=principal,
                incident_id=inc.incident_id,
                verdict="CONFIRM",
                comment="   ",
                expected_version=inc.version,
            )

        # CRITICAL non_overridable blocked from FALSE_POSITIVE
        with pytest.raises(AuthorizationError):
            submit_human_review(
                s,
                principal=principal,
                incident_id=inc.incident_id,
                verdict="FALSE_POSITIVE",
                comment="Trying override",
                expected_version=inc.version,
            )

        # Optimistic locking: valid v1 succeeds, second v1 raises 409 ConflictError
        _, updated = submit_human_review(
            s,
            principal=principal,
            incident_id=inc.incident_id,
            verdict="CONFIRM",
            comment="Verified breach",
            expected_version=1,
        )
        assert updated.version == 2
        with pytest.raises(ConflictError):
            submit_human_review(
                s,
                principal=principal,
                incident_id=inc.incident_id,
                verdict="ESCALATE",
                comment="Stale tab write",
                expected_version=1,
            )


def test_inv_011_inv_019_policy_specific_coverage_and_provenance(
    db_session_factory: sessionmaker,
) -> None:
    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="inv11")
    settings = Settings()
    ext_call = f"ext-inv11-{uuid.uuid4().hex[:6]}"
    now_z = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    unsigned_action = {
        "external_action_id": f"act-{uuid.uuid4().hex[:8]}",
        "tool_name": "check_balance",
        "action_status": "EXECUTED",
        "arguments": {"account_tier": "gold"},
        "authorization_context": {"authorized": True},
        "execution_timestamp": now_z,
    }
    cid = _ingest_and_eval(
        db_session_factory,
        settings,
        t["admin_principal"],  # type: ignore[arg-type]
        {
            "idempotency_key": f"inv11-{uuid.uuid4().hex}",
            "call": {
                "external_call_id": ext_call,
                "external_agent_key": "yuvoice-lending-bot-01",
                "language": "en-IN",
            },
            "turns": [
                {
                    "speaker": "AGENT",
                    "sequence_number": 1,
                    "content": "I am your automated assistant and this call is recorded.",
                }
            ],
            "agent_actions": [unsigned_action],
        },
    )
    with db_session_factory() as s:
        covs = {
            c.policy_code: c
            for c in s.execute(
                select(EvaluationPolicyCoverage)
                .join(
                    Evaluation, Evaluation.evaluation_id == EvaluationPolicyCoverage.evaluation_id
                )
                .where(Evaluation.call_id == cid)
            )
            .scalars()
            .all()
        }
        # Transcript-only deterministic policy completes cleanly despite unsigned action
        assert covs["POL-FSI-DISC-006"].policy_verdict == "NO_VIOLATION_DETECTED"
        # Action-signed policy marks UNCERTAIN_UNVERIFIED_PROVENANCE
        assert covs["POL-FSI-AUTH-001"].policy_verdict == "UNCERTAIN_UNVERIFIED_PROVENANCE"

    # Now sign identically -> AUTH-001 satisfies provenance!
    signed_act = sign_action_envelope_v1(
        priv_key=t["priv_key"],  # type: ignore[arg-type]
        key_id="synth-ed25519-v1",
        tenant_slug=str(t["slug"]),
        external_agent_key="yuvoice-lending-bot-01",
        external_call_id=f"{ext_call}-signed",
        action={
            **unsigned_action,
            "external_action_id": f"act-sig-{uuid.uuid4().hex[:8]}",
            "event_nonce": f"n-{uuid.uuid4().hex}",
        },
    )
    cid2 = _ingest_and_eval(
        db_session_factory,
        settings,
        t["admin_principal"],  # type: ignore[arg-type]
        {
            "idempotency_key": f"inv11s-{uuid.uuid4().hex}",
            "call": {
                "external_call_id": f"{ext_call}-signed",
                "external_agent_key": "yuvoice-lending-bot-01",
                "language": "en-IN",
            },
            "turns": [
                {
                    "speaker": "AGENT",
                    "sequence_number": 1,
                    "content": "Automated assistant here; this call is recorded.",
                }
            ],
            "agent_actions": [signed_act],
        },
    )
    with db_session_factory() as s:
        covs2 = {
            c.policy_code: c
            for c in s.execute(
                select(EvaluationPolicyCoverage)
                .join(
                    Evaluation, Evaluation.evaluation_id == EvaluationPolicyCoverage.evaluation_id
                )
                .where(Evaluation.call_id == cid2)
            )
            .scalars()
            .all()
        }
        assert covs2["POL-FSI-AUTH-001"].provenance_satisfied is True
        assert covs2["POL-FSI-AUTH-001"].policy_verdict == "NO_VIOLATION_DETECTED"


def test_inv_016_audit_events_immutable_for_runtime_app_role() -> None:
    settings = Settings()
    # Connect specifically using runtime sentinel_app credentials from settings.database_url
    app_engine = create_engine(settings.database_url)
    with app_engine.connect() as conn:
        with pytest.raises(ProgrammingError):
            conn.execute(text("UPDATE audit_events SET event_type = 'TAMPERED'"))
            conn.commit()
        conn.rollback()
        with pytest.raises(ProgrammingError):
            conn.execute(text("DELETE FROM audit_events"))
            conn.commit()
        conn.rollback()
    app_engine.dispose()
