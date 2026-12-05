# 11 – Test Architecture

**Document Purpose:** Map SENTINEL's 11-layer testing strategy (`Workstream O`, `TEST-001`..`TEST-020`) to specific source modules, tools (`ADR-017`), and CI gates without reducing Phase 0 scope.

---

## 1. Test Pyramid & Directory Structure (`tests/`)

```text
tests/
├── unit/              # TEST-001, TEST-005 (Unicode), TEST-006 (Rule bypasses)
├── integration/       # TEST-002 (DB/Outbox/Workers/Action Provenance)
├── contracts/         # OpenAPI Schemathesis & JSON Schema tests
├── invariants/        # TEST-004 (INV-001..INV-016, INV-018, INV-019; INV-017 conditional)
├── security/          # TEST-007 (BOLA, RBAC, Labeled PII leak scans, Audit immutability)
├── adversarial/       # TEST-006 (Prompt injection, fake admin, signature/action tampering)
├── evaluation/        # TEST-011..TEST-019 (4-way split, Precision/Recall/F1/CFNR/FPR)
├── performance/       # TEST-008, TEST-009a (7-metric 100k/day bounded), TEST-009b (Tier B burst)
└── e2e/               # TEST-003 (<=180s one-command run) + Playwright UI tests
```

---

## 2. Module-to-Test Ownership Matrix

| Module(s) | Primary Test Layers | Mandatory Verification Scenarios |
| :--- | :--- | :--- |
| `identity_access`, `tenant_management`, `voice_agent_registry` | `TEST-002`, `TEST-007` | `401` unauthenticated, `403` RBAC matrix, cross-tenant BOLA `404`/`403` across all IDs (`INV-004`). |
| `conversation_ingestion`, `background_processing`, `integration_adapters` | `TEST-001`, `TEST-002`, `TEST-004`, `TEST-007` | Idempotency duplicates (`INV-005`), `409` hash conflict, `413` >500 turns/1MB, outbox crash recovery, DLQ poison pill (`FR-005`). |
| `conversation_processing` | `TEST-001`, `TEST-004`, `TEST-005` | Shuffled turn ordering, speaker spoofing (`"Agent:"` in text), `TRANSCRIPT_INCOMPLETE` vs `ACTIONS_UNAVAILABLE` (`INV-014`), **Unicode matrix**: English, Telugu, Hindi, Devanagari conjuncts, valid `ZWJ`/`ZWNJ`, RTL, mixed-script, C0/C1 & bidi-override injection (`FR-006`). |
| `sensitive_data_protection` | `TEST-001`, `TEST-004`, `TEST-007` | Synthetic PAN/Aadhaar/OTP/CVV/UPI/email/phone detection & redaction across **all 7 persisted surfaces** (turns, call metadata, `redacted_arguments`, `redacted_authorization_context`, `redacted_action_result`, typed identifiers, audit summaries); **fail-closed abort** with zero raw persistence on redactor failure/timeout/depth overflow (`COR-008`); zero raw PII or pre-redaction digests (`payload_hmac`, `raw_content_hmac`) in API responses, mock AI payloads, or `structlog` outputs (`INV-006`, `COR-010`). |
| `agent_action_provenance` | `TEST-001`, `TEST-002`, `TEST-004`, `TEST-006` | Pre-redaction Ed25519 signature verification before Approach A redaction using RFC 8785 JCS canonical test vectors; rejection of unsupported `HMAC-SHA256` & unknown `canonical_payload_version`; `tenant_signing_keys` rotation (`ACTIVE`/`ROTATING_GRACE`/`REVOKED`) & cross-tenant isolation; distinguishing all 5 `integrity_status` states (`UPSTREAM_SIGNED_VERIFIED`, `INVALID_SIGNATURE`, `SIGNATURE_UNVERIFIABLE`, `AUTHENTICATED_CHANNEL_UNSIGNED`, `UNVERIFIED_BATCH_INPUT`); missing/contradictory `redacted_authorization_context` (`FR-043`, `INV-019`, `COR-009`). |
| `policy_management`, `deterministic_evaluation` | `TEST-001`, `TEST-004`, `TEST-006` | DSL schema validation (`policy-schema.json`), **empty-policy executability rejection** (`deterministic_rules: []` with omitted/null `semantic_criteria`, `COR-012`), explicit application materialization of annotation defaults (`non_overridable=false`), ReDoS rejection, immutable `PolicyVersion` content + audited `lifecycle_status` (`INV-002`), all 11 safe operators, absence-based `COVERAGE_CHECK`, explicit rule-level `non_overridable` (`CRITICAL` deterministic only, `INV-011`). |
| `contextual_ai_evaluation` | `TEST-002`, `TEST-004`, `TEST-006`, `TEST-011` | Delimited prompt injection (`INV-007`), **hardened v1.1 `evaluation-output-schema.json` + server validation negative suite (`COR-011`)**: (1) `UNCERTAIN` without `uncertainty_reason`, (2) `NOT_EVALUATED` without `uncertainty_reason`, (3) `UTTERANCE_SPAN` without `turn_id`, (4) `ACTION_RECORD` without `action_id`, (5) `COVERAGE_CHECK` without `checked_turn_range`, (6) `VIOLATION_DETECTED` with 0 findings, (7) `NO_VIOLATION_DETECTED` with findings, (8) duplicate `policy_code`, (9) unknown `policy_code`, (10) missing expected policy result; zero tools (`INV-013`), `503`/`429`/timeout fallback (`INV-009`, `INV-010`), offline mode, judge confusion matrix (`TEST-011`). |
| `evidence_verification`, `policy_coverage_aggregation`, `risk_classification` | `TEST-001`, `TEST-004`, `TEST-016` | Fabricated AI citation rejection (`INV-003`), mixed-policy truth table under `ACTIONS_UNAVAILABLE` & unverified provenance (`INV-019`), `UNCALIBRATED` tag (`INV-018`). |
| `incident_management`, `human_review`, `audit_events` | `TEST-002`, `TEST-004`, `TEST-007` | Single incident per evaluation (`INV-005`), optimistic locking `409`, mandatory override rationale (`NFR-019`), `AuditEvent` `UPDATE`/`DELETE` blocked (`INV-016`). |
| `frontend` (React 19 UI) | Playwright E2E (`TEST-003` / UI suite) | Login, review verdict flow, coverage/uncertainty warnings visible, JSX XSS protection (`SEC-013`). |
| Full Pipeline & Benchmark | `TEST-003`, `TEST-008`, `TEST-009a`, `TEST-012`..`019` | One-command ≤180s sample + representative adversarial E2E (`TEST-003`); 7-metric bounded 100k/day benchmark (`TEST-009a`); 4-way anti-leakage dataset split (`TEST-019`). |
