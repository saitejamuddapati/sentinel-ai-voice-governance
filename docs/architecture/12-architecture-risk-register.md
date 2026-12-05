# 12 – Architecture Risk Register

**Document Purpose:** Map Phase 0 risks (`RISK-001`..`RISK-019`) to concrete Phase 1 architectural mitigations and residual monitoring controls.

| Risk ID | Architectural Risk | Phase 1 Architectural Mitigation | Residual Verification |
| :--- | :--- | :--- | :--- |
| `RISK-001` | Prompt injection hijacking Track 2 | Untrusted `<untrusted_conversation_data>` delimiters + independent unoverridable Track 1 (`INV-011`) + zero evaluator tools (`INV-013`). | `TEST-006` adversarial injection suite. |
| `RISK-002` | Silent evaluation failure marked clean | 4-axis state schema forbidding `NO_VIOLATION_DETECTED` unless `COMPLETED` + all policies satisfied (`INV-009`, `INV-019`). | `TEST-004` fault-injection tests. |
| `RISK-003` | PII leakage to external AI, DB, identifiers, or logs | Fail-closed Approach A redaction across all 7 surfaces + `external_*` PII tokenization (`COR-015`) + versioned keyed HMACs (`COR-016`) + `structlog` scrubbing (`ADR-015`). | `TEST-007` labeled PII, identifier & hash scan. |
| `RISK-004` | Cross-tenant BOLA exposure | Auth-derived `TenantContext`, composite `(tenant_id, id)` FKs, mandatory repository `WHERE tenant_id =` (`ADR-014`). | `TEST-007` cross-tenant BOLA suite. |
| `RISK-005` | Excessive evaluator autonomy | `AIProviderPort` runs read-only with zero tool-calling bindings (`ADR-009`, `INV-013`). | Architecture & `TEST-004` checks. |
| `RISK-006` | Overfitting / hardcoded rules | Declarative JSON/YAML Policy DSL (`ADR-010`) + 4-way Dev/Cal/Held-Out/Adversarial dataset split (`TEST-019`). | Policy swap test + unseen eval slice. |
| `RISK-007` | Hallucinated AI citations / invalid JSON | Hardened `evaluation-output-schema.json` v1.2 (`COR-013`, `COR-017`) + backend `EvidenceVerifier` certifying spans, canonical `action_summary`, & `COVERAGE_CHECK` `check_summary` (`INV-003`). | `TEST-004` negative schema & coverage tests. |
| `RISK-008` | External LLM outage / missing keys in eval | `AIProviderPort` includes `OfflineDeterministicFallbackAdapter` + circuit breaker → `COMPLETED_DEGRADED` (`ADR-008`, `INV-010`). | `TEST-003` offline run & `TEST-004`. |
| `RISK-009` | LLM cost/latency explosion at 100k/day | Consolidated rubric evaluation (`ASM-016`) reduces calls 10×–20× + Track 1 fast filter (`ADR-009`). | `TEST-009a` 7-metric cost/latency report. |
| `RISK-010` | Postgres `outbox_events` bloat or OOM | Worker semaphore backpressure + 500-turn/1MB payload caps (`SEC-004`) + completed outbox cleanup job (`ADR-005`). | `TEST-009a` / `TEST-009b` stress tests. |
| `RISK-011` | Duplicate incidents under worker retries | `UNIQUE(tenant_id, idempotency_key)` on ingestion + `UNIQUE(tenant_id, evaluation_id)` on incidents (`INV-005`). | Concurrent duplicate & stale-lock tests. |
| `RISK-012` | Indic/Unicode corruption or non-EN blind spots | Unicode-safe NFC preserving `ZWJ`/`ZWNJ`/Telugu/Hindi/RTL (`FR-006`) + `UNSUPPORTED_LANGUAGE` escalation (`INV-015`). | `TEST-005` Unicode matrix tests. |
| `RISK-013` | Missing upstream `AgentAction` logs | Per-policy `required_evidence_types`: transcript-only rules pass while action rules emit `UNCERTAIN_INSUFFICIENT_EVIDENCE` (`FR-044`, `INV-019`). | `TEST-004` mixed-policy coverage tests. |
| `RISK-014` | Reviewer automation bias | UI renders `coverage_status`, `UNCALIBRATED` tags, and requires override rationale (`ADR-018`, `NFR-019`). | Playwright UI + `FR-031` API tests. |
| `RISK-015` | Policy/model version drift | Immutable `PolicyVersion` `content_hash` + `ModelRun` tracking + separated `evaluation_mode` (`INV-002`, `INV-017`). | `TEST-004` immutability tests. |
| `RISK-016` | Exceeding 180s one-command demo ceiling | Fast `uv --frozen` Docker build, lightweight deterministic PII core default, offline Track 2 mode (`ADR-012`, `ADR-013`, `ADR-015`). | Timed clean-clone `TEST-003` run. |
| `RISK-017` | Future real-time streaming pivot | `conversation_turns.sequence_number` + `JobQueuePort` adapter keep incremental streaming upgrade path open (`NFR-021`). | Schema & port interface review. |
| `RISK-018` | Incomplete transcripts cleared as clean | `coverage_status=TRANSCRIPT_INCOMPLETE` explicitly blocks `NO_VIOLATION_DETECTED` & creates escalation incident (`INV-014`, `INV-015`). | `TEST-004`, `TEST-005`. |
| `RISK-019` | Unverified/tampered/replayed `AgentAction` | Context-bound Ed25519 signature verify (tenant+agent+call+nonce JCS v1.0) + agent-scoped `tenant_signing_keys` + anti-replay index (`SIGNATURE_REPLAY_DETECTED`) + 5-dim provenance (`FR-043`, `COR-014`). | `TEST-002`, `TEST-004`, `TEST-006` signature/replay tests. |
