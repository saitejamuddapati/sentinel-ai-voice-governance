# 01 – Scope and Boundaries

**Document Purpose:** Define the complete product scope of SENTINEL as an independent AI-agent safety verification and invariant-auditing platform, critically evaluate all 20 proposed capabilities, and separate Challenge MVP from architecture constraints and future production enhancements.

---

## 1. Scope Classification Tiers

| Tier | Definition | Delivery Target |
| :--- | :--- | :--- |
| **A. Core MVP (Challenge Demonstrable)** | Minimum capabilities required to satisfy `YUBI-001`–`YUBI-012`, enforce core safety invariants, verify tool actions & transcripts, run end-to-end on unseen/adversarial data in ≤3 minutes, and demonstrate defensible engineering. | Initial Evaluable Release |
| **B. Important Advanced / Production-Grade** | Capabilities that elevate SENTINEL into a full multi-tenant enterprise governance suite (full historical replay engine, rich analytics dashboards, automated retention purge, SIEM webhooks, cryptographic hash-chained audit checkpoints). Foundational hooks/models exist in MVP; full operational scale comes in Tier B. | Post-MVP / Phase 2+ |
| **C. Future Enhancements** | Capabilities dependent on unconfirmed upstream APIs, raw telephony streams, or broad multilingual models. | Future Roadmap |
| **D. Explicitly Excluded Capabilities** | Features outside SENTINEL's mandate—specifically acting as a voice chatbot, ASR/TTS engine, generic sentiment/coaching QA tool, or inline live-call blocker. | Permanently Out of Scope |

---

## 2. Evaluation of the 20 Proposed Capabilities

### `CAP-001`: Conversation Ingestion
- **Business Purpose:** Accept completed call records (metadata, turns, optional agent actions) reliably and idempotently.
- **User Benefit:** Enables continuous automated safety auditing without manual exports.
- **Required Inputs:** Call metadata, turns, optional action logs, tenant/agent IDs, idempotency key.
- **Expected Outputs:** Ingestion receipt (`call_id`, `ingestion_id`, `processing_status=INGESTED`) or validation error (`4xx`).
- **Dependencies:** Auth, tenant context, schema validator, deduplication store.
- **Complexity:** Medium | **Testing:** Contract, duplicate/idempotency, size-limit tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-002`: Transcript Normalization
- **Business Purpose:** Convert upstream transcript payloads into a canonical conversation model with validated turn ordering and explicit coverage flags.
- **User Benefit:** Prevents detector fragility on unseen or malformed inputs (`YUBI-007`).
- **Required Inputs:** Raw turns, sequence numbers, timestamps, `call_status`.
- **Expected Outputs:** Canonical turns + coverage flags (`TRANSCRIPT_INCOMPLETE`, `ordering_repaired`, `EMPTY_TRANSCRIPT`).
- **Dependencies:** `CAP-001`.
- **Complexity:** Medium | **Testing:** Unit & edge-case ordering/truncation tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-003`: Speaker Identification
- **Business Purpose:** Map and isolate upstream speaker labels onto canonical roles (`AGENT`, `CUSTOMER`, `SYSTEM`, `UNKNOWN`) so caller utterances or spoofed labels are not misattributed to the AI agent.
- **User Benefit:** Eliminates role-confusion false positives and speaker-spoofing bypasses.
- **Required Inputs:** Upstream speaker labels and turn metadata.
- **Expected Outputs:** Canonical speaker enum + ambiguity flag when unmapped.
- **Dependencies:** `CAP-002`.
- **Complexity:** Low–Medium | **Testing:** Role-mapping & adversarial spoofing tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP — transcript role normalization; raw audio diarization deferred).

### `CAP-004`: Call Metadata Management
- **Business Purpose:** Persist and index call-level context (tenant, agent ID, start/end timestamps, call status, language, source) for policy matching and audit traceability.
- **User Benefit:** Supports per-agent policy selection and scoped auditing.
- **Required Inputs:** Call metadata fields.
- **Expected Outputs:** Canonical `Call` record.
- **Dependencies:** `CAP-001`.
- **Complexity:** Low | **Testing:** Integration & missing-optional-field tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-005`: Agent Action / Event Ingestion
- **Business Purpose:** Ingest tool calls, API parameters, authorization context, and execution results emitted by autonomous voice agents.
- **User Benefit:** Core differentiator vs. generic CI tools—enables detecting unauthorized agent actions, parameter abuse, and spoken-vs-tool-result contradictions.
- **Required Inputs:** Optional `agent_actions` records (`action_id`, `tool_name`, `arguments`, `authorization_context`, `action_result`, `execution_timestamp`).
- **Expected Outputs:** Canonical `AgentAction` records linked to `Call`, or `ACTIONS_UNAVAILABLE` coverage flag when omitted upstream.
- **Dependencies:** `CAP-001`, `CAP-004`.
- **Complexity:** Medium | **Testing:** Action-rich & transcript-only fallback tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-006`: Sensitive Information Identification
- **Business Purpose:** Detect configured PII, financial identifiers, and secrets across transcripts, metadata, and tool payloads.
- **User Benefit:** Flags unauthorized sensitive data disclosure by agents and identifies spans requiring redaction prior to external AI or log output.
- **Required Inputs:** Canonical turns, metadata, and actions.
- **Expected Outputs:** Typed entity spans (`PAN`, `OTP`, `ACCOUNT_NO`, `PHONE`, `EMAIL`, etc.) with offsets.
- **Dependencies:** `CAP-002`, `CAP-005`.
- **Complexity:** Medium | **Testing:** Precision/recall tests on labeled synthetic PII corpora.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-007`: PII Redaction
- **Business Purpose:** Mask detected sensitive spans before outbound external AI calls, application logging, or unprivileged review views (`INV-006`).
- **User Benefit:** Minimizes secondary data exposure while maintaining deterministic offset traceability.
- **Required Inputs:** Canonical text + `CAP-006` spans.
- **Expected Outputs:** Redacted canonical text (`[REDACTED_PAN_1]`) + integrity hash of canonical content.
- **Dependencies:** `CAP-006`.
- **Complexity:** Medium | **Testing:** Secret-leakage checks on outbound mock LLM payloads and logs over labeled synthetic PII cases.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-008`: Policy Management
- **Business Purpose:** Configure, validate syntax/schema/provenance rules, activate, and deactivate safety policies declaratively via config/API without hardcoding rules in source code (`YUBI-006`).
- **User Benefit:** Enables auditing unseen policy sets and rapid governance updates; mandatory syntax/schema validation runs pre-activation, while full curated-dataset dry-run preview (`FR-018`) remains post-MVP (`COULD HAVE`).
- **Required Inputs:** Structured policy definition (deterministic checks, semantic criteria, severity, applicability).
- **Expected Outputs:** Validated stored policies.
- **Dependencies:** Schema validation, RBAC.
- **Complexity:** Medium | **Testing:** Dynamic policy creation/swap tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP — config/API CRUD).

### `CAP-009`: Policy Versioning
- **Business Purpose:** Maintain immutable `PolicyVersion` snapshots so every `Evaluation` permanently records the exact rule version applied (`INV-002`).
- **User Benefit:** Prevents retroactive ambiguity when rules change.
- **Required Inputs:** Policy update + author + change summary.
- **Expected Outputs:** Immutable `policy_version_id` + content digest.
- **Dependencies:** `CAP-008`.
- **Complexity:** Low–Medium | **Testing:** Immutability & `INV-002` tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-010`: Deterministic Rule-Based Detection
- **Business Purpose:** Enforce configured deterministic safety checks, absence-based mandatory disclosure checks, tool allowlists, parameter bounds, and spoken-vs-tool consistency checks (`INV-011`).
- **User Benefit:** Deterministic checks provide predictable execution of configured rules and invariants that cannot be silenced by contextual AI (`INV-011`). Their effectiveness remains dependent on rule correctness, input quality, evidence availability, policy coverage, and correct implementation.
- **Required Inputs:** Canonical call/turns/actions + active `PolicyVersion` (`required_evidence_types`).
- **Expected Outputs:** Evidence-bound deterministic `Finding` records and per-policy coverage outcomes.
- **Dependencies:** `CAP-002`, `CAP-005`, `CAP-009`.
- **Complexity:** Medium | **Testing:** Unit, absence-violation, policy-coverage, and adversarial obfuscation tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-011`: Contextual AI-Based Evaluation
- **Business Purpose:** Detect nuanced multi-turn manipulation, indirect prompt injection, coercion, and misleading financial statements beyond deterministic patterns.
- **User Benefit:** Broadens semantic coverage while enforcing untrusted-data isolation (`INV-007`), strict schema validation (`INV-008`), and offline/deterministic fallback (`INV-010`).
- **Required Inputs:** Redacted transcript (`CAP-007`), redacted action summaries, semantic rubric (`CAP-009`).
- **Expected Outputs:** Schema-validated findings, `UNCERTAIN` verdict, or `COMPLETED_DEGRADED` / `FAILED` status on outage.
- **Dependencies:** `CAP-007`, `CAP-009`, `CAP-010`.
- **Complexity:** High | **Testing:** Mock/live contract tests, malformed JSON tests, injection resistance, offline fallback.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP — with swappable provider + offline fallback so 3-minute E2E evaluation runs reliably without external keys).

### `CAP-012`: Risk and Severity Classification
- **Business Purpose:** Classify `Severity` (impact) independently from `Confidence` (ordinal reliability band) and determine escalation routing (`FR-025`, `INV-018`).
- **User Benefit:** Prevents conflating uncalibrated AI scores with compliance safety.
- **Required Inputs:** Track 1 + Track 2 findings, coverage flags, processing status.
- **Expected Outputs:** `assessment_verdict`, `overall_severity`, `confidence_band`, `escalation_required`.
- **Dependencies:** `CAP-010`, `CAP-011`.
- **Complexity:** Medium | **Testing:** Verdict/severity separation & fail-closed state tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-013`: Evidence Extraction
- **Business Purpose:** Bind every `Finding` to verifiable `EvidenceReference` records covering turn spans, `AgentAction` records, or checked coverage ranges for absence-based violations (`INV-003`).
- **User Benefit:** Eliminates ungrounded AI allegations and speeds human verification.
- **Required Inputs:** Canonical/redacted turns, actions, coverage spans, detector outputs.
- **Expected Outputs:** Verified `EvidenceReference` objects; ungrounded AI findings rejected.
- **Dependencies:** `CAP-010`, `CAP-011`.
- **Complexity:** Medium | **Testing:** Grounding & hallucinated-citation rejection tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-014`: Incident Generation
- **Business Purpose:** Generate deduplicated, evidence-backed `Incident` records for detected violations, evaluator failures, and mandatory escalations (`INV-005`, `INV-015`).
- **User Benefit:** Operationalizes findings without alert duplication.
- **Required Inputs:** `Evaluation` + `Finding` + `EvidenceReference` + idempotency key.
- **Expected Outputs:** Deduplicated `Incident` in `OPEN` state.
- **Dependencies:** `CAP-012`, `CAP-013`.
- **Complexity:** Medium | **Testing:** Idempotency & grouping tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-015`: Human Review
- **Business Purpose:** Enable Safety Reviewers to inspect incidents + evidence, confirm violations, dismiss false positives, escalate, and record rationale (`INV-012`, `INV-015`).
- **User Benefit:** Ensures accountable human oversight and generates labeled feedback.
- **Required Inputs:** `Incident` + reviewer verdict + comment.
- **Expected Outputs:** Updated incident status + `HumanReview` + `AuditEvent`.
- **Dependencies:** `CAP-014`, `CAP-016`, RBAC.
- **Complexity:** Medium | **Testing:** RBAC/BOLA & audit completeness tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP — API/CLI review workflow; advanced assignment/SLA UI in Tier B).

### `CAP-016`: Audit Trail Generation
- **Business Purpose:** Emit immutable, append-only `AuditEvent` records across ingestion, evaluation, policy changes, and human reviews (`INV-001`, `INV-002`, `INV-012`, `INV-016`).
- **User Benefit:** Provides traceable compliance provenance.
- **Required Inputs:** System lifecycle events.
- **Expected Outputs:** Queryable append-only `AuditEvent` store.
- **Dependencies:** Core services.
- **Complexity:** Medium | **Testing:** Append-only immutability & event-coverage tests.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP — application-level append-only in MVP; cryptographic hash-chain checkpoints in Tier B).

### `CAP-017`: Dashboard and Analytics
- **Business Purpose:** Aggregate safety metrics (violation rate, unauthorized action rate, CFNR/FPR trends, evaluator degradation rate, latency/cost).
- **User Benefit:** Visibility into agent safety posture across 100k calls/day.
- **Required Inputs:** Aggregated evaluations, incidents, reviews, telemetry.
- **Expected Outputs:** Structured summary metrics API/CLI report (MVP) + visual BI dashboard (Tier B).
- **Dependencies:** `CAP-014`, `CAP-015`, `CAP-016`.
- **Complexity:** Medium | **Testing:** Tenant-scoped aggregation accuracy tests.
- **MoSCoW Priority:** **SHOULD HAVE** (Rich visual dashboard in Tier B; structured summary JSON/CLI output included in MVP `CAP-019`/`CAP-020`).

### `CAP-018`: Historical Policy Replay
- **Business Purpose:** Non-destructively re-evaluate retained canonical `Call`, `ConversationTurn`, and available `AgentAction` records against a selected immutable `PolicyVersion` (`evaluation_mode=REPLAY`) without altering `LIVE` records (`INV-017`).
- **User Benefit:** Quantifies rule impact and catches historical blind spots safely while logging replay events to `AuditEvent`.
- **Required Inputs:** Retained canonical calls/turns/actions + target immutable `policy_version_id`.
- **Expected Outputs:** Isolated `REPLAY` evaluations + comparison delta + `AuditEvent` record.
- **Dependencies:** `CAP-009`, `CAP-010`, `CAP-011`, `CAP-016`.
- **Complexity:** Medium–High | **Testing:** Non-mutation & diff tests (conditional on replay implementation).
- **MoSCoW Priority:** **SHOULD HAVE** (Data-model separation in MVP; full batch replay job runner in Tier B / Post-MVP).

### `CAP-019`: Batch Evaluation
- **Business Purpose:** Run deterministic + contextual evaluation over sample/adversarial call datasets via a single command (`YUBI-008`).
- **User Benefit:** Proves correctness, invariant compliance, and performance in ≤3 minutes.
- **Required Inputs:** Synthetic JSON/JSONL dataset + configured policy set.
- **Expected Outputs:** Per-call verdicts, invariant check summary, precision/recall/F1 (if labeled).
- **Dependencies:** `CAP-001`–`CAP-016`.
- **Complexity:** Medium | **Testing:** Timed ≤180s E2E benchmark run.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

### `CAP-020`: Performance Benchmarking
- **Business Purpose:** Benchmark throughput, P50/P95/P99 latency, queue lag, retry rates, and cost against 100k/day and burst scenarios (`YUBI-001`, `YUBI-012`).
- **User Benefit:** Substantiates scalability claims with empirical metrics.
- **Required Inputs:** Synthetic load generator + OpenTelemetry spans/metrics.
- **Expected Outputs:** Reproducible benchmark report.
- **Dependencies:** `CAP-019`, telemetry.
- **Complexity:** Medium | **Testing:** Automated benchmark run.
- **MoSCoW Priority:** **MUST HAVE** (Core MVP).

---

## 3. Consolidated Scope Summary

- **A. Core MVP (Challenge Demonstrable):** Idempotent REST & batch ingestion; canonical turn/speaker normalization & separate `TRANSCRIPT_INCOMPLETE` / `ACTIONS_UNAVAILABLE` coverage detection; `AgentAction` tool-call verification; pre-AI/log PII detection & redaction; declarative versioned policies; hybrid Track 1 deterministic + isolated Track 2 contextual AI (with offline fallback); independent `processing_status`, `assessment_verdict` (`NO_VIOLATION_DETECTED` / `VIOLATION_DETECTED` / `UNCERTAIN` / `NOT_EVALUATED`), and `coverage_status`; evidence verification (spans, actions, absence coverage); deduplicated incidents & core review workflow; append-only audit log; OpenTelemetry telemetry; ≤3-min one-command E2E + invariant/benchmark runner.
- **B. Production-Grade / Tier B Enhancements:** Full Historical Policy Replay job runner (`CAP-018`), interactive Analytics UI (`CAP-017`), cryptographic hash-chain audit checkpoints (`INV-016` enhancement), automated retention purge (`SEC-017`), multi-turn red-team CI harness (`TEST-020`), and outbound non-PII webhooks (`FR-039`).
- **C. Future Enhancements:** Incremental real-time streaming evaluation, raw audio/ASR pipeline, broad multilingual support beyond primary language, proprietary vendor connectors.
- **D. Permanently Excluded:** Voice chatbot/conversational synthesis, ASR/TTS media transport, generic sentiment/agent-coaching QA positioning, inline blocking of live customer calls, hardcoded/overfitted evaluation logic, or evaluator write autonomy (`INV-013`).
