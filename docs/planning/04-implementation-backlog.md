# 04 – Implementation Backlog

**Document Purpose:** Actionable, phase-aligned engineering backlog tracing epics and work items to Phase 0 IDs without leaving ambiguous scope.

---

## Backlog Epics & Work Items

| Item ID | Phase | Epic / Module | Work Item Description | Mapped Reqs | Priority |
| :--- | :---: | :--- | :--- | :--- | :---: |
| `BL-001` | 2 | Foundation | Initialize `uv` Python 3.12 workspace (`pyproject.toml`, `uv.lock`) and `npm`/`pnpm` React+Vite+TS workspace with pinned lockfiles. | `YUBI-009`, `SEC-016a`, `NFR-015` | `MUST HAVE` |
| `BL-002` | 2 | Foundation | Create multi-stage `Dockerfile`, `docker-compose.yml` (Postgres 17, API, Worker, Frontend), `.env.example`, and single-command runner entrypoint. | `YUBI-004`, `YUBI-008`, `NFR-001`, `SEC-006` | `MUST HAVE` |
| `BL-003` | 3 | Database & Auth | Implement SQLAlchemy 2.0 models & Alembic initial migration for all 21 logical tables (`outbox_events` + append-only `audit_events` rules). | `FR-032`, `INV-004`, `INV-016` | `MUST HAVE` |
| `BL-004` | 3 | Identity & Tenant | Implement JWT + hashed scoped API-key authentication, 6-role RBAC guard, and tenant-scoped repository mixin enforcing BOLA ownership checks. | `SEC-001`, `SEC-002`, `SEC-003`, `INV-004` | `MUST HAVE` |
| `BL-005` | 3 | Observability | Wire OpenTelemetry SDK (`trace_id`/`span_id`), `structlog` JSON logger with PII-scrubbing processor, Prometheus/OTLP metrics, `/healthz` & `/readyz`. | `NFR-016`, `SEC-010`, `FR-037` | `MUST HAVE` |
| `BL-006` | 4 | Ingestion & Outbox | Implement `POST /api/v1/calls/ingest`, batch CLI/endpoint, RFC 9457 error handler, 500-turn/1MB payload guard, `(tenant_id, idempotency_key)` deduplication, and `outbox_events` transactional write. | `FR-001`..`FR-004`, `INV-001`, `INV-005`, `SEC-004` | `MUST HAVE` |
| `BL-007` | 4 | Background Worker | Implement `JobQueuePort` + PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED` worker polling/wake loop with bounded retries and `FAILED` terminal transition. | `NFR-004`, `NFR-006`, `NFR-022` | `MUST HAVE` |
| `BL-008` | 4 | Normalization & PII | Implement Unicode-safe normalizer (preserving Telugu/Hindi/Devanagari `ZWJ`/`ZWNJ` & RTL; neutralizing C0/C1 control chars; flagging bidi overrides), turn reconciliation, speaker isolation, coverage classification (`TRANSCRIPT_INCOMPLETE` vs `ACTIONS_UNAVAILABLE`), and layered PII detector/redactor. | `FR-006`..`FR-009`, `FR-012`, `FR-013`, `INV-006`, `INV-014` | `MUST HAVE` |
| `BL-009` | 4 | Action Provenance | Implement `AgentAction` ingestion adapter, HMAC/Ed25519 signature verification hook (when upstream signs), `integrity_status` & `auth_context_trust` tagging, and contradictory-action detector. | `FR-038`, `FR-043`, `OQ-019` | `MUST HAVE` |
| `BL-010` | 5 | Policy Registry | Implement Policy DSL JSON Schema validator (`policy-schema.json`), `Policy` & immutable `PolicyVersion` store (`content_hash`), and audited `lifecycle_status` transitions. | `FR-015`..`FR-017`, `INV-002`, `INV-012` | `MUST HAVE` |
| `BL-011` | 5 | Track 1 Engine | Implement bounded safe rule compiler & executor for all 11 deterministic operators (`PHRASE_MATCH`, bounded `REGEX_MATCH`, `REQUIRED_DISCLOSURE`/`ABSENCE_CHECK`, `TOOL_ALLOWLIST`, `TOOL_PARAMETER_CONSTRAINT`, `TOOL_RESULT_CONSISTENCY`, etc.) + 10+ illustrative FSI starter policies. | `FR-019`, `FR-023`, `INV-011`, `NFR-002` | `MUST HAVE` |
| `BL-012` | 6 | Track 2 Engine | Implement `AIProviderPort` (external LLM adapter + deterministic/offline fallback), prompt-injection isolation template, token caps, strict JSON schema validator (`evaluation-output-schema.json`), `ModelRun` logger, and `COMPLETED_DEGRADED` fallback. | `FR-020`..`FR-022`, `FR-024`, `FR-040`, `INV-007`..`010`, `INV-013` | `MUST HAVE` |
| `BL-013` | 7 | Coverage, Evidence & Incidents | Implement `EvidenceVerifier` (`UTTERANCE_SPAN`/`ACTION_RECORD`/`COVERAGE_CHECK`), `PolicyCoverageAggregator` (`INV-019`), Severity/Confidence classifier (`INV-018`), deduplicated `Incident` service, and Human Review API. | `FR-025`..`FR-031`, `FR-044`, `INV-003`, `INV-015`, `INV-018`, `INV-019` | `MUST HAVE` |
| `BL-014` | 8 | Frontend UI | Build React 19 + TypeScript + Vite 8 app with auth, dashboard overview, agent registry, call explorer, evaluation detail, incident queue, review workspace, and policy viewer. | `NFR-018`, `NFR-019`, `SEC-013` | `MUST HAVE` |
| `BL-015` | 9–10 | Verification & Benchmark | Build 4-way synthetic corpus (`TEST-019`), 18-invariant test suite (`TEST-004`), Unicode & provenance attack tests (`TEST-005`, `TEST-006`), BOLA & SCA checks (`TEST-007`, `SEC-016b`), one-command ≤180s E2E (`TEST-003`), and 7-metric 100k/day benchmark (`TEST-009a`). | `TEST-001`..`009a`, `TEST-011`..`019`, `NFR-001`, `NFR-004` | `MUST HAVE` |
| `BL-016` | 11 | Submission | Author `README.md`, `SUBMISSION.md` (≤800 words + AI Assistance Audit Log), verify commit SHA. | `YUBI-003`, `YUBI-004`, `YUBI-010`, `YUBI-011`, `FR-041` | `MUST HAVE` |
| `BL-017` | Post-MVP | Tier B Extensions | Implement Historical Policy Replay job runner (`FR-034`, `INV-017`), Audit Report Export (`FR-033`), Dry-Run simulator (`FR-018`), advanced DLQ/25s burst stress (`TEST-009b`), retention purge (`SEC-017`), and outbound webhooks (`FR-039`). | `FR-005`, `FR-010`, `FR-011`, `FR-014`, `FR-018`, `FR-033`..`036`, `FR-039`, `TEST-009b` | `SHOULD`/`COULD HAVE` |
