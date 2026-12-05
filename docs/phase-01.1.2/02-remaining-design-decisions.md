# 02 – Remaining Design Decisions & Open Items (Post-Phase 1.1.2)

**Phase:** 1.1.2 Closure
**Purpose:** Record genuine remaining decisions deferred intentionally to Phase 2+ implementation or upstream Yubi confirmation, plus limitations of design-only specifications.

---

## 1. Intentional Phase 2 Implementation Decisions
- **Pinned Package & Image Versions:** Exact library versions (`cryptography`/`PyNaCl` for Ed25519, JCS canonicalizer library, `FastAPI`, `Pydantic`, `SQLAlchemy`, `React`, `Vite`, `PostgreSQL 17`) are verified and locked via `uv.lock`, `package-lock.json`, and Dockerfiles in Phase 2.
- **RFC 8785 (JCS) Vector & Crypto Verification Suite:** Phase 2 must implement and run live cryptographic vectors for RFC 8785 JCS canonicalization and Ed25519 signature verification (Phase 1.1.2 provides the architectural/contract specification only).
- **Schema Validator Dependency in Dev/CI:** Phase 1.1.2 documentation validation ran with system Python `3.x` where `jsonschema` and `PyYAML` packages were not pre-installed globally; Phase 2 initializes a locked `uv` environment installing `jsonschema` (`Draft202012Validator`), `openapi-spec-validator`, `schemathesis`, and `pydantic` v2.

## 2. Cryptographic & KMS Evolution Options (Post-MVP)
- **Symmetric HMAC-SHA256 Event Signing (`COR-009` Option B):** Currently excluded from MVP so zero shared signing secrets reside in PostgreSQL. May be added post-MVP only when a dedicated KMS / envelope-secret vault is integrated.
- **KMS Integration for `HASH_HMAC_KEY` (`COR-010`):** MVP supplies `HASH_HMAC_KEY` cleanly via environment secret injection (`HASH_HMAC_KEY` rotated via `hash_key_id`); production hardening can delegate HMAC operations directly to cloud KMS / HSM without changing table columns.
- **Role-Based Unmasked Transcript Viewing (`FR-014` `SHOULD HAVE`) & Retention Purge (`SEC-017` `COULD HAVE`):** Deferred to Tier B encrypted raw-payload vault; zero raw conversation or action PII is stored in MVP.

## 3. Upstream Yubi Clarifications (`OQ-001`–`OQ-019`)
- Upstream voice platform Ed25519 canonicalization adoption (`OQ-019`) and proprietary webhook connector mappings (`OQ-018`) remain cleanly decoupled behind `integration_adapters`.
