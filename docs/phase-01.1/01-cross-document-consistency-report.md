# 01 – Cross-Document Consistency Report (Phase 1.1)

**Phase:** 1.1 – Architecture Corrections, Contract Alignment & Design Consistency
**Verification Scope:** All Phase 1 architecture, database, JSON Schema, OpenAPI, ADR, UI, and planning documents.

---

## Cross-Document Consistency Verification Matrix

| # | Relationship Checked | Documents Verified | Verification Result | Status |
| :-: | :--- | :--- | :--- | :---: |
| 1 | **Approach A Redaction & Data Lifecycle** | `00`, `01`, `03` (`FLOW 1`/`FLOW 3`), `04`, `05`, `06`, `07`, `08`, `09`, `ADR-015`, `openapi.yaml`, `01-frozen-mvp-scope` | All ingestion flows hash (`raw_content_sha256`), normalize (`content_hash`), and redact in memory before PostgreSQL write; `outbox_events` & canonical tables store zero raw PII; `FR-014`/`SEC-017` cleanly deferred to Tier B. | Consistent |
| 2 | **5-Dimension `AgentAction` Provenance** | `agent-action-schema.json`, `openapi.yaml` (`PersistedAgentAction`), `02`, `04`, `05` (`agent_actions`), `07`, `11`, `ADR-007`, `02-wireframes` | Upstream schema carries zero self-asserted trust booleans; `signature_verified` boolean removed everywhere; `source_auth_mode`, `integrity_status`, and `auth_context_trust` enums match verbatim across DB `CHECK`, OpenAPI, and wireframes. | Consistent |
| 3 | **Track 2 Per-Policy Output (`v1.1`)** | `evaluation-output-schema.json`, `02`, `03` (`FLOW 5`), `04`, `05` (`evaluation_policy_coverage`), `11`, `ADR-009`, `ui-design/01` & `02` | Schema v1.1 emits `policy_results[]` keyed by `policy_code` with conditional findings rules; server checks 1:1 policy coverage and never delegates call-level verdict to Track 2. | Consistent |
| 4 | **Canonical Policy Naming** | `policy-schema.json`, `02`, `04`, `05` (`policies`, `policy_versions`), `openapi.yaml` (`PolicySummary`, `CreatePolicyRequest`, `PolicyVersionSummary`), `ADR-010`, `ui-design/01` | `policy_code`, `version_number`, `lifecycle_status`, `severity_default`, `semantic_criteria` (with `rubric`), `required_evidence_types`, `minimum_provenance_policy`, `deterministic_rules`, `content_hash` aligned identically across DSL, DB, OpenAPI, and UI specs. | Consistent |
| 5 | **Physical Table Count Reconciliation** | `00`, `05`, `ADR-004`, `ADR-006`, `04-implementation-backlog.md` (`BL-003`) | Explicitly reconciled to **22 physical tables** with `voice_agent_policies` numbered as Table 6. | Consistent |
| 6 | **Rule-Level `non_overridable`** | `policy-schema.json`, `02`, `04`, `05` (`findings`), `07`, `11`, `openapi.yaml` (`FindingDetail`), `ADR-010`, `04-implementation-backlog` (`BL-010`, `BL-011`) | Moved from policy object to `DeterministicRule` (`default: false`); restricted to validated `CRITICAL` deterministic Track 1 rules (`allOf` schema + DB `CHECK(NOT (detector_type='CONTEXTUAL_AI' AND non_overridable))`). | Consistent |
| 7 | **OpenAPI Path, Auth, Pagination & UUIDs** | `openapi.yaml`, `03` (`FLOW 10`/`11`/`14`), `ui-design/00` & `01`, `ADR-007`, `ADR-018` | Root host server; `/api/v1/*` business paths; `/healthz` & `/readyz` at root; unique `operationId` on every endpoint; `LoginRequest.tenant_slug`; `{items, next_cursor, has_more}` envelopes + `cursor`/`limit`; single canonical `/api/v1/policy-versions/{policy_version_id}/lifecycle`; internal UUIDs vs `external_*` strings separated. | Consistent |
| 8 | **Idempotency & Conflict Behavior** | `openapi.yaml` (`/api/v1/calls/ingest`), `03` (`FLOW 1`), `04-implementation-backlog` (`BL-006`) | Explicitly specifies header `Idempotency-Key` vs `body.idempotency_key`: at least one required (`422` if neither or if both present and mismatched); `409` on key reuse with differing `raw_content_sha256`. | Consistent |
| 9 | **Supported-Line Tech Decisions (No Unverified Patches)** | `adr/README.md`, `ADR-002`..`018`, `01`, `08`, `10`, `03-roadmap`, `04-backlog`, `ui-design/00` | Unverified future patch numbers removed; supported-line choices (`Python 3.12+`, `FastAPI 0.x + Pydantic v2`, `React 19 + TypeScript + Vite`, `Node.js Active LTS`, `PostgreSQL 17`, `SQLAlchemy 2.0 + psycopg 3 + Alembic`, `OpenTelemetry Python SDK + structlog`, `Nginx stable`) stated consistently with Phase 2 lockfile resolution noted. | Consistent |
| 10 | **Phase 0 Baseline Preservation** | `docs/discovery/*` | Phase 0 requirements, IDs, counts (`129` core: `104 MUST HAVE`, `19 SHOULD HAVE`, `6 COULD HAVE`), and open questions remain intact and respected. | Preserved |

---

## Automated Validation Check Summary
See command verification output executed at Phase 1.1 closure (`validate_phase1.py` updated for Phase 1.1 Draft 2020-12 schema checks, OpenAPI structural verification, 22-table count check, zero stale identifier scan, and zero-code boundary check).

---

## Blueprint Approval Readiness
With all 7 mandatory Phase 1.1 corrections resolved and cross-document consistency verified across specifications, contracts, schemas, ADRs, UI designs, and implementation planning, the SENTINEL architecture blueprint is ready for Phase 1.1 review sign-off prior to starting Phase 2 implementation.
