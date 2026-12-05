# 03 – Data Flow and Sequence Diagrams (FLOW 1 – FLOW 14)

**Document Purpose:** Document SENTINEL's end-to-end Data Flow Diagram and all 14 mandatory workflow sequence diagrams (`FLOW 1`–`FLOW 14`), specifying triggers, inputs, processing steps, components, state transitions, errors, results, and audit events.

---

## D. System Data Flow Diagram (Approach A — Redaction Before Persistence)

```mermaid
flowchart LR
    RAW["Raw Call Payload<br/>(Metadata, Turns, Optional Actions + Ed25519 Sig)"] -->|"1. Auth, Size/Schema Gate,<br/>Pre-Redact Ed25519 Verify, Keyed HMAC, Fail-Closed Redact"| ING["Ingestion & Pre-Persistence Gate"]
    ING -->|"2. Store ONLY Redacted Turns/Actions/Meta + Sig Metadata + Outbox<br/>(Discard raw payload & event_signature)"| DB_CALL[("Redacted Store & Outbox")]
    DB_CALL -->|"3. Worker Claim (SKIP LOCKED)"| COV["Turn Ordering, Coverage &<br/>Policy Provenance Evaluator"]
    COV -->|"4a. Canonical Redacted + Provenance"| T1["Track 1 Rules"]
    COV -->|"4b. Delimited Redacted + Rubrics"| T2["Track 2 AI (Per-Policy v1.1)"]
    T1 --> AGG["EvidenceVerifier & Coverage Aggregator"]
    T2 --> AGG
    AGG -->|"5. Verdict + Findings + Incidents + Audit"| DB_OUT[("Evaluations / Findings / Incidents / AuditEvents")]
```

---

## FLOW 1: New Conversation Ingestion (Pre-Redaction Ed25519 Verify + Fail-Closed Approach A)
- **Trigger:** Upstream platform calls `POST /api/v1/calls/ingest` with valid API key.
- **Input:** Call metadata, raw turns, optional `agent_actions` (with optional Ed25519 `event_signature`), `Idempotency-Key` header (and/or body `idempotency_key`).
- **Steps & Components:** `IdentityAccess` verifies API key & extracts `tenant_id`, `tenant_slug` (`organizations.slug`), `source_auth_mode`, and `source_identity`; resolves registered `VoiceAgent` (`voice_agent_id`, `external_agent_key`) → `SchemaValidator` checks 500-turn/1MB/JSON depth caps, strict UTC `Z` `execution_timestamp` presence if signed, and `Idempotency-Key` consistency → **Idempotency & HMAC Keyring Check (`COR-016`)** verifies any existing `ingestion_events` row using `row.hash_key_id` across `ACTIVE`/`VERIFY_ONLY` keys (`422`/`500` fail-closed if retired/unavailable) → **Upstream-Reproducible Ed25519 Verifier (`COR-009`, `COR-014`, Preflight Items 1–3)** extracts raw `AgentAction` in memory, validates `canonical_payload_version == "1.0"`, enforces clock skew (`+300s` future / `24h` live age window), constructs RFC 8785 (JCS) canonical bytes using provisioned identifiers (`tenant_slug`, `external_agent_key`, `external_call_id`, `event_nonce`, `execution_timestamp`, raw action—zero internal DB UUIDs required), queries `tenant_signing_keys` (`tenant_id` AND `(voice_agent_id IS NULL OR voice_agent_id = :va)` AND validity window), runs pre-insert replay lookup (checking candidate tokens across `ACTIVE`+`VERIFY_ONLY` `ID_TOKEN_KEYRING`), and sets provenance (`integrity_status`, `signature_key_id`, `signature_algorithm`, `canonical_payload_version`, `event_nonce`, `signature_verified_at`, `auth_context_trust`) → **Post-Verify >=128-Bit Identifier Tokenization & Fail-Closed Redactor (`COR-008`, `COR-015`, `COR-016`, Correction E)** discards raw `event_signature`, computes literal `raw_content_sha256` in memory and encrypts it via **AES-256-GCM** (`raw_content_sha256_enc`, `raw_content_sha256_nonce`, `raw_content_sha256_key_id` using `ACTIVE` `RAW_HASH_ENCRYPTION_KEY_ID`) + computes versioned keyed HMACs (`payload_hmac`, `raw_content_hmac`, `normalized_content_hmac` with `ACTIVE` `hash_key_id`), scans/tokenizes untrusted IDs (`external_call_id`, `external_turn_id`, `external_action_id` via `>=128-bit` `ID_TOKEN_KEYRING` `ext*_<keytag>_<32hex>`), checks `tool_name` catalog, normalizes NFC, redacts all text/JSON fields, computes `redacted_content_sha256`, and discards raw payload → `IngestionService` inserts redacted tables & `OutboxEvent(PENDING)` inside one ACID tx with **concurrency-safe `SQLSTATE 23505` savepoint handling**: if concurrent `uq_agent_actions_verified_nonce`/`uq_agent_actions_verified_ext_id` conflict hits, converts deterministically to `SIGNATURE_REPLAY_DETECTED` + `AuditEvent(ACTION_REPLAY_DETECTED)` (never unhandled `500`); if concurrent `ingestion_events` idempotency race hits, returns committed duplicate receipt (`200`) or `409` → returns `202 Accepted` (omitting pre-redaction hashes).
- **State Transition:** `Call.processing_status`: `None` → `INGESTED` (raw text and raw `event_signature` discarded from memory after tx; if redaction fails or times out, tx aborts fail-closed with zero raw persistence).
- **Errors:** `401` (invalid auth), `403` (missing scope), `413` (>500 turns/1MB), `422` (schema, depth cap, or `Idempotency-Key` mismatch), `500` (fail-closed `REDACTION_PIPELINE_FAILURE`).
- **Audit Events:** `CALL_INGESTED`.

```mermaid
sequenceDiagram
    participant Up as Upstream Agent
    participant Auth as Auth & Tenant Guard
    participant Sig as Pre-Redact Ed25519 Verifier
    participant Red as In-Memory Keyed-HMAC & PII Redactor
    participant Ing as Ingestion Service
    participant DB as PostgreSQL (ACID)
    Up->>Auth: POST /api/v1/calls/ingest (API Key + Idempotency-Key)
    Auth-->>Ing: Verified tenant_id (tenant_slug) + resolved VoiceAgent (external_agent_key)
    Ing->>Ing: Validate schema, UTC Z timestamp if signed, 500-turn/1MB/depth caps & Idempotency-Key
    Ing->>Sig: Raw AgentActions + (tenant_slug, external_agent_key, external_call_id) + event_signature
    Sig->>DB: Lookup scoped tenant_signing_keys + check nonce/candidate tokens (incl. skew window)
    Sig-->>Ing: integrity_status, sig metadata (discard raw event_signature)
    Ing->>Red: AES-256-GCM raw_content_sha256_enc -> Keyed HMACs -> >=128-bit ID_TOKEN_KEYRING -> Fail-closed redact ALL fields
    Ing->>DB: BEGIN TX: Insert Redacted Call/Turns/Actions (on SQLSTATE 23505 replay race -> savepoint SIGNATURE_REPLAY_DETECTED)
    DB-->>Ing: COMMIT OK (zero raw PII or raw event_signature persisted)
    Ing-->>Up: 202 Accepted (ingestion_id, call_id, processing_status=INGESTED)
```

---

## FLOW 2: Duplicate Conversation Ingestion (With HMAC Keyring Rotation Support)
- **Trigger:** Network retry resends `POST /api/v1/calls/ingest` with existing `(tenant_id, idempotency_key)`.
- **Input:** Same `idempotency_key` + raw payload verified via stored `row.hash_key_id`.
- **Steps & Components:** `IngestionService` queries `ingestion_events` by `(tenant_id, idempotency_key)`, reads `row.hash_key_id`, looks up the key in the versioned HMAC keyring (`ACTIVE` or `VERIFY_ONLY`), computes `payload_hmac` under `row.hash_key_id` (`422`/`500` fail-closed if retired/unavailable), and compares constant-time. If equal, records `AuditEvent(INGESTION_DUPLICATE_SUPPRESSED)` and returns `200`/`202` with existing `call_id` and `ingestion_id`. If digest differs, returns `409 Conflict`.
- **State Transition:** No new `Call`, `Evaluation`, `OutboxEvent`, `AgentAction`, or `Incident` created (`INV-005`, zero false replay alarm on legitimate retry).
- **Audit Events:** `INGESTION_DUPLICATE_SUPPRESSED` (or `INGESTION_IDEMPOTENCY_CONFLICT` / `HMAC_KEY_MISSING_FOR_RETRY`).

```mermaid
sequenceDiagram
    participant Up as Upstream Agent (Retry)
    participant Ing as Ingestion Service
    participant DB as PostgreSQL
    Up->>Ing: POST /api/v1/calls/ingest (same idempotency_key)
    Ing->>DB: Lookup (tenant_id, idempotency_key) -> read stored payload_hmac & hash_key_id
    Ing->>Ing: Resolve keyring[hash_key_id] (ACTIVE / VERIFY_ONLY) & compute payload_hmac
    alt Key missing / retired
        Ing-->>Up: 422 / 500 Fail-Closed (HASH_KEY_UNAVAILABLE) + AuditEvent
    else payload_hmac matches
        Ing->>DB: Append AuditEvent(INGESTION_DUPLICATE_SUPPRESSED)
        Ing-->>Up: 200 OK (existing call_id, duplicate=true)
    else payload_hmac differs
        Ing-->>Up: 409 Conflict (RFC 9457 Problem Details)
    end
```

---

## FLOW 3: Worker Turn Ordering, Coverage Classification & Action Provenance Evaluation
- **Trigger:** Worker claims `OutboxEvent` via `SKIP LOCKED`.
- **Input:** Already-redacted canonical `Call`, `ConversationTurn`s, and `AgentAction`s with pre-redaction persisted signature verification metadata (`integrity_status`, `signature_key_id`, `signature_algorithm`, `canonical_payload_version`, `signature_verified_at`) written in `FLOW 1`.
- **Steps & Components:** `ConversationProcessing` sorts redacted turns by `(sequence_number, timestamp)`, verifies sequence continuity, maps speaker roles, and classifies `coverage_status` (`COMPLETE`, `TRANSCRIPT_INCOMPLETE`, `ACTIONS_UNAVAILABLE`, `UNSUPPORTED_LANGUAGE`). `AgentActionProvenance` reads the persisted verification metadata and `redacted_authorization_context` (**never attempting to re-verify discarded raw `event_signature`s**), runs cross-action contradiction checks, and prepares action provenance status for per-policy `minimum_provenance_policy` enforcement (`FR-043`, `COR-009`).
- **State Transition:** `Call.processing_status`: `INGESTED` → `NORMALIZED`.
- **Errors:** DB persistence error triggers worker retry; malformed unrecoverable payload after retries moves to `QUARANTINED_DLQ`.
- **Audit Events:** `CALL_NORMALIZED`.

```mermaid
sequenceDiagram
    participant W as Worker
    participant DB as PostgreSQL
    participant Cov as Turn Ordering & Coverage
    participant Prov as Action Provenance Evaluator
    W->>DB: Claim OutboxEvent (FOR UPDATE SKIP LOCKED) & load redacted turns/actions + sig metadata
    W->>Cov: Order turns, map speakers, classify coverage_status (COMPLETE / TRANSCRIPT_INCOMPLETE / ACTIONS_UNAVAILABLE)
    Cov-->>W: Ordered canonical redacted turns + coverage_status
    W->>Prov: Evaluate persisted integrity_status, redacted_authorization_context & contradictions (no raw sig re-verify)
    Prov-->>W: Final action provenance report (auth_context_trust updated on contradictions)
    W->>DB: Update Call(NORMALIZED), AgentAction provenance, AuditEvent(CALL_NORMALIZED)
```

---

## FLOW 4: Deterministic Evaluation (Track 1)
- **Trigger:** `Evaluation` begins (`EVALUATING`) with pinned `ACTIVE` `PolicyVersion`s (`INV-002`).
- **Input:** Normalized turns, `AgentAction`s + provenance, applicable `PolicyVersion`s.
- **Steps & Components:** `DeterministicEngine` checks per-policy `required_evidence_types` & `minimum_provenance_policy`. For satisfied policies, executes compiled safe operators (`PHRASE_MATCH`, bounded `REGEX_MATCH`, `REQUIRED_DISCLOSURE`/`ABSENCE_CHECK`, `TOOL_ALLOWLIST`, `TOOL_PARAMETER_CONSTRAINT`, `TOOL_RESULT_CONSISTENCY`, `SEQUENCE_CONDITION`). Emits `Finding`s (`non_overridable` flag on critical breaches).
- **State Transition:** `Evaluation.processing_status`: `EVALUATING`.
- **Errors:** Regex timeout/unexpected operator error marks rule/evaluation `FAILED` (`NOT_EVALUATED`).
- **Audit Events:** Recorded inside evaluation completion `AuditEvent`.

```mermaid
sequenceDiagram
    participant Orch as Eval Orchestrator
    participant Pol as Policy Registry
    participant T1 as Track 1 Deterministic Engine
    Orch->>Pol: Load ACTIVE PolicyVersions for voice_agent_id
    Pol-->>Orch: Immutable PolicyVersions + content_hashes
    Orch->>T1: Evaluate configured deterministic operators over satisfied policies
    T1-->>Orch: Track 1 Findings (with non_overridable flags) + CoverageCheck Evidence
```

---

## FLOW 5: Contextual AI Evaluation (Track 2 — Per-Policy Output v1.1)
- **Trigger:** Applicable policies include `semantic_criteria` and Track 2 is enabled.
- **Input:** Redacted turns (`redacted_content`), redacted action summaries, expected semantic policy list (`policy_code`, `semantic_criteria`), token budgets.
- **Steps & Components:** `ContextualAIEvaluator` wraps redacted data inside `<untrusted_conversation_data>` delimiters (`INV-007`), calls `AIProviderPort` (read-only, zero tools `INV-013`), records `ModelRun` (provider, model, tokens, latency), and validates response against `evaluation-output-schema.json` v1.1 (`INV-008`), verifying every expected semantic `policy_code` has exactly one `PolicyEvaluationResult` (`NO_VIOLATION_DETECTED` | `VIOLATION_DETECTED` | `UNCERTAIN` | `NOT_EVALUATED`) with zero duplicates or missing policies.
- **State Transition:** Validated per-policy results pass to `EvidenceVerifier` & `PolicyCoverageAggregator` (Track 2 never decides final call verdict). Missing policy results are marked `NOT_EVALUATED` or trigger bounded repair/failure.
- **Errors:** Timeout/429/5xx triggers `FLOW 8`.
- **Audit Events:** `MODEL_RUN_RECORDED`.

```mermaid
sequenceDiagram
    participant Orch as Eval Orchestrator
    participant T2 as Track 2 Evaluator
    participant Port as AIProviderPort
    participant Gate as Schema v1.1 & Policy-Set Gate
    Orch->>T2: Redacted Turns + Expected Semantic Policies (policy_code, semantic_criteria)
    T2->>T2: Build delimited untrusted prompt + check token cap
    T2->>Port: Invoke AI model (read-only, zero tools)
    Port-->>T2: Raw JSON response + token/latency telemetry
    T2->>Gate: Validate evaluation-output-schema.json v1.1 + exact expected policy_code coverage
    Gate-->>Orch: Per-Policy Track 2 Outcomes + Candidate Findings + ModelRun
```

---

## FLOW 6: Policy-Specific Evidence Verification
- **Trigger:** Track 1 & Track 2 produce candidate `Finding`s.
- **Input:** Candidate `Finding`s, canonical redacted turns/actions, checked coverage ranges.
- **Steps & Components:** `EvidenceVerifier` validates every finding (`INV-003`, `COR-013`): `UTTERANCE_SPAN` (verifies `turn_id` exists & `redacted_excerpt` matches `redacted_content[char_start:char_end]`), `ACTION_RECORD` (verifies `action_id` exists & replaces/verifies `action_summary` from canonical `agent_actions`), and `COVERAGE_CHECK` (independently verifies `checked_turn_range`, `checked_speaker_role`, and attaches/verifies authoritative backend `check_summary`; LLM never independently certifies coverage). Any Track 2 finding with fabricated or unverified citation fails verification and escalates evaluation (`FAILED` / `NOT_EVALUATED`).
- **State Transition:** Validated `Finding` + `EvidenceReference` persisted; fabricated citations blocked.
- **Audit Events:** `EVIDENCE_VERIFICATION_FAILED` if hallucinated citation rejected.

```mermaid
sequenceDiagram
    participant Orch as Eval Orchestrator
    participant EV as EvidenceVerifier
    participant Store as Canonical Redacted Store
    Orch->>EV: Candidate Findings (Track 1 + Track 2)
    EV->>Store: Verify turn_id/action_id & substring/coverage_range
    alt All evidence verified
        EV-->>Orch: Verified Findings + EvidenceReferences
    else Track 2 fabricated citation
        EV-->>Orch: Reject finding -> Evaluation FAILED (NOT_EVALUATED) + Escalate
    end
```

---

## FLOW 7: Policy Aggregation and Final Verdict
- **Trigger:** Track 1, Track 2, and `EvidenceVerifier` complete.
- **Input:** Per-policy `required_evidence_types`, `minimum_provenance_policy`, provenance statuses, verified findings, `coverage_status`.
- **Steps & Components:** `PolicyCoverageAggregator` computes per-policy `PolicyCoverageOutcome` (`INV-019`)—allowing transcript-only policies to complete even under `ACTIONS_UNAVAILABLE`, while marking unmet action/provenance policies `UNCERTAIN_INSUFFICIENT_EVIDENCE` / `UNCERTAIN_UNVERIFIED_PROVENANCE`. `RiskClassifier` computes overall `assessment_verdict` (`NO_VIOLATION_DETECTED` | `VIOLATION_DETECTED` | `UNCERTAIN` | `NOT_EVALUATED`), `overall_severity`, and ordinal `confidence_band` (`UNCALIBRATED`). Persists `Evaluation` + `AuditEvent`.
- **State Transition:** `Call.processing_status` → `COMPLETED` (or `COMPLETED_DEGRADED`).
- **Audit Events:** `EVALUATION_COMPLETED`.

```mermaid
sequenceDiagram
    participant Orch as Eval Orchestrator
    participant Agg as PolicyCoverageAggregator
    participant Risk as RiskClassifier
    participant DB as PostgreSQL
    Orch->>Agg: Per-policy requirements + available evidence/provenance + findings
    Agg-->>Risk: policy_coverage_outcomes[] (transcript-only OK; missing action/provenance UNCERTAIN)
    Risk->>Risk: Derive overall verdict + Severity + Uncalibrated Confidence
    Risk->>DB: Persist Evaluation, Findings, PolicyCoverage, AuditEvent(EVALUATION_COMPLETED)
```

---

## FLOW 8: AI Provider Timeout and Degraded Evaluation
- **Trigger:** External/local AI provider times out, returns `429`/`5xx`, or circuit breaker opens (`INV-010`).
- **Input:** In-progress evaluation with Track 1 results already computed.
- **Steps & Components:** `AIProviderPort` retries up to 2 times with jittered backoff; if exhausted, marks `ModelRun(PROVIDER_TIMEOUT/ERROR)`, preserves all Track 1 findings (`INV-011`), sets `processing_status=COMPLETED_DEGRADED`, sets `assessment_verdict = VIOLATION_DETECTED` (if Track 1 fired) else `UNCERTAIN` (never `NO_VIOLATION_DETECTED`), and sets `requires_human_review=true`.
- **State Transition:** `EVALUATING` → `COMPLETED_DEGRADED`; `assessment_verdict` → `UNCERTAIN` or `VIOLATION_DETECTED`.
- **Audit Events:** `EVALUATION_DEGRADED`.

```mermaid
sequenceDiagram
    participant T2 as Track 2 Evaluator
    participant LLM as External AI Provider
    participant Agg as Aggregator
    participant DB as PostgreSQL
    T2->>LLM: Request contextual evaluation
    LLM--xT2: Timeout / 429 / 503 (retries exhausted)
    T2-->>Agg: ProviderUnavailable (Track 1 findings preserved)
    Agg->>DB: Persist Evaluation(COMPLETED_DEGRADED, verdict=UNCERTAIN or VIOLATION_DETECTED) + AuditEvent
```

---

## FLOW 9: Incident Creation
- **Trigger:** `Evaluation` ends with `VIOLATION_DETECTED`, `UNCERTAIN`, `NOT_EVALUATED`, or `requires_human_review=true` (`INV-015`).
- **Input:** `Evaluation`, `Finding`s, `escalation_reason`.
- **Steps & Components:** `IncidentService` checks unique constraint on `(tenant_id, evaluation_id)` (`INV-005`). Creates single grouped `Incident(OPEN)` with `severity`, `escalation_reason`, and linked findings/evidence; emits `AuditEvent(INCIDENT_CREATED)`.
- **State Transition:** `Incident.incident_status`: `None` → `OPEN`.
- **Errors:** Duplicate call skipped idempotently (`INV-005`).
- **Audit Events:** `INCIDENT_CREATED`.

```mermaid
sequenceDiagram
    participant Agg as Aggregator
    participant Inc as Incident Service
    participant DB as PostgreSQL
    Agg->>Inc: Evaluation requires review (violation / uncertain / degraded)
    Inc->>DB: Check unique (tenant_id, evaluation_id) -> Insert Incident(OPEN) + AuditEvent(INCIDENT_CREATED)
    DB-->>Inc: incident_id
```

---

## FLOW 10: Human Review and Verdict Recording
- **Trigger:** Safety Reviewer submits `POST /api/v1/incidents/{incident_id}/reviews`.
- **Input:** Reviewer verdict (`CONFIRM`, `FALSE_POSITIVE`, `ESCALATE`, `NEEDS_INFO`), comment, optimistic-lock `version`.
- **Steps & Components:** `AuthGuard` verifies `SafetyReviewer` role + `tenant_id` ownership (`INV-004`). `HumanReviewService` validates mandatory comment on `FALSE_POSITIVE` overrides (`NFR-019`), validates state transition (`OPEN`/`IN_REVIEW` → `CONFIRMED`/`FALSE_POSITIVE`/`ESCALATED`), inserts immutable `HumanReview`, updates `Incident`, and appends `AuditEvent(HUMAN_REVIEW_SUBMITTED)` in one transaction (`INV-012`).
- **Errors:** `403`/`404` cross-tenant, `409` stale version, `422` missing override rationale.
- **Audit Events:** `HUMAN_REVIEW_SUBMITTED`, `INCIDENT_STATUS_CHANGED`.

```mermaid
sequenceDiagram
    participant Rev as Safety Reviewer UI
    participant Auth as RBAC & BOLA Guard
    participant HR as HumanReview Service
    participant DB as PostgreSQL
    Rev->>Auth: POST /api/v1/incidents/{id}/reviews
    Auth-->>HR: Verified SafetyReviewer + tenant_id
    HR->>DB: BEGIN TX: Verify tenant ownership & version -> Insert HumanReview -> Update Incident -> AuditEvent
    DB-->>HR: COMMIT OK
    HR-->>Rev: 201 Created (review_id, updated incident_status)
```

---

## FLOW 11: Policy Publication and Lifecycle Activation
- **Trigger:** Compliance Admin publishes a new policy version or transitions `lifecycle_status` (`FR-015`–`FR-017`).
- **Input:** Policy DSL payload (`policy-schema.json`) or `POST /api/v1/policy-versions/{policy_version_id}/lifecycle` (`target_status`, `rationale`).
- **Steps & Components:** `PolicyService` validates schema (`policy-schema.json`, including `anyOf` executability rule requiring `>=1` deterministic rule or `semantic_criteria`), explicitly materializes annotation defaults (`non_overridable=false`), checks safe operators, ReDoS bounds, `required_evidence_types`, `minimum_provenance_policy`, and `non_overridable` eligibility (`CRITICAL` deterministic rules only). Rule edits insert a **new immutable `PolicyVersion` (`version_number + 1`)** with SHA-256 `content_hash`. Lifecycle transitions call `/api/v1/policy-versions/{policy_version_id}/lifecycle`, rejecting empty unexecutable policies and updating only `lifecycle_status` (never overwriting content) while emitting `AuditEvent(POLICY_LIFECYCLE_TRANSITIONED)` (`INV-012`).
- **Audit Events:** `POLICY_VERSION_CREATED`, `POLICY_LIFECYCLE_TRANSITIONED`.

```mermaid
sequenceDiagram
    participant Adm as Compliance Admin
    participant Pol as Policy Service
    participant Val as Policy DSL Validator
    participant DB as PostgreSQL
    Adm->>Pol: POST /api/v1/policies/{policy_id}/versions (DSL JSON)
    Pol->>Val: Validate policy-schema.json + ReDoS + non_overridable rules
    Val-->>Pol: Valid + SHA-256 content_hash
    Pol->>DB: Insert immutable PolicyVersion(version_number+1, DRAFT) + AuditEvent
    Adm->>Pol: POST /api/v1/policy-versions/{policy_version_id}/lifecycle (target_status=ACTIVE)
    Pol->>DB: Update lifecycle_status=ACTIVE (content untouched) + AuditEvent(POLICY_LIFECYCLE_TRANSITIONED)
```

---

## FLOW 12: Historical Replay Architecture *(Tier B / Future Capability)*
- **Trigger:** Compliance Admin schedules a replay job for retained calls under target `policy_version_id` (`FR-034`).
- **Input:** Tenant filter (`voice_agent_id`, date range) + selected immutable `policy_version_id`.
- **Steps & Components:** `ReplayService` reads retained canonical `Call`, `ConversationTurn`, and available `AgentAction` records (never reading conversation content from `AuditEvent`), runs Track 1/2 under target `policy_version_id`, writes **new** `Evaluation(evaluation_mode=REPLAY)` rows (`LIVE` evaluations untouched `INV-017`), and logs `AuditEvent(HISTORICAL_REPLAY_EXECUTED)`.

```mermaid
sequenceDiagram
    participant Adm as Compliance Admin
    participant Rep as Replay Service (Tier B)
    participant Store as Canonical Store (Calls/Turns/Actions)
    participant Pol as Policy Registry
    participant DB as Eval & Audit Store
    Adm->>Rep: Trigger Replay(filter, target_policy_version_id)
    Rep->>Store: Read retained Call + Turns + available Actions
    Rep->>Pol: Load selected immutable PolicyVersion
    Rep->>DB: Write NEW Evaluation(mode=REPLAY) [LIVE untouched] + AuditEvent(HISTORICAL_REPLAY_EXECUTED)
```

---

## FLOW 13: Invalid or Unverified `AgentAction` Provenance
- **Trigger:** Worker evaluates an action-dependent policy (`POL-FSI-003`/`005`) against `AgentAction` records with missing signature (`AUTHENTICATED_CHANNEL_UNSIGNED`), `INVALID_SIGNATURE`, missing `authorization_context`, or contradictory action records.
- **Input:** `AgentAction` provenance metadata + `PolicyVersion.minimum_provenance_policy`.
- **Steps & Components:** `AgentActionProvenance` flags `integrity_status` & `auth_context_trust`. `PolicyCoverageAggregator` detects `provenance_satisfied=false`: action-dependent policies emit `UNCERTAIN_UNVERIFIED_PROVENANCE` (or `VIOLATION_DETECTED` on tamper/contradiction breach) + `requires_human_review=true`, while transcript-only policies still evaluate normally (`INV-019`).
- **Audit Events:** `ACTION_PROVENANCE_FAILURE` / `EVALUATION_COMPLETED`.

```mermaid
sequenceDiagram
    participant Prov as Action Provenance Verifier
    participant Agg as Coverage Aggregator
    participant Inc as Incident Service
    Prov-->>Agg: integrity_status=INVALID_SIGNATURE (or UNSIGNED / MISSING_AUTH / CONTRADICTORY)
    Agg->>Agg: Transcript-only policies evaluate normally; Action policies -> UNCERTAIN_UNVERIFIED_PROVENANCE
    Agg->>Inc: Create Incident(OPEN, escalation_reason=UNVERIFIED_ACTION_PROVENANCE) + AuditEvent
```

---

## FLOW 14: Cross-Tenant API Authorization Rejection
- **Trigger:** Authenticated user/client of Tenant A requests `GET /api/v1/incidents/{tenant_b_incident_id}` (or any resource owned by Tenant B).
- **Input:** Valid JWT/API key (`tenant_id = A`) + path `incident_id` owned by `B`.
- **Steps & Components:** `AuthGuard` extracts `tenant_id=A` from verified token; `IncidentRepository` executes `WHERE tenant_id = :A AND incident_id = :id` returning `None` (`404 Not Found` / `403 Forbidden` without leaking resource existence); `AuditService` records security `AuditEvent(CROSS_TENANT_ACCESS_DENIED)` (`INV-004`, `SEC-003`).

```mermaid
sequenceDiagram
    participant Att as Tenant A Principal
    participant Auth as Auth & Tenant Guard
    participant Repo as Tenant-Scoped Repository
    participant Aud as Audit Service
    Att->>Auth: GET /api/v1/incidents/{tenant_B_id} (Token tenant=A)
    Auth-->>Repo: Query with mandatory WHERE tenant_id = A
    Repo-->>Auth: 0 rows (Tenant B data never returned)
    Auth->>Aud: Append AuditEvent(CROSS_TENANT_ACCESS_DENIED)
    Auth-->>Att: 404 Not Found / 403 Forbidden
```
