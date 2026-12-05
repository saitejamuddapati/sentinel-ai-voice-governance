# 00 – Phase 1 Architecture Correction Log (Phase 2 Preflight)

**Phase:** Phase 2 Mandatory Architecture Preflight
**Baseline Preceding Preflight:** Phase 1.3 (`5ff89159fb80bcb8e829184aa05bdfecb93d22a6`)
**Purpose:** Document the five mandatory architecture & contract refinements resolved prior to Phase 2 repository foundation scaffolding, cleanly separating **Completed Design Corrections** from **Pending Implementation Functionality**.

---

## 1. Completed Design Corrections (Architecture, Schema & Contract Baseline)

| Item | Priority | Finding Resolved | Architectural & Contract Fix | Updated Artifacts |
| :---: | :---: | :--- | :--- | :--- |
| **1** | `CRITICAL` | Signed canonical payload included server-resolved internal DB UUIDs (`tenant_id`, `voice_agent_id`) that upstream signers cannot reproduce | Replaced internal UUIDs in RFC 8785 (JCS) v1.0 signing envelope with upstream-known provisioned identifiers: `{canonical_payload_version, algorithm, key_id, event_nonce, tenant_slug, external_agent_key, external_call_id, external_action_id, execution_timestamp, ...raw action}` (excluding `event_signature.signature`). Server resolves `tenant_id` (`organizations.slug = tenant_slug`) and `voice_agent_id` (`voice_agents.external_agent_key`) internally during verification and enforces `voice_agent_id` scope on `tenant_signing_keys`. Cross-tenant, cross-agent, and cross-call protections remain intact. | `agent-action-schema.json`, `openapi.yaml`, `00`, `03`, `04`, `05`, `07`, `ADR-007`, `04-implementation-backlog.md` |
| **2** | `CRITICAL` | `AgentAction` schema permitted signed events without `execution_timestamp` | Added Draft 2020-12 `dependentRequired` + `allOf` conditional requiring `execution_timestamp` in strict UTC `Z` RFC 3339 format (`YYYY-MM-DDTHH:MM:SS[.sss]Z`) whenever `event_signature` is present. Documented `+300s` (`5m`) future skew ceiling and `24h` (`MAX_SIGNED_ACTION_AGE`) live staleness window plus key validity window comparison (`valid_from <= execution_timestamp <= expires_at`). Unverified/missing/skewed timestamps yield `SIGNATURE_UNVERIFIABLE` (never verified). | `agent-action-schema.json`, `openapi.yaml`, `03`, `05`, `07`, `11`, `ADR-007` |
| **3** | `CRITICAL` | Replay protection lacked concurrency-safe DB race handling rules | Documented 4-phase concurrency-safe protocol: lookup-before-insert → PostgreSQL partial unique indexes (`uq_agent_actions_verified_nonce`, `uq_agent_actions_verified_ext_id` on `UPSTREAM_SIGNED_VERIFIED`) as final authority → deterministic `SQLSTATE 23505` savepoint recovery separating benign `ingestion_events(tenant_id, idempotency_key)` retry races (`200` duplicate / `409` conflict) from malicious cross-call replay races (`SIGNATURE_REPLAY_DETECTED`, `event_nonce=NULL` + `replayed_event_nonce_hmac`, audit + incident). Never emits unhandled HTTP 500 or double-commits verified copies. | `03`, `04`, `05`, `07`, `11`, `ADR-007`, `openapi.yaml`, `04-implementation-backlog.md` |
| **4** | `HIGH` | Identifier HMAC tokenization used 64-bit (`<hmac16>`) tags and shared fast-rotating `HASH_HMAC_KEYRING` lifecycle risks | Upgraded deterministic identifier tokens in `calls` & `agent_actions` to **`>=128-bit` (`32` hex chars)** self-identifying versioned tokens (`extcall_<keytag>_<32hex>`, `extturn_<keytag>_<32hex>`, `extact_<keytag>_<32hex>`). Introduced separate long-lived `ID_TOKEN_KEYRING` (stable over uniqueness/replay retention horizon) with HKDF tenant + domain derivation and `ACTIVE`/`VERIFY_ONLY` multi-key lookup across uniqueness checks so key rotation never silently breaks dedup or replay prevention. | `agent-action-schema.json`, `openapi.yaml`, `03`, `04`, `05`, `07`, `10`, `11`, `ADR-015` |
| **5** | `HIGH` | Phase 0 `FR-006` compatibility vs. keyed-HMAC substitution needed honest non-equivalence disposition | Stated explicitly that unkeyed SHA-256 and keyed HMAC-SHA256 are **NOT mathematically identical** and neither is encryption or anonymization. Recorded exact lifecycle disposition: unkeyed `raw_content_sha256` is computed **ephemerally in memory only** and discarded pre-commit; persisted internal DB digests store domain-separated keyed HMAC-SHA256 (`raw_content_hmac`, `normalized_content_hmac`, `payload_hmac`); APIs expose post-redaction `redacted_content_sha256` only. Formally documented this substitution as a **security refinement requiring explicit Phase 0 owner sign-off** before claiming literal unkeyed-SHA-256 compliance (with KMS-encrypted column fallback documented if literal unkeyed SHA-256 retention is mandated). Phase 0 `docs/discovery/` remains untouched. | `00`, `05`, `07`, `ADR-015`, `docs/phase-01.3/02-requirement-compatibility-and-security-decisions.md` |

---

## 2. Preflight Verification Results (Design-Time Contracts & Cross-Document Checks)

- **Command Executed:** `python "C:\Users\tejbo\.gemini\antigravity\brain\f287c256-0a1c-467f-80bb-7a400a4d7d59\scratch\validate_phase2_preflight.py"`
- **Validator Environment:** System Python 3.12 (`jsonschema=False`, `PyYAML=False` installed globally). External `jsonschema.Draft202012Validator` and `openapi-spec-validator` CLI checks did **not** execute due to absent global packages and remain scheduled when locked `uv` dependencies install in Phase 2 foundation. Checks ran via the repository's deterministic Python Draft 2020-12 rule evaluator and structural OpenAPI `$ref` checker:
  - Signed `AgentAction` with UTC `Z` `execution_timestamp` (whole-second and fractional forms): **PASS**.
  - Unsigned `AgentAction` without `execution_timestamp`: **PASS**.
  - Signed `AgentAction` missing `execution_timestamp`: **REJECTED** (`dependentRequired 'event_signature' requires 'execution_timestamp'`).
  - Signed `AgentAction` with non-UTC offset `+05:30`: **REJECTED** (UTC `Z` pattern mismatch).
  - Canonical signing envelope binds `tenant_slug` + `external_agent_key` + `external_call_id` (zero internal DB UUIDs required from signer): **VERIFIED**.
  - Hardened `evaluation-output-schema.json` (typed `COVERAGE_CHECK` w/ `check_summary`, mixed `NOT_EVALUATED` rejection) & `policy-schema.json` (empty policy rejection): **VERIFIED**.
  - `openapi.yaml`: `24` unique `operationId`s, all internal & relative `$ref`s resolved, concurrency/tokenization/timestamp semantics documented: **VERIFIED**.
  - Cross-document integrity: `69` docs checked, `23` numbered physical DB tables, zero trailing whitespace or Mermaid block errors: **VERIFIED**.

---

## 3. Clear Separation: Completed Design vs. Pending Implementation Functionality

- **Completed in Phase 2 Preflight (Design Only):** Architecture documentation, JSON Schema constraints, OpenAPI contract descriptions, ADRs, database logical schema definitions, test matrix specifications, and backlog updates.
- **NOT Yet Implemented (Deferred to Future Phases per Scope Rules):**
  - Repository foundation files (`pyproject.toml`, `uv.lock`, `package.json`, `Dockerfile`, `docker-compose.yml` — **Phase 2 Foundation**, awaiting explicit Phase 2 foundation prompt).
  - PostgreSQL migrations & SQLAlchemy ORM (`tenant_signing_keys`, `agent_actions` partial unique indexes, `HASH_HMAC_KEYRING`/`ID_TOKEN_KEYRING` config — **Phase 3–4**).
  - Pre-redaction Ed25519 signature verifier, RFC 8785 (JCS) serializer, `SQLSTATE 23505` savepoint handler, `>=128-bit` identifier tokenizer, fail-closed PII redactor (**Phase 4**).
  - Track 1 / Track 2 evaluation engines & backend `EvidenceVerifier` (**Phases 5–7**).
