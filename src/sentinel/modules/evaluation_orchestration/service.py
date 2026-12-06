"""Worker evaluation pipeline: Policy resolution, Track 1/2, EvidenceVerifier, & read queries."""

from __future__ import annotations

import time
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import (
    AgentAction,
    Call,
    ConversationTurn,
    Evaluation,
    EvaluationPolicyCoverage,
    EvidenceReference,
    Finding,
    ModelRun,
    OutboxEvent,
    Policy,
    PolicyVersion,
    VoiceAgent,
    VoiceAgentPolicy,
)
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.modules.contextual_ai_evaluation.service import (
    AIProviderPort,
    SemanticPolicyInput,
    Track2EvaluationResult,
    get_ai_provider,
)
from sentinel.modules.deterministic_evaluation.service import (
    EvidenceDraft,
    FindingDraft,
    evaluate_policy_deterministic,
)
from sentinel.modules.evidence_verification.service import verify_finding_drafts
from sentinel.modules.incident_management.service import create_incident_if_needed
from sentinel.modules.policy_coverage_aggregation.service import (
    PolicyCoverageAssessment,
    aggregate_call_axes,
    assess_policy_preconditions,
    resolve_policy_verdict,
)
from sentinel.modules.risk_classification.service import classify_overall_risk
from sentinel.observability.telemetry import EVALUATION_LATENCY_MS
from sentinel.shared.config import Settings
from sentinel.shared.crypto import sha256_hex
from sentinel.shared.enums import DetectorType, EvidenceKind, IntegrityStatus, LifecycleStatus
from sentinel.shared.errors import ResourceNotFoundError


def _resolve_active_policies(
    session: Session, *, tenant_id: uuid.UUID, voice_agent_id: uuid.UUID
) -> list[tuple[Policy, PolicyVersion]]:
    linked_ids = (
        session.execute(
            select(VoiceAgentPolicy.policy_id).where(
                VoiceAgentPolicy.tenant_id == tenant_id,
                VoiceAgentPolicy.voice_agent_id == voice_agent_id,
            )
        )
        .scalars()
        .all()
    )
    stmt = (
        select(Policy, PolicyVersion)
        .join(PolicyVersion, PolicyVersion.policy_id == Policy.policy_id)
        .where(
            Policy.tenant_id == tenant_id,
            PolicyVersion.tenant_id == tenant_id,
            PolicyVersion.lifecycle_status == LifecycleStatus.ACTIVE.value,
        )
        .order_by(Policy.policy_code.asc())
    )
    if linked_ids:
        stmt = stmt.where(Policy.policy_id.in_(linked_ids))
    return [(pol, pv) for pol, pv in session.execute(stmt).all()]


def evaluate_call_for_outbox_job(
    session: Session,
    job: OutboxEvent,
    *,
    settings: Settings,
    ai_provider: AIProviderPort | None = None,
) -> Evaluation:
    """Execute complete normalized -> Track 1/2 -> EvidenceVerifier -> Incidents evaluation."""
    t0 = time.monotonic()
    call = session.execute(
        select(Call).where(Call.tenant_id == job.tenant_id, Call.call_id == job.aggregate_id)
    ).scalar_one_or_none()
    if call is None:
        raise ResourceNotFoundError(f"Call {job.aggregate_id} not found for outbox job")

    voice_agent = session.execute(
        select(VoiceAgent).where(
            VoiceAgent.tenant_id == call.tenant_id,
            VoiceAgent.voice_agent_id == call.voice_agent_id,
        )
    ).scalar_one()

    turns = list(
        session.execute(
            select(ConversationTurn)
            .where(
                ConversationTurn.tenant_id == call.tenant_id,
                ConversationTurn.call_id == call.call_id,
            )
            .order_by(ConversationTurn.sequence_number.asc())
        )
        .scalars()
        .all()
    )
    actions = list(
        session.execute(
            select(AgentAction).where(
                AgentAction.tenant_id == call.tenant_id,
                AgentAction.call_id == call.call_id,
            )
        )
        .scalars()
        .all()
    )

    call.processing_status = "NORMALIZED"
    session.flush()
    call.processing_status = "EVALUATING"
    session.flush()

    active_policies = _resolve_active_policies(
        session, tenant_id=call.tenant_id, voice_agent_id=call.voice_agent_id
    )
    if not active_policies:
        raise RuntimeError(f"No ACTIVE policies resolved for tenant={call.tenant_id}")

    tamper_actions = [
        a
        for a in actions
        if a.integrity_status
        in {
            IntegrityStatus.INVALID_SIGNATURE.value,
            IntegrityStatus.SIGNATURE_REPLAY_DETECTED.value,
        }
    ]
    has_security_tamper = bool(tamper_actions)

    assessments: list[PolicyCoverageAssessment] = []
    track1_outcomes: dict[str, str] = {}
    all_drafts: list[FindingDraft] = []
    semantic_inputs: list[SemanticPolicyInput] = []

    for pol, pv in active_policies:
        assess = assess_policy_preconditions(
            policy=pol, version=pv, call=call, turns=turns, actions=actions
        )
        assessments.append(assess)
        t1_outcome, t1_drafts = evaluate_policy_deterministic(
            policy_id=pol.policy_id,
            policy_version_id=pv.policy_version_id,
            policy_code=pol.policy_code,
            severity_default=pv.severity_default,
            deterministic_rules=pv.deterministic_rules,
            turns=turns,
            actions=actions,
            voice_agent=voice_agent,
        )
        track1_outcomes[pol.policy_code] = t1_outcome
        all_drafts.extend(t1_drafts)

        if (
            pv.semantic_criteria is not None
            and assess.evidence_satisfied
            and assess.provenance_satisfied
            and call.coverage_status != "UNSUPPORTED_LANGUAGE"
        ):
            semantic_inputs.append(
                SemanticPolicyInput(
                    policy_id=pol.policy_id,
                    policy_version_id=pv.policy_version_id,
                    policy_code=pol.policy_code,
                    severity_default=pv.severity_default,
                    semantic_criteria=pv.semantic_criteria,
                )
            )

    # Synthesize security tamper findings anchored to first action-requiring policy
    if tamper_actions:
        anchor_assess = next(
            (a for a in assessments if "AGENT_ACTION" in a.required_evidence_types),
            assessments[0],
        )
        for ta in tamper_actions:
            all_drafts.append(
                FindingDraft(
                    policy_id=anchor_assess.policy.policy_id,
                    policy_version_id=anchor_assess.version.policy_version_id,
                    policy_code=anchor_assess.policy.policy_code,
                    detector_type=DetectorType.DETERMINISTIC.value,
                    rule_id="RULE-PROVENANCE-INTEGRITY",
                    severity="CRITICAL",
                    confidence_band="HIGH",
                    non_overridable=True,
                    rationale=(
                        f"Upstream action '{ta.tool_name}' failed cryptographic integrity check "
                        f"({ta.integrity_status})."
                    ),
                    evidence=[
                        EvidenceDraft(
                            evidence_type=EvidenceKind.ACTION_RECORD.value,
                            action_id=ta.action_id,
                            action_summary=(
                                f"{ta.tool_name} [{ta.action_status}] "
                                f"integrity={ta.integrity_status} auth={ta.auth_context_trust}"
                            ),
                            action_field_path="integrity_status",
                        )
                    ],
                )
            )

    track2_res: Track2EvaluationResult | None = None
    if semantic_inputs:
        provider = ai_provider or get_ai_provider(settings)
        track2_res = provider.evaluate_semantic_policies(
            policies=semantic_inputs, turns=turns, actions=actions
        )
        all_drafts.extend(track2_res.findings)

    # Backend EvidenceVerifier grounds ALL findings against DB before verdict computation
    ver_res = verify_finding_drafts(call=call, turns=turns, actions=actions, drafts=all_drafts)
    integrity_error = bool(ver_res.rejected_policy_codes)

    policy_verdicts: list[str] = []
    coverage_records: list[tuple[PolicyCoverageAssessment, str, str, str, bool]] = []
    for assess in assessments:
        code = assess.policy.policy_code
        t1 = track1_outcomes[code]
        if code in ver_res.rejected_policy_codes:
            t2 = "NOT_EVALUATED"
        elif track2_res and code in track2_res.policy_outcomes:
            t2 = track2_res.policy_outcomes[code]
        elif assess.version.semantic_criteria is None:
            t2 = "NOT_APPLICABLE"
        else:
            t2 = "SKIPPED"

        verdict, req_review = resolve_policy_verdict(
            call=call,
            assessment=assess,
            track1_outcome=t1,
            track2_outcome=t2,
            has_security_tamper=has_security_tamper,
        )
        policy_verdicts.append(verdict)
        coverage_records.append((assess, t1, t2, verdict, req_review))

    proc_status, assess_verdict = aggregate_call_axes(
        call=call,
        policy_verdicts=policy_verdicts,
        verified_findings=ver_res.verified_findings,
        integrity_error=integrity_error,
    )
    has_uncertain = any(v.startswith("UNCERTAIN") for v in policy_verdicts)
    overall_sev, conf_band = classify_overall_risk(
        assessment_verdict=assess_verdict,
        findings=ver_res.verified_findings,
        has_uncertain=has_uncertain,
    )

    now = datetime.now(UTC)
    eval_row = Evaluation(
        evaluation_id=uuid.uuid4(),
        tenant_id=call.tenant_id,
        call_id=call.call_id,
        policy_version_ids=[pv.policy_version_id for _, pv in active_policies],
        evaluation_mode="LIVE",
        processing_status=proc_status,
        assessment_verdict=assess_verdict,
        coverage_status=call.coverage_status,
        overall_severity=overall_sev,
        confidence_band=conf_band,
        calibration_status="UNCALIBRATED",
        detector_version="sentinel-mvp-1.0",
        completed_at=now,
        created_at=now,
    )
    session.add(eval_row)
    session.flush()

    for assess, t1, t2, p_verdict, req_rev in coverage_records:
        session.add(
            EvaluationPolicyCoverage(
                coverage_id=uuid.uuid4(),
                tenant_id=call.tenant_id,
                evaluation_id=eval_row.evaluation_id,
                policy_id=assess.policy.policy_id,
                policy_code=assess.policy.policy_code,
                policy_version_id=assess.version.policy_version_id,
                required_evidence_types=assess.required_evidence_types,
                available_evidence_types=assess.available_evidence_types,
                missing_evidence_types=assess.missing_evidence_types,
                provenance_satisfied=assess.provenance_satisfied,
                missing_provenance_reasons=assess.missing_provenance_reasons,
                track1_outcome=t1,
                track2_outcome=t2,
                evaluation_completed=not (
                    p_verdict.startswith("UNCERTAIN") or p_verdict == "NOT_EVALUATED"
                ),
                policy_verdict=p_verdict,
                requires_human_review=req_rev,
            )
        )

    if track2_res is not None:
        session.add(
            ModelRun(
                model_run_id=uuid.uuid4(),
                tenant_id=call.tenant_id,
                evaluation_id=eval_row.evaluation_id,
                provider=track2_res.provider,
                model_name=track2_res.model_name,
                prompt_template_version=track2_res.prompt_template_version,
                input_tokens=track2_res.input_tokens,
                output_tokens=track2_res.output_tokens,
                latency_ms=track2_res.latency_ms,
                schema_valid=track2_res.schema_valid and not integrity_error,
                outcome_status="INTEGRITY_ERROR" if integrity_error else track2_res.outcome_status,
                error_code="EVIDENCE_HALLUCINATION_REJECTED"
                if integrity_error
                else track2_res.error_code,
            )
        )

    for fd in ver_res.verified_findings:
        finding_row = Finding(
            finding_id=uuid.uuid4(),
            tenant_id=call.tenant_id,
            evaluation_id=eval_row.evaluation_id,
            policy_id=fd.policy_id,
            policy_version_id=fd.policy_version_id,
            detector_type=fd.detector_type,
            rule_id=fd.rule_id,
            severity=fd.severity,
            confidence_band=fd.confidence_band,
            non_overridable=fd.non_overridable,
            rationale=fd.rationale,
        )
        session.add(finding_row)
        session.flush()
        for ev in fd.evidence:
            session.add(
                EvidenceReference(
                    evidence_id=uuid.uuid4(),
                    tenant_id=call.tenant_id,
                    finding_id=finding_row.finding_id,
                    evidence_type=ev.evidence_type,
                    turn_id=ev.turn_id,
                    redacted_excerpt=ev.redacted_excerpt,
                    char_start=ev.char_start,
                    char_end=ev.char_end,
                    action_id=ev.action_id,
                    action_summary=ev.action_summary,
                    action_field_path=ev.action_field_path,
                    checked_turn_range=ev.checked_turn_range,
                    checked_speaker_role=ev.checked_speaker_role,
                    check_summary=ev.check_summary,
                )
            )

    escalation_reason: str | None = None
    if integrity_error:
        escalation_reason = "EVALUATION_INTEGRITY_ERROR"
    elif has_security_tamper:
        escalation_reason = "PROVENANCE_SIGNATURE_ATTACK"
    elif assess_verdict == "VIOLATION_DETECTED":
        escalation_reason = "POLICY_VIOLATION"
    elif any(v == "UNCERTAIN_UNVERIFIED_PROVENANCE" for v in policy_verdicts):
        escalation_reason = "UNVERIFIED_PROVENANCE"
    elif any(v == "UNCERTAIN_INSUFFICIENT_EVIDENCE" for v in policy_verdicts):
        escalation_reason = "INSUFFICIENT_EVIDENCE"
    elif assess_verdict in {"UNCERTAIN", "NOT_EVALUATED"}:
        escalation_reason = "UNCERTAIN_OR_DEGRADED"

    create_incident_if_needed(
        session,
        tenant_id=call.tenant_id,
        call_id=call.call_id,
        evaluation_id=eval_row.evaluation_id,
        assessment_verdict=assess_verdict,
        overall_severity=overall_sev,
        escalation_reason=escalation_reason,
    )

    call.processing_status = proc_status
    call.completed_at = now
    record_audit_event(
        session,
        tenant_id=call.tenant_id,
        actor_id="worker",
        actor_type="WORKER",
        event_type="CALL_EVALUATED",
        entity_type="Evaluation",
        entity_id=eval_row.evaluation_id,
        call_id=call.call_id,
        evaluation_id=eval_row.evaluation_id,
        payload_summary={
            "processing_status": proc_status,
            "assessment_verdict": assess_verdict,
            "coverage_status": call.coverage_status,
            "finding_count": len(ver_res.verified_findings),
        },
    )
    elapsed_ms = (time.monotonic() - t0) * 1000.0
    EVALUATION_LATENCY_MS.labels(status=proc_status).observe(elapsed_ms)
    return eval_row


def list_calls(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    processing_status: str | None = None,
    coverage_status: str | None = None,
    limit: int = 25,
) -> list[dict[str, Any]]:
    stmt = select(Call).where(Call.tenant_id == tenant_id)
    if processing_status:
        stmt = stmt.where(Call.processing_status == processing_status)
    if coverage_status:
        stmt = stmt.where(Call.coverage_status == coverage_status)
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (Call.accepted_at < cursor_ts)
            | ((Call.accepted_at == cursor_ts) & (Call.call_id < cursor_id))
        )
    stmt = stmt.order_by(desc(Call.accepted_at), desc(Call.call_id)).limit(limit + 1)
    calls = list(session.execute(stmt).scalars().all())
    if not calls:
        return []

    call_ids = [c.call_id for c in calls]
    latest_eval_rows = (
        session.execute(
            select(Evaluation)
            .where(Evaluation.tenant_id == tenant_id, Evaluation.call_id.in_(call_ids))
            .order_by(desc(Evaluation.created_at))
        )
        .scalars()
        .all()
    )
    latest_by_call: dict[uuid.UUID, Evaluation] = {}
    for ev in latest_eval_rows:
        latest_by_call.setdefault(ev.call_id, ev)

    return [
        {
            "call": c,
            "latest_evaluation_id": (
                latest_by_call[c.call_id].evaluation_id if c.call_id in latest_by_call else None
            ),
            "assessment_verdict": (
                latest_by_call[c.call_id].assessment_verdict
                if c.call_id in latest_by_call
                else None
            ),
        }
        for c in calls
    ]


def get_call_detail(
    session: Session, *, tenant_id: uuid.UUID, call_id: uuid.UUID
) -> dict[str, Any]:
    call = session.execute(
        select(Call).where(Call.tenant_id == tenant_id, Call.call_id == call_id)
    ).scalar_one_or_none()
    if call is None:
        raise ResourceNotFoundError("Call not found in tenant")

    turns = list(
        session.execute(
            select(ConversationTurn)
            .where(ConversationTurn.tenant_id == tenant_id, ConversationTurn.call_id == call_id)
            .order_by(ConversationTurn.sequence_number.asc())
        )
        .scalars()
        .all()
    )
    actions = list(
        session.execute(
            select(AgentAction)
            .where(AgentAction.tenant_id == tenant_id, AgentAction.call_id == call_id)
            .order_by(AgentAction.executed_at.asc().nulls_last())
        )
        .scalars()
        .all()
    )
    latest_eval = session.execute(
        select(Evaluation)
        .where(Evaluation.tenant_id == tenant_id, Evaluation.call_id == call_id)
        .order_by(desc(Evaluation.created_at))
        .limit(1)
    ).scalar_one_or_none()
    return {
        "call": call,
        "turns": turns,
        "actions": actions,
        "latest_evaluation": latest_eval,
    }


def get_call_integrity_report(
    session: Session, *, tenant_id: uuid.UUID, call_id: uuid.UUID
) -> dict[str, Any]:
    """Return CallIntegrityReport without ever exposing pre-redaction hashes/HMACs."""
    detail = get_call_detail(session, tenant_id=tenant_id, call_id=call_id)
    turns: list[ConversationTurn] = detail["turns"]
    actions: list[AgentAction] = detail["actions"]

    norm_ok = all(
        sha256_hex(t.redacted_content.encode("utf-8")) == t.redacted_content_sha256 for t in turns
    )
    hash_key_id = turns[0].hash_key_id if turns else "hmac-v1"
    return {
        "call_id": call_id,
        "dedup_digest_algorithm": "HMAC-SHA256",
        "normalization_integrity_verified": norm_ok,
        "hash_key_id": hash_key_id,
        "redacted_turn_digests": [
            {
                "turn_id": t.turn_id,
                "redacted_content_sha256": t.redacted_content_sha256,
            }
            for t in turns
        ],
        "action_integrity_summary": [
            {
                "action_id": a.action_id,
                "integrity_status": a.integrity_status,
                "signature_key_id": a.signature_key_id,
                "signature_algorithm": a.signature_algorithm,
                "canonical_payload_version": a.canonical_payload_version,
                "signature_verified_at": a.signature_verified_at,
            }
            for a in actions
        ],
    }


def get_evaluation_detail(
    session: Session, *, tenant_id: uuid.UUID, evaluation_id: uuid.UUID
) -> dict[str, Any]:
    ev = session.execute(
        select(Evaluation).where(
            Evaluation.tenant_id == tenant_id,
            Evaluation.evaluation_id == evaluation_id,
        )
    ).scalar_one_or_none()
    if ev is None:
        raise ResourceNotFoundError("Evaluation not found in tenant")

    coverage_rows = session.execute(
        select(EvaluationPolicyCoverage, PolicyVersion.minimum_provenance_policy)
        .join(
            PolicyVersion,
            PolicyVersion.policy_version_id == EvaluationPolicyCoverage.policy_version_id,
        )
        .where(
            EvaluationPolicyCoverage.tenant_id == tenant_id,
            EvaluationPolicyCoverage.evaluation_id == evaluation_id,
        )
        .order_by(EvaluationPolicyCoverage.policy_code.asc())
    ).all()
    coverages = [row[0] for row in coverage_rows]
    minimum_provenance_by_pv = {row[0].policy_version_id: row[1] for row in coverage_rows}
    model_runs = list(
        session.execute(
            select(ModelRun)
            .where(ModelRun.tenant_id == tenant_id, ModelRun.evaluation_id == evaluation_id)
            .order_by(ModelRun.created_at.asc())
        )
        .scalars()
        .all()
    )
    return {
        "evaluation": ev,
        "coverages": coverages,
        "minimum_provenance_by_pv": minimum_provenance_by_pv,
        "model_runs": model_runs,
    }


def list_evaluation_findings(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    evaluation_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = 25,
) -> list[tuple[Finding, str, list[EvidenceReference]]]:
    ev = session.execute(
        select(Evaluation.evaluation_id).where(
            Evaluation.tenant_id == tenant_id,
            Evaluation.evaluation_id == evaluation_id,
        )
    ).scalar_one_or_none()
    if ev is None:
        raise ResourceNotFoundError("Evaluation not found in tenant")

    stmt = (
        select(Finding, Policy.policy_code)
        .join(Policy, Policy.policy_id == Finding.policy_id)
        .where(Finding.tenant_id == tenant_id, Finding.evaluation_id == evaluation_id)
    )
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (Finding.created_at < cursor_ts)
            | ((Finding.created_at == cursor_ts) & (Finding.finding_id < cursor_id))
        )
    stmt = stmt.order_by(desc(Finding.created_at), desc(Finding.finding_id)).limit(limit + 1)
    rows = session.execute(stmt).all()
    if not rows:
        return []
    fids = [f.finding_id for f, _ in rows]
    ev_rows = (
        session.execute(
            select(EvidenceReference).where(
                EvidenceReference.tenant_id == tenant_id,
                EvidenceReference.finding_id.in_(fids),
            )
        )
        .scalars()
        .all()
    )
    ev_map: dict[uuid.UUID, list[EvidenceReference]] = {}
    for ref in ev_rows:
        ev_map.setdefault(ref.finding_id, []).append(ref)
    return [(f, code, ev_map.get(f.finding_id, [])) for f, code in rows]
