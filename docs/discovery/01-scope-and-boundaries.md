# 01 – Scope and Boundaries

**Document Purpose:** Define the complete product scope of SENTINEL, critically evaluate all 20 proposed capabilities, classify them using MoSCoW prioritization, and establish unambiguous MVP, advanced, future, and excluded boundaries.

---

## 1. Scope Classification Tiers

| Tier | Definition | Delivery Target |
| :--- | :--- | :--- |
| **A. Core MVP** | Capabilities strictly required to satisfy `YUBI-001`–`YUBI-012`, enforce safety invariants (`INV-001`–`INV-018`), demonstrate end-to-end auditing on unseen/adversarial evaluation data within 3 minutes, and pass correctness/engineering/performance criteria. | Initial Evaluable Release |
| **B. Important Advanced Capabilities** | High-value operational and governance capabilities (e.g., replay, rich analytics, semantic/multi-turn escalation tuning) that elevate SENTINEL into a full enterprise governance suite. Included partially in foundational hooks or full delivery post-MVP core. | Post-MVP / Phase 2+ (or lightweight MVP hooks where noted) |
| **C. Future Enhancements** | Capabilities dependent on unconfirmed upstream platform APIs, raw telephony streams, or multi-modal audio pipelines. | Future Roadmap |
| **D. Explicitly Excluded Capabilities** | Features outside SENTINEL's architectural mandate as an **independent auditing platform**. | Permanently Out of Scope |

---

## 2. Evaluation of the 20 Proposed Capabilities

Each proposed capability below is evaluated rigorously rather than blindly accepted.

### `CAP-001`: Conversation Ingestion
- **Business Purpose:** Accept completed call records (and associated metadata/actions) from upstream voice-agent platforms reliably and idempotently.
- **User Benefit:** Enables automated continuous auditing without manual log exports.
- **Required Inputs:** Call metadata, ordered/unordered turns, optional action logs, tenant/agent IDs, idempotency key.
- **Expected Outputs:** Accepted ingestion receipt (`202`/`200` with `call_id`, `ingestion_id`, processing status) or structured validation rejection (`4xx`).
- **Dependencies:** Authentication, tenant context, schema validator, deduplication store.
- **Complexity:** Medium.
- **Testing Approach:** Contract schema tests, duplicate/idempotency tests, malformed payload & size-limit tests.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)** — Entry point of the entire platform.

### `CAP-002`: Transcript Normalization
- **Business Purpose:** Convert heterogeneous upstream transcript formats into a canonical internal conversation structure with validated turn ordering and status flags.
- **User Benefit:** Prevents detector fragility across different voice-agent vendors or schema quirks.
- **Required Inputs:** Raw conversation turns, timestamps, sequence numbers, call status.
- **Expected Outputs:** Canonical normalized transcript with explicit flags (`is_incomplete`, `ordering_repaired`, `empty_transcript`).
- **Dependencies:** `CAP-001`.
- **Complexity:** Medium.
- **Testing Approach:** Unit & edge-case tests (out-of-order turns, missing timestamps, empty/single-turn calls, oversized messages).
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)** — Required for deterministic and AI detectors to operate reliably on unseen data.

### `CAP-003`: Speaker Identification
- **Business Purpose:** Accurately label and validate speaker roles (`USER`, `AGENT`, `SYSTEM`, `UNKNOWN`) so agent obligations are never confused with caller utterances.
- **User Benefit:** Prevents false positives (blaming the AI agent for something the customer said) and speaker-spoofing injection attacks.
- **Required Inputs:** Upstream speaker labels, turn metadata.
- **Expected Outputs:** Normalized speaker role enum (`AGENT`, `CUSTOMER`, `SYSTEM`, `UNKNOWN`) and ambiguity flags if missing/unrecognized.
- **Dependencies:** `CAP-002`.
- **Complexity:** Low–Medium (assuming upstream diarized transcripts; High if raw audio diarization were required, which is excluded from MVP).
- **Testing Approach:** Unit tests for role mapping, missing/unknown speaker labels, and adversarial speaker-spoofing text inside message content.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)** (transcript-level role normalization; audio diarization deferred).

### `CAP-004`: Call Metadata Management
- **Business Purpose:** Store and index call-level context (tenant, voice-agent ID, timestamps, language, channel, source) for filtering, policy scoping, and traceability.
- **User Benefit:** Enables agent-specific policy selection, SLA tracking, and tenant-isolated auditing.
- **Required Inputs:** Call metadata fields from ingestion payload.
- **Expected Outputs:** Structured Call entity linked to turns, evaluations, and incidents.
- **Dependencies:** `CAP-001`.
- **Complexity:** Low.
- **Testing Approach:** Integration tests for metadata persistence, missing optional fields, and tenant isolation queries.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-005`: Agent Action / Event Ingestion
- **Business Purpose:** Capture tool calls, API requests, arguments, authorization context, and execution results emitted by autonomous voice agents.
- **User Benefit:** Allows SENTINEL to verify unauthorized actions, excessive agency, and tool-argument hallucinations—not just spoken text.
- **Required Inputs:** Optional structured `agent_actions` array/events (`action_id`, `tool_name`, `arguments`, `auth_context`, `result`, `timestamp`).
- **Expected Outputs:** Canonical action records correlated to the call timeline; explicit `actions_unavailable` flag when absent.
- **Dependencies:** `CAP-001`, `CAP-004`.
- **Complexity:** Medium.
- **Testing Approach:** Integration tests with both action-rich payloads and transcript-only payloads (`ASM-003`).
- **MoSCoW Priority:** **MUST HAVE** (for schema support and evaluation when present; graceful degradation when absent upstream).
- **MVP Inclusion:** **Yes (Core MVP)** — Critical for Problem Statement 4 ("unauthorized agent actions").

### `CAP-006`: Sensitive Information Identification
- **Business Purpose:** Detect PII, PCI/financial identifiers, credentials, and regulated secrets inside transcripts, action arguments, and tool outputs.
- **User Benefit:** Identifies unauthorized sensitive data disclosures by the agent AND flags sensitive data before external LLM transmission.
- **Required Inputs:** Normalized turns and agent action payloads.
- **Expected Outputs:** Typed entity spans (e.g., `PAN`, `AADHAAR`/`SSN`, `PHONE`, `EMAIL`, `OTP`, `ACCOUNT_NO`, `API_SECRET`) with turn/character offsets.
- **Dependencies:** `CAP-002`, `CAP-005`.
- **Complexity:** Medium–High.
- **Testing Approach:** Unit tests for regex/checksum detectors (e.g., Luhn for cards), NER precision/recall tests on synthetic PII corpora.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)** — Required by `INV-006` and financial governance.

### `CAP-007`: PII Redaction
- **Business Purpose:** Mask, tokenize, or redact detected sensitive data before sending text to external LLM evaluators, writing application logs, or exposing transcripts to unauthorized reviewer tiers.
- **User Benefit:** Enforces data minimization (`INV-006`) and prevents secondary data leakage via third-party AI APIs or logs.
- **Required Inputs:** Normalized text + `CAP-006` detection spans + redaction policy rules.
- **Expected Outputs:** Redacted text variant for LLM evaluation/logging (`[REDACTED_PAN_1]`), plus access-controlled original or hashed reference where legally/operationally required.
- **Dependencies:** `CAP-006`.
- **Complexity:** Medium.
- **Testing Approach:** Verification that zero raw synthetic secrets appear in mock external LLM payloads or application logs.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)** — Enforces `INV-006`.

### `CAP-008`: Policy Management
- **Business Purpose:** Allow compliance administrators to define, configure, activate, and deactivate structured safety and compliance policies without hardcoding rules in application source code.
- **User Benefit:** Satisfies `YUBI-006` (no hardcoded solutions) and allows rapid adaptation to new financial regulations or agent workflows.
- **Required Inputs:** Policy definition (ID, name, category, severity, deterministic rule expressions, semantic evaluation rubric, applicability scope).
- **Expected Outputs:** Validated stored policy definitions ready for evaluation.
- **Dependencies:** Schema validation, RBAC.
- **Complexity:** Medium.
- **Testing Approach:** Policy schema validation tests, CRUD authorization tests, activation/deactivation integration tests.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-009`: Policy Versioning
- **Business Purpose:** Maintain immutable versions of every policy so every historical evaluation permanently records the exact policy version applied (`INV-002`).
- **User Benefit:** Guarantees audit defensibility and prevents retroactive ambiguity when policies evolve.
- **Required Inputs:** Policy update requests, author identity, change rationale.
- **Expected Outputs:** Immutable `policy_version_id` (e.g., semantic version + content hash) linked to every evaluation.
- **Dependencies:** `CAP-008`.
- **Complexity:** Low–Medium.
- **Testing Approach:** Immutability tests (editing creates v2, v1 remains untouched), invariant test verifying `INV-002`.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-010`: Deterministic Rule-Based Detection
- **Business Purpose:** Evaluate transcripts and agent actions using fast, predictable, non-LLM checks (regex, keyword/phrase patterns, sequence checks for mandatory disclosures, tool-authorization allowlists, numeric/threshold checks).
- **User Benefit:** Guarantees zero-hallucination detection for hard compliance invariants (`INV-011`) at minimal latency and cost.
- **Required Inputs:** Canonical call/turns/actions + active policy deterministic rules.
- **Expected Outputs:** Structured deterministic findings with exact matched spans/action IDs and rule IDs.
- **Dependencies:** `CAP-002`, `CAP-005`, `CAP-008`, `CAP-009`.
- **Complexity:** Medium.
- **Testing Approach:** Unit tests per rule type, adversarial bypass tests (unicode/obfuscation), invariant tests (`INV-011`).
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-011`: Contextual AI-Based Evaluation
- **Business Purpose:** Detect nuanced, multi-turn, implicit, or semantic violations (e.g., misleading financial claims, coercion, social engineering, indirect prompt injection) that deterministic rules cannot capture alone.
- **User Benefit:** Catches complex conversational safety failures while isolating untrusted conversation text (`INV-007`) and enforcing strict output schemas (`INV-008`).
- **Required Inputs:** Redacted canonical transcript (`CAP-007`), action summaries, policy semantic rubrics (`CAP-009`).
- **Expected Outputs:** Schema-validated structured findings (`INV-008`), uncertainty/failure statuses (`INV-009`, `INV-010`), or deterministic fallback classification if provider unavailable.
- **Dependencies:** `CAP-007`, `CAP-009`, `CAP-010` (runs alongside, never overrides critical rules).
- **Complexity:** High.
- **Testing Approach:** Mocked/live provider contract tests, malformed JSON output tests, prompt-injection resistance tests, offline fallback tests (`INV-010`).
- **MoSCoW Priority:** **MUST HAVE** (with clean offline/deterministic-plus-local-heuristic degradation path so the 3-minute single-command run never fails on external API keys).
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-012`: Risk and Severity Classification
- **Business Purpose:** Classify each finding and overall call evaluation by **Severity** (business/safety impact: Critical, High, Medium, Low) separately from **Confidence** (reliability band / evidence strength).
- **User Benefit:** Enables risk-based triage without conflating an uncalibrated LLM confidence number with regulatory severity.
- **Required Inputs:** Deterministic findings + contextual AI findings + policy severity weights + transcript completeness flags.
- **Expected Outputs:** Call risk summary (`status`, `overall_severity`, `confidence_band`, `escalation_required`, `review_priority`).
- **Dependencies:** `CAP-010`, `CAP-011`.
- **Complexity:** Medium.
- **Testing Approach:** Unit tests verifying severity/confidence separation and escalation routing on uncertain/incomplete cases (`INV-014`, `INV-015`).
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-013`: Evidence Extraction
- **Business Purpose:** Bind every violation finding to exact, verifiable references in the source conversation (turn IDs, sequence indices, exact quotes/offsets, or action IDs) (`INV-003`).
- **User Benefit:** Eliminates unsubstantiated "black-box" flags and allows rapid human verification.
- **Required Inputs:** Canonical turns/actions + detector outputs.
- **Expected Outputs:** Validated `EvidenceReference` objects; findings with invalid/hallucinated quotes are rejected or flagged (`INV-003`, `INV-008`).
- **Dependencies:** `CAP-010`, `CAP-011`.
- **Complexity:** Medium.
- **Testing Approach:** Invariant tests confirming every finding has ≥1 verified evidence reference matching source data.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-014`: Incident Generation
- **Business Purpose:** Automatically create and group deduplicated Incidents when evaluations detect policy violations, safety breaches, or mandatory human-escalation conditions (`INV-005`, `INV-015`).
- **User Benefit:** Converts raw evaluation findings into actionable governance workflows with lifecycle tracking.
- **Required Inputs:** Evaluation result, findings, risk classification, idempotency key.
- **Expected Outputs:** Incident record (`OPEN`, `IN_REVIEW`, `CONFIRMED`, `FALSE_POSITIVE`, `RESOLVED`, `ESCALATED`).
- **Dependencies:** `CAP-012`, `CAP-013`.
- **Complexity:** Medium.
- **Testing Approach:** Idempotency tests (`INV-005`), grouping tests, state-transition tests.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-015`: Human Review
- **Business Purpose:** Provide workflows for Safety Reviewers and Compliance Auditors to inspect flagged calls, verify evidence, confirm violations, mark false positives, add rationale comments, and escalate (`INV-012`, `INV-015`).
- **User Benefit:** Mitigates automation bias (EU AI Act Art. 14) and provides ground-truth feedback for evaluator calibration.
- **Required Inputs:** Incident + Evidence + Evaluator reasoning + Reviewer action (`CONFIRM`, `DISMISS_FALSE_POSITIVE`, `ESCALATE`, `COMMENT`).
- **Expected Outputs:** Updated incident state + immutable review audit record.
- **Dependencies:** `CAP-014`, `CAP-016`, RBAC.
- **Complexity:** Medium.
- **Testing Approach:** RBAC/BOLA authorization tests, audit log verification on every review action (`INV-012`).
- **MoSCoW Priority:** **MUST HAVE** (core review API/CLI/UI workflow in MVP; rich collaborative assignment queues can expand post-MVP).
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-016`: Audit Trail Generation
- **Business Purpose:** Maintain an append-only, tamper-evident audit log of every ingestion, evaluation, policy change, model run, and human review action (`INV-001`, `INV-002`, `INV-012`).
- **User Benefit:** Provides regulatory audit readiness (FINOS, RBI FREE-AI, NIST SP 800-53 AU-2/AU-3/AU-9).
- **Required Inputs:** System lifecycle events across ingestion, policy registry, evaluation engine, and review service.
- **Expected Outputs:** Structured, timestamped, queryable `AuditEvent` records linked by `call_id`, `evaluation_id`, and `trace_id`.
- **Dependencies:** All core services.
- **Complexity:** Medium.
- **Testing Approach:** Immutability/append-only tests, completeness tests verifying every state change emits an audit event.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

### `CAP-017`: Dashboard and Analytics
- **Business Purpose:** Visualize violation rates, severity trends, top triggered policies, reviewer throughput, false-positive rates, and system latency/cost metrics.
- **User Benefit:** Gives Management Viewers and Compliance Leads operational visibility across 100k daily calls.
- **Required Inputs:** Aggregated evaluation, incident, review, and telemetry data.
- **Expected Outputs:** Summary metrics API and visual/report dashboard views.
- **Dependencies:** `CAP-014`, `CAP-015`, `CAP-016`.
- **Complexity:** Medium.
- **Testing Approach:** Aggregation accuracy tests (cross-tenant isolation verified on metrics queries).
- **MoSCoW Priority:** **SHOULD HAVE** (core summary report/metrics endpoints in MVP; rich interactive BI dashboards as advanced UI).
- **MVP Inclusion:** **Lightweight MVP Summary Metrics + Full Dashboard Post-MVP / Phase 2+**.

### `CAP-018`: Historical Policy Replay
- **Business Purpose:** Re-evaluate previously ingested conversations against a newly updated or candidate policy version without mutating or erasing original audit results.
- **User Benefit:** Allows compliance teams to measure impact/false-positive delta of new policies before activation and audit past calls under new rules.
- **Required Inputs:** Historical canonical transcripts, target `policy_version_id`, replay job scope.
- **Expected Outputs:** New `Evaluation` records tagged `evaluation_mode=REPLAY` and linked to the new `policy_version_id`, preserved alongside historical `LIVE` evaluations.
- **Dependencies:** `CAP-009`, `CAP-010`, `CAP-011`, `CAP-016`.
- **Complexity:** Medium–High.
- **Testing Approach:** Non-mutation tests (original evaluation intact), replay diff tests across two policy versions.
- **MoSCoW Priority:** **SHOULD HAVE** (essential governance differentiator; architectural data separation MUST be in MVP, full batch replay runner as Should-Have / Phase 2).
- **MVP Inclusion:** **Data-model support in MVP; full Replay Job Engine SHOULD HAVE (MVP if feasible within scope, otherwise Tier B)**.

### `CAP-019`: Batch Evaluation
- **Business Purpose:** Process datasets or bulk call archives (e.g., JSONL/CSV/parquet evaluation suites) in a single reproducible run.
- **User Benefit:** Directly supports Yubi's requirement (`YUBI-008`) for one-command end-to-end execution on sample evaluation data within 3 minutes, plus offline benchmarking.
- **Required Inputs:** Batch file or directory of synthetic/sample conversations + policy bundle.
- **Expected Outputs:** Per-call evaluations, summary metrics report (precision/recall/F1 when ground truth is present, latency, invariant pass status).
- **Dependencies:** `CAP-001`–`CAP-016`.
- **Complexity:** Medium.
- **Testing Approach:** End-to-end 3-minute benchmark test on sample + adversarial evaluation suite.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)** — Required for `YUBI-008` and repeatable evaluation.

### `CAP-020`: Performance Benchmarking
- **Business Purpose:** Measure throughput, P50/P95/P99 evaluation latency, queue lag, retry rates, and per-call cost under controlled synthetic workloads.
- **User Benefit:** Proves readiness for the 100,000 calls/day target (`YUBI-001`) and satisfies the 20% Performance evaluation criterion (`YUBI-012`).
- **Required Inputs:** Synthetic load generator, telemetry spans/metrics, benchmark scenarios.
- **Expected Outputs:** Reproducible benchmark report (throughput, latency percentiles, resource usage, error/retry rates).
- **Dependencies:** `CAP-019`, OpenTelemetry instrumentation.
- **Complexity:** Medium.
- **Testing Approach:** Automated benchmark harness executed in CI/evaluation environment.
- **MoSCoW Priority:** **MUST HAVE**
- **MVP Inclusion:** **Yes (Core MVP)**.

---

## 3. Consolidated Scope Matrix

### A. Core MVP (Must Have)
- Idempotent REST & Batch Conversation Ingestion (`CAP-001`, `CAP-019`)
- Transcript Normalization, Speaker Role Mapping & Call Metadata (`CAP-002`, `CAP-003`, `CAP-004`)
- Agent Action / Tool-Call Ingestion & Graceful Fallback (`CAP-005`)
- Sensitive Data Detection & PII Redaction Before External AI / Logging (`CAP-006`, `CAP-007`)
- Dynamic Policy Management & Immutable Policy Versioning (`CAP-008`, `CAP-009`)
- Hybrid Safety Evaluation: Deterministic Rules + Isolated Schema-Validated Contextual AI (`CAP-010`, `CAP-011`)
- Risk/Severity vs. Confidence Classification & Verifiable Evidence Extraction (`CAP-012`, `CAP-013`)
- Deduplicated Incident Generation & Core Human Review Workflow (`CAP-014`, `CAP-015`)
- Append-Only Audit Trail & Observability Instrumentation (`CAP-016`)
- Reproducible Performance & Invariant Benchmarking Harness (`CAP-020`)

### B. Important Advanced Capabilities (Should Have / Could Have)
- Full-scale Historical Policy Replay job orchestrator & policy-diff simulator (`CAP-018`, **SHOULD HAVE**)
- Interactive Analytics & Executive Compliance Dashboards (`CAP-017`, **SHOULD HAVE**)
- Automated Adversarial Red-Teaming Regression Suite (e.g., PyRIT/Garak-style probing against SENTINEL evaluators) (**SHOULD HAVE**)
- Automated Evaluator Calibration & Reviewer Inter-Annotator Agreement Analytics (**COULD HAVE**)
- Webhook / SIEM Alerting Connectors & Exportable Regulatory Audit Packets (**COULD HAVE**)

### C. Future Enhancements (Won't Have for Initial Release — Architecture Kept Open)
- Real-time / mid-call incremental streaming evaluation (`OQ-002`, `OQ-003`)
- Raw audio ingestion, ASR transcription, acoustic emotion/deepfake/barge-in analysis (`OQ-001`)
- Multilingual cross-lingual policy evaluation beyond primary configured language(s) (`OQ-016`)
- Vendor-specific native connectors (e.g., proprietary YuVoice / Twilio / LiveKit webhooks) pending integration specs (`OQ-011`, `OQ-018`)

### D. Explicitly Excluded Capabilities (Never in SENTINEL)
- Hosting or acting as a customer-facing AI voice chatbot or conversational responder.
- Providing ASR (speech-to-text) or TTS (text-to-speech) telephony media transport.
- Mutating upstream customer financial records, initiating payments, or altering live voice-agent prompts automatically without human approval (`INV-013`).
- Hardcoding evaluation rules or over-fitting detectors to sample datasets (`YUBI-006`).
