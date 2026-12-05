# 01 – Final Contract & Security Validation Report (Phase 1.3)

**Phase:** 1.3 – Final Evidence, Provenance and Integrity Corrections
**Command Executed:** `python "C:\Users\tejbo\.gemini\antigravity\brain\f287c256-0a1c-467f-80bb-7a400a4d7d59\scratch\validate_phase1_3.py"`
**Validator Environment Honesty Note:** System Python 3.12 reported `jsonschema=False, PyYAML=False`. Therefore, external `jsonschema.Draft202012Validator` and `openapi-spec-validator` libraries could **not** execute in this design-only environment; validation used `validate_phase1_3.py`'s deterministic Python Draft 2020-12 rule evaluator (supporting `type`, `required`, `dependentRequired`, `additionalProperties`, `pattern`, `enum`, `const`, `minLength`/`maxLength`, `minimum`, `minItems`/`maxItems`, `uniqueItems`, `items`, `contains`, `not`, `anyOf`, `if`/`then`, `allOf`, `#/$defs/*`) and regex/structural OpenAPI 3.1 `$ref` resolution. Full external `jsonschema` + `openapi-spec-validator` execution runs in Phase 2 once locked `uv` packages install.

---

## 1. Track 2 Evidence Citation (`COR-013`) & Assessment Status (`COR-017`) Validation Results

| Case ID | Scenario Tested | Expected | Observed Output | Enforcement Layer |
| :--- | :--- | :---: | :--- | :--- |
| **Pos 1** | All policies completed cleanly (`NO_VIOLATION_DETECTED`) + `EVALUATED` | PASS | `PASS: Pos1 All Clean (EVALUATED)` | Schema + Server |
| **Pos 2** | Violation using all 3 evidence types (`COVERAGE_CHECK` w/ `check_summary`, `ACTION_RECORD` w/ `action_summary`, `UTTERANCE_SPAN` w/ `turn_id`+offsets) + `EVALUATED` | PASS | `PASS: Pos2 Violation w/ COVERAGE_CHECK+ACTION_RECORD+UTTERANCE_SPAN (EVALUATED)` | Schema + Server |
| **Pos 3** | One `UNCERTAIN` among completed policies + `PARTIAL_UNCERTAIN` | PASS | `PASS: Pos3 Uncertain among completed (PARTIAL_UNCERTAIN)` | Schema + Server |
| **Pos 4** | One `NOT_EVALUATED` among completed policies + `PARTIAL_UNCERTAIN` | PASS | `PASS: Pos4 NOT_EVALUATED among completed (PARTIAL_UNCERTAIN)` | Schema + Server |
| **Pos 5** | All expected policies `NOT_EVALUATED` + `NOT_EVALUATED` | PASS | `PASS: Pos5 All NOT_EVALUATED (NOT_EVALUATED)` | Schema + Server |
| **`COR-013` Neg 1** | `COVERAGE_CHECK` without `check_summary` | REJECT | `REJECTED (Schema): missing required property 'check_summary'` | Draft 2020-12 Schema |
| **`COR-013` Neg 2** | `COVERAGE_CHECK` with forbidden `quoted_excerpt` | REJECT | `REJECTED (Schema): matched forbidden 'not' schema` | Draft 2020-12 Schema |
| **`COR-013` Neg 3** | `ACTION_RECORD` with forbidden `quoted_excerpt` | REJECT | `REJECTED (Schema): matched forbidden 'not' schema` | Draft 2020-12 Schema |
| **`COR-013` Neg 4** | `ACTION_RECORD` without `action_summary` | REJECT | `REJECTED (Schema): missing required property 'action_summary'` | Draft 2020-12 Schema |
| **`COR-013` Neg 5** | `UTTERANCE_SPAN` with unpaired `char_start` (missing `char_end`) | REJECT | `REJECTED (Schema): property 'char_start' requires 'char_end'` | Draft 2020-12 Schema |
| **`COR-017` Neg 6** | Mixed `NO_VIOLATION_DETECTED` + `NOT_EVALUATED` labeled `assessment_status: "NOT_EVALUATED"` | REJECT | `REJECTED (Schema): expected const 'NOT_EVALUATED', got 'NO_VIOLATION_DETECTED'` | Draft 2020-12 Schema |
| **`COR-017` Neg 7** | Mixed `NO_VIOLATION_DETECTED` + `UNCERTAIN` labeled `assessment_status: "EVALUATED"` | REJECT | `REJECTED (Schema): 'UNCERTAIN' not in enum ['NO_VIOLATION_DETECTED', 'VIOLATION_DETECTED']` | Draft 2020-12 Schema |
| **`COR-017` Neg 8** | All `NOT_EVALUATED` labeled `assessment_status: "PARTIAL_UNCERTAIN"` | REJECT | `REJECTED (Schema): expected const 'NOT_EVALUATED', got 'PARTIAL_UNCERTAIN'` | Draft 2020-12 Schema |
| **`COR-017` Neg 9** | Missing expected policy result | REJECT | `REJECTED (Server): Missing expected policy_results: ['POL-FSI-008']` | Server Validator |
| **`COR-017` Neg 10** | Duplicate `policy_code` with distinct outcome | REJECT | `REJECTED (Server): Duplicate policy_code: POL-FSI-001` | Server Validator |

---

## 2. `AgentAction` Signing, Identifier PII & Policy Schema Validation Results

- **Context-Bound Ed25519 Schema (`COR-014`):** Valid `AgentAction` with `event_signature` containing `event_nonce`, `algorithm: "Ed25519"`, and `canonical_payload_version: "1.0"` **PASSED**; omitting `event_nonce` **REJECTED** (`missing required property 'event_nonce'`).
- **Database Anti-Replay & Key Scope Constraints (`COR-014`):** Verified `05-database-and-logical-schema.md` specifies `event_nonce`, `SIGNATURE_REPLAY_DETECTED`, both partial unique indexes on `UPSTREAM_SIGNED_VERIFIED` rows, and `(voice_agent_id IS NULL OR voice_agent_id = :voice_agent_id)` lookup scoping.
- **Identifier PII Negative Checks (`COR-015`):** Confirmed all 5 negative identifier patterns matching alphanumeric syntax (`ABCDE1234F` -> `PAN`, `919876543210` -> `PHONE`, `rohan.sharma@bank.in` -> `EMAIL`, `234567890123` -> `AADHAAR_LIKE`, `customer_id@okicici` -> `UPI_VPA`) are flagged cleanly by deterministic PII rules for rejection or keyed tokenization.
- **HMAC Keyring Rotation (`COR-016`):** Verified `05-database-and-logical-schema.md` & `FLOW 2` define `ACTIVE`, `VERIFY_ONLY`, and `RETIRED` keyring states lookup by `row.hash_key_id` preserving retry idempotency across rotation.
- **Policy DSL Executability (`COR-012`):** Valid policy **PASSED**; empty policy (`deterministic_rules: []` with no `semantic_criteria`) **REJECTED**.

---

## 3. OpenAPI 3.1 & Cross-Document Verification

- **OpenAPI Structural Check:** `24` unique `operationId`s verified, all `#/components/{schemas,parameters,responses}/*` and external relative refs (`./agent-action-schema.json`, `./policy-schema.json`) resolved, `SIGNATURE_REPLAY_DETECTED` and typed `EvidenceReference` w/ `check_summary` verified, and zero pre-redaction digests on ordinary response DTOs.
- **Repository Hygiene & Consistency:** `68` repository documents checked, `23` numbered physical DB tables verified, `0` undefined Phase 0 requirement IDs, `0` trailing whitespace errors, `0` unclosed/nested Mermaid blocks, `0` leaked secret patterns, zero application code added, and private notes stored outside Git.
