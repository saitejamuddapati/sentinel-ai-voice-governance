"""Complete 23-table SQLAlchemy 2.x ORM definitions matching 05-database-and-logical-schema.md."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from sentinel.infrastructure.db.base import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


# 1. organizations
class Organization(Base):
    __tablename__ = "organizations"
    __table_args__ = (
        UniqueConstraint("slug", name="uq_organizations_slug"),
        CheckConstraint("status IN ('ACTIVE','SUSPENDED')", name="status"),
        CheckConstraint("retention_days > 0", name="retention_days_pos"),
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False, default=365)
    pii_masking_profile: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 2. users
class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),
        UniqueConstraint("tenant_id", "user_id", name="uq_users_tenant_user"),
        CheckConstraint("status IN ('ACTIVE','DISABLED')", name="status"),
        Index("ix_users_tenant_status", "tenant_id", "status"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 3. roles
class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (UniqueConstraint("name", name="uq_roles_name"),)

    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    permissions: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


# 4. user_roles
class UserRole(Base):
    __tablename__ = "user_roles"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "user_id"],
            ["users.tenant_id", "users.user_id"],
            name="fk_user_roles_tenant_user",
        ),
        Index("ix_user_roles_tenant_user", "tenant_id", "user_id"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    role_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("roles.role_id"), primary_key=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 5. voice_agents
class VoiceAgent(Base):
    __tablename__ = "voice_agents"
    __table_args__ = (
        UniqueConstraint("tenant_id", "external_agent_key", name="uq_voice_agents_ext_key"),
        UniqueConstraint("tenant_id", "voice_agent_id", name="uq_voice_agents_tenant_agent"),
        Index("ix_voice_agents_tenant_status", "tenant_id", "status"),
    )

    voice_agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    external_agent_key: Mapped[str] = mapped_column(String(128), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(64), nullable=False)
    allowed_tool_catalog: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 13 (declared before #6 voice_agent_policies so Python ORM metadata orders cleanly)
class Policy(Base):
    __tablename__ = "policies"
    __table_args__ = (
        UniqueConstraint("tenant_id", "policy_code", name="uq_policies_tenant_code"),
        UniqueConstraint("tenant_id", "policy_id", name="uq_policies_tenant_policy"),
        ForeignKeyConstraint(
            ["tenant_id", "owner_user_id"],
            ["users.tenant_id", "users.user_id"],
            name="fk_policies_tenant_owner",
        ),
        Index("ix_policies_tenant_category", "tenant_id", "category"),
    )

    policy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    policy_code: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 6. voice_agent_policies
class VoiceAgentPolicy(Base):
    __tablename__ = "voice_agent_policies"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "voice_agent_id"],
            ["voice_agents.tenant_id", "voice_agents.voice_agent_id"],
            name="fk_vap_tenant_agent",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "policy_id"],
            ["policies.tenant_id", "policies.policy_id"],
            name="fk_vap_tenant_policy",
        ),
    )

    voice_agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    policy_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 7. api_credentials
class ApiCredential(Base):
    __tablename__ = "api_credentials"
    __table_args__ = (
        UniqueConstraint("key_hash", name="uq_api_credentials_key_hash"),
        CheckConstraint("status IN ('ACTIVE','REVOKED')", name="status"),
        ForeignKeyConstraint(
            ["tenant_id", "voice_agent_id"],
            ["voice_agents.tenant_id", "voice_agents.voice_agent_id"],
            name="fk_api_creds_tenant_agent",
        ),
        Index("ix_api_credentials_key_prefix", "key_prefix"),
    )

    credential_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    voice_agent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    key_prefix: Mapped[str] = mapped_column(String(16), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    scopes: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 8. tenant_signing_keys
class TenantSigningKey(Base):
    __tablename__ = "tenant_signing_keys"
    __table_args__ = (
        UniqueConstraint("tenant_id", "key_id", name="uq_signing_keys_tenant_key_id"),
        CheckConstraint("algorithm IN ('Ed25519')", name="algorithm"),
        CheckConstraint("status IN ('ACTIVE','ROTATING_GRACE','REVOKED')", name="status"),
        ForeignKeyConstraint(
            ["tenant_id", "voice_agent_id"],
            ["voice_agents.tenant_id", "voice_agents.voice_agent_id"],
            name="fk_signing_keys_tenant_agent",
        ),
    )

    signing_key_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    voice_agent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    key_id: Mapped[str] = mapped_column(String(64), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(16), nullable=False, default="Ed25519")
    public_key: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 10. calls (declared before #9 ingestion_events for FK metadata)
class Call(Base):
    __tablename__ = "calls"
    __table_args__ = (
        UniqueConstraint("tenant_id", "call_id", name="uq_calls_tenant_call"),
        UniqueConstraint("tenant_id", "external_call_id", name="uq_calls_tenant_ext_call"),
        ForeignKeyConstraint(
            ["tenant_id", "voice_agent_id"],
            ["voice_agents.tenant_id", "voice_agents.voice_agent_id"],
            name="fk_calls_tenant_agent",
        ),
        CheckConstraint(
            "processing_status IN ('INGESTED','NORMALIZED','EVALUATING','COMPLETED',"
            "'COMPLETED_DEGRADED','FAILED','QUARANTINED_DLQ','EVALUATION_INTEGRITY_ERROR')",
            name="processing_status",
        ),
        CheckConstraint(
            "coverage_status IN ('COMPLETE','TRANSCRIPT_INCOMPLETE','ACTIONS_UNAVAILABLE',"
            "'UNSUPPORTED_LANGUAGE')",
            name="coverage_status",
        ),
        Index("ix_calls_tenant_accepted_call", "tenant_id", text("accepted_at DESC, call_id DESC")),
    )

    call_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    voice_agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    external_call_id: Mapped[str] = mapped_column(String(128), nullable=False)
    id_token_key_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    call_status: Mapped[str] = mapped_column(String(24), nullable=False, default="COMPLETED")
    language: Mapped[str | None] = mapped_column(String(16), nullable=True)
    call_source: Mapped[str | None] = mapped_column(String(64), nullable=True)
    redacted_metadata: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False, default="INGESTED")
    coverage_status: Mapped[str] = mapped_column(String(32), nullable=False, default="COMPLETE")
    coverage_flags: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    accepted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


# 9. ingestion_events
class IngestionEvent(Base):
    __tablename__ = "ingestion_events"
    __table_args__ = (
        UniqueConstraint("tenant_id", "idempotency_key", name="uq_ingestion_tenant_idemp"),
        ForeignKeyConstraint(
            ["tenant_id", "call_id"],
            ["calls.tenant_id", "calls.call_id"],
            name="fk_ingestion_tenant_call",
        ),
        CheckConstraint(
            "ingestion_status IN ('ACCEPTED','DUPLICATE','REJECTED','QUARANTINED_DLQ')",
            name="ingestion_status",
        ),
        Index("ix_ingestion_tenant_received", "tenant_id", text("received_at DESC")),
    )

    ingestion_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    call_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    payload_hmac: Mapped[str] = mapped_column(String(64), nullable=False)
    hash_key_id: Mapped[str] = mapped_column(String(32), nullable=False)
    source_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    ingestion_status: Mapped[str] = mapped_column(String(24), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 11. conversation_turns
class ConversationTurn(Base):
    __tablename__ = "conversation_turns"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id", "call_id", "sequence_number", name="uq_turns_tenant_call_seq"
        ),
        UniqueConstraint("tenant_id", "turn_id", name="uq_turns_tenant_turn"),
        ForeignKeyConstraint(
            ["tenant_id", "call_id"],
            ["calls.tenant_id", "calls.call_id"],
            name="fk_turns_tenant_call",
        ),
        CheckConstraint(
            "speaker_role IN ('AGENT','CUSTOMER','SYSTEM','UNKNOWN')", name="speaker_role"
        ),
        Index("ix_turns_tenant_call_seq", "tenant_id", "call_id", "sequence_number"),
    )

    turn_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    call_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    external_turn_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    sequence_number: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker_role: Mapped[str] = mapped_column(String(16), nullable=False)
    turn_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    message_type: Mapped[str] = mapped_column(String(24), nullable=False, default="UTTERANCE")
    redacted_content: Mapped[str] = mapped_column(Text, nullable=False)
    pii_entities_detected: Mapped[list[Any]] = mapped_column(JSONB, nullable=False, default=list)
    formatting_flags: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False, default=list)
    raw_content_sha256_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    raw_content_sha256_nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    raw_content_sha256_key_id: Mapped[str] = mapped_column(String(32), nullable=False)
    raw_content_hmac: Mapped[str] = mapped_column(String(64), nullable=False)
    normalized_content_hmac: Mapped[str] = mapped_column(String(64), nullable=False)
    redacted_content_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    hash_key_id: Mapped[str] = mapped_column(String(32), nullable=False)


# 12. agent_actions
class AgentAction(Base):
    __tablename__ = "agent_actions"
    __table_args__ = (
        UniqueConstraint("tenant_id", "action_id", name="uq_actions_tenant_action"),
        ForeignKeyConstraint(
            ["tenant_id", "call_id"],
            ["calls.tenant_id", "calls.call_id"],
            name="fk_actions_tenant_call",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "voice_agent_id"],
            ["voice_agents.tenant_id", "voice_agents.voice_agent_id"],
            name="fk_actions_tenant_agent",
        ),
        CheckConstraint(
            "integrity_status IN ('UPSTREAM_SIGNED_VERIFIED','AUTHENTICATED_CHANNEL_UNSIGNED',"
            "'INVALID_SIGNATURE','SIGNATURE_UNVERIFIABLE','SIGNATURE_REPLAY_DETECTED',"
            "'UNVERIFIED_BATCH_INPUT')",
            name="integrity_status",
        ),
        CheckConstraint(
            "signature_algorithm IS NULL OR signature_algorithm IN ('Ed25519')",
            name="signature_algorithm",
        ),
        Index(
            "uq_agent_actions_verified_nonce",
            "tenant_id",
            "signature_key_id",
            "event_nonce",
            unique=True,
            postgresql_where=text(
                "event_nonce IS NOT NULL AND integrity_status = 'UPSTREAM_SIGNED_VERIFIED'"
            ),
        ),
        Index(
            "uq_agent_actions_verified_ext_id",
            "tenant_id",
            "voice_agent_id",
            "external_action_id",
            unique=True,
            postgresql_where=text("integrity_status = 'UPSTREAM_SIGNED_VERIFIED'"),
        ),
    )

    action_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    call_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    voice_agent_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    external_action_id: Mapped[str] = mapped_column(String(128), nullable=False)
    id_token_key_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    tool_name: Mapped[str] = mapped_column(String(128), nullable=False)
    requested_action: Mapped[str | None] = mapped_column(String(128), nullable=True)
    action_status: Mapped[str] = mapped_column(String(16), nullable=False)
    redacted_arguments: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    redacted_authorization_context: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    redacted_action_result: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    source_auth_mode: Mapped[str] = mapped_column(String(32), nullable=False)
    source_identity: Mapped[str] = mapped_column(String(128), nullable=False)
    integrity_status: Mapped[str] = mapped_column(String(36), nullable=False)
    signature_key_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    signature_algorithm: Mapped[str | None] = mapped_column(String(16), nullable=True)
    canonical_payload_version: Mapped[str | None] = mapped_column(String(16), nullable=True)
    event_nonce: Mapped[str | None] = mapped_column(String(128), nullable=True)
    replayed_event_nonce_hmac: Mapped[str | None] = mapped_column(String(64), nullable=True)
    signature_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    auth_context_trust: Mapped[str] = mapped_column(String(36), nullable=False)


# 14. policy_versions
class PolicyVersion(Base):
    __tablename__ = "policy_versions"
    __table_args__ = (
        UniqueConstraint("policy_id", "version_number", name="uq_pv_policy_version"),
        UniqueConstraint("tenant_id", "policy_version_id", name="uq_pv_tenant_pv"),
        ForeignKeyConstraint(
            ["tenant_id", "policy_id"],
            ["policies.tenant_id", "policies.policy_id"],
            name="fk_pv_tenant_policy",
        ),
        CheckConstraint(
            "lifecycle_status IN ('DRAFT','VALIDATED','ACTIVE','DEPRECATED','ARCHIVED')",
            name="lifecycle_status",
        ),
        CheckConstraint(
            "severity_default IN ('CRITICAL','HIGH','MEDIUM','LOW')", name="severity_default"
        ),
        CheckConstraint(
            "jsonb_array_length(deterministic_rules) > 0 OR semantic_criteria IS NOT NULL",
            name="executable_policy",
        ),
        Index("ix_pv_tenant_lifecycle", "tenant_id", "lifecycle_status"),
    )

    policy_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    policy_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    lifecycle_status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    required_evidence_types: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    minimum_provenance_policy: Mapped[str] = mapped_column(String(48), nullable=False)
    deterministic_rules: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    semantic_criteria: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    escalation_conditions: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    severity_default: Mapped[str] = mapped_column(String(16), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 15. evaluations
class Evaluation(Base):
    __tablename__ = "evaluations"
    __table_args__ = (
        UniqueConstraint("tenant_id", "evaluation_id", name="uq_evaluations_tenant_eval"),
        ForeignKeyConstraint(
            ["tenant_id", "call_id"],
            ["calls.tenant_id", "calls.call_id"],
            name="fk_evaluations_tenant_call",
        ),
        CheckConstraint("cardinality(policy_version_ids) >= 1", name="min_policies"),
        CheckConstraint("evaluation_mode IN ('LIVE','REPLAY','DRY_RUN')", name="evaluation_mode"),
        CheckConstraint(
            "assessment_verdict IN ('NO_VIOLATION_DETECTED','VIOLATION_DETECTED',"
            "'UNCERTAIN','NOT_EVALUATED')",
            name="assessment_verdict",
        ),
        Index(
            "ix_evaluations_tenant_call_created",
            "tenant_id",
            "call_id",
            text("created_at DESC"),
        ),
    )

    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    call_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    policy_version_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(UUID(as_uuid=True)), nullable=False
    )
    evaluation_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="LIVE")
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False)
    assessment_verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    coverage_status: Mapped[str] = mapped_column(String(32), nullable=False)
    overall_severity: Mapped[str] = mapped_column(String(16), nullable=False)
    confidence_band: Mapped[str] = mapped_column(String(16), nullable=False)
    calibration_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="UNCALIBRATED"
    )
    detector_version: Mapped[str] = mapped_column(String(32), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 16. evaluation_policy_coverage
class EvaluationPolicyCoverage(Base):
    __tablename__ = "evaluation_policy_coverage"
    __table_args__ = (
        UniqueConstraint("evaluation_id", "policy_version_id", name="uq_epc_eval_pv"),
        ForeignKeyConstraint(
            ["tenant_id", "evaluation_id"],
            ["evaluations.tenant_id", "evaluations.evaluation_id"],
            name="fk_epc_tenant_eval",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "policy_version_id"],
            ["policy_versions.tenant_id", "policy_versions.policy_version_id"],
            name="fk_epc_tenant_pv",
        ),
        CheckConstraint(
            "policy_verdict IN ('NO_VIOLATION_DETECTED','VIOLATION_DETECTED','UNCERTAIN',"
            "'UNCERTAIN_INSUFFICIENT_EVIDENCE','UNCERTAIN_UNVERIFIED_PROVENANCE',"
            "'UNCERTAIN_PROVIDER_UNAVAILABLE','NOT_EVALUATED')",
            name="policy_verdict",
        ),
        Index("ix_epc_tenant_eval", "tenant_id", "evaluation_id"),
    )

    coverage_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    evaluation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    policy_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    policy_code: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    required_evidence_types: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    available_evidence_types: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    missing_evidence_types: Mapped[list[str]] = mapped_column(ARRAY(Text), nullable=False)
    provenance_satisfied: Mapped[bool] = mapped_column(Boolean, nullable=False)
    missing_provenance_reasons: Mapped[list[str]] = mapped_column(
        ARRAY(Text), nullable=False, default=list
    )
    track1_outcome: Mapped[str] = mapped_column(String(40), nullable=False)
    track2_outcome: Mapped[str | None] = mapped_column(String(40), nullable=True)
    evaluation_completed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    policy_verdict: Mapped[str] = mapped_column(String(40), nullable=False)
    requires_human_review: Mapped[bool] = mapped_column(Boolean, nullable=False)


# 17. model_runs
class ModelRun(Base):
    __tablename__ = "model_runs"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "evaluation_id"],
            ["evaluations.tenant_id", "evaluations.evaluation_id"],
            name="fk_model_runs_tenant_eval",
        ),
        CheckConstraint("input_tokens >= 0 AND output_tokens >= 0", name="non_negative_tokens"),
        Index("ix_model_runs_tenant_eval", "tenant_id", "evaluation_id"),
    )

    model_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    evaluation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    provider: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    prompt_template_version: Mapped[str] = mapped_column(String(32), nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    schema_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    outcome_status: Mapped[str] = mapped_column(String(32), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 18. findings
class Finding(Base):
    __tablename__ = "findings"
    __table_args__ = (
        UniqueConstraint("tenant_id", "finding_id", name="uq_findings_tenant_finding"),
        ForeignKeyConstraint(
            ["tenant_id", "evaluation_id"],
            ["evaluations.tenant_id", "evaluations.evaluation_id"],
            name="fk_findings_tenant_eval",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "policy_version_id"],
            ["policy_versions.tenant_id", "policy_versions.policy_version_id"],
            name="fk_findings_tenant_pv",
        ),
        CheckConstraint("detector_type IN ('DETERMINISTIC','CONTEXTUAL_AI')", name="detector_type"),
        CheckConstraint(
            "NOT (detector_type = 'CONTEXTUAL_AI' AND non_overridable = TRUE)",
            name="contextual_ai_overridable",
        ),
        Index("ix_findings_tenant_eval", "tenant_id", "evaluation_id"),
    )

    finding_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    evaluation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    policy_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    policy_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    detector_type: Mapped[str] = mapped_column(String(24), nullable=False)
    rule_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    confidence_band: Mapped[str] = mapped_column(String(16), nullable=False)
    non_overridable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 19. evidence_references
class EvidenceReference(Base):
    __tablename__ = "evidence_references"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "finding_id"],
            ["findings.tenant_id", "findings.finding_id"],
            name="fk_evidence_tenant_finding",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "turn_id"],
            ["conversation_turns.tenant_id", "conversation_turns.turn_id"],
            name="fk_evidence_tenant_turn",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "action_id"],
            ["agent_actions.tenant_id", "agent_actions.action_id"],
            name="fk_evidence_tenant_action",
        ),
        CheckConstraint(
            "evidence_type IN ('UTTERANCE_SPAN','ACTION_RECORD','COVERAGE_CHECK')",
            name="evidence_type",
        ),
        CheckConstraint(
            "(evidence_type='UTTERANCE_SPAN' AND turn_id IS NOT NULL "
            "AND redacted_excerpt IS NOT NULL AND action_id IS NULL "
            "AND action_summary IS NULL AND checked_turn_range IS NULL AND check_summary IS NULL) "
            "OR (evidence_type='ACTION_RECORD' AND action_id IS NOT NULL "
            "AND action_summary IS NOT NULL AND turn_id IS NULL "
            "AND redacted_excerpt IS NULL AND checked_turn_range IS NULL "
            "AND check_summary IS NULL) "
            "OR (evidence_type='COVERAGE_CHECK' AND checked_turn_range IS NOT NULL "
            "AND checked_speaker_role IS NOT NULL AND check_summary IS NOT NULL "
            "AND turn_id IS NULL AND redacted_excerpt IS NULL "
            "AND action_id IS NULL AND action_summary IS NULL)",
            name="typed_exclusivity",
        ),
        Index("ix_evidence_tenant_finding", "tenant_id", "finding_id"),
    )

    evidence_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    finding_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(24), nullable=False)
    turn_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    redacted_excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    char_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    char_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    action_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    action_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    action_field_path: Mapped[str | None] = mapped_column(String(128), nullable=True)
    checked_turn_range: Mapped[str | None] = mapped_column(String(64), nullable=True)
    checked_speaker_role: Mapped[str | None] = mapped_column(String(16), nullable=True)
    check_summary: Mapped[str | None] = mapped_column(Text, nullable=True)


# 20. incidents
class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        UniqueConstraint("tenant_id", "evaluation_id", name="uq_incidents_tenant_eval"),
        UniqueConstraint("tenant_id", "incident_id", name="uq_incidents_tenant_incident"),
        ForeignKeyConstraint(
            ["tenant_id", "call_id"],
            ["calls.tenant_id", "calls.call_id"],
            name="fk_incidents_tenant_call",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "evaluation_id"],
            ["evaluations.tenant_id", "evaluations.evaluation_id"],
            name="fk_incidents_tenant_eval",
        ),
        CheckConstraint(
            "incident_status IN ('OPEN','IN_REVIEW','CONFIRMED',"
            "'FALSE_POSITIVE','ESCALATED','RESOLVED')",
            name="incident_status",
        ),
        Index(
            "ix_incidents_tenant_created_id",
            "tenant_id",
            text("created_at DESC, incident_id DESC"),
        ),
    )

    incident_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    call_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    evaluation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    incident_status: Mapped[str] = mapped_column(String(24), nullable=False, default="OPEN")
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    escalation_reason: Mapped[str] = mapped_column(String(64), nullable=False)
    assigned_reviewer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 21. human_reviews
class HumanReview(Base):
    __tablename__ = "human_reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "incident_id"],
            ["incidents.tenant_id", "incidents.incident_id"],
            name="fk_reviews_tenant_incident",
        ),
        ForeignKeyConstraint(
            ["tenant_id", "reviewer_user_id"],
            ["users.tenant_id", "users.user_id"],
            name="fk_reviews_tenant_reviewer",
        ),
        CheckConstraint(
            "verdict IN ('CONFIRM','FALSE_POSITIVE','ESCALATE','NEEDS_INFO')", name="verdict"
        ),
        Index(
            "ix_reviews_tenant_incident_created",
            "tenant_id",
            "incident_id",
            text("created_at DESC"),
        ),
    )

    review_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    incident_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    reviewer_user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    verdict: Mapped[str] = mapped_column(String(24), nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 22. audit_events (append-only; REVOKE UPDATE, DELETE FROM sentinel_app)
class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_tenant_occurred", "tenant_id", text("occurred_at DESC")),
        Index("ix_audit_tenant_call", "tenant_id", "call_id"),
    )

    audit_event_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(128), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(24), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(48), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    call_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    evaluation_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    policy_version_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    payload_summary: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    prev_event_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )


# 23. outbox_events
class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDING','PROCESSING','COMPLETED','QUARANTINED_DLQ')", name="status"
        ),
        Index(
            "ix_outbox_available_active",
            "available_at",
            postgresql_where=text("status IN ('PENDING','PROCESSING')"),
        ),
    )

    outbox_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.tenant_id"), nullable=False
    )
    job_type: Mapped[str] = mapped_column(String(48), nullable=False)
    aggregate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    traceparent: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    available_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    locked_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
