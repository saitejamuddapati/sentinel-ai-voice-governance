"""Automated incident escalation and cursor-paginated incident queries."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import (
    Evaluation,
    EvaluationPolicyCoverage,
    EvidenceReference,
    Finding,
    HumanReview,
    Incident,
    Policy,
)
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.shared.errors import ResourceNotFoundError


def create_incident_if_needed(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    call_id: uuid.UUID,
    evaluation_id: uuid.UUID,
    assessment_verdict: str,
    overall_severity: str,
    escalation_reason: str | None,
    trace_id: str = "",
) -> Incident | None:
    """Create at most one Incident per Evaluation whenever escalation is triggered."""
    if not escalation_reason and assessment_verdict not in {
        "VIOLATION_DETECTED",
        "UNCERTAIN",
        "NOT_EVALUATED",
    }:
        return None

    existing = session.execute(
        select(Incident).where(
            Incident.tenant_id == tenant_id,
            Incident.evaluation_id == evaluation_id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return existing

    reason = escalation_reason or f"VERDICT_{assessment_verdict}"
    inc = Incident(
        incident_id=uuid.uuid4(),
        tenant_id=tenant_id,
        call_id=call_id,
        evaluation_id=evaluation_id,
        incident_status="OPEN",
        severity=overall_severity if overall_severity != "NONE" else "MEDIUM",
        escalation_reason=reason[:64],
        version=1,
    )
    session.add(inc)
    session.flush()
    record_audit_event(
        session,
        tenant_id=tenant_id,
        actor_id="worker",
        actor_type="WORKER",
        event_type="INCIDENT_OPENED",
        entity_type="Incident",
        entity_id=inc.incident_id,
        call_id=call_id,
        evaluation_id=evaluation_id,
        payload_summary={"severity": inc.severity, "escalation_reason": inc.escalation_reason},
        trace_id=trace_id,
    )
    return inc


def list_incidents(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    status_filter: str | None = None,
    severity_filter: str | None = None,
    limit: int = 25,
) -> list[Incident]:
    stmt = select(Incident).where(Incident.tenant_id == tenant_id)
    if status_filter:
        stmt = stmt.where(Incident.incident_status == status_filter)
    if severity_filter:
        stmt = stmt.where(Incident.severity == severity_filter)
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (Incident.created_at < cursor_ts)
            | ((Incident.created_at == cursor_ts) & (Incident.incident_id < cursor_id))
        )
    stmt = stmt.order_by(desc(Incident.created_at), desc(Incident.incident_id)).limit(limit + 1)
    return list(session.execute(stmt).scalars().all())


def get_incident_detail(
    session: Session, *, tenant_id: uuid.UUID, incident_id: uuid.UUID
) -> dict[str, Any]:
    inc = session.execute(
        select(Incident).where(
            Incident.tenant_id == tenant_id,
            Incident.incident_id == incident_id,
        )
    ).scalar_one_or_none()
    if inc is None:
        raise ResourceNotFoundError("Incident not found in tenant")

    eval_row = session.execute(
        select(Evaluation).where(
            Evaluation.tenant_id == tenant_id,
            Evaluation.evaluation_id == inc.evaluation_id,
        )
    ).scalar_one()

    coverages = (
        session.execute(
            select(EvaluationPolicyCoverage).where(
                EvaluationPolicyCoverage.tenant_id == tenant_id,
                EvaluationPolicyCoverage.evaluation_id == inc.evaluation_id,
            )
        )
        .scalars()
        .all()
    )

    finding_rows = session.execute(
        select(Finding, Policy.policy_code)
        .join(Policy, Policy.policy_id == Finding.policy_id)
        .where(Finding.tenant_id == tenant_id, Finding.evaluation_id == inc.evaluation_id)
        .order_by(Finding.created_at.asc())
    ).all()
    finding_ids = [f.finding_id for f, _ in finding_rows]
    ev_rows = (
        session.execute(
            select(EvidenceReference).where(
                EvidenceReference.tenant_id == tenant_id,
                EvidenceReference.finding_id.in_(finding_ids),
            )
        )
        .scalars()
        .all()
        if finding_ids
        else []
    )
    ev_by_finding: dict[uuid.UUID, list[EvidenceReference]] = {}
    for ev in ev_rows:
        ev_by_finding.setdefault(ev.finding_id, []).append(ev)

    reviews = (
        session.execute(
            select(HumanReview)
            .where(
                HumanReview.tenant_id == tenant_id,
                HumanReview.incident_id == inc.incident_id,
            )
            .order_by(desc(HumanReview.created_at))
        )
        .scalars()
        .all()
    )

    return {
        "incident": inc,
        "evaluation": eval_row,
        "coverages": coverages,
        "findings": [(f, code, ev_by_finding.get(f.finding_id, [])) for f, code in finding_rows],
        "reviews": reviews,
    }
