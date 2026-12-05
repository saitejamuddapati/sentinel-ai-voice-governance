# 00 – Phase 1.1.2 Architecture Correction Log

**Phase:** 1.1.2 – PII Completeness, Signature Verification & Schema Hardening
**Baseline Reviewed:** Phase 1.1 Blueprint (`55019e25cbe3738fef73221a63247e3a0b57b530`)
**Scope:** Security, cryptographic verification, hash privacy, and schema hardening design corrections only (zero application code or migrations created).

---

## Summary of Corrections (`COR-008` – `COR-012`)

| Correction ID | Priority | Issue Addressed | Resolution Summary | Related Phase 0 IDs |
| :--- | :---: | :--- | :--- | :--- |
| `COR-008` | `CRITICAL` | `AgentAction.authorization_context` and `action_result` were persisted as raw/ordinary JSONB alongside unguarded free text | Extended pre-persistence Approach A redaction across all 7 persisted surfaces; replaced columns with `redacted_authorization_context` and `redacted_action_result` (typed allowlists for safety flags + recursive `PiiDetectorPort` sanitization); enforced identifier regex on `requested_action`/`tool_name`; added fail-closed abort guaranteeing zero raw persistence if redaction fails. | `FR-012`, `FR-013`, `INV-006`, `SEC-004`, `SEC-009`, `SEC-010` |
| `COR-009` | `CRITICAL` | Worker attempted signature verification after ingestion discarded raw signature/payload; key registry conflicted between `HMAC-SHA256` and `signing_public_key`; missing mapping to `FR-043` `signature_verified` | Moved cryptographic verification into synchronous `FLOW 1` ingestion **before** redaction; selected **Option A (asymmetric Ed25519 only in MVP)** removing `HMAC-SHA256`; added `tenant_signing_keys` (Table 8, total **23 physical tables**); defined RFC 8785 (JCS) v1.0 canonicalization; persisted verification metadata (`integrity_status`, `signature_key_id`, `signature_algorithm`, `canonical_payload_version`, `signature_verified_at`); added `SIGNATURE_UNVERIFIABLE` and explicit non-destructive `FR-043` traceability mapping. | `FR-043`, `FR-044`, `INV-014`, `INV-019`, `SEC-001`, `OQ-019` |
| `COR-010` | `HIGH` | Unkeyed pre-redaction SHA-256 digests (`raw_content_sha256`, `content_hash`, `payload_sha256`) stored in DB and exposed in ordinary OpenAPI responses | Defined full hash classification matrix; upgraded internal pre-redaction/dedup digests to tenant-scoped **keyed HMAC-SHA256** (`payload_hmac`, `raw_content_hmac`, `normalized_content_hmac` via `HASH_HMAC_KEY` + HKDF); removed pre-redaction hashes from `IngestionReceipt`, `CallSummary`, `CallDetail`, `RedactedConversationTurn`, and logs; exposed post-redaction `redacted_content_sha256` plus RBAC/audit-gated `GET /api/v1/calls/{call_id}/integrity`. | `FR-006`, `FR-013`, `INV-005`, `INV-006`, `SEC-010`, `SEC-018` |
| `COR-011` | `HIGH` | `evaluation-output-schema.json` accepted `UNCERTAIN`/`NOT_EVALUATED` without reason, `UTTERANCE_SPAN` without `turn_id`, and incompatible citation fields | Hardened Draft 2020-12 schema: required `uncertainty_reason` (`5..500` chars) on `UNCERTAIN`/`NOT_EVALUATED`; enforced mutually exclusive citation fields per `evidence_type`; linked `assessment_status` (`EVALUATED` vs `PARTIAL_UNCERTAIN`/`NOT_EVALUATED`) to `policy_results[]`; documented boundary between JSON Schema rules and server-side duplicate/`policy_code`-set validation; added 10 negative test cases. | `FR-020`–`FR-022`, `INV-003`, `INV-008`, `INV-018`, `INV-019` |
| `COR-012` | `MEDIUM` | `policy-schema.json` permitted empty no-op policies (`deterministic_rules: []` and no `semantic_criteria`) and risked reliance on JSON Schema `default` annotations | Added Draft 2020-12 `anyOf` executability rule requiring `>=1` deterministic rule OR `semantic_criteria` object; added matching DB `CHECK` constraint; documented that `default` keywords (`non_overridable: false`) are annotations only and must be explicitly materialized in application validation prior to `VALIDATED`/`ACTIVE`. | `FR-015`–`FR-017`, `INV-002`, `INV-011`, `YUBI-006` |

---

## Detailed Change Mapping

- **Schemas Updated:** `docs/contracts/agent-action-schema.json`, `docs/contracts/evaluation-output-schema.json`, `docs/contracts/policy-schema.json`.
- **API Contract Updated:** `docs/contracts/openapi.yaml` (`1.1.2-draft` — pre-redaction Ed25519 verify in ingest docs, `GET/POST /api/v1/integrations/signing-keys`, `GET /api/v1/calls/{call_id}/integrity`, removed `raw_content_sha256` / pre-redaction `content_hash` from ordinary responses, hardened `PersistedAgentAction` fields and verification metadata).
- **Architecture Updated:** `00-system-architecture-overview.md`, `02-component-architecture.md`, `03-data-flow-and-sequence-diagrams.md`, `04-module-boundaries-and-interfaces.md`, `05-database-and-logical-schema.md` (**23 physical tables**), `06-background-processing-design.md`, `07-security-and-privacy-architecture.md`, `08-observability-design.md`, `10-deployment-architecture.md`, `11-test-architecture.md`, `12-architecture-risk-register.md`.
- **ADRs Updated:** `docs/adr/README.md`, `ADR-004`, `ADR-006`, `ADR-007`, `ADR-010`, `ADR-015`.
- **UI & Planning Updated:** `docs/ui-design/01-screen-specifications.md`, `02-wireframes.md`, `docs/planning/01-frozen-mvp-scope.md`, `03-release-and-delivery-roadmap.md`, `04-implementation-backlog.md`.
