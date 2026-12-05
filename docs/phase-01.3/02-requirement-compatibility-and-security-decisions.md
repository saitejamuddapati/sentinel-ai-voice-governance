# 02 – Requirement Compatibility & Security Decisions (Phase 1.3)

**Phase:** 1.3 Closure
**Purpose:** Record formal Phase 0 requirement compatibility decisions, upstream assumptions (`OQ-019`), HMAC keyring governance, and remaining design boundaries prior to Phase 2 implementation.

---

## 1. Phase 0 `FR-006` Hash Compatibility Decision (`COR-016`)
- **Authoritative Requirement (`docs/discovery/03-functional-requirements.md`, unchanged):** `FR-006` specifies preserving `raw_content_sha256` during Unicode-safe normalization.
- **Architectural Refinement (`COR-010` + `COR-016`):**
  1. `raw_content_sha256` ($\text{SHA-256}(\text{raw\_utf8})$) is computed transiently in memory at ingestion if needed for pre-normalization checksum verification, and is immediately discarded without DB persistence or API/log exposure.
  2. Persistent DB verification columns store tenant-scoped, domain-separated **keyed HMAC-SHA256** digests (`raw_content_hmac`, `normalized_content_hmac`, `payload_hmac`) keyed by an external HMAC keyring (`HASH_HMAC_ACTIVE_KEY_ID` / `HASH_HMAC_KEYRING`) via `HKDF-SHA256`.
  3. **Mathematical Precision:** Unkeyed SHA-256 and keyed HMAC-SHA256 are mathematically distinct primitives; HMAC is adopted solely for pre-redaction digests to mitigate offline brute-force dictionary/correlation attacks on low-entropy utterance segments (`OTP`, `PAN`), and **neither** primitive replaces encryption or constitutes anonymization.
  4. Post-redaction binding uses standard SHA-256 (`redacted_content_sha256`) on redacted strings only.

## 2. Phase 0 `FR-043` Signature Provenance Mapping & `OQ-019` (`COR-014`)
- **Non-Destructive Compatibility:** Phase 0 `FR-043` (`signature_verified`: `true`, `false`, `NOT_APPLICABLE`) maps cleanly to authoritative `agent_actions.integrity_status` across all 6 mutually exclusive states (`UPSTREAM_SIGNED_VERIFIED`, `INVALID_SIGNATURE`, `SIGNATURE_REPLAY_DETECTED`, `SIGNATURE_UNVERIFIABLE`, `AUTHENTICATED_CHANNEL_UNSIGNED`, `UNVERIFIED_BATCH_INPUT`) without reintroducing redundant boolean columns.
- **Upstream Non-Claim (`OQ-019`):** SENTINEL does **not** assume Yubi/YuVoice currently produces RFC 8785 context-bound Ed25519 event envelopes; any upstream stream omitting signatures or using unsupported formats remains explicitly classified as unsigned or `SIGNATURE_UNVERIFIABLE`.

## 3. External Keyring & Signing-Key Lifecycle Governance
- **HMAC Keyring Storage Rule:** HMAC root keys reside strictly in external KMS/environment secrets (`HASH_HMAC_KEYRING`) and **never** in PostgreSQL tables. `VERIFY_ONLY` keys remain available until idempotency retention windows close; missing/retired keys fail retries cleanly (`HASH_KEY_UNAVAILABLE`).
- **Ed25519 Key Scope:** `tenant_signing_keys` stores public keys only (`algorithm='Ed25519'`), enforcing `(tenant_id, key_id)` AND `(voice_agent_id IS NULL OR voice_agent_id = :call_voice_agent_id)`.

## 4. Remaining Implementation Dependencies Deferred to Phase 2+
- Installing Python `jsonschema` (`Draft202012Validator`), `openapi-spec-validator`, `PyYAML`, `cryptography`/`PyNaCl` (Ed25519), and a RFC 8785 JCS serializer inside a locked `uv.lock` environment (`BL-001`–`BL-009`).
- Implementing SQLAlchemy/Alembic DDL, ingestion redaction/tokenization pipelines, `EvidenceVerifier`, and executing automated unit/integration/replay/PII suites (`TEST-001`–`TEST-020`).
