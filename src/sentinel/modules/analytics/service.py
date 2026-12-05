"""Tenant-scoped SQL telemetry and safety posture aggregation."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import Call, Evaluation, Incident, ModelRun, OutboxEvent


def get_analytics_overview(session: Session, *, tenant_id: uuid.UUID) -> dict[str, Any]:
    """Compute real database metrics for Overview & Performance Monitoring screens."""
    total_calls = int(
        session.execute(
            select(func.count()).select_from(Call).where(Call.tenant_id == tenant_id)
        ).scalar_one()
    )
    violation_count = int(
        session.execute(
            select(func.count())
            .select_from(Evaluation)
            .where(
                Evaluation.tenant_id == tenant_id,
                Evaluation.assessment_verdict == "VIOLATION_DETECTED",
            )
        ).scalar_one()
    )
    uncertain_count = int(
        session.execute(
            select(func.count())
            .select_from(Evaluation)
            .where(
                Evaluation.tenant_id == tenant_id,
                Evaluation.assessment_verdict == "UNCERTAIN",
            )
        ).scalar_one()
    )
    degraded_count = int(
        session.execute(
            select(func.count())
            .select_from(Call)
            .where(
                Call.tenant_id == tenant_id,
                Call.processing_status.in_(
                    [
                        "COMPLETED_DEGRADED",
                        "FAILED",
                        "QUARANTINED_DLQ",
                        "EVALUATION_INTEGRITY_ERROR",
                    ]
                ),
            )
        ).scalar_one()
    )
    open_incidents = int(
        session.execute(
            select(func.count())
            .select_from(Incident)
            .where(
                Incident.tenant_id == tenant_id,
                Incident.incident_status.in_(["OPEN", "IN_REVIEW", "ESCALATED"]),
            )
        ).scalar_one()
    )

    latencies = (
        session.execute(
            select(func.extract("epoch", Call.completed_at - Call.accepted_at) * 1000.0).where(
                Call.tenant_id == tenant_id,
                Call.completed_at != None,  # noqa: E711
            )
        )
        .scalars()
        .all()
    )
    sorted_lat = sorted(max(0.0, float(x)) for x in latencies if x is not None)
    p95_ms: float | None = None
    p50_ms: float | None = None
    if sorted_lat:
        p50_ms = round(sorted_lat[int(0.50 * (len(sorted_lat) - 1))], 2)
        p95_ms = round(sorted_lat[int(0.95 * (len(sorted_lat) - 1))], 2)

    queue_depth = int(
        session.execute(
            select(func.count())
            .select_from(OutboxEvent)
            .where(
                OutboxEvent.tenant_id == tenant_id,
                OutboxEvent.status.in_(["PENDING", "PROCESSING"]),
            )
        ).scalar_one()
    )

    ai_runs = int(
        session.execute(
            select(func.count()).select_from(ModelRun).where(ModelRun.tenant_id == tenant_id)
        ).scalar_one()
    )

    return {
        "total_calls": total_calls,
        "violation_count": violation_count,
        "uncertain_count": uncertain_count,
        "degraded_count": degraded_count,
        "open_incidents": open_incidents,
        "p95_audit_latency_ms": p95_ms,
        "p50_audit_latency_ms": p50_ms,
        "queue_depth": queue_depth,
        "model_run_count": ai_runs,
    }
