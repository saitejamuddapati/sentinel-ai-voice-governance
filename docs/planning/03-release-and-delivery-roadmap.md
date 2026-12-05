# 03 – Release and Delivery Roadmap

**Document Purpose:** Define the dependency-aware implementation roadmap from Phase 2 through Phase 11, ensuring a complete working MVP is prioritized before optional enterprise extensions.

---

## 1. Phase Dependency Graph

```mermaid
flowchart TD
    P2["Phase 2: Repo Foundation,<br/>Docker & Pinned Lockfiles"] --> P3["Phase 3: Core Backend,<br/>Auth/RBAC, Tenant & DB Schema"]
    P3 --> P4["Phase 4: Ingestion, Normalization,<br/>PII Redaction & Action Provenance"]
    P3 --> P5["Phase 5: Policy DSL, Versioning<br/>& Track 1 Deterministic Engine"]
    P4 --> P6["Phase 6: Contextual AI Adapter,<br/>Prompt Isolation & Schema Gate"]
    P5 --> P6
    P4 --> P7["Phase 7: Coverage Aggregation,<br/>Evidence Verifier, Incidents & Audit"]
    P5 --> P7
    P6 --> P7
    P7 --> P8["Phase 8: React Frontend &<br/>Human Review Workspace"]
    P7 --> P9["Phase 9: One-Command E2E,<br/>Invariants & Adversarial Integration"]
    P8 --> P9
    P9 --> P10["Phase 10: Security, BOLA, SCA &<br/>7-Metric 100k/Day Benchmark"]
    P10 --> P11["Phase 11: Final Docs, SUBMISSION.md<br/>(<=800w) & Exact Commit SHA"]
```

---

## 2. Phase-by-Phase Delivery Specification

### Phase 2: Repository Foundation & Development Environment
- **Objective:** Establish pinned Python/Node environments, Docker Compose stack, CI/lint/test runners, and empty modular package structure (`src/`, `tests/`, `README.md`, `Dockerfile`).
- **Prerequisites:** Approved Phase 1 blueprint.
- **Features & Reqs:** `YUBI-004`, `YUBI-009`, `NFR-014`, `NFR-015`, `SEC-006`, `SEC-016a`, `ADR-012`, `ADR-013`.
- **Modules Affected:** Repo root, `backend/`, `frontend/`, `infra/`, `policies/`.
- **Expected Files:** `pyproject.toml`, `uv.lock`, `package.json`, `package-lock.json`, `Dockerfile`, `docker-compose.yml`, `.env.example`, `Makefile` / `scripts/run_eval.sh`, `README.md`.
- **Tests & DoD:** `docker compose build` succeeds cleanly; `pytest` & `vitest` smoke tests pass; `.env` remains untracked.

### Phase 3: Core Backend, Identity, Tenant Isolation & Database
- **Objective:** Implement FastAPI app shell, PostgreSQL 17 schema (all **23 physical tables**, incl. `tenant_signing_keys`) & Alembic migrations, `tenant_slug`-aware JWT/API-key auth, RBAC, tenant-scoping middleware, `AuditEvent` append-only repository, and OpenTelemetry base setup.
- **Prerequisites:** Phase 2 (including official package version resolution & lockfile pinning).
- **Features & Reqs:** `SEC-001`..`SEC-003`, `SEC-014`, `INV-004`, `INV-016`, `FR-032`, `NFR-008`, `NFR-016`.
- **Modules Affected:** `identity_access`, `tenant_management`, `voice_agent_registry`, `audit_events`, `observability`.
- **Expected Files:** DB models, Alembic migration `0001_initial_schema.py`, auth dependencies, tenant-scoped base repository, root `/healthz` & `/readyz`.
- **Tests & DoD:** Auth `401`, RBAC `403`, cross-tenant BOLA tests pass (`TEST-007`); `AuditEvent` update/delete blocked (`INV-016`).

### Phase 4: Conversation Ingestion, Pre-Redaction Ed25519 Verify, Fail-Closed Approach A & Provenance
- **Objective:** Implement REST & batch ingestion, `Idempotency-Key` consistency (`422`/`409` via keyed `payload_hmac`), **pre-redaction Ed25519 signature verification** (`tenant_signing_keys`, RFC 8785 JCS) before discarding raw `event_signature`, synchronous **fail-closed Approach A** redaction across all 7 surfaces (`redacted_content`, `redacted_metadata`, `redacted_arguments`, `redacted_authorization_context`, `redacted_action_result`) + internal keyed HMACs (`raw_content_hmac`, `normalized_content_hmac`), `outbox_events` + `SKIP LOCKED` worker consuming persisted provenance, and turn ordering/coverage (`ZWJ`/`ZWNJ`/RTL safe).
- **Prerequisites:** Phase 3.
- **Features & Reqs:** `FR-001`..`FR-004`, `FR-006`..`FR-009`, `FR-012`, `FR-013`, `FR-038`, `FR-043`, `INV-001`, `INV-005`, `INV-006`, `INV-014`.
- **Modules Affected:** `conversation_ingestion`, `conversation_processing`, `sensitive_data_protection`, `agent_action_provenance`, `integration_adapters`, `background_processing`.
- **Tests & DoD:** Idempotency `INV-005` tests, Unicode matrix (`TEST-005`: EN/TE/HI/ZWJ/ZWNJ/RTL/control chars), zero-raw-PII DB/log leak scans (`NFR-010`), and action provenance unit/integration tests pass.

### Phase 5: Policy Management & Track 1 Deterministic Engine
- **Objective:** Implement Policy DSL loader/validator (`policy-schema.json` with executability `anyOf` check, explicit default materialization e.g. `non_overridable=false`, canonical naming), immutable `PolicyVersion` store + audited `/api/v1/policy-versions/{policy_version_id}/lifecycle` transitions, and Track 1 deterministic operator engine.
- **Prerequisites:** Phase 3.
- **Features & Reqs:** `FR-015`..`FR-017`, `FR-019`, `FR-023`, `INV-002`, `INV-011`, `NFR-002`.
- **Modules Affected:** `policy_management`, `deterministic_evaluation`.
- **Tests & DoD:** Policy content immutability (`INV-002`), dynamic policy swap (`YUBI-006`), safe regex timeout/ReDoS guard, absence-based `COVERAGE_CHECK` tests pass (`TEST-001`, `TEST-004`).

### Phase 6: Contextual AI Evaluation (Track 2, v1.1) & Provider Abstraction
- **Objective:** Implement `AIProviderPort` (external HTTP LLM adapter, local adapter, deterministic/offline fallback), untrusted-data framing, input/output token caps, strict per-policy `evaluation-output-schema.json` v1.1 gate (`policy_results[]`), `ModelRun` provenance logging, and degraded fallback routing.
- **Prerequisites:** Phases 4 & 5.
- **Features & Reqs:** `FR-020`..`FR-022`, `FR-024`, `FR-040`, `INV-007`..`INV-010`, `INV-013`, `SEC-011`..`013`, `SEC-015`, `SEC-019`, `SEC-020`, `NFR-012`, `NFR-017`.
- **Modules Affected:** `contextual_ai_evaluation`.
- **Tests & DoD:** Malformed LLM JSON (`INV-008`), timeout/503 outage (`INV-010`), prompt injection isolation (`INV-007`), zero raw PII in outbound mock payloads (`INV-006`), and offline fallback tests pass.

### Phase 7: Evidence Verification, Coverage Aggregation, Risk Classification, Incidents & Human Review
- **Objective:** Implement `EvidenceVerifier`, `PolicyCoverageAggregator` (`FR-044`, `INV-019`), independent Severity/Confidence classifier (`INV-018`), deduplicated `Incident` engine, and Human Review REST endpoints.
- **Prerequisites:** Phases 4, 5, 6.
- **Features & Reqs:** `FR-025`..`FR-031`, `FR-044`, `INV-003`, `INV-009`, `INV-012`, `INV-015`, `INV-018`, `INV-019`.
- **Modules Affected:** `evidence_verification`, `policy_coverage_aggregation`, `risk_classification`, `incident_management`, `human_review`, `analytics`.
- **Tests & DoD:** Truth-table tests for mixed policies under `ACTIONS_UNAVAILABLE` and unverified/invalid/contradictory action provenance (`INV-019`), hallucinated-citation rejection (`INV-003`), incident deduplication, and review audit tests pass.

### Phase 8: Frontend Dashboard & Human Review Workspace
- **Objective:** Build React 19 + TypeScript + Vite compliance console covering `tenant_slug` login, overview metrics, voice agents, conversation explorer, evaluation details, cursor-paginated queues, human review workspace with evidence highlighting & uncertainty/coverage warnings, and policy viewer.
- **Prerequisites:** Phase 7 APIs stabilized.
- **Features & Reqs:** `NFR-018`, `NFR-019`, `SEC-013`, `ADR-003`, `ADR-018`, `docs/ui-design/`.
- **Modules Affected:** `frontend/src/`.
- **Tests & DoD:** Typecheck/build passes; Playwright E2E smoke tests cover review verdict submission, completeness/provenance warnings, and XSS escaping.

### Phase 9: Integration, Synthetic Corpus & One-Command 3-Minute E2E Verification
- **Objective:** Assemble stratified synthetic Dev/Calibration/Held-Out/Adversarial corpora (`TEST-019`), wire the single documented command (`TEST-003`), and run full invariant (`TEST-004`) + adversarial (`TEST-006`) + judge evaluation (`TEST-011`..`017`) suites.
- **Prerequisites:** Phases 7 & 8.
- **Features & Reqs:** `YUBI-005`..`YUBI-008`, `TEST-003`..`TEST-006`, `TEST-011`..`TEST-019`.
- **Tests & DoD:** Clean single-command E2E run finishes in **≤ 180 seconds**; 100% invariant suite pass rate; precision/recall/F1/CFNR/FPR reported honestly on held-out split.

### Phase 10: Security, Performance & Scalability Verification
- **Objective:** Execute BOLA/RBAC/log-hygiene security audit (`TEST-007`), SCA CVE threshold gate (`SEC-016b`), and 7-metric bounded 100k/day equivalent sustained capacity benchmark (`TEST-009a`, `NFR-004`), plus optional stress checks (`TEST-009b`).
- **Prerequisites:** Phase 9.
- **Features & Reqs:** `YUBI-001`, `NFR-001`..`NFR-010`, `SEC-016b`, `TEST-007`, `TEST-008`, `TEST-009a`.
- **Tests & DoD:** Zero unmitigated patched `HIGH`/`CRITICAL` CVEs; sustained throughput ≥ 2.78 calls/s (10h rate) proven with 100% completion accounting and separated offline vs. live LLM reporting.

### Phase 11: Final Documentation, AI Assistance Audit & Submission Closure
- **Objective:** Author `SUBMISSION.md` (≤ 800 words, including AI Assistance Audit Log with tools used and ≥1 genuine AI error/diagnosis/fix per `YUBI-003`/`YUBI-011`), finalize `README.md`, verify pinned builds, record exact Git commit SHA (`YUBI-010`).
- **Prerequisites:** Phase 10 green.
- **Tests & DoD:** Fresh clean-clone test of the one documented command passes ≤180s; `SUBMISSION.md` word count ≤800; exact commit SHA verified.
