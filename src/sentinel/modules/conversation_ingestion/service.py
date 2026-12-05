"""ACID conversation ingestion with pre-redaction Ed25519 verify, PII redaction, and AES-256-GCM."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import (
    AgentAction,
    Call,
    ConversationTurn,
    IngestionEvent,
    OutboxEvent,
    VoiceAgent,
)
from sentinel.modules.agent_action_provenance.service import (
    compute_replay_nonce_hmac,
    parse_utc_z_timestamp,
    verify_action_provenance_pre_redaction,
)
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.modules.conversation_processing.service import (
    classify_call_coverage,
    normalize_turn_content,
    sort_turns_canonical,
)
from sentinel.modules.sensitive_data_protection.service import (
    DeterministicFsiPiiDetector,
    PiiDetectorPort,
    protect_external_identifier,
)
from sentinel.observability.telemetry import (
    INGESTION_COUNTER,
    parse_or_generate_traceparent,
)
from sentinel.shared.config import Settings
from sentinel.shared.crypto import (
    HmacKeyring,
    IdTokenKeyring,
    RawHashAesGcmKeyring,
    jcs_canonicalize,
    sha256_hex,
)
from sentinel.shared.enums import IntegrityStatus
from sentinel.shared.errors import (
    AuthorizationError,
    ConflictError,
    PayloadTooLargeError,
    ResourceNotFoundError,
    ValidationError,
)
from sentinel.shared.tenant import PrincipalContext

MAX_PAYLOAD_BYTES = 1_048_576
MAX_TURNS = 500


@dataclass(frozen=True, slots=True)
class IngestResult:
    ingestion_id: uuid.UUID
    call_id: uuid.UUID
    processing_status: str
    duplicate: bool = False
    action_integrity_statuses: tuple[str, ...] = ()


def _parse_optional_dt(raw: str | None) -> datetime | None:
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"Invalid ISO-8601 timestamp: {raw}") from exc


def _resolve_voice_agent(
    session: Session, principal: PrincipalContext, call_obj: dict[str, Any]
) -> VoiceAgent:
    va_id_raw = call_obj.get("voice_agent_id")
    ext_key = call_obj.get("external_agent_key")
    if not va_id_raw and not ext_key:
        raise ValidationError("call must specify either voice_agent_id or external_agent_key")

    stmt = select(VoiceAgent).where(VoiceAgent.tenant_id == principal.tenant_id)
    if va_id_raw:
        try:
            va_uuid = uuid.UUID(str(va_id_raw))
        except ValueError as exc:
            raise ValidationError("Invalid voice_agent_id UUID") from exc
        stmt = stmt.where(VoiceAgent.voice_agent_id == va_uuid)
    else:
        stmt = stmt.where(VoiceAgent.external_agent_key == str(ext_key).strip())

    agent = session.execute(stmt).scalar_one_or_none()
    if agent is None:
        raise ResourceNotFoundError("VoiceAgent not found within authenticated tenant")
    if ext_key and agent.external_agent_key != str(ext_key).strip():
        raise ValidationError("voice_agent_id does not match external_agent_key")
    if (
        principal.bound_voice_agent_id is not None
        and principal.bound_voice_agent_id != agent.voice_agent_id
    ):
        raise AuthorizationError("API credential is not authorized for this VoiceAgent")
    return agent


def ingest_conversation(
    session: Session,
    *,
    settings: Settings,
    principal: PrincipalContext,
    payload: dict[str, Any],
    header_idempotency_key: str | None = None,
    source_mode: str = "REST_API",
    traceparent: str | None = None,
    raw_body_bytes: int | None = None,
    pii_detector: PiiDetectorPort | None = None,
    now_override: datetime | None = None,
) -> IngestResult:
    """Ingest a call transactionally with pre-redaction Ed25519 verify & Approach A protection."""
    detector = pii_detector or DeterministicFsiPiiDetector()
    hmac_keyring = HmacKeyring.from_settings(settings)
    id_keyring = IdTokenKeyring.from_settings(settings)
    raw_enc_keyring = RawHashAesGcmKeyring.from_settings(settings)

    trace_id, eff_traceparent = parse_or_generate_traceparent(traceparent)

    body_idemp = payload.get("idempotency_key")
    if header_idempotency_key and body_idemp and header_idempotency_key != body_idemp:
        raise ValidationError("Header Idempotency-Key does not match body idempotency_key")
    idempotency_key = (header_idempotency_key or body_idemp or "").strip()
    if not idempotency_key:
        raise ValidationError("Idempotency-Key header or idempotency_key body field is required")
    if len(idempotency_key) > 128:
        raise ValidationError("idempotency_key exceeds 128 characters")

    turns = payload.get("turns")
    call_obj = payload.get("call")
    actions = payload.get("agent_actions") or []
    if not isinstance(call_obj, dict) or not isinstance(turns, list) or not turns:
        raise ValidationError("Payload requires call object and non-empty turns array")
    if len(turns) > MAX_TURNS:
        raise PayloadTooLargeError(f"Turn count {len(turns)} exceeds maximum limit of {MAX_TURNS}")

    canonical_body_bytes = jcs_canonicalize(
        {
            "call": call_obj,
            "turns": turns,
            "agent_actions": actions,
        }
    )
    byte_size = raw_body_bytes if raw_body_bytes is not None else len(canonical_body_bytes)
    if byte_size > MAX_PAYLOAD_BYTES:
        raise PayloadTooLargeError(f"Payload size {byte_size} exceeds 1 MB limit")

    # 1. Check idempotency across versioned HMAC keyring (COR-016)
    existing_ingest = session.execute(
        select(IngestionEvent).where(
            IngestionEvent.tenant_id == principal.tenant_id,
            IngestionEvent.idempotency_key == idempotency_key,
        )
    ).scalar_one_or_none()
    if existing_ingest is not None:
        matches = hmac_keyring.verify_with_key_id(
            existing_ingest.hash_key_id,
            principal.tenant_id,
            "payload",
            canonical_body_bytes,
            existing_ingest.payload_hmac,
        )
        if not matches:
            record_audit_event(
                session,
                tenant_id=principal.tenant_id,
                actor_id=str(principal.user_id or principal.credential_id or "system"),
                actor_type=principal.principal_type,
                event_type="INGESTION_IDEMPOTENCY_CONFLICT",
                entity_type="IngestionEvent",
                entity_id=existing_ingest.ingestion_id,
                call_id=existing_ingest.call_id,
                payload_summary={"idempotency_key": idempotency_key},
                trace_id=trace_id,
            )
            session.commit()
            INGESTION_COUNTER.labels(outcome="conflict").inc()
            raise ConflictError("Idempotency-Key reused with different payload digest")

        record_audit_event(
            session,
            tenant_id=principal.tenant_id,
            actor_id=str(principal.user_id or principal.credential_id or "system"),
            actor_type=principal.principal_type,
            event_type="INGESTION_DUPLICATE_SUPPRESSED",
            entity_type="IngestionEvent",
            entity_id=existing_ingest.ingestion_id,
            call_id=existing_ingest.call_id,
            payload_summary={"idempotency_key": idempotency_key},
            trace_id=trace_id,
        )
        session.commit()
        INGESTION_COUNTER.labels(outcome="duplicate").inc()
        return IngestResult(
            ingestion_id=existing_ingest.ingestion_id,
            call_id=existing_ingest.call_id or uuid.uuid4(),
            processing_status="INGESTED",
            duplicate=True,
        )

    # 2. Resolve VoiceAgent strictly within tenant
    voice_agent = _resolve_voice_agent(session, principal, call_obj)
    raw_external_call_id = str(call_obj.get("external_call_id") or "").strip()
    if not raw_external_call_id:
        raise ValidationError("call.external_call_id is required")

    # 3. Pre-redaction Ed25519 provenance verification (before any redaction or tokenization!)
    provenance_decisions = [
        verify_action_provenance_pre_redaction(
            session,
            settings=settings,
            hmac_keyring=hmac_keyring,
            id_keyring=id_keyring,
            principal=principal,
            voice_agent=voice_agent,
            raw_external_call_id=raw_external_call_id,
            raw_action=act,
            source_mode=source_mode,
            now=now_override,
        )
        for act in actions
    ]

    # 4. External ID PII protection (>=128-bit ID_TOKEN_KEYRING) + call uniqueness check
    stored_ext_call_id, call_id_tok_key = protect_external_identifier(
        detector,
        id_keyring,
        tenant_id=principal.tenant_id,
        prefix="extcall",
        raw_identifier=raw_external_call_id,
    )
    cand_call_ids = [raw_external_call_id] + id_keyring.candidate_tokens(
        principal.tenant_id, "extcall", raw_external_call_id
    )
    dup_call = session.execute(
        select(Call.call_id).where(
            Call.tenant_id == principal.tenant_id,
            Call.external_call_id.in_(cand_call_ids),
        )
    ).first()
    if dup_call is not None:
        raise ConflictError("Duplicate external_call_id already exists within tenant")

    # 5. Redact call metadata + compute coverage/sequence ordering
    redacted_meta = detector.redact_json(call_obj.get("metadata") or {})
    sorted_raw_turns = sort_turns_canonical(turns)
    coverage_status, coverage_flags = classify_call_coverage(
        language=call_obj.get("language"),
        turns=sorted_raw_turns,
        actions_count=len(actions),
        metadata=redacted_meta,
    )

    call_id = uuid.uuid4()
    accepted_at = now_override or datetime.now(UTC)

    call_row = Call(
        call_id=call_id,
        tenant_id=principal.tenant_id,
        voice_agent_id=voice_agent.voice_agent_id,
        external_call_id=stored_ext_call_id,
        id_token_key_id=call_id_tok_key,
        start_time=_parse_optional_dt(call_obj.get("call_start_time")),
        end_time=_parse_optional_dt(call_obj.get("call_end_time")),
        call_status=str(call_obj.get("call_status") or "COMPLETED"),
        language=call_obj.get("language"),
        call_source=call_obj.get("call_source"),
        redacted_metadata=redacted_meta,
        processing_status="INGESTED",
        coverage_status=coverage_status,
        coverage_flags=coverage_flags,
        accepted_at=accepted_at,
    )
    session.add(call_row)
    session.flush()

    # 6. Process turns: Unicode NFC normalize, redact, compute encrypted raw SHA-256 + keyed HMACs
    seen_seqs: set[int] = set()
    for t in sorted_raw_turns:
        seq = int(t["sequence_number"])
        if seq in seen_seqs:
            raise ValidationError(f"Duplicate turn sequence_number {seq}")
        seen_seqs.add(seq)

        raw_content = str(t["content"])
        raw_bytes = raw_content.encode("utf-8")
        literal_raw_sha256 = sha256_hex(raw_bytes)

        norm_res = normalize_turn_content(raw_content)
        redact_res = detector.redact_text(norm_res.normalized_text)
        redacted_sha256 = sha256_hex(redact_res.redacted_text.encode("utf-8"))

        aad = f"{principal.tenant_id}:{call_id}:{seq}".encode()
        raw_enc, raw_nonce, enc_key_id = raw_enc_keyring.encrypt_sha256_hex(
            literal_raw_sha256, aad=aad
        )
        raw_hmac, hmac_key_id = hmac_keyring.compute_active(
            principal.tenant_id, "raw_turn", raw_bytes
        )
        norm_hmac, _ = hmac_keyring.compute_active(
            principal.tenant_id,
            "norm_turn",
            norm_res.normalized_text.encode("utf-8"),
        )

        ext_turn_raw = t.get("external_turn_id")
        stored_ext_turn: str | None = None
        if ext_turn_raw:
            stored_ext_turn, _ = protect_external_identifier(
                detector,
                id_keyring,
                tenant_id=principal.tenant_id,
                prefix="extturn",
                raw_identifier=str(ext_turn_raw),
            )

        turn_row = ConversationTurn(
            turn_id=uuid.uuid4(),
            tenant_id=principal.tenant_id,
            call_id=call_id,
            external_turn_id=stored_ext_turn,
            sequence_number=seq,
            speaker_role=str(t["speaker"]),
            turn_timestamp=_parse_optional_dt(t.get("timestamp")),
            message_type=str(t.get("message_type") or "UTTERANCE"),
            redacted_content=redact_res.redacted_text,
            pii_entities_detected=redact_res.entities_detected,
            formatting_flags=norm_res.formatting_flags,
            raw_content_sha256_enc=raw_enc,
            raw_content_sha256_nonce=raw_nonce,
            raw_content_sha256_key_id=enc_key_id,
            raw_content_hmac=raw_hmac,
            normalized_content_hmac=norm_hmac,
            redacted_content_sha256=redacted_sha256,
            hash_key_id=hmac_key_id,
        )
        session.add(turn_row)

    # 7. Process AgentActions with savepoint SQLSTATE 23505 replay catcher + full JSON redaction
    final_integrity_statuses: list[str] = []
    for raw_act, prov in zip(actions, provenance_decisions, strict=True):
        raw_ext_act_id = str(raw_act["external_action_id"])
        stored_ext_act_id, act_tok_key = protect_external_identifier(
            detector,
            id_keyring,
            tenant_id=principal.tenant_id,
            prefix="extact",
            raw_identifier=raw_ext_act_id,
        )
        redacted_args = detector.redact_json(raw_act.get("arguments") or {})
        raw_auth_ctx = raw_act.get("authorization_context")
        redacted_auth = detector.redact_json(raw_auth_ctx) if raw_auth_ctx is not None else None
        raw_res = raw_act.get("action_result")
        redacted_res = detector.redact_json(raw_res) if raw_res is not None else None

        exec_dt = parse_utc_z_timestamp(raw_act.get("execution_timestamp"))
        if exec_dt is None and raw_act.get("execution_timestamp"):
            exec_dt = _parse_optional_dt(raw_act.get("execution_timestamp"))

        action_uuid = uuid.uuid4()
        action_row = AgentAction(
            action_id=action_uuid,
            tenant_id=principal.tenant_id,
            call_id=call_id,
            voice_agent_id=voice_agent.voice_agent_id,
            external_action_id=stored_ext_act_id,
            id_token_key_id=act_tok_key,
            tool_name=str(raw_act["tool_name"]),
            requested_action=raw_act.get("requested_action"),
            action_status=str(raw_act["action_status"]),
            redacted_arguments=redacted_args,
            redacted_authorization_context=redacted_auth,
            redacted_action_result=redacted_res,
            executed_at=exec_dt,
            source_auth_mode=prov.source_auth_mode,
            source_identity=prov.source_identity,
            integrity_status=prov.integrity_status,
            signature_key_id=prov.signature_key_id,
            signature_algorithm=prov.signature_algorithm,
            canonical_payload_version=prov.canonical_payload_version,
            event_nonce=prov.event_nonce,
            replayed_event_nonce_hmac=prov.replayed_event_nonce_hmac,
            signature_verified_at=prov.signature_verified_at,
            auth_context_trust=prov.auth_context_trust,
        )

        try:
            with session.begin_nested():
                session.add(action_row)
                session.flush()
            eff_integrity = prov.integrity_status
        except IntegrityError as exc:
            pgcode = getattr(exc.orig, "pgcode", None) or getattr(exc.orig, "sqlstate", None)
            err_msg = str(exc.orig)
            if pgcode == "23505" and (
                "uq_agent_actions_verified_nonce" in err_msg
                or "uq_agent_actions_verified_ext_id" in err_msg
            ):
                replay_hmac = compute_replay_nonce_hmac(
                    hmac_keyring,
                    principal.tenant_id,
                    prov.signature_key_id,
                    prov.event_nonce,
                )
                replay_row = AgentAction(
                    action_id=uuid.uuid4(),
                    tenant_id=principal.tenant_id,
                    call_id=call_id,
                    voice_agent_id=voice_agent.voice_agent_id,
                    external_action_id=stored_ext_act_id,
                    id_token_key_id=act_tok_key,
                    tool_name=str(raw_act["tool_name"]),
                    requested_action=raw_act.get("requested_action"),
                    action_status=str(raw_act["action_status"]),
                    redacted_arguments=redacted_args,
                    redacted_authorization_context=redacted_auth,
                    redacted_action_result=redacted_res,
                    executed_at=exec_dt,
                    source_auth_mode=prov.source_auth_mode,
                    source_identity=prov.source_identity,
                    integrity_status=IntegrityStatus.SIGNATURE_REPLAY_DETECTED.value,
                    signature_key_id=prov.signature_key_id,
                    signature_algorithm=prov.signature_algorithm,
                    canonical_payload_version=prov.canonical_payload_version,
                    event_nonce=None,
                    replayed_event_nonce_hmac=replay_hmac,
                    signature_verified_at=None,
                    auth_context_trust="CONTRADICTORY_AUTH_STATE",
                )
                session.add(replay_row)
                session.flush()
                eff_integrity = IntegrityStatus.SIGNATURE_REPLAY_DETECTED.value
            else:
                raise

        final_integrity_statuses.append(eff_integrity)
        if eff_integrity == IntegrityStatus.SIGNATURE_REPLAY_DETECTED.value:
            record_audit_event(
                session,
                tenant_id=principal.tenant_id,
                actor_id=str(principal.user_id or principal.credential_id or "system"),
                actor_type=principal.principal_type,
                event_type="ACTION_REPLAY_DETECTED",
                entity_type="AgentAction",
                entity_id=action_uuid,
                call_id=call_id,
                payload_summary={
                    "tool_name": raw_act["tool_name"],
                    "signature_key_id": prov.signature_key_id,
                },
                trace_id=trace_id,
            )

    # 8. Persist IngestionEvent + OutboxEvent + AuditEvent atomically
    payload_hmac, payload_key_id = hmac_keyring.compute_active(
        principal.tenant_id, "payload", canonical_body_bytes
    )
    ingest_row = IngestionEvent(
        ingestion_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        call_id=call_id,
        idempotency_key=idempotency_key,
        payload_hmac=payload_hmac,
        hash_key_id=payload_key_id,
        source_mode=source_mode,
        ingestion_status="ACCEPTED",
        received_at=accepted_at,
    )
    session.add(ingest_row)

    outbox_row = OutboxEvent(
        outbox_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        job_type="EVALUATE_CALL",
        aggregate_id=call_id,
        traceparent=eff_traceparent,
        status="PENDING",
        attempts=0,
        max_attempts=settings.worker_max_attempts,
        available_at=accepted_at,
    )
    session.add(outbox_row)

    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id or principal.credential_id or "system"),
        actor_type=principal.principal_type,
        event_type="CALL_INGESTED",
        entity_type="Call",
        entity_id=call_id,
        call_id=call_id,
        payload_summary={
            "turn_count": len(sorted_raw_turns),
            "action_count": len(actions),
            "coverage_status": coverage_status,
        },
        trace_id=trace_id,
    )
    session.commit()
    INGESTION_COUNTER.labels(outcome="accepted").inc()
    return IngestResult(
        ingestion_id=ingest_row.ingestion_id,
        call_id=call_id,
        processing_status="INGESTED",
        duplicate=False,
        action_integrity_statuses=tuple(final_integrity_statuses),
    )
