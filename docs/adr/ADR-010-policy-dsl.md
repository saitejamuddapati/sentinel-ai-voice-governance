# ADR-010: Policy Configuration Format

- **1. Decision ID:** `ADR-010`
- **2. Title:** Declarative JSON/YAML Policy DSL (`policy-schema.json`) with Executability Rule & Rule-Level `non_overridable`
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1.2)
- **4. Context:** `YUBI-006` prohibits hardcoded or over-fitted solutions; `FR-015`–`FR-017` require declarative policy rules using standardized field names (`policy_code`, `version_number`, `severity_default`, `semantic_criteria` with `rubric`, `required_evidence_types`, `minimum_provenance_policy`, `deterministic_rules`, `lifecycle_status`, `content_hash`), immutable published content, and safe deterministic operators (`Workstream 12`).
- **5. Problem:** Choose a policy representation expressive enough for FSI voice-agent safety rules without enabling arbitrary code execution (`eval()`/Python/shell).
- **6. Options Considered:** (A) Declarative JSON/YAML Policy DSL validated against `docs/contracts/policy-schema.json` with a closed set of 11 safe deterministic operators; (B) Python plugin rule scripts; (C) Embedded OPA/Rego engine.
- **7. Advantages:** Option A is human-readable (YAML/JSON), strictly schema-validated pre-activation, canonically serializable for deterministic SHA-256 `content_hash` calculation, and immune to arbitrary code execution.
- **8. Disadvantages:** Complex stateful logic outside the 11 approved operators requires adding a new audited operator in Track 1 source code.
- **9. Selected Approach:** **Option A — Declarative JSON/YAML Policy DSL with Closed Safe Operator Set (`policy-schema.json`).**
- **10. Reasons:** Prevents RCE/injection via policy definitions, simplifies UI/API editing, and guarantees reproducible content hashing (`INV-002`).
- **11. Security Implications:** Explicitly prohibits `eval()`, `exec()`, shell commands, unbounded catastrophic-backtracking regexes, and empty no-op policies (`policy-schema.json` `anyOf` + DB `CHECK` require at least one deterministic rule OR `semantic_criteria` before `VALIDATED`/`ACTIVE`, `COR-012`). Because JSON Schema `default` annotations (`non_overridable: false`, `escalate_on_uncertain: true`) do not automatically populate fields in Draft 2020-12 validators, `PolicyService` explicitly materializes defaults in application validation and permits `non_overridable=true` only on eligible `CRITICAL` deterministic rules (`CHECK` blocks `CONTEXTUAL_AI` `non_overridable=true`).
- **12. Performance Implications:** Compiled once per `policy_version_id` and cached in memory (`P95 ≤ 50 ms` Track 1 target `NFR-002`).
- **13. Alternatives Rejected:** Option B (arbitrary Python violates untrusted-config safety); Option C (Rego adds a separate Go/Wasm runtime and steep learning curve for compliance admins).
- **14. Future Reconsideration Conditions:** Evaluate Rego/CEL only if cross-service dynamic authorization policies outgrow the 11 structured operators.
