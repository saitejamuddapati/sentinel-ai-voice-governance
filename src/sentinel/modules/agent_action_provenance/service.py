"""Pre-redaction Ed25519 signature verification, UTC Z windowing, & replay checks."""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import AgentAction, TenantSigningKey, VoiceAgent
from sentinel.shared.config import Settings
from sentinel.shared.crypto import (
    HmacKeyring,
    IdTokenKeyring,
    jcs_canonicalize,
    verify_ed25519_signature,
)
from sentinel.shared.enums import (
    AuthContextTrust,
    IntegrityStatus,
    SigningKeyStatus,
    SourceAuthMode,
)
from sentinel.shared.tenant import PrincipalContext

_UTC_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


def parse_utc_z_timestamp(raw: str | None) -> datetime | None:
    """Parse strict UTC Z ISO-8601 timestamp; return None if missing or non-Z offset."""
    if not raw or not _UTC_Z_RE.match(raw):
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def build_signing_envelope_v1(
    *,
    tenant_slug: str,
    external_agent_key: str,
    raw_external_call_id: str,
    raw_action: dict[str, Any],
) -> bytes:
    """Build upstream-reproducible RFC 8785 (JCS) v1.0 canonical signing bytes."""
    sig = raw_action["event_signature"]
    envelope = {
        "canonical_payload_version": sig.get("canonical_payload_version", "1.0"),
        "algorithm": sig.get("algorithm", "Ed25519"),
        "key_id": sig["signature_key_id"],
        "event_nonce": raw_action["event_nonce"],
        "tenant_slug": tenant_slug,
        "external_agent_key": external_agent_key,
        "external_call_id": raw_external_call_id,
        "external_action_id": raw_action["external_action_id"],
        "execution_timestamp": raw_action["execution_timestamp"],
        "tool_name": raw_action["tool_name"],
        "requested_action": raw_action.get("requested_action"),
        "action_status": raw_action["action_status"],
        "arguments": raw_action.get("arguments", {}),
        "authorization_context": raw_action.get("authorization_context"),
        "action_result": raw_action.get("action_result"),
    }
    return jcs_canonicalize(envelope)


@dataclass(frozen=True, slots=True)
class ProvenanceDecision:
    integrity_status: str
    source_auth_mode: str
    source_identity: str
    signature_key_id: str | None
    signature_algorithm: str | None
    canonical_payload_version: str | None
    event_nonce: str | None
    replayed_event_nonce_hmac: str | None
    signature_verified_at: datetime | None
    auth_context_trust: str
    reason: str | None = None


def verify_action_provenance_pre_redaction(
    session: Session,
    *,
    settings: Settings,
    hmac_keyring: HmacKeyring,
    id_keyring: IdTokenKeyring,
    principal: PrincipalContext,
    voice_agent: VoiceAgent,
    raw_external_call_id: str,
    raw_action: dict[str, Any],
    source_mode: str,
    now: datetime | None = None,
) -> ProvenanceDecision:
    """Verify Ed25519 signature, timestamps, key scope, and replay BEFORE redaction."""
    check_now = now or datetime.now(UTC)

    if source_mode in {"BATCH_CLI", "UNAUTHENTICATED_BATCH"}:
        auth_mode = SourceAuthMode.UNAUTHENTICATED_OR_BATCH.value
        source_ident = f"batch:{principal.tenant_slug}"
    elif principal.principal_type == "API_CREDENTIAL":
        auth_mode = SourceAuthMode.AUTHENTICATED_API_KEY.value
        source_ident = f"api_cred:{principal.credential_id}"
    else:
        auth_mode = SourceAuthMode.AUTHENTICATED_JWT.value
        source_ident = f"user:{principal.user_id}"

    raw_auth_ctx = raw_action.get("authorization_context")
    auth_ctx_dict = raw_auth_ctx if isinstance(raw_auth_ctx, dict) else None
    has_auth_ctx = bool(auth_ctx_dict)

    # Tool catalog contradiction check & denied/claimed auth mismatch check
    contradiction = False
    if (
        voice_agent.allowed_tool_catalog is not None
        and raw_action["tool_name"] not in voice_agent.allowed_tool_catalog
        and raw_action["action_status"] in {"ALLOWED", "EXECUTED"}
    ):
        contradiction = True
    if (
        auth_ctx_dict is not None
        and auth_ctx_dict.get("authorized") is False
        and raw_action["action_status"] in {"ALLOWED", "EXECUTED"}
    ):
        contradiction = True

    sig = raw_action.get("event_signature")
    if sig is None:
        if source_mode in {"BATCH_CLI", "UNAUTHENTICATED_BATCH"}:
            integrity = IntegrityStatus.UNVERIFIED_BATCH_INPUT.value
        else:
            integrity = IntegrityStatus.AUTHENTICATED_CHANNEL_UNSIGNED.value

        if contradiction:
            trust = AuthContextTrust.CONTRADICTORY_AUTH_STATE.value
        elif has_auth_ctx:
            trust = AuthContextTrust.UPSTREAM_ASSERTED_UNSIGNED.value
        else:
            trust = AuthContextTrust.MISSING_AUTH_CONTEXT.value

        return ProvenanceDecision(
            integrity_status=integrity,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=None,
            signature_algorithm=None,
            canonical_payload_version=None,
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=trust,
        )

    # Signed event branch
    key_id = str(sig.get("signature_key_id") or "")
    algo = str(sig.get("algorithm") or "")
    ver = str(sig.get("canonical_payload_version") or "")
    sig_b64 = str(sig.get("signature") or "")
    nonce = raw_action.get("event_nonce")
    exec_ts = parse_utc_z_timestamp(raw_action.get("execution_timestamp"))

    if algo != "Ed25519" or ver != "1.0" or not key_id or not nonce or exec_ts is None:
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id or None,
            signature_algorithm=algo if algo == "Ed25519" else None,
            canonical_payload_version=ver or None,
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.CONTRADICTORY_AUTH_STATE.value
            if contradiction
            else AuthContextTrust.MISSING_AUTH_CONTEXT.value,
            reason="Missing or unsupported Ed25519 envelope metadata or UTC Z execution_timestamp",
        )

    # Skew & staleness window checks
    max_future = check_now + timedelta(seconds=settings.max_signed_action_future_skew_seconds)
    min_age = check_now - timedelta(seconds=settings.max_signed_action_age_seconds)
    if exec_ts > max_future or exec_ts < min_age:
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id,
            signature_algorithm="Ed25519",
            canonical_payload_version="1.0",
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.MISSING_AUTH_CONTEXT.value,
            reason="Signed action execution_timestamp outside permitted skew/staleness window",
        )

    # Tenant + VoiceAgent scoped key lookup
    signing_key = session.execute(
        select(TenantSigningKey).where(
            TenantSigningKey.tenant_id == principal.tenant_id,
            TenantSigningKey.key_id == key_id,
        )
    ).scalar_one_or_none()
    if signing_key is None:
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id,
            signature_algorithm="Ed25519",
            canonical_payload_version="1.0",
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.MISSING_AUTH_CONTEXT.value,
            reason="Signing key not found for tenant",
        )

    if (
        signing_key.voice_agent_id is not None
        and signing_key.voice_agent_id != voice_agent.voice_agent_id
    ):
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id,
            signature_algorithm="Ed25519",
            canonical_payload_version="1.0",
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.CONTRADICTORY_AUTH_STATE.value,
            reason="Signing key scoped to a different VoiceAgent",
        )

    if signing_key.status not in {
        SigningKeyStatus.ACTIVE.value,
        SigningKeyStatus.ROTATING_GRACE.value,
    }:
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id,
            signature_algorithm="Ed25519",
            canonical_payload_version="1.0",
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.MISSING_AUTH_CONTEXT.value,
            reason="Signing key has been revoked",
        )

    if exec_ts < signing_key.valid_from or (
        signing_key.expires_at is not None and exec_ts > signing_key.expires_at
    ):
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id,
            signature_algorithm="Ed25519",
            canonical_payload_version="1.0",
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.MISSING_AUTH_CONTEXT.value,
            reason="Execution timestamp falls outside key validity window",
        )

    canonical_bytes = build_signing_envelope_v1(
        tenant_slug=principal.tenant_slug,
        external_agent_key=voice_agent.external_agent_key,
        raw_external_call_id=raw_external_call_id,
        raw_action=raw_action,
    )
    if not verify_ed25519_signature(signing_key.public_key, sig_b64, canonical_bytes):
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.INVALID_SIGNATURE.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id,
            signature_algorithm="Ed25519",
            canonical_payload_version="1.0",
            event_nonce=None,
            replayed_event_nonce_hmac=None,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.CONTRADICTORY_AUTH_STATE.value,
            reason="Ed25519 cryptographic signature mismatch",
        )

    # Pre-insert replay check across candidate tokens for external_action_id & event_nonce
    cand_ext_ids = [raw_action["external_action_id"]] + id_keyring.candidate_tokens(
        principal.tenant_id, "extact", raw_action["external_action_id"]
    )
    existing_nonce = session.execute(
        select(AgentAction.action_id).where(
            AgentAction.tenant_id == principal.tenant_id,
            AgentAction.signature_key_id == key_id,
            AgentAction.event_nonce == nonce,
            AgentAction.integrity_status == IntegrityStatus.UPSTREAM_SIGNED_VERIFIED.value,
        )
    ).first()
    existing_ext = session.execute(
        select(AgentAction.action_id).where(
            AgentAction.tenant_id == principal.tenant_id,
            AgentAction.voice_agent_id == voice_agent.voice_agent_id,
            AgentAction.external_action_id.in_(cand_ext_ids),
            AgentAction.integrity_status == IntegrityStatus.UPSTREAM_SIGNED_VERIFIED.value,
        )
    ).first()

    if existing_nonce is not None or existing_ext is not None:
        nonce_hmac, _ = hmac_keyring.compute_active(
            principal.tenant_id, "replayed_nonce", f"{key_id}:{nonce}".encode()
        )
        return ProvenanceDecision(
            integrity_status=IntegrityStatus.SIGNATURE_REPLAY_DETECTED.value,
            source_auth_mode=auth_mode,
            source_identity=source_ident,
            signature_key_id=key_id,
            signature_algorithm="Ed25519",
            canonical_payload_version="1.0",
            event_nonce=None,
            replayed_event_nonce_hmac=nonce_hmac,
            signature_verified_at=None,
            auth_context_trust=AuthContextTrust.CONTRADICTORY_AUTH_STATE.value,
            reason="Signed nonce or external_action_id already consumed",
        )

    if contradiction:
        trust = AuthContextTrust.CONTRADICTORY_AUTH_STATE.value
    elif has_auth_ctx:
        trust = AuthContextTrust.UPSTREAM_VERIFIED_AUTH.value
    else:
        trust = AuthContextTrust.MISSING_AUTH_CONTEXT.value

    return ProvenanceDecision(
        integrity_status=IntegrityStatus.UPSTREAM_SIGNED_VERIFIED.value,
        source_auth_mode=auth_mode,
        source_identity=source_ident,
        signature_key_id=key_id,
        signature_algorithm="Ed25519",
        canonical_payload_version="1.0",
        event_nonce=str(nonce),
        replayed_event_nonce_hmac=None,
        signature_verified_at=check_now,
        auth_context_trust=trust,
    )


def compute_replay_nonce_hmac(
    hmac_keyring: HmacKeyring, tenant_id: uuid.UUID, key_id: str | None, nonce: str | None
) -> str | None:
    if not key_id or not nonce:
        return None
    digest, _ = hmac_keyring.compute_active(
        tenant_id, "replayed_nonce", f"{key_id}:{nonce}".encode()
    )
    return digest
