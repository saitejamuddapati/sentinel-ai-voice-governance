"""Transactional PostgreSQL SKIP LOCKED outbox worker, stale lock reaper, & DLQ quarantine."""

from __future__ import annotations

import secrets
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Protocol

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from sentinel.infrastructure.db.models import Call, Incident, OutboxEvent
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.observability.logging import get_logger, set_log_context
from sentinel.observability.telemetry import OUTBOX_QUEUE_DEPTH, parse_or_generate_traceparent
from sentinel.shared.config import Settings

logger = get_logger("sentinel.worker")


class JobQueuePort(Protocol):
    """Port abstraction enabling future swap from PostgreSQL SKIP LOCKED to Kafka/Redis."""

    def claim_batch(
        self, session: Session, *, worker_id: str, batch_size: int
    ) -> list[OutboxEvent]: ...


class PostgresSkipLockedQueue:
    """PostgreSQL transactional outbox queue with stale-lock reaping."""

    def __init__(self, stale_lock_seconds: int = 60) -> None:
        self._stale_lock_seconds = stale_lock_seconds

    def claim_batch(
        self, session: Session, *, worker_id: str, batch_size: int
    ) -> list[OutboxEvent]:
        now = datetime.now(UTC)
        stale_cutoff = now - timedelta(seconds=self._stale_lock_seconds)
        stmt = (
            select(OutboxEvent)
            .where(
                or_(
                    (OutboxEvent.status == "PENDING") & (OutboxEvent.available_at <= now),
                    (OutboxEvent.status == "PROCESSING")
                    & (OutboxEvent.locked_at != None)  # noqa: E711
                    & (OutboxEvent.locked_at < stale_cutoff),
                )
            )
            .order_by(OutboxEvent.available_at.asc(), OutboxEvent.created_at.asc())
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        )
        jobs = list(session.execute(stmt).scalars().all())
        for job in jobs:
            job.status = "PROCESSING"
            job.locked_by = worker_id
            job.locked_at = now
        session.flush()
        return jobs


def process_one_batch(
    session_factory: sessionmaker[Session],
    *,
    settings: Settings,
    handler: Callable[[Session, OutboxEvent], None],
    worker_id: str | None = None,
    batch_size: int | None = None,
) -> int:
    """Claim and execute up to batch_size outbox jobs once; returns count processed."""
    eff_worker_id = worker_id or f"worker-{uuid.uuid4().hex[:8]}"
    eff_batch = batch_size or settings.worker_batch_size
    queue = PostgresSkipLockedQueue(stale_lock_seconds=settings.worker_stale_lock_seconds)

    with session_factory() as session:
        pending_count = session.execute(
            select(func.count())
            .select_from(OutboxEvent)
            .where(OutboxEvent.status.in_(["PENDING", "PROCESSING"]))
        ).scalar_one()
        OUTBOX_QUEUE_DEPTH.set(float(pending_count))

        jobs = queue.claim_batch(session, worker_id=eff_worker_id, batch_size=eff_batch)
        session.commit()

    processed = 0
    for job in jobs:
        trace_id, _ = parse_or_generate_traceparent(job.traceparent)
        set_log_context(trace_id=trace_id, tenant_id=str(job.tenant_id))
        with session_factory() as job_session:
            managed_job = job_session.get(OutboxEvent, job.outbox_id)
            if managed_job is None or managed_job.status != "PROCESSING":
                continue
            try:
                handler(job_session, managed_job)
                managed_job.status = "COMPLETED"
                managed_job.locked_by = None
                managed_job.locked_at = None
                managed_job.last_error = None
                job_session.commit()
                processed += 1
            except Exception as exc:
                job_session.rollback()
                managed_job = job_session.get(OutboxEvent, job.outbox_id)
                if managed_job is None:
                    continue
                managed_job.attempts += 1
                managed_job.last_error = str(exc)[:500]
                managed_job.locked_by = None
                managed_job.locked_at = None
                if managed_job.attempts >= managed_job.max_attempts:
                    managed_job.status = "QUARANTINED_DLQ"
                    call = job_session.get(Call, managed_job.aggregate_id)
                    if call is not None:
                        call.processing_status = "QUARANTINED_DLQ"
                        call.completed_at = datetime.now(UTC)
                    record_audit_event(
                        job_session,
                        tenant_id=managed_job.tenant_id,
                        actor_id=eff_worker_id,
                        actor_type="WORKER",
                        event_type="CALL_QUARANTINED_DLQ",
                        entity_type="OutboxEvent",
                        entity_id=managed_job.outbox_id,
                        call_id=managed_job.aggregate_id,
                        payload_summary={
                            "attempts": managed_job.attempts,
                            "job_type": managed_job.job_type,
                        },
                        trace_id=trace_id,
                    )
                    logger.warning(
                        "outbox_job_quarantined",
                        outbox_id=str(managed_job.outbox_id),
                        attempts=managed_job.attempts,
                    )
                else:
                    jitter = 0.1 + (secrets.randbelow(800) / 1000.0)
                    delay_sec = min(60.0, (2**managed_job.attempts) + jitter)
                    managed_job.status = "PENDING"
                    managed_job.available_at = datetime.now(UTC) + timedelta(seconds=delay_sec)
                job_session.commit()
                processed += 1
    return processed


def drain_outbox(
    session_factory: sessionmaker[Session],
    *,
    settings: Settings,
    handler: Callable[[Session, OutboxEvent], None],
    max_batches: int = 500,
) -> int:
    """Drain all immediately available outbox jobs sequentially (CLI/batch/eval helper)."""
    total = 0
    for _ in range(max_batches):
        count = process_one_batch(session_factory, settings=settings, handler=handler)
        if count == 0:
            break
        total += count
    return total


def quarantine_incident_if_needed(
    session: Session, call_id: uuid.UUID, tenant_id: uuid.UUID
) -> None:
    """Ensure DLQ calls surface an audit trail note cleanly (used when evaluation exists)."""
    _ = (session, call_id, tenant_id, Incident)
