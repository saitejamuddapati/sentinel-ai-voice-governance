# 04 – Module Boundaries and Interfaces (20 Business Modules)

**Document Purpose:** Define clean modular monolith package boundaries (`src/sentinel/`), strict dependency rules (no circular dependencies; no cross-module direct DB table access), public interfaces, domain objects, error conditions, test ownership, and MVP status for all 20 modules.

---

## 1. Proposed Source Tree (`src/sentinel/`)

```text
src/sentinel/
├── main.py                      # FastAPI ASGI composition root
├── worker.py                    # Background worker loop entrypoint
├── cli.py                       # One-command batch & benchmark CLI
├── shared/                      # Kernel primitives (TenantContext, RFC9457 errors, Result, Config)
├── identity_access/             # Module 1
├── tenant_management/           # Module 2
├── voice_agent_registry/        # Module 3
├── conversation_ingestion/      # Module 4
├── conversation_processing/     # Module 5
├── sensitive_data_protection/   # Module 6
├── agent_action_provenance/     # Module 7
├── policy_management/           # Module 8
├── deterministic_evaluation/    # Module 9
├── contextual_ai_evaluation/    # Module 10
├── evidence_verification/       # Module 11
├── policy_coverage_aggregation/ # Module 12
├── risk_classification/         # Module 13
├── incident_management/         # Module 14
├── human_review/                # Module 15
├── audit_events/                # Module 16
├── analytics/                   # Module 17
├── observability/               # Module 18
├── integration_adapters/        # Module 19
└── background_processing/       # Module 20
```

> **Boundary Enforcement Rule:** Module A may only call Module B through B's public `service.py` / `ports.py` interface and DTOs—**never** importing B's internal ORM models directly.

---

## 2. Complete 20-Module Catalogue

| # | Module | MVP? | Responsibility | Inputs / Outputs | Main Domain Objects | Dependencies | Public Interface | Error Conditions & Tests |
| :---: | :--- | :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `identity_access` | Yes | Authenticate JWTs & hashed API keys; resolve roles & scopes (`SEC-001`, `SEC-002`). | Header tokens → `AuthPrincipal(user_id, tenant_id, role, scopes)`. | `User`, `Role`, `ApiCredential` | `tenant_management`, `audit_events` | `authenticate()`, `authorize(role, scope)` | `UnauthorizedError` (401), `ForbiddenError` (403). Tests: `TEST-007`. |
| 2 | `tenant_management` | Yes | Manage `Organization` lifecycle, settings, quotas (`INV-004`). | Tenant creation/lookup → `Organization`. | `Organization` | `audit_events` | `get_tenant()`, `create_tenant()` | `TenantNotFoundError`, `TenantSuspendedError`. Tests: `TEST-002`, `TEST-007`. |
| 3 | `voice_agent_registry` | Yes | Register `VoiceAgent`s & direct `assigned_policy_ids`. | Agent metadata + policy IDs → `VoiceAgent`. | `VoiceAgent` | `tenant_management`, `policy_management`, `audit_events` | `register_agent()`, `get_assigned_policies()` | `AgentNotFoundError`, `CrossTenantError`. Tests: `TEST-002`. |
| 4 | `conversation_ingestion` | Yes | Validate ingestion requests, enforce `Idempotency-Key` (`422`), resolve retry dedup via `HASH_HMAC_KEYRING` (`hash_key_id`, `COR-016`), execute **upstream-reproducible pre-redaction Ed25519 verification** (`tenant_slug` + `external_agent_key` + `external_call_id` + `event_nonce` + UTC `Z` `execution_timestamp` in RFC 8785 JCS v1.0, scoped `tenant_signing_keys`, concurrency-safe `SQLSTATE 23505` savepoint replay conversion to `SIGNATURE_REPLAY_DETECTED`) before discarding `event_signature`, run post-verify identifier scan/`>=128-bit` tokenization (`ID_TOKEN_KEYRING`, `COR-015`) & catalog checks, compute keyed internal HMACs + fail-closed Approach A redaction (`COR-008`), persist redacted records + `OutboxEvent`. | Canonical DTO + `TenantContext` → `IngestionReceipt` (pre-redaction hashes omitted). | `IngestionEvent`, `Call` | `identity_access`, `voice_agent_registry`, `integration_adapters`, `sensitive_data_protection`, `agent_action_provenance`, `background_processing`, `audit_events` | `ingest_call()`, `ingest_batch()` | `PayloadTooLargeError` (413), `IdempotencyConflictError` (409), `HashKeyUnavailableError` (422/500), `ValidationError` (422), `RedactionPipelineError` (fail-closed abort). Tests: `TEST-002`–`004`. |
| 5 | `conversation_processing` | Yes | Unicode-safe normalization (`ZWJ`/`ZWNJ`/RTL preserved; C0/C1 stripped), turn sorting, speaker mapping, `TRANSCRIPT_INCOMPLETE` vs. `ACTIONS_UNAVAILABLE` (`FR-006`–`009`). | Raw or canonical `Call` + turns → `NormalizedConversation` / `CoverageReport`. | `ConversationTurn`, `CoverageReport` | `shared` (pure domain logic) | `normalize_call()`, `classify_coverage()` | `MalformedTurnError`, `EmptyTranscriptFlag`. Tests: `TEST-001`, `TEST-005`. |
| 6 | `sensitive_data_protection` | Yes | Fail-closed pre-persistence detection & redaction via `PiiDetectorPort` across turn content, metadata, `arguments`, `authorization_context`, `action_result`, & untrusted `external_*` identifiers via `>=128-bit` `ID_TOKEN_KEYRING` (`COR-008`, `COR-015`), AI egress, & logging (`FR-012`, `FR-013`). | In-memory text/JSON/identifiers (`<=8` depth) → `RedactedPayload` + `>=128-bit` keyed `ext*_<keytag>_<32hex>` tokens. | `PiiSpan`, `RedactionMap`, `HmacKeyring`, `IdTokenKeyring` | `shared` | `redact_conversation()`, `redact_json_object()`, `tokenize_identifier()`, `scrub_log_dict()` | `RedactionFailureError`, `IdentifierPiiRejectedError`, `HashKeyUnavailableError`. Tests: `TEST-001`, `TEST-007`. |
| 7 | `agent_action_provenance` | Yes | Upstream-reproducible Ed25519 verification (`tenant_slug`, `external_agent_key`, `external_call_id`, `event_nonce`, UTC `Z` `execution_timestamp`, raw action via RFC 8785 JCS v1.0 + `+300s`/`24h` skew window + agent-scoped `tenant_signing_keys` + multi-key token replay lookup + `SQLSTATE 23505` savepoint handling) & worker provenance/contradiction analysis (`UPSTREAM_SIGNED_VERIFIED`, `INVALID_SIGNATURE`, `SIGNATURE_UNVERIFIABLE`, `SIGNATURE_REPLAY_DETECTED`, `AUTHENTICATED_CHANNEL_UNSIGNED`, `UNVERIFIED_BATCH_INPUT`) (`FR-043`, `COR-014`). | Raw `AgentAction[]` + resolved org/agent/call context → sig metadata & replay status; persisted actions → `ActionProvenanceReport`. | `AgentAction`, `TenantSigningKey`, `ActionProvenanceReport` | `shared` | `verify_pre_redaction_signature()`, `check_replay()`, `handle_replay_conflict()`, `evaluate_action_provenance()` | `InvalidSignatureFlag`, `SignatureUnverifiableFlag`, `SignatureReplayError`, `ContradictoryActionFlag`. Tests: `TEST-001`, `TEST-002`, `TEST-006`. |
| 8 | `policy_management` | Yes | Validate Policy DSL (`policy-schema.json`: canonical fields, `anyOf` executability rule requiring `>=1` deterministic rule or `semantic_criteria`, explicit default materialization e.g. `non_overridable=false`), store immutable `PolicyVersion` (`content_hash`), transition `/api/v1/policy-versions/{policy_version_id}/lifecycle` (`FR-015`–`017`, `COR-012`). | DSL JSON/YAML → `Policy`, `PolicyVersion`. | `Policy`, `PolicyVersion` | `audit_events`, `identity_access` | `create_version()`, `transition_lifecycle()`, `list_active_for_agent()` | `PolicySchemaError`, `EmptyPolicyError` (422), `ReDoSUnsafeError`, `ImmutableMutationError`. Tests: `TEST-001`, `TEST-004`. |
| 9 | `deterministic_evaluation` | Yes | Compile & execute 11 safe deterministic operators on Track 1 honoring rule-level `non_overridable` (`CRITICAL` only, default `false`) (`FR-019`, `FR-023`). | `RedactedConversation` + `VerifiedActionSet` + `PolicyVersion[]` → `Track1Result`. | `CandidateFinding` | `policy_management`, `conversation_processing`, `agent_action_provenance` | `evaluate_deterministic()` | `RegexTimeoutError`, `UnsupportedOperatorError`. Tests: `TEST-001`, `TEST-004`, `TEST-006`. |
| 10 | `contextual_ai_evaluation` | Yes | Execute read-only semantic evaluation (`PolicyVersion.semantic_criteria`) over delimited redacted inputs via `AIProviderPort`, enforcing hardened `evaluation-output-schema.json` v1.2 (typed citations w/ `check_summary`, bi-directional `assessment_status` `EVALUATED`/`PARTIAL_UNCERTAIN`/`NOT_EVALUATED`, server duplicate/set checks) (`FR-020`–`022`, `COR-013`, `COR-017`). | `RedactedConversation` + semantic policies → per-policy `Track2Result` + `ModelRun`. | `ModelRun`, `CandidateFinding` | `sensitive_data_protection`, `policy_management` | `evaluate_contextual()` | `ProviderTimeoutError`, `RateLimitError`, `SchemaGateError`. Tests: `TEST-002`, `TEST-004`, `TEST-006`, `TEST-011`. |
| 11 | `evidence_verification` | Yes | Independently verify every finding's typed `EvidenceReference` (`COR-013`): `UTTERANCE_SPAN` substring/offsets, `ACTION_RECORD` canonical `action_summary`, and `COVERAGE_CHECK` turn range/speaker scope with authoritative backend `check_summary` (`INV-003`). | Candidate findings + redacted turns/actions → `VerifiedFinding[]`. | `Finding`, `EvidenceReference` | `conversation_processing`, `sensitive_data_protection` | `verify_findings()`, `certify_coverage_check()` | `UngroundedCitationError`, `InvalidCoverageClaimError`. Tests: `TEST-001`, `TEST-004`. |
| 12 | `policy_coverage_aggregation` | Yes | Compute per-policy coverage & provenance satisfaction (`FR-044`, `INV-019`), validate exact 1:1 `policy_results[]`, and compute server-side `track1_outcome`, `track2_outcome`, `policy_verdict`. | `PolicyVersion[]` + coverage + provenance + Track 1/2 outcomes → `AggregatedAssessment`. | `PolicyCoverageOutcome`, `Evaluation` | `deterministic_evaluation`, `contextual_ai_evaluation`, `evidence_verification` | `aggregate_evaluation()` | `EvaluationIntegrityError`. Tests: `TEST-001`, `TEST-004`. |
| 13 | `risk_classification` | Yes | Derive overall `assessment_verdict`, `Severity`, ordinal `confidence_band` (`UNCALIBRATED`), & escalation triggers (`FR-025`, `FR-026`, `INV-018`). | `AggregatedAssessment` → `ClassifiedEvaluation`. | `Evaluation` | `policy_coverage_aggregation` | `classify_risk()` | Invalid state combination error. Tests: `TEST-001`, `TEST-004`. |
| 14 | `incident_management` | Yes | Create/deduplicate `Incident`s (`(tenant_id, evaluation_id)`) and enforce incident lifecycle state machine (`FR-027`–`029`). | `ClassifiedEvaluation` → `Incident`. | `Incident` | `risk_classification`, `audit_events` | `create_or_get_incident()`, `list_incidents()` | `InvalidTransitionError`, `CrossTenantError`. Tests: `TEST-002`, `TEST-004`, `TEST-007`. |
| 15 | `human_review` | Yes | Capture Safety Reviewer verdicts, enforce override comments (`NFR-019`), update incident & emit audit (`FR-030`, `FR-031`). | `ReviewCommand` + `AuthPrincipal` → `HumanReview`. | `HumanReview` | `incident_management`, `identity_access`, `audit_events` | `submit_review()`, `get_review_queue()` | `MissingRationaleError` (422), `OptimisticLockError` (409). Tests: `TEST-002`, `TEST-004`, `TEST-007`. |
| 16 | `audit_events` | Yes | Persist app/DB append-only `AuditEvent`s (`INV-012`, `INV-016`); block `UPDATE`/`DELETE`; Tier B export hook (`FR-033`). | `AuditCommand` → `AuditEvent`. | `AuditEvent` | `shared` | `record_event()`, `query_events()` | `AuditImmutableError`. Tests: `TEST-002`, `TEST-004`, `TEST-007`. |
| 17 | `analytics` | Partial (MVP Summary; Tier B BI) | Aggregate tenant-scoped safety rates, coverage gaps, latency/cost summaries (`FR-036`, `FR-037`). | Tenant filter + date window → `AnalyticsSummary`. | `AnalyticsSnapshot` (read DTO) | `incident_management`, `audit_events`, `observability` | `get_overview_metrics()` | `CrossTenantError`. Tests: `TEST-002`, `TEST-008`. |
| 18 | `observability` | Yes | Configure OpenTelemetry spans/metrics, `structlog` PII scrubbing, `/healthz`, `/readyz` (`NFR-016`). | Telemetry events → OTLP/Prometheus/`structlog`. | `TelemetryContext` | `sensitive_data_protection` | `get_logger()`, `record_metric()` | Never crashes domain pipeline on exporter outage. Tests: `TEST-007`, `TEST-018`. |
| 19 | `integration_adapters` | Yes | Map vendor-neutral / external sample payloads into canonical ingestion DTO (`FR-038`). | External JSON/JSONL → `CanonicalIngestRequest`. | `AdapterSchema` | `shared` | `adapt_payload()` | `AdapterMappingError` (422). Tests: `TEST-001`, `TEST-002`. |
| 20 | `background_processing` | Yes | `JobQueuePort` + PostgreSQL `outbox_events` `SKIP LOCKED` worker loop, jittered retry, DLQ/terminal failure handling. | `OutboxEvent` → worker dispatch → `Evaluation` completion. | `OutboxEvent` | `audit_events`, `observability` + pipeline orchestrator | `enqueue_in_tx()`, `run_worker_loop()` | `MaxRetriesExceeded` (`FAILED`/`QUARANTINED_DLQ`). Tests: `TEST-002`, `TEST-009a`. |
