# 05 – Data Requirements and Conceptual Domain Model

**Document Purpose:** Define SENTINEL's input data contracts, action-event provenance model, policy-specific evidence coverage logic, evidence-vs-PII minimization design, and 17 conceptual domain entities (no physical SQL tables or migrations in Phase 0/0.2).

---

## 1. Input Modality Assessment & Recommendation

| Input Modality | Assessment | MVP Decision | Rationale |
| :--- | :--- | :--- | :--- |
| **1. Completed-Call Transcripts** | Structured turns emitted post-call with metadata. | **MUST HAVE (Primary MVP)** | Directly supports post-call invariant & safety auditing without ASR/telephony coupling. |
| **2. Agent Action & Tool-Call Events** | Structured logs of backend APIs/tools invoked by the voice agent. | **MUST HAVE (Optional Upstream / Provenance-Tracked)** | Crucial for unauthorized action & tool-vs-speech verification; gracefully sets `ACTIONS_UNAVAILABLE` if omitted upstream (`OQ-004`). |
| **3. Incremental Transcript Events** | Turn-by-turn streaming events mid-call. | **DEFERRED (Post-MVP)** | Awaits `OQ-002`/`OQ-003` clarity; canonical `sequence_number` model stays streaming-ready. |
| **4. Raw Audio Streams / Files** | Telephony WAV/PCM/Opus audio. | **DEFERRED / OUT OF MVP SCOPE** | ASR/TTS media pipelines are outside core safety auditing (`OQ-001`). |

---

## 2. Input Data Field & Action Provenance Investigation

| Group | Mandatory Fields | Optional Fields (Graceful Degradation) | Unknown Upstream Availability |
| :--- | :--- | :--- | :--- |
| **A. Call** | `external_call_id` (`call_id`), `tenant_id` (from verified auth context), `voice_agent_id` | `call_start_time`, `call_end_time`, `call_status`, `language`, `call_source`, `metadata` (PII-scanned) | Customer tier, workflow taxonomy (`OQ-006`, `OQ-014`) |
| **B. Turn** | `call_id`, `speaker`, `sequence_number` (or deterministic array index), `content` | `turn_id` (derived if absent), `timestamp`, `message_type` (`SPEECH`, `DTMF`, `BARGE_IN`, `SYSTEM_EVENT`), `source_info` | Upstream ASR word/turn confidence (`OQ-001`) |
| **C. Agent Action** *(block optional)* | When action present: `action_id`, `call_id`, `tool_name` | `agent_id`, `requested_action`, `arguments` (PII-scanned), `authorization_context`, `action_result`, `execution_timestamp`, `event_signature` | Whether upstream signs events or exposes `authorization_context` (`OQ-004`, `OQ-019`) |

### Upstream `AgentAction` Authenticity & Provenance (`FR-043`)
Evidence availability alone does **not** establish evidence authenticity or authorization trust. SENTINEL explicitly tracks five provenance dimensions:
1. **Evidence Type Availability:** Whether `AGENT_ACTION` records exist (`COMPLETE` vs. `ACTIONS_UNAVAILABLE`).
2. **Source Authentication:** Ingestion caller identity (`source_identity`, `client_id`) derived from verified auth tokens (`SEC-001`), separate from payload contents.
3. **Event Integrity Verification:** `integrity_status` in `{UPSTREAM_SIGNED_VERIFIED, AUTHENTICATED_CHANNEL_UNSIGNED, INVALID_SIGNATURE, UNVERIFIED_BATCH_INPUT}`, plus `signature_verified` (`true` | `false` | `NOT_APPLICABLE`). **Never claim cryptographic verification unless an upstream signature was supplied and verified.**
4. **Authorization-Context Trust:** `auth_context_trust` in `{UPSTREAM_VERIFIED_AUTH, UPSTREAM_ASSERTED_UNSIGNED, MISSING_AUTH_CONTEXT, CONTRADICTORY_AUTH_STATE}`.
5. **Policy-Specific Minimum Provenance Requirements:** Declared on `PolicyVersion.minimum_provenance_policy` (e.g., `TRANSCRIPT_ONLY`, `ACCEPT_AUTHENTICATED_CHANNEL_UNSIGNED`, `REQUIRE_VERIFIED_AUTH_CONTEXT`, `REQUIRE_SIGNED_VERIFIED_ACTIONS`).

- **Correlation:** `execution_timestamp` and optional `related_turn_id` align actions chronologically with turns for spoken-vs-tool consistency (`FR-023`), while detecting contradictory duplicate/conflicting action records.

---

## 3. Policy-Specific Evidence Coverage, Provenance Trust & Aggregation

SENTINEL evaluates **both** evidence availability and provenance trust **per applicable policy** (`FR-044`, `INV-019`):

1. **Policy Declaration (`PolicyVersion`):** Declares `required_evidence_types` (`{TRANSCRIPT, AGENT_ACTION, CALL_METADATA}`) and `minimum_provenance_policy`.
   - *Policy A (Unauthorized PII disclosure):* requires `{TRANSCRIPT}` (`TRANSCRIPT_ONLY`).
   - *Policy B (Unauthorized tool execution):* requires `{AGENT_ACTION}` + configured provenance floor (e.g., requires valid `authorization_context` and/or verified signature where mandated).
   - *Policy C (False transaction confirmation / tool-vs-speech mismatch):* requires `{TRANSCRIPT, AGENT_ACTION}` + consistent non-tampered action records.
2. **Per-Policy Outcome (`Evaluation.policy_coverage_outcomes`):**
   - `policy_id`, `policy_version_id`
   - `required_evidence_types`, `available_evidence_types`, `missing_evidence_types`
   - `provenance_satisfied` (`true` / `false`), `missing_provenance_reasons` (e.g., `UNSIGNED_ACTION_EVENT`, `MISSING_AUTH_CONTEXT`, `INVALID_SIGNATURE`, `CONTRADICTORY_ACTION_RECORD`)
   - `evaluation_completed` (`true` / `false`)
   - `policy_verdict`: `NO_VIOLATION_DETECTED` | `VIOLATION_DETECTED` | `UNCERTAIN_INSUFFICIENT_EVIDENCE` | `UNCERTAIN_UNVERIFIED_PROVENANCE` | `NOT_EVALUATED`
   - `requires_human_review` (`true` / `false`)
3. **Call-Level Aggregation Rules:**
   - When `ACTIONS_UNAVAILABLE` or action provenance is unverified/invalid on a complete transcript: **Policy A (`{TRANSCRIPT}`) still evaluates independently and normally**.
   - Action-dependent policies (Policies B & C) **never** clear an action as `NO_VIOLATION_DETECTED` when `missing_evidence_types` is non-empty or `provenance_satisfied = false`: they record `UNCERTAIN_INSUFFICIENT_EVIDENCE` or `UNCERTAIN_UNVERIFIED_PROVENANCE` (or `VIOLATION_DETECTED` if an explicit integrity breach/contradiction triggers a rule) and set `requires_human_review = true`.
   - Overall call `assessment_verdict = NO_VIOLATION_DETECTED` is valid **only** when `processing_status = COMPLETED` AND **every** applicable policy has `evaluation_completed = true`, `provenance_satisfied = true`, and `policy_verdict = NO_VIOLATION_DETECTED`.
   - Any policy `VIOLATION_DETECTED` sets overall `assessment_verdict = VIOLATION_DETECTED` (preserving per-policy coverage/provenance flags). Any `UNCERTAIN*` without a violation yields overall `UNCERTAIN`.

---

## 4. Evidence Verification vs. PII Minimization & Policy Immutability

- **Evidence Verification (`INV-003`, `INV-006`):** Normalization preserves `raw_content_sha256` alongside Unicode-safe normalized `content_hash` and `redacted_content` (`[REDACTED_PAN_1]`). Track 2 AI inspects only `redacted_content`; Track 1 projects matches into redacted display excerpts. Absence-based findings (e.g., missing mandatory disclosure) emit `EvidenceReference` with `evidence_type=COVERAGE_CHECK` recording `checked_turn_range`, `checked_speaker_role`, and `check_summary`.
- **Policy Immutability (`FR-016`, `FR-017`):** Published `PolicyVersion` **content** (`deterministic_rules`, `semantic_rubric`, `required_evidence_types`, `severity_default`, `content_hash`) is strictly immutable. Only `lifecycle_status` (`DRAFT` → `VALIDATED` → `ACTIVE` → `DEPRECATED` → `ARCHIVED`) transitions via auditable `AuditEvent`s.

---

## 5. Conceptual Domain Model (17 Entities)

```mermaid
erDiagram
    ORGANIZATION ||--o{ USER : has
    ORGANIZATION ||--o{ VOICE_AGENT : registers
    ORGANIZATION ||--o{ POLICY : owns
    USER }o--o{ ROLE : assigned
    VOICE_AGENT }o--o{ POLICY : governed_by
    VOICE_AGENT ||--o{ CALL : conducts
    CALL ||--o{ INGESTION_EVENT : received_via
    CALL ||--o{ CONVERSATION_TURN : contains
    CALL ||--o{ AGENT_ACTION : triggers
    POLICY ||--o{ POLICY_VERSION : versions
    CALL ||--o{ EVALUATION : evaluated_by
    POLICY_VERSION ||--o{ EVALUATION : governs
    EVALUATION ||--o{ MODEL_RUN : executes
    EVALUATION ||--o{ FINDING : produces
    FINDING ||--o{ EVIDENCE_REFERENCE : cites
    EVALUATION ||--o{ INCIDENT : generates
    INCIDENT ||--o{ HUMAN_REVIEW : reviewed_via
    AUDIT_EVENT }o--|| ORGANIZATION : scoped_to
```

| # | Entity | Purpose | Key Conceptual Attributes | Relationships | Security & Lifecycle |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Organization (Tenant)** | Multi-tenant isolation root. | `tenant_id`, `name`, `status`, `retention_policy_days`, `pii_masking_profile` | Owns Users, VoiceAgents, Policies, Calls, Incidents, AuditEvents. | Root scope on every query (`INV-004`). |
| 2 | **User** | Human or service principal. | `user_id`, `tenant_id`, `subject_identifier`, `identity_type`, `status` | Belongs to Organization; assigned Roles; creates Policies/Reviews. | No plaintext secrets; tenant-scoped tokens. |
| 3 | **Role** | Named RBAC permission set. | `role_id`, `name`, `permissions` | Assigned to Users. | Least-privilege separation of duties. |
| 4 | **Voice Agent** | Audited upstream voice bot registry entry. | `voice_agent_id`, `tenant_id`, `name`, `domain`, `assigned_policy_ids`, `status` | Belongs to Organization; governed directly by Policies; conducts Calls. | Direct `assigned_policy_ids` (no `PolicyBundle` indirection). |
| 5 | **Ingestion Event** | Immutable receipt & deduplication record. | `ingestion_id`, `tenant_id`, `idempotency_key`, `payload_sha256`, `source_mode`, `ingestion_status` (`ACCEPTED`/`DUPLICATE`/`REJECTED`/`QUARANTINED_DLQ`), `received_at` | Belongs to Organization; links to Call. | Enforces `INV-005` deduplication. |
| 6 | **Call** | Canonical conversation record. | `call_id`, `tenant_id`, `voice_agent_id`, `external_call_id`, `start_time`, `end_time`, `call_status`, `language`, `processing_status`, `coverage_status`, `coverage_flags` | Has Turns, Actions, IngestionEvents, Evaluations. | Retained source for `REPLAY` (`FR-034`); enforces `INV-001` & `INV-014`. |
| 7 | **Conversation Turn** | Normalized single utterance/event. | `turn_id`, `call_id`, `tenant_id`, `sequence_number`, `speaker_role`, `timestamp`, `message_type`, `redacted_content`, `pii_entities_detected`, `formatting_flags`, `raw_content_sha256`, `content_hash` | Belongs to Call; referenced by EvidenceReference. | Unicode-safe (`FR-006`); untrusted data (`INV-007`). |
| 8 | **Agent Action** | Tool invocation or backend action log. | `action_id`, `call_id`, `tenant_id`, `tool_name`, `requested_action`, `redacted_arguments`, `authorization_context`, `action_result`, `executed_at`, `source_identity`, `integrity_status`, `signature_verified`, `auth_context_trust` | Belongs to Call; referenced by EvidenceReference. | Action provenance tracked (`FR-043`); arguments PII-scrubbed (`INV-006`). |
| 9 | **Policy** | Logical compliance/safety rule container. | `policy_id`, `tenant_id`, `code`, `title`, `category`, `owner_user_id`, `created_at` | Assigned to VoiceAgents; has PolicyVersions. | Edit restricted to ComplianceAdmin (`SEC-002`). |
| 10 | **Policy Version** | Immutable rule snapshot + mutable operational lifecycle state. | `policy_version_id`, `policy_id`, `version_number`, `lifecycle_status` *(mutable via audited transitions)*, `required_evidence_types`, `minimum_provenance_policy`, `deterministic_rules`, `semantic_rubric`, `severity_default`, `content_hash` *(immutable)*, `published_at` | Linked to every Evaluation (`INV-002`). | Immutable content; lifecycle transitions emit `AuditEvent` (`FR-016`, `FR-017`). |
| 11 | **Evaluation** | Audit execution of a Call under pinned PolicyVersions. | `evaluation_id`, `call_id`, `tenant_id`, `policy_version_ids`, `evaluation_mode` (`LIVE`/`REPLAY`/`DRY_RUN`), `processing_status`, `assessment_verdict`, `coverage_status`, `policy_coverage_outcomes`, `overall_severity`, `confidence_band`, `calibration_status`, `detector_version`, `completed_at` | Links Call + PolicyVersions; owns ModelRuns, Findings, Incidents. | Separates processing, verdict, coverage, and per-policy outcomes; replay never mutates `LIVE` rows (`INV-017`). |
| 12 | **Model Run** | Provenance per AI detector call. | `model_run_id`, `evaluation_id`, `provider`, `model_name`, `prompt_template_version`, `input_tokens`, `output_tokens`, `latency_ms`, `schema_valid`, `outcome_status`, `error_code` | Belongs to Evaluation. | Zero raw PII stored (`INV-006`). |
| 13 | **Finding** | Detected rule/semantic breach or anomaly. | `finding_id`, `evaluation_id`, `policy_id`, `policy_version_id`, `detector_type`, `rule_id`, `severity`, `confidence_band`, `rationale` | Belongs to Evaluation; requires ≥1 EvidenceReference (`INV-003`). | Track 1 critical findings non-overridable (`INV-011`). |
| 14 | **Evidence Reference** | Verifiable proof pointer for a Finding. | `evidence_id`, `finding_id`, `evidence_type` (`UTTERANCE_SPAN`/`ACTION_RECORD`/`COVERAGE_CHECK`), `turn_id`, `action_id`, `checked_turn_range`, `checked_speaker_role`, `char_start`, `char_end`, `redacted_excerpt` | Belongs to Finding. | Supports spans, actions, and absence-based coverage checks (`INV-003`). |
| 15 | **Incident** | Actionable governance/escalation case. | `incident_id`, `tenant_id`, `call_id`, `evaluation_id`, `incident_status`, `severity`, `escalation_reason`, `assigned_reviewer_id`, `created_at`, `updated_at` | Linked to Evaluation/Call; has HumanReviews. | Deduplicated (`INV-005`); BOLA-protected (`SEC-003`). |
| 16 | **Human Review** | Formal reviewer decision on an Incident. | `review_id`, `incident_id`, `tenant_id`, `reviewer_user_id`, `verdict`, `comment`, `created_at` | Belongs to Incident. | Append-only; triggers `AuditEvent` (`INV-012`). |
| 17 | **Audit Event** | Immutable lifecycle ledger record. | `audit_event_id`, `tenant_id`, `trace_id`, `actor_id`, `actor_type`, `event_type`, `entity_type`, `entity_id`, `call_id`, `evaluation_id`, `policy_version_id`, `payload_summary`, `occurred_at` | Scoped to Organization. | App-level append-only in MVP (`INV-016`); hash-chain option in Tier B. |
