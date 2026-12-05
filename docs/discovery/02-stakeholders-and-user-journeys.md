# 02 – Stakeholders and User Journeys

**Document Purpose:** Evaluate proposed stakeholder roles, determine MVP vs. post-MVP role inclusion, and document concrete end-to-end user journeys with objectives, preconditions, steps, expected outcomes, and failure conditions.

---

## 1. Stakeholder Role Evaluation

Seven potential roles were proposed for investigation. Each is evaluated for necessity in the initial MVP versus post-MVP expansion to avoid unnecessary RBAC bloat while preserving security separation of duties.

| Role | Responsibilities | MVP Inclusion | Rationale & RBAC Boundaries |
| :--- | :--- | :--- | :--- |
| **Platform Administrator** | Manages system-wide infrastructure, tenants/organizations, global quotas, secrets rotation, and platform health telemetry. | **Yes (MVP – Minimal CLI/Config or Super-Admin Scope)** | Required for multi-tenant provisioning (`INV-004`) and operational safety, though tenant-data access must remain restricted or audited. |
| **Organization Administrator** | Manages users, role assignments, voice-agent registrations, API credentials, and retention settings within a single tenant. | **Yes (MVP)** | Enforces tenant boundary (`INV-004`) and delegates integration credentials safely. |
| **Compliance Administrator** | Authors, tests, versions, activates, and deactivates safety/compliance policies; triggers historical policy replays. | **Yes (MVP)** | Core owner of `CAP-008`, `CAP-009`, `CAP-018`. Separated from Safety Reviewer where dual-control is needed. |
| **Safety Reviewer** | Triages flagged calls and incidents, inspects evidence, confirms violations, marks false positives, adds review notes, escalates critical cases. | **Yes (MVP)** | Essential for human-in-the-loop oversight (`CAP-015`, EU AI Act Art. 14) and `INV-015`. |
| **Auditor** | Read-only access to immutable audit trails, evaluation histories, policy versions, and exported compliance reports. | **Yes (MVP – Read-Only Scope)** | Critical for financial-services governance (`INV-012`); cannot mutate policies, incidents, or logs. |
| **Integration Developer** | Connects upstream voice-agent pipelines to SENTINEL ingestion APIs, tests schema compatibility, monitors ingestion/DLQ errors. | **Yes (MVP – Service/API Scope)** | Needed to onboard voice-agent telemetry (`CAP-001`, `CAP-005`); restricted from modifying compliance policies or review outcomes. |
| **Management Viewer** | Views aggregated executive analytics (violation trends, agent risk posture, SLA metrics) without inspecting raw PII transcripts. | **Post-MVP (Tier B – Covered by Aggregated Auditor/Org Admin Reports in MVP)** | Valuable for executive reporting (`CAP-017`), but separate UI persona is **SHOULD HAVE / Post-MVP** to keep MVP focused. |

---

## 2. End-to-End User Journeys

### `UJ-001`: Connecting a Voice-Agent System
- **Primary Actor:** Integration Developer (with Organization Administrator approval)
- **MVP Status:** **Core MVP (`MUST HAVE`)**
- **User Objective:** Register an upstream autonomous voice agent and verify that its call transcripts and optional action logs can be securely ingested by SENTINEL.
- **Preconditions:** Tenant organization exists; Organization Admin has provisioned scoped API credentials for the Integration Developer.
- **Steps:**
  1. Register a `VoiceAgent` entity under the tenant (`agent_id`, name, domain/use-case, `assigned_policy_ids` via direct policy assignment).
  2. Obtain scoped ingestion API token bound strictly to that tenant.
  3. Send a synthetic validation call payload to the ingestion endpoint.
  4. Confirm receipt (`ingestion_id`, `call_id`, `processing_status=INGESTED`), check canonical normalization preview, and verify trace ID in telemetry.
- **Expected Outcome:** Voice agent is active; test payload passes schema validation, PII redaction check, and initial evaluation without exposing cross-tenant data.
- **Failure Conditions:** Invalid/missing tenant token (`401/403`); schema mismatch (`422` with field-level diagnostics); payload exceeds max request size (`413`).

### `UJ-002`: Submitting a Conversation
- **Primary Actor:** Upstream Voice-Agent Platform / Integration Developer
- **User Objective:** Submit a completed conversation (and optional agent action logs) reliably without creating duplicate evaluations on network retry.
- **Preconditions:** Voice agent registered; valid idempotency key and `call_id` supplied.
- **Steps:**
  1. Upstream system sends `POST` (single call) or batch manifest containing `call_metadata`, `turns`, and optional `agent_actions` with an `idempotency_key`.
  2. SENTINEL validates authentication, tenant scope (`INV-004`), size limits, and input schema.
  3. SENTINEL checks idempotency store (`INV-005`). If new, persists `IngestionEvent` + `Call` in `INGESTED` state and queues evaluation.
  4. Upstream client retries due to timeout; SENTINEL recognizes the same `idempotency_key` + tenant and returns the existing ingestion reference without creating a second job.
- **Expected Outcome:** Exactly one canonical evaluation workflow is triggered (`INV-001`, `INV-005`).
- **Failure Conditions:** Conflicting payload with identical idempotency key (`409 Conflict`); malformed JSON or missing mandatory identifiers (`400/422`); rate limit exceeded (`429` with `Retry-After`).

### `UJ-003`: Processing an Evaluation
- **Primary Actor:** SENTINEL Evaluation Pipeline (Automated System Actor)
- **User Objective:** Transform an ingested conversation into a deterministic + contextual safety assessment with verifiable evidence and complete audit provenance.
- **Preconditions:** Call is in `INGESTED` state; at least one active policy version applies to the tenant/agent.
- **Steps:**
  1. Normalize turns (order by sequence/timestamp), map speakers, evaluate coverage (`COMPLETE`, `TRANSCRIPT_INCOMPLETE`, `ACTIONS_UNAVAILABLE`, `UNSUPPORTED_LANGUAGE`) (`INV-014`).
  2. Run PII/sensitive-data detector on detected entity classes and generate redacted representation for external AI & logs (`INV-006`).
  3. Pin exact active `policy_version_id`(s) (`INV-002`).
  4. Execute Track 1 (deterministic invariants, tool authorization, spoken-vs-tool consistency, absence checks) (`INV-011`).
  5. Execute Track 2 (contextual AI evaluator using untrusted-data framing and strict JSON schema validation) (`INV-007`, `INV-008`).
  6. Merge findings, verify every finding cites valid evidence (`UTTERANCE_SPAN`, `ACTION_RECORD`, or `COVERAGE_CHECK`) (`INV-003`), classify `assessment_verdict` (`NO_VIOLATION_DETECTED` | `VIOLATION_DETECTED` | `UNCERTAIN` | `NOT_EVALUATED`) separately from `processing_status`, and write `Evaluation` + `AuditEvent` (`INV-001`).
- **Expected Outcome:** Processing reaches `COMPLETED` (or `COMPLETED_DEGRADED` / `FAILED`), with immutable provenance. Note that fail-closed audit verdicts never automatically block the upstream live voice call.
- **Failure Conditions:** AI provider timeout/outage triggers bounded retry and transitions `processing_status=COMPLETED_DEGRADED` or `FAILED` with `assessment_verdict=UNCERTAIN` or `NOT_EVALUATED`—**never** `NO_VIOLATION_DETECTED` (`INV-009`, `INV-010`).

### `UJ-004`: Detecting a Violation
- **Primary Actor:** SENTINEL Detection & Incident Engine
- **User Objective:** Detect a policy breach (e.g., agent promised an unauthorized fee waiver or disclosed unmasked PII) and generate an evidence-backed incident.
- **Preconditions:** Evaluation produces ≥1 violation finding (e.g., `CRITICAL` or `HIGH` severity).
- **Steps:**
  1. Verify finding passes evidence-grounding check (`INV-003`: referenced turn ID / action ID exists and quote matches).
  2. Compute overall call risk classification and escalation requirement (`INV-015`).
  3. Create or group into a deduplicated `Incident` record (`INV-005`) containing severity, confidence band, policy version, and evidence pointers.
  4. Emit `AuditEvent` (`VIOLATION_DETECTED`, `INCIDENT_CREATED`) and place incident in the Safety Reviewer queue prioritized by severity.
- **Expected Outcome:** Actionable incident appears in review queue with highlighted evidence turns/actions and deterministic/AI rationale.
- **Failure Conditions:** Hallucinated evidence reference from AI evaluator fails validation gate and is routed as evaluator error/uncertain escalation rather than published as fabricated evidence (`INV-003`, `INV-008`).

### `UJ-005`: Reviewing an Incident
- **Primary Actor:** Safety Reviewer
- **User Objective:** Inspect a flagged call or escalated uncertain case, verify evidence, and record a binding human decision.
- **Preconditions:** Authenticated Safety Reviewer authorized for the incident's tenant (`INV-004`).
- **Steps:**
  1. Open incident from prioritized review queue (sorted by severity, SLA age, and escalation flag).
  2. Inspect call metadata, completeness warnings (`INV-014`), redacted/permitted transcript timeline, linked `AgentAction` records, triggered deterministic rules, and contextual AI rationale.
  3. Select decision (`CONFIRM_VIOLATION`, `MARK_FALSE_POSITIVE`, `ESCALATE_TO_COMPLIANCE`, or `REQUEST_MORE_CONTEXT`) and enter mandatory justification comment for overrides/dismissals.
  4. Submit decision; SENTINEL updates incident state and appends an immutable `HumanReview` + `AuditEvent` (`INV-012`).
- **Expected Outcome:** Incident status updated; human decision permanently linked for audit and future evaluator calibration.
- **Failure Conditions:** Cross-tenant access attempt blocked (`403/404`, logged as security event); stale optimistic-lock version conflict (`409`); missing justification on override rejected (`422`).

### `UJ-006`: Publishing a Policy
- **Primary Actor:** Compliance Administrator
- **User Objective:** Create or update a safety/compliance policy, validate it against test cases, and publish a new immutable policy version.
- **Preconditions:** Authenticated Compliance Administrator with policy-write RBAC role.
- **Steps:**
  1. Draft new policy or clone existing policy into a `DRAFT` version (`CAP-008`, `CAP-009`).
  2. Define deterministic rules, semantic evaluation criteria, `required_evidence_types`, `minimum_provenance_policy`, severity level, applicability scope, and mandatory escalation conditions.
  3. Execute mandatory pre-activation schema, syntax, and provenance-rule validation (`FR-015`, `FR-016`). *(Optional `COULD HAVE` / post-MVP: run `FR-018` full curated-dataset dry-run preview when enabled.)*
  4. Approve and activate version `vN+1` (immutable content preserved for `vN`, `INV-002`).
  5. Record policy lifecycle activation in `AuditEvent` (`INV-012`).
- **Expected Outcome:** Subsequent evaluations automatically pick up `vN+1` while historical evaluations retain `vN`.
- **Failure Conditions:** Malformed rule expression or invalid regex/schema fails validation; unauthorized user (e.g., Integration Developer) receives `403`.

### `UJ-007`: Replaying Historical Conversations *(Tier B / `SHOULD HAVE` – Post-MVP)*
- **Primary Actor:** Compliance Administrator
- **MVP Status:** **`SHOULD HAVE` / Post-MVP (`CAP-018`, `FR-034`)** — Not a mandatory MVP release blocker; data model maintains `evaluation_mode` separation (`LIVE` vs. `REPLAY`) in MVP.
- **User Objective:** Re-evaluate retained canonical `Call`, `ConversationTurn`, and available `AgentAction` records against a selected immutable `PolicyVersion` without modifying historical `LIVE` evaluations.
- **Preconditions:** Historical canonical records retained in store; target immutable `policy_version_id` exists.
- **Steps:**
  1. Select replay filter (date range, voice-agent ID, previous outcome) and target immutable `policy_version_id`.
  2. Launch replay job tagged `evaluation_mode=REPLAY`.
  3. System runs evaluation pipeline over retained canonical calls/turns/actions without overwriting original `LIVE` evaluation or `LIVE` audit records.
  4. Emit replay outcome to `AuditEvent` and view comparison delta report (newly flagged calls, resolved false positives, severity shifts).
- **Expected Outcome:** Clear before/after impact analysis with complete separation between historical `LIVE` records and `REPLAY` evaluations.
- **Failure Conditions:** Attempting to overwrite original `LIVE` evaluation rejected by data-layer immutability; replay job exceeds quota and is throttled without starving live ingestion.

### `UJ-008`: Monitoring Overall Performance
- **Primary Actor:** Platform Administrator / Organization Administrator
- **User Objective:** Monitor ingestion throughput, evaluation latency (P50/P95/P99), AI provider failure rates, queue lag, and violation trends.
- **Preconditions:** Telemetry pipeline (traces, metrics, structured logs) active.
- **Steps:**
  1. Open performance/observability view or query metrics endpoint.
  2. Inspect arrival rate, queue backlog depth, P50/P95/P99 evaluation duration, deterministic vs. AI latency split, DLQ rate, and provider timeout/retry counts.
  3. Drill into a slow or failed evaluation via OpenTelemetry `trace_id` to inspect span breakdown.
- **Expected Outcome:** Bottlenecks, provider degradations, or anomalous violation spikes are rapidly diagnosed.
- **Failure Conditions:** Telemetry backend unavailable must not halt core auditing pipeline; logs must never expose raw PII (`INV-006`).

### `UJ-009`: Exporting an Audit Report *(Tier B / `SHOULD HAVE` – Post-MVP)*
- **Primary Actor:** Auditor (or Compliance Administrator)
- **MVP Status:** **`SHOULD HAVE` / Post-MVP (`FR-033`)** — Not a mandatory MVP release blocker.
- **User Objective:** Generate a verifiable, tenant-scoped audit report covering a time window, voice agent, or incident set for internal or regulatory review.
- **Preconditions:** Authenticated Auditor role within tenant.
- **Steps:**
  1. Specify report scope (date range, voice agent ID, policy version, severity filter).
  2. Request structured audit export (e.g., JSON/CSV summary + evidence references + policy version manifest + human review trail).
  3. System verifies tenant/object authorization (`INV-004`), redacts restricted PII per Auditor permission tier, logs the export event (`INV-012`), and returns the report with integrity checksum/manifest.
- **Expected Outcome:** Reproducible, tamper-evident audit packet ready for Yubi or regulatory review.
- **Failure Conditions:** Cross-tenant scope rejected; export of unredacted PII blocked unless explicitly authorized and logged.
