"""VoiceAgent registry, tool allowlist catalog, policy bindings, and Ed25519 signing keys."""

from __future__ import annotations

import base64
import uuid
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import (
    Policy,
    TenantSigningKey,
    VoiceAgent,
    VoiceAgentPolicy,
)
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.shared.enums import SigningKeyStatus
from sentinel.shared.errors import ConflictError, ResourceNotFoundError, ValidationError
from sentinel.shared.tenant import PrincipalContext


def register_voice_agent(
    session: Session,
    *,
    principal: PrincipalContext,
    external_agent_key: str,
    name: str,
    domain: str,
    assigned_policy_ids: list[uuid.UUID] | None = None,
    allowed_tool_catalog: list[str] | None = None,
) -> dict[str, Any]:
    existing = session.execute(
        select(VoiceAgent).where(
            VoiceAgent.tenant_id == principal.tenant_id,
            VoiceAgent.external_agent_key == external_agent_key.strip(),
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(
            f"VoiceAgent external_agent_key '{external_agent_key}' already exists in tenant"
        )

    policy_ids = list(dict.fromkeys(assigned_policy_ids or []))
    if policy_ids:
        found = (
            session.execute(
                select(Policy.policy_id).where(
                    Policy.tenant_id == principal.tenant_id,
                    Policy.policy_id.in_(policy_ids),
                )
            )
            .scalars()
            .all()
        )
        if len(found) != len(policy_ids):
            raise ValidationError("One or more assigned_policy_ids do not belong to tenant")

    agent = VoiceAgent(
        voice_agent_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        external_agent_key=external_agent_key.strip(),
        name=name.strip(),
        domain=domain.strip(),
        allowed_tool_catalog=allowed_tool_catalog,
        status="ACTIVE",
    )
    session.add(agent)
    session.flush()
    for pid in policy_ids:
        session.add(
            VoiceAgentPolicy(
                voice_agent_id=agent.voice_agent_id,
                policy_id=pid,
                tenant_id=principal.tenant_id,
            )
        )

    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id or principal.credential_id),
        actor_type=principal.principal_type,
        event_type="VOICE_AGENT_REGISTERED",
        entity_type="VoiceAgent",
        entity_id=agent.voice_agent_id,
        payload_summary={
            "external_agent_key": agent.external_agent_key,
            "domain": agent.domain,
            "assigned_policy_count": len(policy_ids),
        },
    )
    session.commit()
    return {
        "voice_agent_id": agent.voice_agent_id,
        "tenant_id": agent.tenant_id,
        "external_agent_key": agent.external_agent_key,
        "name": agent.name,
        "domain": agent.domain,
        "assigned_policy_ids": policy_ids,
        "allowed_tool_catalog": agent.allowed_tool_catalog,
        "status": agent.status,
        "created_at": agent.created_at,
    }


def list_voice_agents(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = 25,
) -> list[dict[str, Any]]:
    stmt = select(VoiceAgent).where(VoiceAgent.tenant_id == tenant_id)
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (VoiceAgent.created_at < cursor_ts)
            | ((VoiceAgent.created_at == cursor_ts) & (VoiceAgent.voice_agent_id < cursor_id))
        )
    stmt = stmt.order_by(desc(VoiceAgent.created_at), desc(VoiceAgent.voice_agent_id)).limit(
        limit + 1
    )
    agents = session.execute(stmt).scalars().all()
    if not agents:
        return []

    agent_ids = [a.voice_agent_id for a in agents]
    links = session.execute(
        select(VoiceAgentPolicy.voice_agent_id, VoiceAgentPolicy.policy_id).where(
            VoiceAgentPolicy.tenant_id == tenant_id,
            VoiceAgentPolicy.voice_agent_id.in_(agent_ids),
        )
    ).all()
    policy_map: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    for aid, pid in links:
        policy_map[aid].append(pid)

    return [
        {
            "voice_agent_id": a.voice_agent_id,
            "tenant_id": a.tenant_id,
            "external_agent_key": a.external_agent_key,
            "name": a.name,
            "domain": a.domain,
            "assigned_policy_ids": policy_map[a.voice_agent_id],
            "allowed_tool_catalog": a.allowed_tool_catalog,
            "status": a.status,
            "created_at": a.created_at,
        }
        for a in agents
    ]


def register_signing_key(
    session: Session,
    *,
    principal: PrincipalContext,
    key_id: str,
    public_key: str,
    voice_agent_id: uuid.UUID | None = None,
    algorithm: str = "Ed25519",
    status: str = SigningKeyStatus.ACTIVE.value,
    valid_from: datetime | None = None,
    expires_at: datetime | None = None,
) -> TenantSigningKey:
    """Validate and register an asymmetric Ed25519 public verification key."""
    if algorithm != "Ed25519":
        raise ValidationError("Only Ed25519 asymmetric public keys are supported")
    if status not in {s.value for s in SigningKeyStatus}:
        raise ValidationError("Invalid signing key status")

    try:
        pub_bytes = base64.b64decode(public_key.strip(), validate=True)
        Ed25519PublicKey.from_public_bytes(pub_bytes)
    except Exception as exc:
        raise ValidationError(
            "public_key must be base64-encoded 32-byte raw Ed25519 public key"
        ) from exc

    if voice_agent_id is not None:
        agent = session.execute(
            select(VoiceAgent).where(
                VoiceAgent.tenant_id == principal.tenant_id,
                VoiceAgent.voice_agent_id == voice_agent_id,
            )
        ).scalar_one_or_none()
        if agent is None:
            raise ResourceNotFoundError("VoiceAgent not found within tenant")

    existing = session.execute(
        select(TenantSigningKey).where(
            TenantSigningKey.tenant_id == principal.tenant_id,
            TenantSigningKey.key_id == key_id.strip(),
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(f"Signing key '{key_id}' already registered for tenant")

    eff_valid_from = valid_from or datetime.now(UTC)
    if expires_at is not None and expires_at <= eff_valid_from:
        raise ValidationError("expires_at must be strictly after valid_from")

    row = TenantSigningKey(
        signing_key_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        voice_agent_id=voice_agent_id,
        key_id=key_id.strip(),
        algorithm="Ed25519",
        public_key=public_key.strip(),
        status=status,
        valid_from=eff_valid_from,
        expires_at=expires_at,
        revoked_at=datetime.now(UTC) if status == SigningKeyStatus.REVOKED.value else None,
    )
    session.add(row)
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id or principal.credential_id),
        actor_type=principal.principal_type,
        event_type="SIGNING_KEY_REGISTERED",
        entity_type="TenantSigningKey",
        entity_id=row.signing_key_id,
        payload_summary={
            "key_id": row.key_id,
            "voice_agent_id": str(voice_agent_id) if voice_agent_id else None,
            "status": row.status,
        },
    )
    session.commit()
    return row


def list_signing_keys(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = 25,
) -> list[TenantSigningKey]:
    stmt = select(TenantSigningKey).where(TenantSigningKey.tenant_id == tenant_id)
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (TenantSigningKey.created_at < cursor_ts)
            | (
                (TenantSigningKey.created_at == cursor_ts)
                & (TenantSigningKey.signing_key_id < cursor_id)
            )
        )
    stmt = stmt.order_by(
        desc(TenantSigningKey.created_at), desc(TenantSigningKey.signing_key_id)
    ).limit(limit + 1)
    return list(session.execute(stmt).scalars().all())
