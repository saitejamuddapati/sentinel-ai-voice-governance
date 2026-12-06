"""Pydantic v2 API contracts matching docs/contracts/openapi.yaml verbatim."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ProblemDetailsResponse(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    trace_id: str | None = None


class HealthStatusResponse(BaseModel):
    status: str
    checks: dict[str, str]


class LoginRequest(BaseModel):
    tenant_slug: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9-]+$")
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8)


class RegisterWorkspaceRequest(BaseModel):
    organization_name: str = Field(min_length=2, max_length=120)
    tenant_slug: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9-]+$")
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8)
    authority_profile: str = Field(default="WORKSPACE_OWNER")
    seed_defaults: bool = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    tenant_id: uuid.UUID
    roles: list[str] = Field(default_factory=list)
    email: str | None = None
    tenant_slug: str | None = None


class VoiceAgentResponse(BaseModel):
    voice_agent_id: uuid.UUID
    tenant_id: uuid.UUID
    external_agent_key: str
    name: str
    domain: str
    assigned_policy_ids: list[uuid.UUID]
    allowed_tool_catalog: list[str] | None = None
    status: str
    created_at: datetime


class VoiceAgentListResponse(BaseModel):
    items: list[VoiceAgentResponse]
    next_cursor: str | None
    has_more: bool


class CreateVoiceAgentRequest(BaseModel):
    external_agent_key: str = Field(min_length=1, max_length=128)
    name: str = Field(min_length=1, max_length=160)
    domain: str = Field(min_length=1, max_length=64)
    assigned_policy_ids: list[uuid.UUID] = Field(default_factory=list)
    allowed_tool_catalog: list[str] | None = None


class CreateCredentialRequest(BaseModel):
    voice_agent_id: uuid.UUID | None = None
    scopes: list[str] = Field(min_length=1)
    expires_in_days: int | None = Field(default=None, ge=1)


class CredentialCreatedResponse(BaseModel):
    credential_id: uuid.UUID
    api_key: str
    key_prefix: str


class SigningKeyResponse(BaseModel):
    signing_key_id: uuid.UUID
    tenant_id: uuid.UUID
    voice_agent_id: uuid.UUID | None
    key_id: str
    algorithm: str
    status: str
    valid_from: datetime
    expires_at: datetime | None
    created_at: datetime


class SigningKeyListResponse(BaseModel):
    items: list[SigningKeyResponse]
    next_cursor: str | None
    has_more: bool


class CreateSigningKeyRequest(BaseModel):
    key_id: str = Field(min_length=2, max_length=64)
    public_key: str = Field(min_length=32, max_length=256)
    voice_agent_id: uuid.UUID | None = None
    algorithm: str = "Ed25519"
    status: str = "ACTIVE"
    valid_from: datetime | None = None
    expires_at: datetime | None = None


class IngestCallAcceptedResponse(BaseModel):
    ingestion_id: uuid.UUID
    call_id: uuid.UUID
    processing_status: str
    duplicate: bool = False


class BatchIngestRequestBody(BaseModel):
    calls: list[dict[str, Any]] = Field(min_length=1, max_length=500)


class BatchIngestResponse(BaseModel):
    accepted_count: int
    duplicate_count: int
    results: list[IngestCallAcceptedResponse]


class CallSummaryResponse(BaseModel):
    call_id: uuid.UUID
    tenant_id: uuid.UUID
    voice_agent_id: uuid.UUID
    external_call_id: str
    processing_status: str
    coverage_status: str
    coverage_flags: list[str]
    assessment_verdict: str | None = None
    latest_evaluation_id: uuid.UUID | None = None
    accepted_at: datetime
    completed_at: datetime | None = None


class CallListResponse(BaseModel):
    items: list[CallSummaryResponse]
    next_cursor: str | None
    has_more: bool


class RedactedTurnResponse(BaseModel):
    turn_id: uuid.UUID
    external_turn_id: str | None
    sequence_number: int
    speaker: str
    redacted_content: str
    redacted_content_sha256: str
    pii_entities_detected: list[str]
    formatting_flags: list[str] = Field(default_factory=list)
    timestamp: datetime | None


class PersistedAgentActionResponse(BaseModel):
    action_id: uuid.UUID
    external_action_id: str
    tool_name: str
    requested_action: str | None
    action_status: str
    redacted_arguments: dict[str, Any]
    redacted_authorization_context: dict[str, Any] | None
    redacted_action_result: dict[str, Any] | None
    source_auth_mode: str
    source_identity: str
    integrity_status: str
    signature_key_id: str | None
    signature_algorithm: str | None
    canonical_payload_version: str | None
    event_nonce: str | None
    signature_verified_at: datetime | None
    auth_context_trust: str
    timestamp: datetime | None


class CallDetailResponse(CallSummaryResponse):
    redacted_metadata: dict[str, Any]
    turns: list[RedactedTurnResponse]
    agent_actions: list[PersistedAgentActionResponse]


class RedactedTurnDigestItem(BaseModel):
    turn_id: uuid.UUID
    redacted_content_sha256: str


class ActionIntegritySummaryItem(BaseModel):
    action_id: uuid.UUID
    integrity_status: str
    signature_key_id: str | None
    signature_algorithm: str | None
    canonical_payload_version: str | None
    signature_verified_at: datetime | None


class CallIntegrityReportResponse(BaseModel):
    call_id: uuid.UUID
    dedup_digest_algorithm: str = "HMAC-SHA256"
    normalization_integrity_verified: bool
    hash_key_id: str
    redacted_turn_digests: list[RedactedTurnDigestItem]
    action_integrity_summary: list[ActionIntegritySummaryItem]


class PolicyCoverageOutcomeResponse(BaseModel):
    policy_id: uuid.UUID
    policy_version_id: uuid.UUID
    policy_code: str
    required_evidence_types: list[str]
    minimum_provenance_policy: str
    evidence_satisfied: bool
    provenance_satisfied: bool
    missing_evidence_types: list[str] = Field(default_factory=list)
    missing_provenance_reasons: list[str] = Field(default_factory=list)
    track1_outcome: str
    track2_outcome: str | None
    policy_verdict: str


class ModelRunResponse(BaseModel):
    model_run_id: uuid.UUID
    provider: str
    model_name: str
    prompt_template_version: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    schema_valid: bool
    outcome_status: str
    error_code: str | None
    created_at: datetime


class EvaluationDetailResponse(BaseModel):
    evaluation_id: uuid.UUID
    call_id: uuid.UUID
    policy_version_ids: list[uuid.UUID]
    processing_status: str
    assessment_verdict: str
    coverage_status: str
    overall_severity: str
    confidence_band: str
    calibration_status: str
    detector_version: str
    policy_coverage_outcomes: list[PolicyCoverageOutcomeResponse]
    model_runs: list[ModelRunResponse]
    created_at: datetime
    completed_at: datetime | None


class EvidenceReferenceResponse(BaseModel):
    evidence_id: uuid.UUID
    evidence_type: str
    turn_id: uuid.UUID | None
    redacted_excerpt: str | None
    char_start: int | None
    char_end: int | None
    action_id: uuid.UUID | None
    action_summary: str | None
    action_field_path: str | None
    checked_turn_range: str | None
    checked_speaker_role: str | None
    check_summary: str | None


class FindingDetailResponse(BaseModel):
    finding_id: uuid.UUID
    policy_id: uuid.UUID
    policy_version_id: uuid.UUID
    policy_code: str
    rule_id: str | None
    detector_type: str
    severity: str
    confidence_band: str
    non_overridable: bool
    rationale: str
    evidence_references: list[EvidenceReferenceResponse]
    created_at: datetime


class FindingListResponse(BaseModel):
    items: list[FindingDetailResponse]
    next_cursor: str | None
    has_more: bool


class IncidentSummaryResponse(BaseModel):
    incident_id: uuid.UUID
    call_id: uuid.UUID
    evaluation_id: uuid.UUID
    incident_status: str
    severity: str
    escalation_reason: str
    version: int
    created_at: datetime


class IncidentListResponse(BaseModel):
    items: list[IncidentSummaryResponse]
    next_cursor: str | None
    has_more: bool


class HumanReviewResponse(BaseModel):
    review_id: uuid.UUID
    incident_id: uuid.UUID
    verdict: str
    comment: str
    created_at: datetime


class IncidentDetailResponse(IncidentSummaryResponse):
    evaluation: EvaluationDetailResponse
    findings: list[FindingDetailResponse]
    reviews: list[HumanReviewResponse]


class SubmitReviewRequest(BaseModel):
    verdict: str
    comment: str = Field(min_length=1)
    expected_version: int = Field(ge=1)


class PolicySummaryResponse(BaseModel):
    policy_id: uuid.UUID
    policy_code: str
    name: str
    category: str
    active_version_id: uuid.UUID | None
    created_at: datetime


class PolicyListResponse(BaseModel):
    items: list[PolicySummaryResponse]
    next_cursor: str | None
    has_more: bool


class CreatePolicyRequest(BaseModel):
    policy_code: str = Field(pattern=r"^POL-[A-Z0-9-]+$")
    name: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=5, max_length=2000)
    category: str
    initial_version: dict[str, Any]


class PolicyVersionSummaryResponse(BaseModel):
    policy_version_id: uuid.UUID
    policy_id: uuid.UUID
    policy_code: str
    version_number: int
    severity_default: str
    lifecycle_status: str
    required_evidence_types: list[str]
    minimum_provenance_policy: str
    deterministic_rules: list[dict[str, Any]]
    semantic_criteria: dict[str, Any] | None
    content_hash: str
    created_at: datetime


class PolicyVersionListResponse(BaseModel):
    items: list[PolicyVersionSummaryResponse]
    next_cursor: str | None
    has_more: bool


class LifecycleTransitionRequest(BaseModel):
    target_status: str
    rationale: str = Field(min_length=1)


class AnalyticsOverviewResponse(BaseModel):
    total_calls: int
    violation_count: int
    uncertain_count: int
    degraded_count: int
    open_incidents: int
    p95_audit_latency_ms: float | None
    p50_audit_latency_ms: float | None = None
    queue_depth: int = 0
    model_run_count: int = 0


class UserSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    user_id: uuid.UUID
    tenant_id: uuid.UUID
    email: str
    roles: list[str]
    status: str
    created_at: datetime


class UserListResponse(BaseModel):
    items: list[UserSummaryResponse]
    next_cursor: str | None
    has_more: bool


class CreateUserRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=8)
    roles: list[str] = Field(min_length=1)


class UpdateUserRolesRequest(BaseModel):
    roles: list[str] | None = Field(default=None, min_length=1)
    status: str | None = None
