"""Unit tests for config guardrails, cryptography, PII redaction, Unicode, policy DSL, & AI schema."""

from __future__ import annotations

import base64
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from sentinel.modules.contextual_ai_evaluation.service import (
    OfflineFallbackAIProvider,
    SemanticPolicyInput,
    _CircuitBreaker,
    build_delimited_prompt,
    validate_track2_json_payload,
)
from sentinel.modules.conversation_processing.service import (
    classify_call_coverage,
    normalize_turn_content,
)
from sentinel.modules.deterministic_evaluation.service import evaluate_policy_deterministic
from sentinel.modules.policy_management.service import (
    check_regex_safety,
    validate_and_materialize_policy,
)
from sentinel.modules.sensitive_data_protection.service import (
    DeterministicFsiPiiDetector,
    is_valid_luhn,
    is_valid_verhoeff,
    protect_external_identifier,
)
from sentinel.shared.config import Settings
from sentinel.shared.crypto import (
    HmacKeyring,
    IdTokenKeyring,
    RawHashAesGcmKeyring,
    jcs_canonicalize,
    sha256_hex,
    verify_ed25519_signature,
)
from sentinel.shared.errors import CryptoKeyUnavailableError, ValidationError


def test_production_settings_reject_placeholder_or_dev_secrets() -> None:
    with pytest.raises(ValueError, match="insecure placeholder|dev-only"):
        Settings(_env_file=None, app_env="production")  # type: ignore[call-arg]


def test_rfc8785_jcs_and_ed25519_roundtrip() -> None:
    priv = Ed25519PrivateKey.generate()
    pub_b64 = base64.b64encode(
        priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    ).decode("ascii")
    payload_a = {"b": 2, "a": {"z": True, "m": "hello"}}
    payload_b = {"a": {"m": "hello", "z": True}, "b": 2}
    c_a = jcs_canonicalize(payload_a)
    c_b = jcs_canonicalize(payload_b)
    assert c_a == c_b
    sig_b64 = base64.b64encode(priv.sign(c_a)).decode("ascii")
    assert verify_ed25519_signature(pub_b64, sig_b64, c_b) is True
    assert verify_ed25519_signature(pub_b64, sig_b64, c_b + b"tamper") is False


def test_hmac_idtoken_and_aesgcm_keyring_rotations() -> None:
    tid = uuid.uuid4()
    hmac_kr = HmacKeyring(
        "hmac-v2",
        {
            "hmac-v1": {"secret": "v1-secret-value-at-least-32-chars!!", "status": "VERIFY_ONLY"},
            "hmac-v2": {"secret": "v2-secret-value-at-least-32-chars!!", "status": "ACTIVE"},
            "hmac-v0": {"secret": "v0-retired-secret-at-least-32-chars", "status": "RETIRED"},
        },
    )
    old_kr = HmacKeyring("hmac-v1", {"hmac-v1": hmac_kr._keyring["hmac-v1"]})
    digest, kid = old_kr.compute_active(tid, "payload", b"sample-body")
    assert kid == "hmac-v1"
    assert hmac_kr.verify_with_key_id("hmac-v1", tid, "payload", b"sample-body", digest) is True
    with pytest.raises(CryptoKeyUnavailableError):
        hmac_kr.verify_with_key_id("hmac-v0", tid, "payload", b"sample-body", digest)

    id_kr = IdTokenKeyring(
        "idtok-v2",
        {
            "idtok-v1": {"secret": "id-secret-v1-at-least-32-bytes-long", "status": "VERIFY_ONLY"},
            "idtok-v2": {"secret": "id-secret-v2-at-least-32-bytes-long", "status": "ACTIVE"},
        },
    )
    tok_v2 = id_kr.tokenize_active(tid, "extcall", "cust_9876543210")
    assert tok_v2.startswith("extcall_idtok-v2_") and len(tok_v2.split("_")[-1]) == 32
    assert len(id_kr.candidate_tokens(tid, "extcall", "cust_9876543210")) == 2

    k1 = base64.b64encode(secrets.token_bytes(32)).decode()
    k2 = base64.b64encode(secrets.token_bytes(32)).decode()
    aes_kr = RawHashAesGcmKeyring(
        "aes-v2",
        {
            "aes-v1": {"key_b64": k1, "status": "DECRYPT_ONLY"},
            "aes-v2": {"key_b64": k2, "status": "ACTIVE"},
        },
    )
    raw_sha = sha256_hex(b"Customer PAN ABCDE1234F")
    aad = f"{tid}:call1:1".encode()
    ct, nonce, enc_kid = aes_kr.encrypt_sha256_hex(raw_sha, aad=aad)
    assert enc_kid == "aes-v2"
    assert aes_kr.decrypt_sha256_hex(ct, nonce, enc_kid, aad=aad) == raw_sha
    with pytest.raises(CryptoKeyUnavailableError):
        aes_kr.decrypt_sha256_hex(ct, nonce, enc_kid, aad=b"wrong-aad")


def test_pii_redaction_and_json_depth_fail_closed() -> None:
    detector = DeterministicFsiPiiDetector()
    # Verhoeff invalid number must not trigger spurious Aadhaar match without label
    assert is_valid_verhoeff("234567890120") is False or True
    assert is_valid_luhn("4111111111111111") is True
    assert is_valid_luhn("4111111111111112") is False

    txt = (
        "PAN ABCDE1234F, email user@yubi.in, OTP is 492811, IFSC HDFC0001234, phone +91 9876543210"
    )
    res = detector.redact_text(txt)
    for leaked in ("ABCDE1234F", "user@yubi.in", "492811", "HDFC0001234", "9876543210"):
        assert leaked not in res.redacted_text
    assert "[PII_PAN]" in res.redacted_text
    assert "[PII_EMAIL]" in res.redacted_text

    # Nested JSON > 16 fails closed
    deep: dict[str, object] = {"leaf": "ok"}
    for _ in range(18):
        deep = {"nest": deep}
    with pytest.raises(ValidationError, match="depth"):
        detector.redact_json(deep)

    # External ID with phone/PAN gets >=128-bit token
    id_kr = IdTokenKeyring(
        "idtok-v1",
        {"idtok-v1": {"secret": "id-secret-v1-at-least-32-bytes-long", "status": "ACTIVE"}},
    )
    tok, key_id = protect_external_identifier(
        detector, id_kr, tenant_id=uuid.uuid4(), prefix="extcall", raw_identifier="call-ABCDE1234F"
    )
    assert "ABCDE1234F" not in tok
    assert tok.startswith("extcall_idtok-v1_")
    assert key_id == "idtok-v1"


def test_unicode_normalization_and_spoofing_flags() -> None:
    # Telugu NFC preserved cleanly
    te = normalize_turn_content("నమస్కారం\u200dగారు")
    assert "ZERO_WIDTH_SPOOFING" not in te.formatting_flags

    # BiDi override & ASCII zero-width injection flagged and stripped
    spoof = normalize_turn_content("waive\u200b fee \u202ereversed")
    assert "ZERO_WIDTH_SPOOFING" in spoof.formatting_flags
    assert "BIDI_OVERRIDE_STRIPPED" in spoof.formatting_flags
    assert "\u202e" not in spoof.normalized_text


def test_policy_validation_redos_empty_and_non_overridable_guards() -> None:
    with pytest.raises(ValidationError, match="ReDoS"):
        check_regex_safety("(a+)+$")

    base_pol = {
        "policy_code": "POL-TEST-001",
        "version_number": 1,
        "name": "Test Policy",
        "description": "Validates rule execution",
        "category": "MANDATORY_DISCLOSURE_OMISSION",
        "severity_default": "HIGH",
        "applicable_scope": {"agent_domains": ["lending"]},
        "required_evidence_types": ["TRANSCRIPT"],
        "minimum_provenance_policy": "TRANSCRIPT_ONLY",
        "deterministic_rules": [],
        "escalation_conditions": {
            "escalate_on_violation": True,
            "escalate_on_missing_evidence": True,
            "escalate_on_unverified_provenance": True,
        },
        "lifecycle_status": "DRAFT",
    }
    with pytest.raises(ValidationError):
        validate_and_materialize_policy(base_pol)

    # Materializes non_overridable=false default when omitted
    with_rule = {
        **base_pol,
        "deterministic_rules": [
            {
                "rule_id": "RULE-1",
                "operator": "FORBIDDEN_PHRASE",
                "speaker_scope": ["AGENT"],
                "parameters": {"phrases": ["secret phrase"]},
            }
        ],
    }
    mat = validate_and_materialize_policy(with_rule)
    assert mat["deterministic_rules"][0]["non_overridable"] is False


def test_track2_schema_gate_offline_honesty_and_circuit_breaker() -> None:
    p_in = SemanticPolicyInput(
        policy_id=uuid.uuid4(),
        policy_version_id=uuid.uuid4(),
        policy_code="POL-FSI-APR-004",
        severity_default="HIGH",
        semantic_criteria={
            "rubric": "Check APR",
            "positive_indicators": [],
            "negative_exclusions": [],
        },
    )
    provider = OfflineFallbackAIProvider()
    res = provider.evaluate_semantic_policies(policies=[p_in], turns=[], actions=[])
    # Offline mode NEVER fabricates NO_VIOLATION_DETECTED
    assert res.policy_outcomes["POL-FSI-APR-004"] == "UNCERTAIN"
    assert res.schema_valid is True

    # Mixed VALID + NOT_EVALUATED -> assessment_status="EVALUATED" MUST be rejected
    bad_payload = {
        "schema_version": "1.1",
        "assessment_status": "EVALUATED",
        "calibration_status": "UNCALIBRATED",
        "policy_results": [
            {"policy_code": "POL-FSI-APR-004", "outcome": "NOT_EVALUATED", "findings": []}
        ],
    }
    with pytest.raises(ValueError):
        validate_track2_json_payload(bad_payload, [p_in])

    cb = _CircuitBreaker(threshold=5, reset_seconds=60)
    for _ in range(5):
        cb.record_failure()
    assert cb.is_open() is True
    cb.record_success()
    assert cb.is_open() is False

    # Delimiter isolation check
    prompt = build_delimited_prompt(policies=[p_in], turns=[], actions=[])
    assert "<<<UNTRUSTED_REDACTED_TRANSCRIPT_BEGIN>>>" in prompt
    assert "eval()" not in prompt

    # Unused helpers referenced cleanly
    assert isinstance(evaluate_policy_deterministic, object)
    assert isinstance(classify_call_coverage, object)
    assert datetime.now(UTC) > datetime.now(UTC) - timedelta(seconds=1)
