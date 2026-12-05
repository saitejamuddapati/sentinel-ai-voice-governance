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
| `sensitive_data_protection` | `TEST-001`, `TEST-004`, `TEST-007` | Synthetic PAN/Aadhaar/OTP/CVV/UPI/email/phone detection & redaction across **all 7 persisted surfaces** (turns, call metadata, `redacted_arguments`, `redacted_authorization_context`, `redacted_action_result`, identifier fields, audit summaries); **COR-015 negative identifier tests** (PAN/phone/email/Aadhaar/UPI inside `external_*` & `tool_name` rejected or tokenized cleanly to `>=128-bit` `ext*_<keytag>_<32hex>` via `ID_TOKEN_KEYRING`); **tokenization & HMAC rotation** tests checking `VERIFY_ONLY` lookup preserves duplicate/replay uniqueness across key rotation; **fail-closed abort** on redactor failure (`COR-008`, `COR-010`, Preflight Item 4). |
| `agent_action_provenance` | `TEST-001`, `TEST-002`, `TEST-004`, `TEST-006` | Upstream-reproducible Ed25519 verification (`tenant_slug + external_agent_key + external_call_id + event_nonce + UTC Z execution_timestamp + raw action` RFC 8785 JCS v1.0—no internal DB UUIDs required) BEFORE redaction/tokenization (`Preflight Item 1`); **mandatory `execution_timestamp` schema + `+300s`/`24h` skew/stale** negative tests (`Preflight Item 2`); **concurrency-safe `SQLSTATE 23505`** replay race test proving parallel replay submissions commit at most one `UPSTREAM_SIGNED_VERIFIED` and flag duplicate as `SIGNATURE_REPLAY_DETECTED` (`Preflight Item 3`); **key-scope enforcement** (`voice_agent_id`-bound key rejected for other agents -> `SIGNATURE_UNVERIFIABLE`, `REVOKED`/expired keys rejected). |
| `policy_management`, `deterministic_evaluation` | `TEST-001`, `TEST-004`, `TEST-006` | DSL schema validation (`policy-schema.json`), **empty-policy executability rejection** (`deterministic_rules: []` with omitted/null `semantic_criteria`, `COR-012`), explicit application materialization of annotation defaults (`non_overridable=false`), ReDoS rejection, immutable `PolicyVersion` content + audited `lifecycle_status` (`INV-002`), all 11 safe operators, absence-based `COVERAGE_CHECK` (`check_summary`), explicit rule-level `non_overridable` (`CRITICAL` deterministic only, `INV-011`). |
| `contextual_ai_evaluation` | `TEST-002`, `TEST-004`, `TEST-006`, `TEST-011` | Delimited prompt injection (`INV-007`), **hardened `v1.2` `evaluation-output-schema.json` + server validation suite (`COR-011`, `COR-013`, `COR-017`)**: typed citation rules (`UTTERANCE_SPAN` w/ `turn_id`+`quoted_excerpt`, `ACTION_RECORD` w/ `action_id`+`action_summary` & NO `quoted_excerpt`, `COVERAGE_CHECK` w/ `checked_turn_range`+`checked_speaker_role`+`check_summary` & NO `quoted_excerpt`), bi-directional `assessment_status` matrix (all completed ⇒ `EVALUATED`, all not evaluated ⇒ `NOT_EVALUATED`, mixed/`UNCERTAIN` ⇒ `PARTIAL_UNCERTAIN`), rejecting mixed/`NOT_EVALUATED` mismatch, missing/duplicate/unknown `policy_code`s, and unexplained `UNCERTAIN`/`NOT_EVALUATED`. |
| `evidence_verification`, `policy_coverage_aggregation`, `risk_classification` | `TEST-001`, `TEST-004`, `TEST-016` | Backend `EvidenceVerifier` certifying `UTTERANCE_SPAN` offsets, deriving `ACTION_RECORD` `action_summary` from canonical redacted DB row, independently computing/verifying `COVERAGE_CHECK` `check_summary` (rejecting fabricated LLM coverage claims, `COR-013`, `INV-003`), mixed-policy truth table (`INV-019`), `UNCALIBRATED` tag (`INV-018`). |
| `incident_management`, `human_review`, `audit_events` | `TEST-002`, `TEST-004`, `TEST-007` | Single incident per evaluation (`INV-005`), optimistic locking `409`, mandatory override rationale (`NFR-019`), `AuditEvent` `UPDATE`/`DELETE` blocked (`INV-016`). |
| `frontend` (React 19 UI) | Playwright E2E (`TEST-003` / UI suite) | Login, review verdict flow, coverage/uncertainty warnings visible, JSX XSS protection (`SEC-013`). |
| Full Pipeline & Benchmark | `TEST-003`, `TEST-008`, `TEST-009a`, `TEST-012`..`019` | One-command ≤180s sample + representative adversarial E2E (`TEST-003`); 7-metric bounded 100k/day benchmark (`TEST-009a`); 4-way anti-leakage dataset split (`TEST-019`). |
