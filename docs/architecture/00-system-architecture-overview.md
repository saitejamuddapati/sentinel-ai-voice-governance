# 00 – System Architecture Overview

- **Document Purpose:** Provide the executive architectural blueprint for **SENTINEL** (`sentinel-ai-voice-governance`), linking every architectural layer to Phase 0 requirements and `ADR-001`–`ADR-018`.

---

## 1. Architectural Philosophy & Key Decisions

1. **Approach A — Complete Pre-Persistence PII Redaction, Upstream-Reproducible Ed25519 Verification & Versioned Keyrings (`COR-008`–`COR-010`, `COR-014`–`COR-016`, Phase 2 Preflight, Correction E):** Because `FR-014` (`SHOULD HAVE`) and `SEC-017` (`COULD HAVE`) are Tier B post-MVP, SENTINEL verifies context-bound Ed25519 `AgentAction` signatures using upstream-reproducible identifiers (`tenant_slug`, `external_agent_key`, `external_call_id`, `event_nonce`, mandatory UTC `Z` `execution_timestamp`, raw action) in memory **before** redaction against agent/tenant-scoped `tenant_signing_keys` and concurrency-safe `SQLSTATE 23505` anti-replay indexes, checks retries via `HASH_HMAC_KEYRING` (`hash_key_id`), scans/tokenizes untrusted identifier fields (`>=128-bit` `ID_TOKEN_KEYRING`), validates `tool_name` against catalogs, runs fail-closed PII redaction across all 7 surfaces, computes literal `raw_content_sha256` in memory and stores it **only encrypted at rest via AES-256-GCM** (`raw_content_sha256_enc`, `raw_content_sha256_nonce`, `raw_content_sha256_key_id` via `RAW_HASH_ENCRYPTION_KEYRING`), discards raw payloads and raw `event_signature`, and persists **only** redacted data, encrypted raw-content digests, and keyed internal HMACs (`FR-006`).
2. **Modular Monolith + Isolated Worker Pool (`ADR-001`):** FastAPI handles authenticated ingestion (`202 Accepted` in ms), while worker processes claim jobs via PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED` + transactional `outbox_events` (`ADR-005`).
3. **Zero Unnecessary Infrastructure:** Eliminates Kafka and Redis/Valkey in MVP while preserving `JobQueuePort` (`ADR-005`), `AIProviderPort` (`ADR-008`), and `PiiDetectorPort` (`ADR-015`) so components scale out or swap without touching domain logic.
4. **Dual-Track Defense-in-Depth (`INV-007`, `INV-011`):**
   - **Track 1 (Deterministic Engine):** Fast, predictable execution of configured rules, absence-based mandatory disclosures, tool allowlists, parameter constraints, and spoken-vs-tool consistency. Critical Track 1 findings cannot be overridden by Track 2.
   - **Track 2 (Contextual AI Evaluator):** Strictly read-only, redacted-input semantic evaluator with delimiter isolation, token caps, strict JSON Schema gate (`INV-008`), and `EvidenceVerifier` (`INV-003`).
5. **Orthogonal Four-Axis State Model & Policy-Specific Coverage (`FR-044`, `INV-019`):**
   - `processing_status`: `INGESTED` → `NORMALIZED` → `EVALUATING` → `COMPLETED` | `COMPLETED_DEGRADED` | `FAILED` | `QUARANTINED_DLQ` | `EVALUATION_INTEGRITY_ERROR`.
   - `assessment_verdict`: `NO_VIOLATION_DETECTED` | `VIOLATION_DETECTED` | `UNCERTAIN` | `NOT_EVALUATED`.
   - `coverage_status`: `COMPLETE` | `TRANSCRIPT_INCOMPLETE` | `ACTIONS_UNAVAILABLE` | `UNSUPPORTED_LANGUAGE`.
   - `incident_status`: `OPEN` → `IN_REVIEW` → `CONFIRMED` | `FALSE_POSITIVE` | `ESCALATED` | `RESOLVED`.
   - Each applicable policy evaluates its own `required_evidence_types` and `minimum_provenance_policy` before aggregating into the call-level verdict.

---

## 2. End-to-End Pipeline Summary

```mermaid
flowchart LR
    U["Upstream Voice Agent<br/>(YuVoice / Any Bot)"] -->|"POST /api/v1/calls/ingest"| API["FastAPI API Process<br/>(Auth, Pre-Redact Ed25519 Verify, Fail-Closed PII Redact)"]
    API -->|"ACID Tx: Redacted Call/Turns/Actions + Outbox"| DB[("PostgreSQL 17<br/>(23 Physical Tables)")]
    W["Background Worker Pool"] -->|"SKIP LOCKED Claim + OTel Trace Context"| DB
    W -->|"1. Turn Ordering, Coverage & Provenance Policy Check"| PREP["Coverage & Provenance Evaluator"]
    PREP -->|"2. Track 1 Rules"| T1["Deterministic Engine"]
    PREP -->|"3. Track 2 Per-Policy Rubrics (Redacted)"| T2["Contextual AI Adapter"]
    T1 --> AGG["Evidence Verifier + Coverage & Verdict Aggregator"]
    T2 --> AGG
    AGG -->|"Persist Findings, Incidents & Append-Only Audit"| DB
    UI["React 19 Compliance Console"] -->|"JWT Auth + BOLA-Protected REST"| API
```

---

## 3. Navigation Across `docs/architecture/`

- [01-system-context-and-container-design.md](./01-system-context-and-container-design.md) — System Context, Container, and Deployment Diagrams.
- [02-component-architecture.md](./02-component-architecture.md) — Component Diagram, Policy DSL (11 operators + 10 illustrative FSI policies), Track 1, Track 2, Coverage Aggregation Truth Tables.
- [03-data-flow-and-sequence-diagrams.md](./03-data-flow-and-sequence-diagrams.md) — Data Flow Diagram & all 14 Sequence Diagrams (`FLOW 1`–`FLOW 14`).
- [04-module-boundaries-and-interfaces.md](./04-module-boundaries-and-interfaces.md) — 20 Business Modules, Interfaces, Contracts & Proposed `src/` Tree.
- [05-database-and-logical-schema.md](./05-database-and-logical-schema.md) — Complete **23-Table** Logical PostgreSQL Schema, Constraints, Hash Policy & Transaction Boundaries.
- [06-background-processing-design.md](./06-background-processing-design.md) — Transactional Outbox, `SKIP LOCKED`, Retries, DLQ, Backpressure.
- [07-security-and-privacy-architecture.md](./07-security-and-privacy-architecture.md) — 7 Trust Boundaries, Auth/RBAC/BOLA, PII & AI Egress Controls.
- [08-observability-design.md](./08-observability-design.md) — OpenTelemetry Traces, Metrics, PII-Scrubbed Logs, Alerts.
- [09-performance-and-capacity-model.md](./09-performance-and-capacity-model.md) — 100k/Day Math, 7-Metric Benchmark Model, Cost & Concurrency Formulas.
- [10-deployment-architecture.md](./10-deployment-architecture.md) — Docker Compose Topology & ≤180s Single-Command E2E Design.
- [11-test-architecture.md](./11-test-architecture.md) — Test Ownership & Mapping to `TEST-001`..`TEST-020`.
- [12-architecture-risk-register.md](./12-architecture-risk-register.md) — Architecture Risks & Mitigations.
