"""Append-only audit logging backed by audit_events table (REVOKE UPDATE, DELETE)."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import AuditEvent
from sentinel.observability.logging import get_trace_id
from sentinel.shared.crypto import sha256_hex

_BLOCKED_SUMMARY_KEYS = {
    "raw_content",
    "raw_payload",
    "raw_content_sha256",
    "raw_content_hmac",
    "normalized_content_hmac",
    "payload_hmac",
    "event_signature",
    "password",
    "api_key",
}


def _sanitize_summary(payload: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for k, v in payload.items():
        if k in _BLOCKED_SUMMARY_KEYS:
            continue
        if isinstance(v, dict):
            cleaned[k] = _sanitize_summary(v)
        else:
            cleaned[k] = v
    return cleaned


def record_audit_event(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    actor_id: str,
    actor_type: str,
    event_type: str,
    entity_type: str,
    entity_id: uuid.UUID,
    payload_summary: dict[str, Any] | None = None,
    call_id: uuid.UUID | None = None,
    evaluation_id: uuid.UUID | None = None,
    policy_version_id: uuid.UUID | None = None,
    trace_id: str | None = None,
) -> AuditEvent:
    """Append an immutable AuditEvent row with sequential prev_event_hash linkage."""
    prev_row = session.execute(
        select(AuditEvent)
        .where(AuditEvent.tenant_id == tenant_id)
        .order_by(desc(AuditEvent.occurred_at), desc(AuditEvent.audit_event_id))
        .limit(1)
    ).scalar_one_or_none()

    prev_hash: str | None = None
    if prev_row is not None:
        canonical = json.dumps(
            {
                "audit_event_id": str(prev_row.audit_event_id),
                "event_type": prev_row.event_type,
                "entity_id": str(prev_row.entity_id),
                "occurred_at": prev_row.occurred_at.isoformat(),
                "prev_event_hash": prev_row.prev_event_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        prev_hash = sha256_hex(canonical)

    safe_summary = _sanitize_summary(payload_summary or {})
    row = AuditEvent(
        audit_event_id=uuid.uuid4(),
        tenant_id=tenant_id,
        trace_id=trace_id or get_trace_id() or str(uuid.uuid4()),
        actor_id=actor_id,
        actor_type=actor_type,
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        call_id=call_id,
        evaluation_id=evaluation_id,
        policy_version_id=policy_version_id,
        payload_summary=safe_summary,
        prev_event_hash=prev_hash,
        occurred_at=datetime.now(UTC),
    )
    session.add(row)
    return row
