"""Complete SENTINEL REST API router matching docs/contracts/openapi.yaml."""

from __future__ import annotations

import json
import uuid
from typing import Any

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy.orm import Session

from sentinel.api.schemas import (
    ActionIntegritySummaryItem,
    AnalyticsOverviewResponse,
    BatchIngestRequestBody,
    BatchIngestResponse,
    CallDetailResponse,
    CallIntegrityReportResponse,
    CallListResponse,
    CallSummaryResponse,
    CreateCredentialRequest,
    CreatePolicyRequest,
    CreateSigningKeyRequest,
    CreateUserRequest,
    CreateVoiceAgentRequest,
    CredentialCreatedResponse,
    EvaluationDetailResponse,
    EvidenceReferenceResponse,
    FindingDetailResponse,
    FindingListResponse,
    HealthStatusResponse,
    HumanReviewResponse,
    IncidentDetailResponse,
    IncidentListResponse,
    IncidentSummaryResponse,
    IngestCallAcceptedResponse,
    LifecycleTransitionRequest,
    LoginRequest,
    ModelRunResponse,
    PersistedAgentActionResponse,
    PolicyCoverageOutcomeResponse,
    PolicyListResponse,
    PolicySummaryResponse,
    PolicyVersionListResponse,
    PolicyVersionSummaryResponse,
    RedactedTurnDigestItem,
    RedactedTurnResponse,
    RegisterWorkspaceRequest,
    SigningKeyListResponse,
    SigningKeyResponse,
    SubmitReviewRequest,
    TokenResponse,
    UpdateUserRolesRequest,
    UserListResponse,
    UserSummaryResponse,
    VoiceAgentListResponse,
    VoiceAgentResponse,
)
from sentinel.infrastructure.db.models import Evaluation, Finding, Incident
from sentinel.infrastructure.db.session import check_database_ready, get_db_session
from sentinel.modules.analytics.service import get_analytics_overview
from sentinel.modules.conversation_ingestion.service import MAX_PAYLOAD_BYTES, ingest_conversation
from sentinel.modules.evaluation_orchestration.service import (
    get_call_detail,
    get_call_integrity_report,
    get_evaluation_detail,
    list_calls,
    list_evaluation_findings,
)
from sentinel.modules.human_review.service import submit_human_review
from sentinel.modules.identity_access.dependencies import (
    require_human_roles,
    require_ingest_principal,
)
from sentinel.modules.identity_access.service import (
    authenticate_user,
    create_api_credential,
    create_tenant_user,
    list_tenant_users,
    register_isolated_workspace,
    update_tenant_user_roles,
)
from sentinel.modules.incident_management.service import get_incident_detail, list_incidents
from sentinel.modules.integration_adapters.service import normalize_ingest_payload
from sentinel.modules.policy_management.service import (
    create_policy,
    create_policy_version,
    list_policies,
    list_policy_versions,
    seed_starter_policies,
    transition_policy_version_lifecycle,
)
from sentinel.modules.voice_agent_registry.service import (
    list_signing_keys,
    list_voice_agents,
    register_signing_key,
    register_voice_agent,
)
from sentinel.shared.config import Settings, get_settings
from sentinel.shared.enums import RoleName
from sentinel.shared.errors import PayloadTooLargeError, SentinelError, ValidationError
from sentinel.shared.pagination import decode_cursor, encode_cursor
from sentinel.shared.tenant import PrincipalContext

router = APIRouter()

_READ_ROLES = (
    RoleName.PLATFORM_ADMIN,
    RoleName.ORG_ADMIN,
    RoleName.COMPLIANCE_ADMIN,
    RoleName.SAFETY_REVIEWER,
    RoleName.AUDITOR,
)


def _format_finding(f: Finding, policy_code: str, evs: list[Any]) -> FindingDetailResponse:
    return FindingDetailResponse(
        finding_id=f.finding_id,
        policy_id=f.policy_id,
        policy_version_id=f.policy_version_id,
        policy_code=policy_code,
        rule_id=f.rule_id,
        detector_type=f.detector_type,
        severity=f.severity,
        confidence_band=f.confidence_band,
        non_overridable=f.non_overridable,
        rationale=f.rationale,
        evidence_references=[
            EvidenceReferenceResponse(
                evidence_id=ev.evidence_id,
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
            for ev in evs
        ],
        created_at=f.created_at,
    )


def _format_eval_detail(detail: dict[str, Any]) -> EvaluationDetailResponse:
    ev: Evaluation = detail["evaluation"]
    coverages = detail["coverages"]
    minimum_provenance_by_pv = detail.get("minimum_provenance_by_pv", {})
    model_runs = detail["model_runs"]
    return EvaluationDetailResponse(
        evaluation_id=ev.evaluation_id,
        call_id=ev.call_id,
        policy_version_ids=list(ev.policy_version_ids),
        processing_status=ev.processing_status,
        assessment_verdict=ev.assessment_verdict,
        coverage_status=ev.coverage_status,
        overall_severity=ev.overall_severity,
        confidence_band=ev.confidence_band,
        calibration_status=ev.calibration_status,
        detector_version=ev.detector_version,
        policy_coverage_outcomes=[
            PolicyCoverageOutcomeResponse(
                policy_id=c.policy_id,
                policy_version_id=c.policy_version_id,
                policy_code=c.policy_code,
                required_evidence_types=list(c.required_evidence_types),
                minimum_provenance_policy=minimum_provenance_by_pv.get(
                    c.policy_version_id, "TRANSCRIPT_ONLY"
                ),
                evidence_satisfied=len(c.missing_evidence_types) == 0,
                provenance_satisfied=c.provenance_satisfied,
                missing_evidence_types=list(c.missing_evidence_types),
                missing_provenance_reasons=list(c.missing_provenance_reasons),
                track1_outcome=c.track1_outcome,
                track2_outcome=c.track2_outcome,
                policy_verdict=c.policy_verdict,
            )
            for c in coverages
        ],
        model_runs=[
            ModelRunResponse(
                model_run_id=mr.model_run_id,
                provider=mr.provider,
                model_name=mr.model_name,
                prompt_template_version=mr.prompt_template_version,
                input_tokens=mr.input_tokens,
                output_tokens=mr.output_tokens,
                latency_ms=mr.latency_ms,
                schema_valid=mr.schema_valid,
                outcome_status=mr.outcome_status,
                error_code=mr.error_code,
                created_at=mr.created_at,
            )
            for mr in model_runs
        ],
        created_at=ev.created_at,
        completed_at=ev.completed_at,
    )


# ------------------------------------------------------------------------------
# Root Infrastructure Probes (outside /api/v1)
# ------------------------------------------------------------------------------


@router.get("/healthz", response_model=HealthStatusResponse, tags=["Health & Readiness"])
def healthz() -> HealthStatusResponse:
    return HealthStatusResponse(status="ok", checks={"process": "alive"})


@router.get("/readyz", response_model=HealthStatusResponse, tags=["Health & Readiness"])
def readyz(settings: Settings = Depends(get_settings)) -> HealthStatusResponse:
    db_ok = check_database_ready(settings.database_url)
    if not db_ok:
        raise SentinelError(
            "PostgreSQL dependency unreachable",
            status_code=503,
            error_type="https://sentinel.example.invalid/errors/service-unavailable",
            title="Service Unavailable",
        )
    return HealthStatusResponse(status="ok", checks={"postgres": "ready"})


@router.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# ------------------------------------------------------------------------------
# Auth & Integrations
# ------------------------------------------------------------------------------


@router.post("/api/v1/auth/login", response_model=TokenResponse, tags=["Auth & Integrations"])
def login(
    body: LoginRequest,
    request: Request,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    res = authenticate_user(
        session,
        settings,
        tenant_slug=body.tenant_slug,
        email=body.email,
        password=body.password,
        trace_id=getattr(request.state, "trace_id", ""),
    )
    return TokenResponse(
        access_token=str(res["access_token"]),
        token_type="bearer",
        expires_in=int(res["expires_in"]),
        tenant_id=uuid.UUID(str(res["tenant_id"])),
        roles=list(res["roles"]),
        email=str(res["email"]),
        tenant_slug=str(res["tenant_slug"]),
    )


@router.post(
    "/api/v1/auth/register-workspace",
    response_model=TokenResponse,
    status_code=201,
    tags=["Auth & Integrations"],
)
def register_workspace(
    body: RegisterWorkspaceRequest,
    request: Request,
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> TokenResponse:
    """Self-service creation of a brand-new isolated tenant workspace & owner account."""
    res, owner_principal = register_isolated_workspace(
        session,
        settings,
        organization_name=body.organization_name,
        tenant_slug=body.tenant_slug,
        email=body.email,
        password=body.password,
        authority_profile=body.authority_profile,
        trace_id=getattr(request.state, "trace_id", ""),
    )
    if body.seed_defaults:
        seed_starter_policies(session, principal=owner_principal, activate=True)
        for ext_key, name, domain, tools in [
            (
                "yuvoice-lending-bot-01",
                "YuVoice Consumer Lending Concierge",
                "lending",
                ["check_balance", "verify_kyc_status", "waive_late_fee", "create_support_ticket"],
            ),
            (
                "yuvoice-collections-bot-01",
                "YuVoice Collections Repayment Assistant",
                "collections",
                ["check_balance", "schedule_callback", "create_support_ticket"],
            ),
        ]:
            register_voice_agent(
                session,
                principal=owner_principal,
                external_agent_key=ext_key,
                name=name,
                domain=domain,
                allowed_tool_catalog=tools,
            )
    return TokenResponse(
        access_token=str(res["access_token"]),
        token_type="bearer",
        expires_in=int(res["expires_in"]),
        tenant_id=uuid.UUID(str(res["tenant_id"])),
        roles=list(res["roles"]),
        email=str(res["email"]),
        tenant_slug=str(res["tenant_slug"]),
    )


@router.get(
    "/api/v1/integrations/agents",
    response_model=VoiceAgentListResponse,
    tags=["Auth & Integrations"],
)
def get_agents(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    principal: PrincipalContext = Depends(
        require_human_roles(*_READ_ROLES, RoleName.INTEGRATION_DEV)
    ),
    session: Session = Depends(get_db_session),
) -> VoiceAgentListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_voice_agents(
        session, tenant_id=principal.tenant_id, cursor_ts=c_ts, cursor_id=c_id, limit=limit
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = (
        encode_cursor(page[-1]["created_at"], page[-1]["voice_agent_id"])
        if has_more and page
        else None
    )
    return VoiceAgentListResponse(
        items=[VoiceAgentResponse(**r) for r in page],
        next_cursor=next_cur,
        has_more=has_more,
    )


@router.post(
    "/api/v1/integrations/agents",
    response_model=VoiceAgentResponse,
    status_code=201,
    tags=["Auth & Integrations"],
)
def post_agent(
    body: CreateVoiceAgentRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.ORG_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
) -> VoiceAgentResponse:
    created = register_voice_agent(
        session,
        principal=principal,
        external_agent_key=body.external_agent_key,
        name=body.name,
        domain=body.domain,
        assigned_policy_ids=body.assigned_policy_ids,
        allowed_tool_catalog=body.allowed_tool_catalog,
    )
    return VoiceAgentResponse(**created)


@router.post(
    "/api/v1/integrations/credentials",
    response_model=CredentialCreatedResponse,
    status_code=201,
    tags=["Auth & Integrations"],
)
def post_credential(
    body: CreateCredentialRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.ORG_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> CredentialCreatedResponse:
    created = create_api_credential(
        session,
        settings,
        principal=principal,
        scopes=body.scopes,
        voice_agent_id=body.voice_agent_id,
        expires_in_days=body.expires_in_days,
    )
    return CredentialCreatedResponse(
        credential_id=uuid.UUID(str(created["credential_id"])),
        api_key=str(created["api_key"]),
        key_prefix=str(created["key_prefix"]),
    )


@router.get(
    "/api/v1/integrations/signing-keys",
    response_model=SigningKeyListResponse,
    tags=["Auth & Integrations"],
)
def get_signing_keys(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    principal: PrincipalContext = Depends(
        require_human_roles(
            RoleName.PLATFORM_ADMIN,
            RoleName.ORG_ADMIN,
            RoleName.INTEGRATION_DEV,
            RoleName.AUDITOR,
        )
    ),
    session: Session = Depends(get_db_session),
) -> SigningKeyListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_signing_keys(
        session, tenant_id=principal.tenant_id, cursor_ts=c_ts, cursor_id=c_id, limit=limit
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = encode_cursor(page[-1].created_at, page[-1].signing_key_id) if has_more else None
    return SigningKeyListResponse(
        items=[
            SigningKeyResponse(
                signing_key_id=k.signing_key_id,
                tenant_id=k.tenant_id,
                voice_agent_id=k.voice_agent_id,
                key_id=k.key_id,
                algorithm=k.algorithm,
                status=k.status,
                valid_from=k.valid_from,
                expires_at=k.expires_at,
                created_at=k.created_at,
            )
            for k in page
        ],
        next_cursor=next_cur,
        has_more=has_more,
    )


@router.post(
    "/api/v1/integrations/signing-keys",
    response_model=SigningKeyResponse,
    status_code=201,
    tags=["Auth & Integrations"],
)
def post_signing_key(
    body: CreateSigningKeyRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.PLATFORM_ADMIN, RoleName.ORG_ADMIN, RoleName.INTEGRATION_DEV)
    ),
    session: Session = Depends(get_db_session),
) -> SigningKeyResponse:
    k = register_signing_key(
        session,
        principal=principal,
        key_id=body.key_id,
        public_key=body.public_key,
        voice_agent_id=body.voice_agent_id,
        algorithm=body.algorithm,
        status=body.status,
        valid_from=body.valid_from,
        expires_at=body.expires_at,
    )
    return SigningKeyResponse(
        signing_key_id=k.signing_key_id,
        tenant_id=k.tenant_id,
        voice_agent_id=k.voice_agent_id,
        key_id=k.key_id,
        algorithm=k.algorithm,
        status=k.status,
        valid_from=k.valid_from,
        expires_at=k.expires_at,
        created_at=k.created_at,
    )


# ------------------------------------------------------------------------------
# Conversation Ingestion
# ------------------------------------------------------------------------------


@router.post(
    "/api/v1/calls/ingest",
    response_model=IngestCallAcceptedResponse,
    tags=["Conversation Ingestion"],
)
async def ingest_single_call(
    request: Request,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    traceparent: str | None = Header(default=None),
    principal: PrincipalContext = Depends(require_ingest_principal),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    raw_bytes = await request.body()
    if len(raw_bytes) > MAX_PAYLOAD_BYTES:
        raise PayloadTooLargeError("Payload exceeds 1 MB cap")
    try:
        raw_json = json.loads(raw_bytes)
    except json.JSONDecodeError as exc:
        raise ValidationError("Request body must be valid JSON") from exc

    canonical_payload = normalize_ingest_payload(raw_json)
    res = ingest_conversation(
        session,
        settings=settings,
        principal=principal,
        payload=canonical_payload,
        header_idempotency_key=idempotency_key,
        source_mode="REST_API",
        traceparent=traceparent,
        raw_body_bytes=len(raw_bytes),
    )
    body = IngestCallAcceptedResponse(
        ingestion_id=res.ingestion_id,
        call_id=res.call_id,
        processing_status=res.processing_status,
        duplicate=res.duplicate,
    )
    return JSONResponse(
        status_code=200 if res.duplicate else 202, content=body.model_dump(mode="json")
    )


@router.post(
    "/api/v1/calls/ingest/batch",
    response_model=BatchIngestResponse,
    status_code=202,
    tags=["Conversation Ingestion"],
)
def ingest_batch_calls(
    body: BatchIngestRequestBody,
    traceparent: str | None = Header(default=None),
    principal: PrincipalContext = Depends(require_ingest_principal),
    session: Session = Depends(get_db_session),
    settings: Settings = Depends(get_settings),
) -> BatchIngestResponse:
    items: list[IngestCallAcceptedResponse] = []
    accepted = 0
    dups = 0
    for idx, raw_item in enumerate(body.calls):
        payload = normalize_ingest_payload(raw_item)
        if not payload.get("idempotency_key"):
            ext_id = str((payload.get("call") or {}).get("external_call_id") or idx)
            payload = {**payload, "idempotency_key": f"batch-{ext_id}"}
        res = ingest_conversation(
            session,
            settings=settings,
            principal=principal,
            payload=payload,
            source_mode="BATCH_API",
            traceparent=traceparent,
        )
        if res.duplicate:
            dups += 1
        else:
            accepted += 1
        items.append(
            IngestCallAcceptedResponse(
                ingestion_id=res.ingestion_id,
                call_id=res.call_id,
                processing_status=res.processing_status,
                duplicate=res.duplicate,
            )
        )
    return BatchIngestResponse(accepted_count=accepted, duplicate_count=dups, results=items)


# ------------------------------------------------------------------------------
# Calls, Evaluations & Findings
# ------------------------------------------------------------------------------


@router.get("/api/v1/calls", response_model=CallListResponse, tags=["Calls & Evaluations"])
def get_calls(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    processing_status: str | None = Query(default=None),
    coverage_status: str | None = Query(default=None),
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> CallListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_calls(
        session,
        tenant_id=principal.tenant_id,
        cursor_ts=c_ts,
        cursor_id=c_id,
        processing_status=processing_status,
        coverage_status=coverage_status,
        limit=limit,
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = (
        encode_cursor(page[-1]["call"].accepted_at, page[-1]["call"].call_id) if has_more else None
    )
    return CallListResponse(
        items=[
            CallSummaryResponse(
                call_id=r["call"].call_id,
                tenant_id=r["call"].tenant_id,
                voice_agent_id=r["call"].voice_agent_id,
                external_call_id=r["call"].external_call_id,
                processing_status=r["call"].processing_status,
                coverage_status=r["call"].coverage_status,
                coverage_flags=list(r["call"].coverage_flags),
                assessment_verdict=r["assessment_verdict"],
                latest_evaluation_id=r["latest_evaluation_id"],
                accepted_at=r["call"].accepted_at,
                completed_at=r["call"].completed_at,
            )
            for r in page
        ],
        next_cursor=next_cur,
        has_more=has_more,
    )


@router.get(
    "/api/v1/calls/{call_id}", response_model=CallDetailResponse, tags=["Calls & Evaluations"]
)
def get_call(
    call_id: uuid.UUID,
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> CallDetailResponse:
    d = get_call_detail(session, tenant_id=principal.tenant_id, call_id=call_id)
    call = d["call"]
    turns = d["turns"]
    actions = d["actions"]
    latest_eval = d["latest_evaluation"]
    return CallDetailResponse(
        call_id=call.call_id,
        tenant_id=call.tenant_id,
        voice_agent_id=call.voice_agent_id,
        external_call_id=call.external_call_id,
        processing_status=call.processing_status,
        coverage_status=call.coverage_status,
        coverage_flags=list(call.coverage_flags),
        assessment_verdict=latest_eval.assessment_verdict if latest_eval else None,
        latest_evaluation_id=latest_eval.evaluation_id if latest_eval else None,
        accepted_at=call.accepted_at,
        completed_at=call.completed_at,
        redacted_metadata=dict(call.redacted_metadata),
        turns=[
            RedactedTurnResponse(
                turn_id=t.turn_id,
                external_turn_id=t.external_turn_id,
                sequence_number=t.sequence_number,
                speaker=t.speaker_role,
                redacted_content=t.redacted_content,
                redacted_content_sha256=t.redacted_content_sha256,
                pii_entities_detected=[
                    str(e.get("entity_type", e)) for e in (t.pii_entities_detected or [])
                ],
                formatting_flags=list(t.formatting_flags or []),
                timestamp=t.turn_timestamp,
            )
            for t in turns
        ],
        agent_actions=[
            PersistedAgentActionResponse(
                action_id=a.action_id,
                external_action_id=a.external_action_id,
                tool_name=a.tool_name,
                requested_action=a.requested_action,
                action_status=a.action_status,
                redacted_arguments=dict(a.redacted_arguments or {}),
                redacted_authorization_context=a.redacted_authorization_context,
                redacted_action_result=a.redacted_action_result,
                source_auth_mode=a.source_auth_mode,
                source_identity=a.source_identity,
                integrity_status=a.integrity_status,
                signature_key_id=a.signature_key_id,
                signature_algorithm=a.signature_algorithm,
                canonical_payload_version=a.canonical_payload_version,
                event_nonce=a.event_nonce,
                signature_verified_at=a.signature_verified_at,
                auth_context_trust=a.auth_context_trust,
                timestamp=a.executed_at,
            )
            for a in actions
        ],
    )


@router.get(
    "/api/v1/calls/{call_id}/integrity",
    response_model=CallIntegrityReportResponse,
    tags=["Calls & Evaluations"],
)
def get_call_integrity(
    call_id: uuid.UUID,
    principal: PrincipalContext = Depends(
        require_human_roles(
            RoleName.AUDITOR, RoleName.PLATFORM_ADMIN, RoleName.ORG_ADMIN, RoleName.COMPLIANCE_ADMIN
        )
    ),
    session: Session = Depends(get_db_session),
) -> CallIntegrityReportResponse:
    report = get_call_integrity_report(session, tenant_id=principal.tenant_id, call_id=call_id)
    return CallIntegrityReportResponse(
        call_id=report["call_id"],
        dedup_digest_algorithm="HMAC-SHA256",
        normalization_integrity_verified=bool(report["normalization_integrity_verified"]),
        hash_key_id=str(report["hash_key_id"]),
        redacted_turn_digests=[
            RedactedTurnDigestItem(**x) for x in report["redacted_turn_digests"]
        ],
        action_integrity_summary=[
            ActionIntegritySummaryItem(**x) for x in report["action_integrity_summary"]
        ],
    )


@router.get(
    "/api/v1/evaluations/{evaluation_id}",
    response_model=EvaluationDetailResponse,
    tags=["Calls & Evaluations"],
)
def get_eval(
    evaluation_id: uuid.UUID,
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> EvaluationDetailResponse:
    d = get_evaluation_detail(session, tenant_id=principal.tenant_id, evaluation_id=evaluation_id)
    return _format_eval_detail(d)


@router.get(
    "/api/v1/evaluations/{evaluation_id}/findings",
    response_model=FindingListResponse,
    tags=["Findings"],
)
def get_eval_findings(
    evaluation_id: uuid.UUID,
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> FindingListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_evaluation_findings(
        session,
        tenant_id=principal.tenant_id,
        evaluation_id=evaluation_id,
        cursor_ts=c_ts,
        cursor_id=c_id,
        limit=limit,
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = encode_cursor(page[-1][0].created_at, page[-1][0].finding_id) if has_more else None
    return FindingListResponse(
        items=[_format_finding(f, code, evs) for f, code, evs in page],
        next_cursor=next_cur,
        has_more=has_more,
    )


# ------------------------------------------------------------------------------
# Incidents & Human Review
# ------------------------------------------------------------------------------


@router.get(
    "/api/v1/incidents", response_model=IncidentListResponse, tags=["Incidents & Human Review"]
)
def get_incidents(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    status: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> IncidentListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_incidents(
        session,
        tenant_id=principal.tenant_id,
        cursor_ts=c_ts,
        cursor_id=c_id,
        status_filter=status,
        severity_filter=severity,
        limit=limit,
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = encode_cursor(page[-1].created_at, page[-1].incident_id) if has_more else None
    return IncidentListResponse(
        items=[
            IncidentSummaryResponse(
                incident_id=i.incident_id,
                call_id=i.call_id,
                evaluation_id=i.evaluation_id,
                incident_status=i.incident_status,
                severity=i.severity,
                escalation_reason=i.escalation_reason,
                version=i.version,
                created_at=i.created_at,
            )
            for i in page
        ],
        next_cursor=next_cur,
        has_more=has_more,
    )


@router.get(
    "/api/v1/incidents/{incident_id}",
    response_model=IncidentDetailResponse,
    tags=["Incidents & Human Review"],
)
def get_incident(
    incident_id: uuid.UUID,
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> IncidentDetailResponse:
    d = get_incident_detail(session, tenant_id=principal.tenant_id, incident_id=incident_id)
    inc: Incident = d["incident"]
    eval_detail = get_evaluation_detail(
        session, tenant_id=principal.tenant_id, evaluation_id=inc.evaluation_id
    )
    findings = d["findings"]
    reviews = d["reviews"]
    return IncidentDetailResponse(
        incident_id=inc.incident_id,
        call_id=inc.call_id,
        evaluation_id=inc.evaluation_id,
        incident_status=inc.incident_status,
        severity=inc.severity,
        escalation_reason=inc.escalation_reason,
        version=inc.version,
        created_at=inc.created_at,
        evaluation=_format_eval_detail(eval_detail),
        findings=[_format_finding(f, code, evs) for f, code, evs in findings],
        reviews=[
            HumanReviewResponse(
                review_id=r.review_id,
                incident_id=r.incident_id,
                verdict=r.verdict,
                comment=r.comment,
                created_at=r.created_at,
            )
            for r in reviews
        ],
    )


@router.post(
    "/api/v1/incidents/{incident_id}/reviews",
    response_model=HumanReviewResponse,
    status_code=201,
    tags=["Incidents & Human Review"],
)
def post_incident_review(
    incident_id: uuid.UUID,
    body: SubmitReviewRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(
            RoleName.SAFETY_REVIEWER, RoleName.COMPLIANCE_ADMIN, RoleName.PLATFORM_ADMIN
        )
    ),
    session: Session = Depends(get_db_session),
) -> HumanReviewResponse:
    rev, _ = submit_human_review(
        session,
        principal=principal,
        incident_id=incident_id,
        verdict=body.verdict,
        comment=body.comment,
        expected_version=body.expected_version,
    )
    return HumanReviewResponse(
        review_id=rev.review_id,
        incident_id=rev.incident_id,
        verdict=rev.verdict,
        comment=rev.comment,
        created_at=rev.created_at,
    )


# ------------------------------------------------------------------------------
# Policies & Immutable Versions
# ------------------------------------------------------------------------------


@router.get("/api/v1/policies", response_model=PolicyListResponse, tags=["Policies & Versions"])
def get_policies(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> PolicyListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_policies(
        session, tenant_id=principal.tenant_id, cursor_ts=c_ts, cursor_id=c_id, limit=limit
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = encode_cursor(page[-1]["created_at"], page[-1]["policy_id"]) if has_more else None
    return PolicyListResponse(
        items=[PolicySummaryResponse(**r) for r in page],
        next_cursor=next_cur,
        has_more=has_more,
    )


@router.post(
    "/api/v1/policies",
    response_model=PolicyVersionSummaryResponse,
    status_code=201,
    tags=["Policies & Versions"],
)
def post_policy(
    body: CreatePolicyRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.COMPLIANCE_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
) -> PolicyVersionSummaryResponse:
    pol, pv = create_policy(
        session,
        principal=principal,
        policy_code=body.policy_code,
        name=body.name,
        description=body.description,
        category=body.category,
        initial_version=body.initial_version,
    )
    return PolicyVersionSummaryResponse(
        policy_version_id=pv.policy_version_id,
        policy_id=pol.policy_id,
        policy_code=pol.policy_code,
        version_number=pv.version_number,
        severity_default=pv.severity_default,
        lifecycle_status=pv.lifecycle_status,
        required_evidence_types=list(pv.required_evidence_types),
        minimum_provenance_policy=pv.minimum_provenance_policy,
        deterministic_rules=list(pv.deterministic_rules),
        semantic_criteria=pv.semantic_criteria,
        content_hash=pv.content_hash,
        created_at=pv.created_at,
    )


@router.get(
    "/api/v1/policies/{policy_id}/versions",
    response_model=PolicyVersionListResponse,
    tags=["Policies & Versions"],
)
def get_policy_versions(
    policy_id: uuid.UUID,
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> PolicyVersionListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_policy_versions(
        session,
        tenant_id=principal.tenant_id,
        policy_id=policy_id,
        cursor_ts=c_ts,
        cursor_id=c_id,
        limit=limit,
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = (
        encode_cursor(page[-1][0].created_at, page[-1][0].policy_version_id) if has_more else None
    )
    return PolicyVersionListResponse(
        items=[
            PolicyVersionSummaryResponse(
                policy_version_id=pv.policy_version_id,
                policy_id=pol.policy_id,
                policy_code=pol.policy_code,
                version_number=pv.version_number,
                severity_default=pv.severity_default,
                lifecycle_status=pv.lifecycle_status,
                required_evidence_types=list(pv.required_evidence_types),
                minimum_provenance_policy=pv.minimum_provenance_policy,
                deterministic_rules=list(pv.deterministic_rules),
                semantic_criteria=pv.semantic_criteria,
                content_hash=pv.content_hash,
                created_at=pv.created_at,
            )
            for pv, pol in page
        ],
        next_cursor=next_cur,
        has_more=has_more,
    )


@router.post(
    "/api/v1/policies/{policy_id}/versions",
    response_model=PolicyVersionSummaryResponse,
    status_code=201,
    tags=["Policies & Versions"],
)
def post_policy_version(
    policy_id: uuid.UUID,
    body: dict[str, Any],
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.COMPLIANCE_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
) -> PolicyVersionSummaryResponse:
    pol, pv = create_policy_version(
        session, principal=principal, policy_id=policy_id, version_spec=body
    )
    return PolicyVersionSummaryResponse(
        policy_version_id=pv.policy_version_id,
        policy_id=pol.policy_id,
        policy_code=pol.policy_code,
        version_number=pv.version_number,
        severity_default=pv.severity_default,
        lifecycle_status=pv.lifecycle_status,
        required_evidence_types=list(pv.required_evidence_types),
        minimum_provenance_policy=pv.minimum_provenance_policy,
        deterministic_rules=list(pv.deterministic_rules),
        semantic_criteria=pv.semantic_criteria,
        content_hash=pv.content_hash,
        created_at=pv.created_at,
    )


@router.post(
    "/api/v1/policy-versions/{policy_version_id}/lifecycle",
    response_model=PolicyVersionSummaryResponse,
    tags=["Policies & Versions"],
)
def post_policy_lifecycle(
    policy_version_id: uuid.UUID,
    body: LifecycleTransitionRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.COMPLIANCE_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
) -> PolicyVersionSummaryResponse:
    pol, pv = transition_policy_version_lifecycle(
        session,
        principal=principal,
        policy_version_id=policy_version_id,
        target_status=body.target_status,
        rationale=body.rationale,
    )
    return PolicyVersionSummaryResponse(
        policy_version_id=pv.policy_version_id,
        policy_id=pol.policy_id,
        policy_code=pol.policy_code,
        version_number=pv.version_number,
        severity_default=pv.severity_default,
        lifecycle_status=pv.lifecycle_status,
        required_evidence_types=list(pv.required_evidence_types),
        minimum_provenance_policy=pv.minimum_provenance_policy,
        deterministic_rules=list(pv.deterministic_rules),
        semantic_criteria=pv.semantic_criteria,
        content_hash=pv.content_hash,
        created_at=pv.created_at,
    )


# ------------------------------------------------------------------------------
# Analytics
# ------------------------------------------------------------------------------


@router.get(
    "/api/v1/analytics/overview", response_model=AnalyticsOverviewResponse, tags=["Analytics"]
)
def get_analytics(
    principal: PrincipalContext = Depends(require_human_roles(*_READ_ROLES)),
    session: Session = Depends(get_db_session),
) -> AnalyticsOverviewResponse:
    data = get_analytics_overview(session, tenant_id=principal.tenant_id)
    return AnalyticsOverviewResponse(**data)


# ------------------------------------------------------------------------------
# Users & Roles (Screen 13)
# ------------------------------------------------------------------------------


@router.get("/api/v1/users", response_model=UserListResponse, tags=["Users & Roles"])
def get_users(
    cursor: str | None = Query(default=None),
    limit: int = Query(default=25, ge=1, le=100),
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.ORG_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
) -> UserListResponse:
    c_ts, c_id = decode_cursor(cursor) if cursor else (None, None)
    rows = list_tenant_users(
        session, tenant_id=principal.tenant_id, cursor_ts=c_ts, cursor_id=c_id, limit=limit
    )
    has_more = len(rows) > limit
    page = rows[:limit]
    next_cur = encode_cursor(page[-1]["created_at"], page[-1]["user_id"]) if has_more else None
    return UserListResponse(
        items=[UserSummaryResponse(**r) for r in page],
        next_cursor=next_cur,
        has_more=has_more,
    )


@router.post(
    "/api/v1/users", response_model=UserSummaryResponse, status_code=201, tags=["Users & Roles"]
)
def post_user(
    body: CreateUserRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.ORG_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
) -> UserSummaryResponse:
    created = create_tenant_user(
        session,
        principal=principal,
        email=body.email,
        password=body.password,
        roles=body.roles,
    )
    return UserSummaryResponse(**created)


@router.patch(
    "/api/v1/users/{user_id}/roles",
    response_model=UserSummaryResponse,
    tags=["Users & Roles"],
)
def patch_user_roles(
    user_id: uuid.UUID,
    body: UpdateUserRolesRequest,
    principal: PrincipalContext = Depends(
        require_human_roles(RoleName.ORG_ADMIN, RoleName.PLATFORM_ADMIN)
    ),
    session: Session = Depends(get_db_session),
) -> UserSummaryResponse:
    updated = update_tenant_user_roles(
        session,
        principal=principal,
        target_user_id=user_id,
        roles=body.roles,
        status=body.status,
    )
    return UserSummaryResponse(**updated)
