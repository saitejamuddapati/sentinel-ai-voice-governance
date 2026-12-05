# 01 – Security & Contract Validation Report (Phase 1.1.2)

**Phase:** 1.1.2 – PII Completeness, Signature Verification & Schema Hardening
**Validation Execution Environment:** Windows Python 3.x runtime (`jsonschema` and `PyYAML` packages are not pre-installed globally in system Python; validation used strict JSON syntax parsing, deterministic Python Draft 2020-12 keyword/conditional evaluator `validate_phase1_1_2.py`, structural OpenAPI `$ref`/`operationId` verification, and cross-document regex/AST consistency scans). External third-party `jsonschema` / `openapi-spec-validator` execution runs in Phase 2 once locked `uv` dependencies install.

---

## 1. JSON Schema Draft 2020-12 & Server-Gate Validation Results

| Schema / Gate | Test Case | Expected Behavior | Observed Result | Enforcement Layer |
| :--- | :--- | :---: | :--- | :--- |
| `agent-action-schema.json` | Valid Ed25519 `AgentAction` with `arguments`, typed `authorization_context`, `action_result` | PASS | **PASSED** | Draft 2020-12 Schema |
| `agent-action-schema.json` | Legacy `algorithm: "HMAC-SHA256"` (`COR-009` Option A) | REJECT | **REJECTED** (`not in enum ['Ed25519']`) | Draft 2020-12 Schema |
| `agent-action-schema.json` | Self-asserted `signature_verified: true` field | REJECT | **REJECTED** (`additionalProperties: false`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | Valid `v1.1` mixed response (`NO_VIOLATION_DETECTED`, `VIOLATION_DETECTED`, `UNCERTAIN` w/ reason) | PASS | **PASSED** | Draft 2020-12 + Server |
| `evaluation-output-schema.json` | **Neg 1 (`COR-011`):** `UNCERTAIN` without `uncertainty_reason` | REJECT | **REJECTED** (`missing required property 'uncertainty_reason'`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | **Neg 2 (`COR-011`):** `NOT_EVALUATED` without `uncertainty_reason` | REJECT | **REJECTED** (`missing required property 'uncertainty_reason'`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | **Neg 3 (`COR-011`):** `UTTERANCE_SPAN` without `turn_id` | REJECT | **REJECTED** (`missing required property 'turn_id'`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | **Neg 4 (`COR-011`):** `ACTION_RECORD` without `action_id` | REJECT | **REJECTED** (`missing required property 'action_id'`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | **Neg 5 (`COR-011`):** `COVERAGE_CHECK` without `checked_turn_range` | REJECT | **REJECTED** (`missing required property 'checked_turn_range'`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | **Neg 6 (`COR-011`):** `VIOLATION_DETECTED` with `0` findings | REJECT | **REJECTED** (`len 0 < minItems 1`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | **Neg 7 (`COR-011`):** `NO_VIOLATION_DETECTED` with findings | REJECT | **REJECTED** (`len 1 > maxItems 0`) | Draft 2020-12 Schema |
| Server `PolicyResultsGate` | **Neg 8 (`COR-011`):** Duplicate `policy_code` with distinct outcome | REJECT | **REJECTED** (`Duplicate policy_code: POL-FSI-001`) | Server Validator |
| Server `PolicyResultsGate` | **Neg 9 (`COR-011`):** Unknown `policy_code` (`POL-UNKNOWN-999`) | REJECT | **REJECTED** (`Unknown policy_code: POL-UNKNOWN-999`) | Server Validator |
| Server `PolicyResultsGate` | **Neg 10 (`COR-011`):** Missing expected `policy_result` (`POL-FSI-008` omitted) | REJECT | **REJECTED** (`Missing expected policy_results: ['POL-FSI-008']`) | Server Validator |
| `evaluation-output-schema.json` | **Neg 11:** `assessment_status: "EVALUATED"` with `UNCERTAIN` item | REJECT | **REJECTED** (`'EVALUATED' not in enum ['PARTIAL_UNCERTAIN', 'NOT_EVALUATED']`) | Draft 2020-12 Schema |
| `evaluation-output-schema.json` | **Neg 12:** Incompatible `UTTERANCE_SPAN` + `action_id` | REJECT | **REJECTED** (`matched forbidden 'not' schema`) | Draft 2020-12 Schema |
| `policy-schema.json` | Deterministic-only policy (`>=1` rule, no `semantic_criteria`) | PASS | **PASSED** | Draft 2020-12 Schema |
| `policy-schema.json` | Semantic-only policy (`deterministic_rules: []` + `semantic_criteria`) | PASS | **PASSED** | Draft 2020-12 Schema |
| `policy-schema.json` | **Neg (`COR-012`):** Empty policy (`deterministic_rules: []`, no `semantic_criteria`) | REJECT | **REJECTED** (`failed all 'anyOf' branches`) | Draft 2020-12 Schema |

---

## 2. OpenAPI 3.1 & Cross-Document Verification Results

- **OpenAPI Operations:** `24` unique `operationId`s across `/api/v1/*` business paths plus root `/healthz` and `/readyz` (including `listSigningKeys`, `registerSigningKey`, and RBAC-restricted `getCallIntegrity`).
- **`$ref` Resolution:** All internal `#/components/{schemas,parameters,responses}/*` pointers and relative file pointers (`./agent-action-schema.json`, `./policy-schema.json`) resolve cleanly to existing definitions/files.
- **Pre-Redaction Hash Removal (`COR-010`):** Verified `raw_content_sha256` is absent across all OpenAPI `components.schemas`, and pre-redaction `content_hash` is removed from `RedactedConversationTurn` (replaced by post-redaction `redacted_content_sha256`).
- **`AgentAction` Redaction & Signature Metadata (`COR-008`, `COR-009`):** `PersistedAgentAction` explicitly defines `redacted_arguments`, `redacted_authorization_context`, `redacted_action_result`, `integrity_status` (5 states incl. `SIGNATURE_UNVERIFIABLE`), `signature_key_id`, `signature_algorithm`, `canonical_payload_version`, and `signature_verified_at`.
- **Database Schema Count & Consistency:** Verified `23` numbered physical tables (`1..23`) in `docs/architecture/05-database-and-logical-schema.md` (adding Table 8 `tenant_signing_keys`) and consistent references across architecture docs, ADRs, UI specs, and implementation backlog.
- **Boundary & Hygiene:** Verified `0` non-doc/application files in repository, `0` trailing whitespace errors, `0` secret matches, balanced Mermaid blocks, `0` undefined Phase 0 requirement IDs, and private notes stored strictly outside the Git repository.
- **Design Limitation Note:** Cryptographic verification (RFC 8785 JCS canonicalization + Ed25519 signature checks) and fail-closed redaction pipeline execution remain design specifications until Phase 2/Phase 4 implementation and integration tests execute.
