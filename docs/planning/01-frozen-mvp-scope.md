# 01 – Frozen MVP Scope

**Document Purpose:** Freeze the exact Phase 1–11 MVP boundary against the 17 mandatory MVP pillars, explicitly excluding non-MVP enterprise bloat while preserving schema hooks for future expansion.

---

## 1. The 17 Frozen MVP Pillars

| # | Frozen MVP Pillar | Mapped Phase 0 IDs | Included in MVP | Explicitly Deferred Outside MVP |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **Completed-Call Transcript Ingestion** | `CAP-001`, `FR-001`, `FR-003`, `FR-004`, `FR-038` | Authenticated REST `POST /api/v1/calls/ingest`, batch CLI/endpoint (`FR-002`), idempotency keys (`INV-005`), 500-turn/1MB caps, reference adapter. | Live mid-call WebSocket streaming (`OQ-003`); raw audio files (`OQ-001`). |
| 2 | **Optional `AgentAction` Ingestion with Provenance** | `CAP-005`, `FR-043`, `OQ-019` | Optional `agent_actions` array; 5-dimension provenance (`source_identity`, `integrity_status`, `signature_verified`, `auth_context_trust`); graceful `ACTIONS_UNAVAILABLE`. | Native proprietary YuVoice/YuCI webhook connectors (`OQ-018`). |
| 3 | **Unicode-Safe Transcript Normalization** | `CAP-002`, `CAP-003`, `CAP-004`, `FR-006`..`FR-009` | UTF-8 NFC preserving `ZWJ`/`ZWNJ` (Telugu/Hindi/Devanagari/RTL), control-char sanitization, suspicious formatting flags, turn ordering, speaker role isolation, `TRANSCRIPT_INCOMPLETE` detection. | Multi-language NLP translation/evaluators beyond English + `UNSUPPORTED_LANGUAGE` escalation (`FR-010` `SHOULD HAVE`). |
| 4 | **Sensitive Information Detection & Redaction** | `CAP-006`, `CAP-007`, `FR-012`, `FR-013`, `SEC-009`, `SEC-010` | Layered deterministic regex/checksum + optional Presidio detector interface; pre-AI & pre-log redaction (`[REDACTED_<TYPE>_N]`); canonical `raw_content_sha256` preservation. | Automated tenant retention purge scheduler (`SEC-017` `COULD HAVE`). |
| 5 | **Declarative Policy Management** | `CAP-008`, `FR-015`, `FR-017` | JSON/YAML Policy DSL validated against JSON Schema (`policy-schema.json`), REST/CLI CRUD, mandatory pre-activation syntax/provenance validation, lifecycle state transitions. | Curated-dataset `DRY_RUN` impact simulator (`FR-018` `COULD HAVE`). |
| 6 | **Immutable Policy Content Versioning** | `CAP-009`, `FR-016`, `INV-002` | Immutable rule/rubric/`content_hash` per `PolicyVersion`; rule edits create `vN+1`; mutable `lifecycle_status` audited separately. | Multi-approver dual-control policy workflow UI. |
| 7 | **Deterministic Safety Checks (Track 1)** | `CAP-010`, `FR-019`, `INV-011` | Safe bounded regex/phrase checks, absence-based mandatory disclosure checks (`COVERAGE_CHECK`), tool allowlists, parameter bounds, spoken-vs-tool consistency; non-overridable critical findings. | Arbitrary custom code/Python execution in policies (permanently excluded). |
| 8 | **Contextual AI Evaluation (Track 2)** | `CAP-011`, `FR-020`..`FR-022`, `FR-024`, `FR-040` | Provider-agnostic adapter (external LLM, local model, deterministic/offline fallback); untrusted-data delimiters + layered injection checks (`INV-007`); strict JSON output schema (`INV-008`); zero write autonomy (`INV-013`). | Automated fine-tuning or RLHF feedback loops. |
| 9 | **Policy-Specific Evidence Coverage & Trust** | `FR-044`, `INV-019` | Per-policy `required_evidence_types` vs. `available_evidence_types` and `minimum_provenance_policy`; transcript-only rules evaluate independently; action-dependent rules block `NO_VIOLATION_DETECTED` when evidence/provenance unmet. | Dynamic cross-call statistical anomaly scoring. |
| 10 | **Risk & Severity Classification** | `CAP-012`, `FR-025`, `FR-026`, `INV-018` | Independent `processing_status`, `assessment_verdict`, `coverage_status`, `Severity`, and ordinal `confidence_band` (`calibration_status=UNCALIBRATED`). | Empirical Platt/isotonic probability calibration pipeline (`FR-042` `COULD HAVE`). |
| 11 | **Evidence-Backed Findings** | `CAP-013`, `INV-003` | `EvidenceVerifier` enforcing `UTTERANCE_SPAN`, `ACTION_RECORD`, and `COVERAGE_CHECK` against canonical redacted content; hallucinated AI citations rejected. | Audio timestamp waveform playback. |
| 12 | **Incident Management** | `CAP-014`, `FR-027`..`FR-029`, `INV-005` | Deduplicated `Incident` creation per evaluation, grouping, lifecycle state machine (`OPEN`→`RESOLVED`), escalation reason tracking. | Outbound PagerDuty/Slack/SIEM webhooks (`FR-039` `COULD HAVE`). |
| 13 | **Human Review Workflow** | `CAP-015`, `FR-030`, `FR-031`, `INV-012` | Prioritized tenant-scoped review queue (API + React UI), evidence & coverage/provenance warnings, verdict capture (`CONFIRM`, `FALSE_POSITIVE`, `ESCALATE`, `NEEDS_INFO`) with rationale. | Reviewer SLA auto-reassignment & workload balancing. |
| 14 | **Audit Event Recording** | `CAP-016`, `FR-032`, `INV-016` | Application-level append-only `AuditEvent` ledger across ingestion, policy, evaluation, model runs, and human review (`UPDATE`/`DELETE` blocked). | Cryptographic hash-chain / WORM external anchoring (Tier B hook in schema); bulk export (`FR-033` `SHOULD HAVE`). |
| 15 | **Pipeline Observability** | `FR-037`, `NFR-016`, `NFR-017` | OpenTelemetry W3C `traceparent` traces, PII-scrubbed structured JSON logs (`structlog`), throughput/latency/failure/token/cost metrics, `/healthz` & `/readyz`. | External managed APM vendor lock-in. |
| 16 | **Sample End-to-End Execution (≤ 3 Min)** | `CAP-019`, `FR-002`, `NFR-001`, `TEST-003` | Single documented command (`docker compose` / `make` / CLI script) building and running sample + representative adversarial E2E evaluation in ≤180s. | Full 24h soak execution inside the 3-min demo command. |
| 17 | **Required Testing & Performance Benchmarks** | `CAP-020`, `TEST-001`..`008`, `TEST-009a`, `TEST-011`..`019` | Unit, integration, contract, 18-invariant suite, Unicode/edge suite, adversarial/provenance-attack suite, BOLA/security/SCA suite, 7-metric bounded 100k/day equivalent benchmark (`TEST-009a`). | `TEST-009b` (25/s burst stress) & `TEST-010` golden CI regression (`SHOULD HAVE` post-core). |

---

## 2. MVP Freeze Rules
1. **No Scope Creep Before MVP Gate:** Tier B features (`CAP-018` Historical Replay runner, `FR-018` Dry-Run simulator, `FR-033` Export, `FR-036` rich BI dashboard) must **not** delay the working 17-pillar MVP.
2. **Schema Readiness Only for Deferred Items:** Database schemas reserve `evaluation_mode` (`LIVE`/`REPLAY`) and `prev_event_hash` nullable hooks so Tier B adds zero breaking migrations.
3. **Challenge Demo Independence:** The MVP must run end-to-end offline (without paid external LLM keys) via `FR-040`, while seamlessly supporting real LLM providers when configured.
