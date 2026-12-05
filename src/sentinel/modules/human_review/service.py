"""Human-in-the-loop incident review workflow with atomic optimistic locking (409)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import Finding, HumanReview, Incident
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.shared.enums import IncidentStatus, ReviewVerdict
from sentinel.shared.errors import (
    AuthorizationError,
    ConflictError,
    ResourceNotFoundError,
    ValidationError,
)
from sentinel.shared.tenant import PrincipalContext

_VERDICT_TO_INCIDENT_STATUS = {
    ReviewVerdict.CONFIRM.value: IncidentStatus.CONFIRMED.value,
    ReviewVerdict.FALSE_POSITIVE.value: IncidentStatus.FALSE_POSITIVE.value,
    ReviewVerdict.ESCALATE.value: IncidentStatus.ESCALATED.value,
    ReviewVerdict.NEEDS_INFO.value: IncidentStatus.IN_REVIEW.value,
}


def submit_human_review(
    session: Session,
    *,
    principal: PrincipalContext,
    incident_id: uuid.UUID,
    verdict: str,
    comment: str,
    expected_version: int,
) -> tuple[HumanReview, Incident]:
    """Submit audited human review with atomic optimistic version check & non-overridable guard."""
    if not comment.strip():
        raise ValidationError("Review rationale comment is mandatory")
    new_inc_status = _VERDICT_TO_INCIDENT_STATUS.get(verdict)
    if new_inc_status is None:
        raise ValidationError(f"Unsupported review verdict '{verdict}'")

    inc = session.execute(
        select(Incident).where(
            Incident.tenant_id == principal.tenant_id,
            Incident.incident_id == incident_id,
        )
    ).scalar_one_or_none()
    if inc is None:
        raise ResourceNotFoundError("Incident not found in tenant")

    if verdict == ReviewVerdict.FALSE_POSITIVE.value:
        blocking = session.execute(
            select(Finding.finding_id).where(
                Finding.tenant_id == principal.tenant_id,
                Finding.evaluation_id == inc.evaluation_id,
                Finding.non_overridable == True,  # noqa: E712
            )
        ).first()
        if blocking is not None:
            raise AuthorizationError(
                "Cannot override a non_overridable CRITICAL deterministic finding as FALSE_POSITIVE"
            )

    now = datetime.now(UTC)
    res = session.execute(
        update(Incident)
        .where(
            Incident.tenant_id == principal.tenant_id,
            Incident.incident_id == incident_id,
            Incident.version == expected_version,
        )
        .values(
            incident_status=new_inc_status,
            assigned_reviewer_id=principal.user_id,
            version=expected_version + 1,
            updated_at=now,
        )
    )
    if res.rowcount == 0:  # type: ignore[attr-defined]
        raise ConflictError(
            f"Optimistic lock conflict: incident version != expected_version ({expected_version})"
        )

    reviewer_uuid = principal.user_id
    if reviewer_uuid is None:
        raise AuthorizationError("Human user identity is required to submit reviews")

    review = HumanReview(
        review_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        incident_id=incident_id,
        reviewer_user_id=reviewer_uuid,
        verdict=verdict,
        comment=comment.strip(),
        created_at=now,
    )
    session.add(review)
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(reviewer_uuid),
        actor_type="HUMAN_USER",
        event_type="HUMAN_REVIEW_SUBMITTED",
        entity_type="Incident",
        entity_id=incident_id,
        call_id=inc.call_id,
        evaluation_id=inc.evaluation_id,
        payload_summary={
            "verdict": verdict,
            "new_incident_status": new_inc_status,
            "expected_version": expected_version,
        },
        trace_id=principal.trace_id,
    )
    session.commit()
    session.refresh(inc)
    return review, inc
