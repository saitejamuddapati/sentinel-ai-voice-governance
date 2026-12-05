# 02 – Remaining Design Decisions & Open Items (Post-Phase 1.1)

**Phase:** 1.1 Closure
**Purpose:** Record only genuine remaining decisions or external clarifications that belong to Phase 2+ setup, upstream Yubi confirmations, or optional Tier B scope—distinct from resolved Phase 1.1 architecture inconsistencies.

---

## 1. Phase 2 Toolchain Resolution & Pinning (Intentional Deferral)
- **Item:** Exact minor/patch package versions (`FastAPI`, `Pydantic`, `SQLAlchemy`, `psycopg`, `Alembic`, `OpenTelemetry`, `structlog`, `httpx`, `pytest`, `React`, `Vite`, `TanStack Query`) and container base image tags/digests (`PostgreSQL 17`, `Python 3.12+ slim`, `Node.js Active LTS`, `Nginx stable`).
- **Resolution Mechanism:** Phase 2 (`BL-001`, `BL-002`) resolves exact latest stable versions directly from official registries/release pages and pins transitive hashes via `uv.lock` and `package-lock.json` plus pinned Docker base tags (`YUBI-009`, `SEC-016a`, `ADR-013`).

## 2. External Yubi Environment & Upstream Payload Clarifications (From Phase 0)
- **Live Upstream Payloads & Native Signatures (`OQ-018`, `OQ-019`):** Whether Yubi/YuVoice supplies native Ed25519/HMAC event signatures or proprietary webhook formats. Phase 1.1 handles both via SENTINEL's vendor-neutral `IngestCallRequest` contract, `integration_adapters`, and server-derived 5-dimension `AgentAction` provenance (`integrity_status`).
- **Evaluation Network / LLM Key Policy (`OQ-009`, `OQ-010`):** Whether Yubi's evaluation runner allows external LLM calls or runs fully air-gapped. Resolved cleanly by `ADR-008` (`OfflineDeterministicFallbackAdapter` default when external key/network is absent, with `OpenAICompatibleAdapter` / `GeminiAdapter` switchable via config).
- **Remaining Open Questions (`OQ-001`..`OQ-017`):** Audio/streaming scope (`Tier C`), organization-specific PII catalogs, and tenant SSO/OIDC requirements remain cleanly outside MVP Phase 2–11 blockers unless explicitly changed by Yubi.

## 3. Optional Post-MVP Tier B Capabilities (`FR-014`, `SEC-017`, `FR-034`)
- **Unmasked Reviewer Vault (`FR-014` `SHOULD HAVE` / `SEC-017` `COULD HAVE`):** Because Phase 1.1 standardizes MVP on **Approach A (Redaction Before Canonical Persistence)**, adding unmasked viewing later requires creating an isolated encrypted raw-payload vault (e.g., separate KMS-encrypted table/bucket with strict `PII_UNMASKED_VIEW` audit logging and TTL expiry) without altering `conversation_turns.redacted_content`.
- **Empirical Calibration Pipeline (`FR-042` `COULD HAVE`):** MVP honestly flags `confidence_band` as `UNCALIBRATED`; empirical Platt/isotonic calibration remains a future Tier B enhancement once labeled review volume exists.

## 4. Schema Naming Note Relative to Phase 0 Discovery Prose
- Phase 0 (`docs/discovery/`) refers descriptively to `semantic_rubric` and lists high-level entity names; Phase 1.1 standardizes the implementation identifier to `semantic_criteria` (wrapping `rubric`, `positive_indicators`, `negative_exclusions`) across `policy-schema.json`, DB `policy_versions`, and `openapi.yaml` without mutating frozen Phase 0 requirements.
