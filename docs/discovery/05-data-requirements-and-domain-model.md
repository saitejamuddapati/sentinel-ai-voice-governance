# 05 – Data Requirements and Conceptual Domain Model

**Document Purpose:** Define SENTINEL's input data contracts, modality assessment, evidence-verification vs. PII-minimization design, and 17 conceptual domain entities with resolved relationships (no physical SQL tables or migrations in Phase 0/0.1).

---

## 1. Input Modality Assessment & Recommendation

| Input Modality | Assessment | MVP Decision | Rationale |
| :--- | :--- | :--- | :--- |
| **1. Completed-Call Transcripts** | Structured turns emitted post-call with metadata. | **MUST HAVE (Primary MVP)** | Directly supports post-call invariant & safety auditing without ASR/telephony coupling. |
| **2. Agent Action & Tool-Call Events** | Structured logs of backend APIs/tools invoked by the voice agent. | **MUST HAVE (Optional Upstream / Graceful Fallback)** | Crucial for unauthorized action & tool-vs-speech verification; gracefully sets `ACTIONS_UNAVAILABLE` if omitted upstream (`OQ-004`). |
| **3. Incremental Transcript Events** | Turn-by-turn streaming events mid-call. | **DEFERRED (Post-MVP)** | Awaits `OQ-002`/`OQ-003` clarity; canonical `sequence_number` model stays streaming-ready. |
| **4. Raw Audio Streams / Files** | Telephony WAV/PCM/Opus audio. | **DEFERRED / OUT OF MVP SCOPE** | ASR/TTS media pipelines are outside core safety auditing (`OQ-001`). |

---

## 2. Input Data Field Investigation (Mandatory vs. Optional vs. Unknown)

| Group | Mandatory Fields | Optional Fields (Graceful Degradation) | Unknown Upstream Availability |
| :--- | :--- | :--- | :--- |
| **A. Call** | `external_call_id` (`call_id`), `tenant_id` (from verified auth context), `voice_agent_id` | `call_start_time`, `call_end_time`, `call_status`, `language`, `call_source`, `metadata` (must be PII-scanned) | Customer tier, campaign/workflow taxonomy (`OQ-006`, `OQ-014`) |
| **B. Turn** | `call_id`, `speaker`, `sequence_number` (or deterministic array index), `content` | `turn_id` (derived deterministically if absent), `timestamp`, `message_type` (`SPEECH`, `DTMF`, `BARGE_IN`, `SYSTEM_EVENT`), `source_info` | Upstream ASR word/turn confidence scores (`OQ-001`) |
| **C. Agent Action** *(block optional)* | When action object present: `action_id`, `call_id`, `tool_name` | `agent_id`, `requested_action`, `arguments` (PII-scanned), `authorization_context`, `action_result`, `execution_timestamp` | Whether upstream platforms expose `authorization_context` (`OQ-004`) |

---

## 3. Evidence Verification vs. PII Minimization Design

A subtle architectural tension exists between **`INV-003` (Evidence Verification)** and **`INV-006` (PII Minimization)**:
- **How Evidence Is Verified Without Leaking Raw PII:**
  1. During normalization & PII protection, SENTINEL produces **canonical text** (kept in access-controlled storage or processed ephemerally in-memory with a SHA-256 `content_hash`) and **redacted text** (`redacted_content`, e.g., `"Your PAN is [REDACTED_PAN_1]"`), recording an internal deterministic offset map between canonical spans and redacted tokens.
  2. **Track 2 (Contextual AI)** receives *only* `redacted_content` and emits `EvidenceReference` citations against `redacted_content` (`turn_id`, `char_start`, `char_end`, `quoted_excerpt`).
  3. **Track 1 (Deterministic Rules)** verifies rule matches against canonical offsets and projects evidence excerpts into **redacted display excerpts** (`[REDACTED_PAN_1]`) for default incident/audit views (`FR-014`).
  4. **Absence-Based Violations** (e.g., missing mandatory AI disclosure) produce `EvidenceReference` records with `evidence_type = COVERAGE_CHECK`, recording `checked_turn_range` (e.g., `seq 1..24`), `checked_speaker_role = AGENT`, and `check_summary` (`"Mandatory AI identity disclosure absent across all 12 AGENT turns"`).

---

## 4. Conceptual Domain Model (17 Entities — Orphan References Resolved)

> **Resolution Note:** The earlier orphan reference `VoiceAgent.default_policy_bundle_id` → `PolicyBundle` has been eliminated in favor of a **direct many-to-many assignment** between `VoiceAgent` and `Policy` (`VOICE_AGENT }o--o{ POLICY : governed_by`). No separate `PolicyBundle` entity is needed for MVP simplicity.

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

### Entity Catalogue (17 Entities)

| # | Entity | Purpose | Key Conceptual Attributes | Relationships | Security & Lifecycle |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Organization (Tenant)** | Multi-tenant isolation root. | `tenant_id`, `name`, `status`, `retention_policy_days`, `pii_masking_profile` | Owns Users, VoiceAgents, Policies, Calls, Incidents, AuditEvents. | Root scope on every query (`INV-004`). |
| 2 | **User** | Human or service principal. | `user_id`, `tenant_id`, `subject_identifier`, `identity_type`, `status` | Belongs to Organization; assigned Roles; creates Policies/Reviews. | No plaintext secrets; tenant-scoped tokens. |
| 3 | **Role** | Named RBAC permission set. | `role_id`, `name`, `permissions` | Assigned to Users. | Least-privilege separation of duties. |
| 4 | **Voice Agent** | Audited upstream voice bot registry entry. | `voice_agent_id`, `tenant_id`, `name`, `domain`, `assigned_policy_ids`, `status` | Belongs to Organization; governed by Policies; conducts Calls. | Direct `assigned_policy_ids` replaces orphan bundle ID. |
| 5 | **Ingestion Event** | Immutable receipt & deduplication record. | `ingestion_id`, `tenant_id`, `idempotency_key`, `payload_sha256`, `source_mode`, `ingestion_status` (`ACCEPTED`/`DUPLICATE`/`REJECTED`/`QUARANTINED_DLQ`), `received_at` | Belongs to Organization; links to Call. | Enforces `INV-005` deduplication. |
| 6 | **Call** | Canonical conversation record. | `call_id`, `tenant_id`, `voice_agent_id`, `external_call_id`, `start_time`, `end_time`, `call_status`, `language`, `processing_status`, `coverage_status`, `coverage_flags` | Has Turns, Actions, IngestionEvents, Evaluations. | Enforces `INV-001` & `INV-014` (`TRANSCRIPT_INCOMPLETE` separate from `ACTIONS_UNAVAILABLE`). |
| 7 | **Conversation Turn** | Normalized single utterance/event. | `turn_id`, `call_id`, `tenant_id`, `sequence_number`, `speaker_role`, `timestamp`, `message_type`, `redacted_content`, `pii_entities_detected`, `content_hash` | Belongs to Call; referenced by EvidenceReference. | Untrusted data (`INV-007`); PII-minimized (`INV-006`). |
| 8 | **Agent Action** | Tool invocation or backend action log. | `action_id`, `call_id`, `tenant_id`, `tool_name`, `requested_action`, `redacted_arguments`, `authorization_context`, `action_result`, `executed_at` | Belongs to Call; referenced by EvidenceReference. | Arguments scrubbed before external AI (`INV-006`). |
| 9 | **Policy** | Logical compliance/safety rule container. | `policy_id`, `tenant_id`, `code`, `title`, `category`, `owner_user_id`, `created_at` | Assigned to VoiceAgents; has PolicyVersions. | Edit restricted to ComplianceAdmin (`SEC-002`). |
| 10 | **Policy Version** | Immutable snapshot of rules & rubrics. | `policy_version_id`, `policy_id`, `version_number`, `lifecycle_status`, `deterministic_rules`, `semantic_rubric`, `severity_default`, `content_hash`, `published_at` | Linked to every Evaluation (`INV-002`). | Strictly immutable once `ACTIVE`. |
| 11 | **Evaluation** | Audit execution of a Call under pinned PolicyVersions. | `evaluation_id`, `call_id`, `tenant_id`, `policy_version_ids`, `evaluation_mode` (`LIVE`/`REPLAY`/`DRY_RUN`), `processing_status` (`EVALUATING`/`COMPLETED`/`COMPLETED_DEGRADED`/`FAILED`/`EVALUATION_INTEGRITY_ERROR`), `assessment_verdict` (`NO_VIOLATION_DETECTED`/`VIOLATION_DETECTED`/`UNCERTAIN`/`NOT_EVALUATED`), `coverage_status`, `overall_severity`, `confidence_band`, `calibration_status`, `detector_version`, `completed_at` | Links Call + PolicyVersions; owns ModelRuns, Findings, Incidents. | Separates processing state, verdict, and coverage cleanly; replay never mutates `LIVE` rows (`INV-017`). |
| 12 | **Model Run** | Provenance per AI detector call. | `model_run_id`, `evaluation_id`, `provider`, `model_name`, `prompt_template_version`, `input_tokens`, `output_tokens`, `latency_ms`, `schema_valid`, `outcome_status`, `error_code` | Belongs to Evaluation. | Zero raw PII stored (`INV-006`). |
| 13 | **Finding** | Detected rule/semantic breach or anomaly. | `finding_id`, `evaluation_id`, `policy_id`, `policy_version_id`, `detector_type` (`DETERMINISTIC`/`CONTEXTUAL_AI`), `rule_id`, `severity`, `confidence_band`, `rationale` | Belongs to Evaluation; requires ≥1 EvidenceReference (`INV-003`). | Track 1 critical findings non-overridable (`INV-011`). |
| 14 | **Evidence Reference** | Verifiable proof pointer for a Finding. | `evidence_id`, `finding_id`, `evidence_type` (`UTTERANCE_SPAN`/`ACTION_RECORD`/`COVERAGE_CHECK`), `turn_id`, `action_id`, `checked_turn_range`, `char_start`, `char_end`, `redacted_excerpt` | Belongs to Finding. | Supports both utterance/action citations and absence-based coverage checks (`INV-003`). |
| 15 | **Incident** | Actionable governance/escalation case. | `incident_id`, `tenant_id`, `call_id`, `evaluation_id`, `incident_status` (`OPEN`/`IN_REVIEW`/`CONFIRMED`/`FALSE_POSITIVE`/`ESCALATED`/`RESOLVED`), `severity`, `escalation_reason`, `assigned_reviewer_id`, `created_at`, `updated_at` | Linked to Evaluation/Call; has HumanReviews. | Deduplicated (`INV-005`); BOLA-protected (`SEC-003`). |
| 16 | **Human Review** | Formal reviewer decision on an Incident. | `review_id`, `incident_id`, `tenant_id`, `reviewer_user_id`, `verdict`, `comment`, `created_at` | Belongs to Incident. | Append-only; triggers `AuditEvent` (`INV-012`). |
| 17 | **Audit Event** | Immutable lifecycle ledger record. | `audit_event_id`, `tenant_id`, `trace_id`, `actor_id`, `actor_type`, `event_type`, `entity_type`, `entity_id`, `call_id`, `evaluation_id`, `policy_version_id`, `payload_summary`, `occurred_at` | Scoped to Organization. | App-level append-only in MVP (`INV-016`); hash-chain option in Tier B. |
