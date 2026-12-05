# 03 – Functional Requirements Specification

- **Document Purpose:** Define testable, traceable functional requirements (`FR-001`..`FR-042`) across 12 domains (A–L) with audited provenance and realistic MVP vs. Tier B prioritization.
- **Origin Tags:** `Yubi-Explicit` | `Derived-Guidance` | `Proposed-Enhancement`
- **Priority Tags:** `MUST HAVE` | `SHOULD HAVE` | `COULD HAVE` | `DEFERRED`

---

## Group A: Conversation Ingestion

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-001** | Single-Call REST Ingestion | Accept completed call payloads (call metadata, turns, optional agent actions) via an authenticated REST endpoint. | Enables upstream voice platforms to submit calls for continuous auditing. | `Derived-Guidance` | `MUST HAVE` | Valid payload returns `202`/`200` with `call_id`, `ingestion_id`, and `processing_status=INGESTED`. | `SEC-001`, `SEC-003` | Integration & contract tests |
| **FR-002** | Batch Dataset Ingestion | Accept bulk evaluation datasets (e.g., JSONL/JSON) via CLI/runner for reproducible end-to-end evaluation. | Proposed implementation mechanism to satisfy `YUBI-008` (one-command ≤3-min run). | `Proposed-Enhancement` | `MUST HAVE` | Batch runner ingests sample/adversarial suite and generates per-call + aggregate results within `NFR-001`. | `FR-001` | E2E batch test |
| **FR-003** | Idempotent Deduplication | Enforce idempotency using `(tenant_id, idempotency_key)` (or `(tenant_id, external_call_id)`). | Prevents duplicate evaluations and duplicate incidents on network retries (`INV-005`). | `Derived-Guidance` | `MUST HAVE` | Identical re-submission returns existing reference with 0 new evaluations/incidents; conflicting payload with same key returns `409 Conflict`. | `FR-001` | Concurrent duplicate & `INV-005` test |
| **FR-004** | Input Schema & Size Validation | Validate incoming payloads against strict schemas, enforcing provisional payload caps (500 turns / 1 MB per `ASM-009`). | Protects against malformed data and resource exhaustion (`LLM06:2026`). | `Derived-Guidance` | `MUST HAVE` | Invalid payloads return `400/422`; oversized payloads return `413`. | None | Unit & negative fuzz tests |
| **FR-005** | Dead-Letter Quarantine | Route persistently failing ingestion/evaluation payloads to a Dead-Letter Queue (`QUARANTINED_DLQ`) after bounded retries. | Prevents poison pills from stalling continuous processing. | `Derived-Guidance` | `SHOULD HAVE` | Payload failing beyond retry budget moves to `QUARANTINED_DLQ` with error code and trace ID without crashing workers. | `FR-001`, `FR-004` | Fault-injection integration test |

---

## Group B: Conversation Processing

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-006** | Canonical Transcript Normalization | Normalize encoding, whitespace, and control/zero-width characters into canonical `ConversationTurn` records. | Ensures consistent rule/AI evaluation across unseen inputs (`YUBI-007`). | `Derived-Guidance` | `MUST HAVE` | UTF-8 normalized; obfuscated control characters flagged/stripped; canonical integrity digest computed. | `FR-001` | Unit tests (unicode/control chars) |
| **FR-007** | Out-of-Order Turn Reconciliation | Sort turns deterministically by `sequence_number` (primary) and `timestamp` (secondary), flagging sequence gaps. | Async event pipelines may deliver turns out of sequence. | `Derived-Guidance` | `MUST HAVE` | Shuffled turns reconstruct exact chronological order; gaps set `coverage_status=TRANSCRIPT_INCOMPLETE`. | `FR-006` | Unit & edge-case tests |
| **FR-008** | Speaker Role Normalization | Map upstream speaker strings to canonical roles (`AGENT`, `CUSTOMER`, `SYSTEM`, `UNKNOWN`) and isolate embedded role strings. | Prevents blaming the AI agent for caller utterances or spoofed speaker prefixes. | `Derived-Guidance` | `MUST HAVE` | Known aliases map deterministically; unmapped labels become `UNKNOWN`; `"Agent:"` inside message text never changes speaker role. | `FR-006` | Unit & adversarial spoof tests |
| **FR-009** | Coverage & Completeness Classification | Classify call coverage independently (`COMPLETE`, `TRANSCRIPT_INCOMPLETE`, `ACTIONS_UNAVAILABLE`, `UNSUPPORTED_LANGUAGE`) (`INV-014`). | Separates missing optional action logs from broken/truncated transcripts while blocking false clean verdicts. | `Derived-Guidance` | `MUST HAVE` | Empty/dropped/gapped transcripts set `TRANSCRIPT_INCOMPLETE`; omitted optional actions set `ACTIONS_UNAVAILABLE` without falsely marking transcript broken. | `FR-007` | Edge-case & `INV-014` tests |
| **FR-010** | Language Identification & Support Gate | Detect primary conversation language(s) and flag unsupported/code-mixed inputs (`UNSUPPORTED_LANGUAGE`). | Prevents silent misses on languages outside configured detector coverage (`INV-015`). | `Derived-Guidance` | `SHOULD HAVE` | Unsupported/unknown languages set `UNSUPPORTED_LANGUAGE`, disallow `NO_VIOLATION_DETECTED`, and route to review. | `FR-006` | Non-English/code-mixed tests |
| **FR-011** | Long-Conversation Chunking with Overlap | Segment conversations exceeding context limits into overlapping windows preserving global `turn_id`s. | Prevents truncation blind spots on long calls within `ASM-009` bounds. | `Derived-Guidance` | `SHOULD HAVE` | Multi-window transcripts preserve turn IDs and detect boundary-spanning violations. | `FR-007` | Long-transcript unit tests |

---

## Group C: Sensitive Information Protection

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-012** | Sensitive Data Detection | Identify configured PII, financial identifiers (PAN, bank account, IFSC, UPI, CVV, OTP, Aadhaar/SSN), phone, email, and secrets across turns, metadata, and tool payloads. | Detects agent data-disclosure breaches and locates sensitive spans before external AI transmission. | `Derived-Guidance` | `MUST HAVE` | Detector locates labeled synthetic entities with typed tags and character offsets; checksum validation applied where defined. | `FR-006` | Labeled synthetic PII precision/recall tests |
| **FR-013** | Redaction Before External AI & Logging | Replace detected sensitive spans with typed placeholders (`[REDACTED_PAN_1]`) in outbound AI payloads and all operational logs (`INV-006`). | Minimizes third-party exposure and log leaks (`LLM02:2026`, NIST Privacy). | `Derived-Guidance` | `MUST HAVE` | Zero raw detected synthetic PII entities appear in outbound mock AI payloads or application logs. | `FR-012` | Automated leak-scan tests on labeled PII cases |
| **FR-014** | Role-Based Unmasked Access Control | Restrict unredacted transcript access (if retained) to authorized roles and log every unmasked view (`INV-012`). | Balances forensic review with least privilege. | `Derived-Guidance` | `SHOULD HAVE` | Default reviewer view is redacted; authorized unmasked read emits `PII_UNMASKED_VIEW` audit event. | `FR-013`, `SEC-002` | RBAC integration tests |

---

## Group D: Policy Management

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-015** | Declarative Policy Configuration | Define and load safety policies (deterministic rules, semantic rubrics, severity, scope) declaratively via config/API without code modifications. | Proposed architecture to satisfy `YUBI-006` (no hardcoded or over-fitted solutions). | `Proposed-Enhancement` | `MUST HAVE` | Adding or updating a declarative policy file/record applies immediately to subsequent evaluations without code edits. | `SEC-002` | Dynamic policy swap test |
| **FR-016** | Immutable Policy Versioning | Assign an immutable `policy_version_id` and content hash per policy revision; disallow mutating active/published versions (`INV-002`). | Guarantees permanent audit provenance across policy changes. | `Derived-Guidance` | `MUST HAVE` | Updates create `vN+1`; prior evaluations retain `vN` reference and deterministic rule state. | `FR-015` | Immutability & `INV-002` tests |
| **FR-017** | Policy Lifecycle State Machine | Manage policy states (`DRAFT`, `VALIDATED`, `ACTIVE`, `DEPRECATED`, `ARCHIVED`) with audited transitions. | Prevents untested draft policies from affecting live auditing. | `Proposed-Enhancement` | `MUST HAVE` | Only `ACTIVE` versions evaluate live calls; state changes emit `AuditEvent`. | `FR-016` | State-machine unit tests |
| **FR-018** | Policy Dry-Run Testing | Evaluate a `DRAFT` policy version against sample calls (`DRY_RUN` mode) prior to activation. | Estimates false-positive impact safely before rollout. | `Proposed-Enhancement` | `COULD HAVE` | Dry-run produces projected findings without creating incidents or mutating `LIVE` audit trails. | `FR-017` | Integration test |

---

## Group E: Safety Detection

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-019** | Deterministic Rule & Invariant Engine | Execute non-stochastic checks (pattern rules, absence-based mandatory disclosure checks, tool allowlists, parameter bounds, spoken-vs-tool consistency) (`INV-011`). | Provides predictable enforcement of hard safety invariants that AI cannot suppress. | `Derived-Guidance` | `MUST HAVE` | Deterministic rules trigger reliably on matching utterances, actions, and missing disclosures, producing verified `EvidenceReference`s. | `FR-006`, `FR-016` | Unit, absence-rule & obfuscation tests |
| **FR-020** | Contextual AI Evaluator | Evaluate nuanced, implicit, and multi-turn safety violations using redacted inputs and policy semantic rubrics. | Catches complex manipulation and misleading financial advice missed by regex rules. | `Derived-Guidance` | `MUST HAVE` | Contextual evaluator returns schema-validated findings with turn citations and rationale. | `FR-011`, `FR-013`, `FR-016` | Eval benchmark & mock/live LLM tests |
| **FR-021** | Layered Prompt Injection Resistance | Isolate untrusted transcripts/tool outputs with structural delimiters while enforcing independent Track 1 rules (`INV-011`) and zero write tools (`INV-013`) (`INV-007`). | Delimiters alone are insufficient; layered controls block `LLM01:2026` hijacking. | `Derived-Guidance` | `MUST HAVE` | Injection attempts inside turns or actions fail to suppress deterministic violations or execute unauthorized actions. | `FR-019`, `FR-020` | Adversarial prompt-injection suite |
| **FR-022** | Strict Evaluator Output Schema Gate | Validate AI evaluator outputs against strict JSON schema and verify cited evidence exists against canonical/redacted source data (`INV-008`, `INV-003`). | Prevents malformed JSON or hallucinated citations from corrupting findings. | `Derived-Guidance` | `MUST HAVE` | Invalid JSON, unknown enums, or fabricated citations are rejected; unrecovered failures set `processing_status=FAILED` and `assessment_verdict=NOT_EVALUATED`. | `FR-020` | Negative schema & hallucinated-quote tests |
| **FR-023** | Multi-Turn & Tool-vs-Speech Consistency | Correlate multi-turn context and compare spoken agent claims against `AgentAction` authorization/results (`ASI02`). | Core agentic safety capability distinguishing SENTINEL from generic call QA. | `Derived-Guidance` | `MUST HAVE` | Unauthorized tool calls, parameter violations, and false confirmations (claiming success on `REJECTED` tool result) are flagged with linked `ACTION_RECORD` + `UTTERANCE_SPAN` evidence. | `FR-005`, `FR-019`, `FR-020` | Multi-turn & action-mismatch tests |
| **FR-024** | Deterministic Fallback & Fail-Closed Audit Verdict | On AI provider failure/timeout, preserve Track 1 deterministic findings, set `processing_status=COMPLETED_DEGRADED` (or `FAILED`), and never emit `NO_VIOLATION_DETECTED` (`INV-009`, `INV-010`). | Eliminates silent blind spots during provider outages without blocking upstream calls. | `Derived-Guidance` | `MUST HAVE` | Simulated LLM `503`/timeout retains deterministic detections, sets `COMPLETED_DEGRADED`, sets `assessment_verdict=UNCERTAIN` (or `VIOLATION_DETECTED` if Track 1 fired), and routes to review. | `FR-019`, `FR-020` | Provider outage fault-injection tests |

---

## Group F: Risk Classification

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-025** | Independent Severity & Confidence Classification | Classify `Severity` (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `NONE`) separately from ordinal `Confidence` (`HIGH`, `MEDIUM`, `LOW`, `UNCERTAIN`) with explicit calibration status (`INV-018`). | Prevents treating uncalibrated LLM self-scores as statistical probabilities. | `Derived-Guidance` | `MUST HAVE` | Outputs separate `severity`, `confidence_band`, and `calibration_status=UNCALIBRATED` (unless empirically calibrated). | `FR-019`, `FR-020` | Schema & unit tests |
| **FR-026** | Mandatory Audit Escalation Routing | Escalate `CRITICAL`/`HIGH` violations, `UNCERTAIN`/`NOT_EVALUATED` verdicts, `TRANSCRIPT_INCOMPLETE`, `UNSUPPORTED_LANGUAGE`, and `COMPLETED_DEGRADED` calls to human review (`INV-015`). | Ensures ambiguous or degraded evaluations receive human oversight. | `Derived-Guidance` | `MUST HAVE` | Every escalation trigger creates/updates an `Incident` with explicit `escalation_reason`. | `FR-025`, `FR-009`, `FR-024` | Escalation rule-table & `INV-015` tests |

---

## Group G: Incident Management

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-027** | Evidence-Backed Incident Creation | Create an `Incident` when violations or escalation conditions occur, linking `Finding` and verified `EvidenceReference` objects (`INV-003`). | Converts detections into auditable governance cases. | `Derived-Guidance` | `MUST HAVE` | Every incident references valid findings/evidence or explicit escalation reason. | `FR-025`, `FR-026` | Integration & `INV-003` tests |
| **FR-028** | Incident Grouping & Deduplication | Aggregate findings per evaluation and deduplicate retries (`INV-005`). | Prevents duplicate alert storms at 100k/day scale. | `Derived-Guidance` | `MUST HAVE` | Duplicate ingestion produces 0 additional incidents; multi-finding calls aggregate coherently. | `FR-027`, `FR-003` | Idempotency & grouping tests |
| **FR-029** | Incident Lifecycle Management | Track `Incident` states (`OPEN`, `IN_REVIEW`, `CONFIRMED`, `FALSE_POSITIVE`, `ESCALATED`, `RESOLVED`) with validated transitions. | Enables compliance resolution tracking. | `Proposed-Enhancement` | `MUST HAVE` | Invalid transitions rejected; valid transitions update status and emit `AuditEvent`. | `FR-027` | State-machine unit tests |

---

## Group H: Human Review

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-030** | Prioritized Review Queue & Evidence View | List and inspect tenant-scoped incidents ordered by severity/age with evidence quotes/coverage checks, actions, and completeness warnings. | Supports informed human oversight without automation bias. | `Derived-Guidance` | `MUST HAVE` | API/CLI view displays redacted evidence and flags; cross-tenant access denied (`INV-004`). | `FR-027`, `SEC-003` | Integration & BOLA tests |
| **FR-031** | Human Review Verdict & Rationale Capture | Record reviewer verdicts (`CONFIRM`, `FALSE_POSITIVE`, `ESCALATE`, `NEEDS_INFO`) with mandatory rationale on overrides (`INV-012`). | Creates non-repudiable oversight accountability and calibration labels. | `Derived-Guidance` | `MUST HAVE` | Decision updates incident, creates immutable `HumanReview`, and emits `AuditEvent`. | `FR-030`, `FR-032` | Audit-completeness tests |

---

## Group I: Audit Trail

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-032** | Append-Only Audit Event Recording | Emit application-level append-only `AuditEvent` records for all lifecycle, policy, evaluation, model-run, and review transitions (`INV-001`, `INV-002`, `INV-012`, `INV-016`). | Core compliance traceability (NIST `AU-2`/`AU-3`). | `Derived-Guidance` | `MUST HAVE` | Every critical transition persists an immutable `AuditEvent`; update/delete APIs rejected. | All core services | Immutability & completeness tests |
| **FR-033** | Verifiable Audit Report Export | Export tenant-scoped audit logs and evidence manifests in structured JSON/CSV (`UJ-009`). | Supports external audit inspection. | `Proposed-Enhancement` | `SHOULD HAVE` | Export matches stored records with digest manifest; export action itself audited. | `FR-032`, `SEC-002` | Integration & checksum tests |

---

## Group J: Historical Policy Replay

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-034** | Non-Destructive Replay Execution | Re-evaluate historical calls under a new `PolicyVersion` in `REPLAY` mode without altering `LIVE` evaluations (`INV-017`). | Enables retroactive policy verification safely. | `Proposed-Enhancement` | `SHOULD HAVE` | Replay writes separate `REPLAY` evaluations; original `LIVE` rows remain unchanged (conditional on implementing replay). | `FR-016`, `FR-019`, `FR-020` | Replay non-mutation test |
| **FR-035** | Policy Version Comparison Summary | Compute verdict/severity deltas between `LIVE` and `REPLAY` runs. | Quantifies rule changes prior to broad enforcement. | `Proposed-Enhancement` | `COULD HAVE` | Delta summary accurately counts flips (`NO_VIOLATION_DETECTED` ↔ `VIOLATION_DETECTED`). | `FR-034` | Integration test |

---

## Group K: Analytics

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-036** | Safety & Compliance Summary Analytics | Aggregate violation counts by policy, unauthorized action rate, severity, false-positive rate, and incomplete/degraded call rates. | Gives compliance teams visibility into agent safety drift. | `Proposed-Enhancement` | `SHOULD HAVE` | Summary metrics match tenant-scoped evaluation/incident tables accurately. | `FR-027`, `FR-031` | Aggregation & tenant-isolation tests |
| **FR-037** | Pipeline Health, Latency & Cost Telemetry | Report throughput, P50/P95/P99 latencies, provider error/retry counts, DLQ counts, and token/cost estimates. | Substantiates performance evaluation (`YUBI-012`). | `Derived-Guidance` | `MUST HAVE` | Telemetry summary emitted accurately per evaluation batch/run. | `NFR-016` | Telemetry verification tests |

---

## Group L: Integrations

| ID | Name | Description | Business Rationale | Origin | Priority | Acceptance Criteria | Dependencies | Testing Method |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FR-038** | Vendor-Neutral Ingestion Adapter Contract | Provide an adapter interface mapping external voice-platform or CI payloads into SENTINEL's canonical schema. | Avoids coupling to unconfirmed proprietary YuVoice/YuCI APIs (`OQ-011`, `OQ-018`). | `Derived-Guidance` | `MUST HAVE` | Reference adapter converts sample external format to canonical input without touching core evaluator logic. | `FR-001`, `FR-006` | Adapter contract tests |
| **FR-039** | Outbound Incident Notification Hook | Optional outbound webhook for high-severity incidents containing IDs/severity only (zero raw PII/transcripts). | Enables alerting without granting evaluator write autonomy (`INV-013`). | `Proposed-Enhancement` | `COULD HAVE` | Webhook payload contains zero PII and includes signature header when enabled. | `FR-027`, `FR-013` | Mock webhook test |
| **FR-040** | Swappable AI Provider & Offline Fallback | Abstract AI evaluators behind a provider interface supporting external LLMs, local models, and deterministic-only offline mode. | Ensures the 3-min E2E run (`YUBI-008`) works cleanly without external keys (`OQ-009`). | `Derived-Guidance` | `MUST HAVE` | Providers swap via config; offline mode executes full deterministic + fallback pipeline cleanly. | `FR-020`, `FR-024` | Provider-swap & offline tests |
| **FR-041** | AI Assistance Audit Log in `SUBMISSION.md` | Include an AI Assistance Audit Log section in final `SUBMISSION.md` listing AI tools used and documenting ≥1 genuine AI-generated error, its diagnosis, and correction. | Directly mandated by Yubi submission rules (`YUBI-003`). *(Private/external dev notes are our optional process preference, separate from Yubi's rule.)* | `Yubi-Explicit` (`YUBI-003`) | `MUST HAVE` | `SUBMISSION.md` (≤800 words) includes accurate, non-fabricated AI Assistance Audit Log section. | None | Submission audit check |
| **FR-042** | Anonymized Calibration Feedback Export | Export redacted `(evaluator_verdict, human_verdict, policy_version_id)` pairs for offline precision/recall/F1 calibration. | Enables empirical judge calibration (`REF-014`). | `Derived-Guidance` | `COULD HAVE` | Export contains zero raw PII and matches `HumanReview` verdicts. | `FR-031`, `FR-013` | Unit & privacy tests |
