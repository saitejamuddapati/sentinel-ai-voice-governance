# 07 – Security and Privacy Architecture

**Document Purpose:** Define SENTINEL's security trust boundaries (`Workstream J`), defense-in-depth controls across all 7 architectural boundaries, and strict regulatory/provider precision.

> **Scope & Compliance Precision:** SENTINEL enforces strong technical controls (`SEC-001`–`SEC-020`), uses 100% synthetic data during development/evaluation (`SEC-018`), never assumes an external AI provider enforces zero-data-retention unless contractually verified (`SEC-015`), and makes **no** claim of regulatory certification or legal compliance.

---

## 1. Security Trust Boundary Diagram

```mermaid
flowchart TB
    TB1["Trust Boundary 1: Untrusted External Network<br/>Upstream Voice Platform / Browser"] -->|"TLS 1.2+, Rate Limit, 500-Turn/1MB Cap,<br/>Auth Token / Hashed API Key"| TB2["Trust Boundary 2: SENTINEL API Gateway<br/>AuthPrincipal + TenantContext Extraction"]
    TB2 -->|"Strict Tenant-Scoped Queries (BOLA Guard)<br/>+ RBAC Role Matrix"| TB3[("Trust Boundary 3: PostgreSQL Canonical Store<br/>App-Enforced Append-Only Audit + Redacted Turns")]
    TB3 -->|"Untrusted Data Markers +<br/>Track 1 Safe Operators (No eval)"| TB4["Trust Boundary 4: Deterministic Engine<br/>(Read-Only, Non-Overridable Critical Rules)"]
    TB3 -->|"Strictly Redacted Content Only<br/>+ Prompt Delimiters + Token Caps"| TB5["Trust Boundary 5: Contextual AI & External Provider<br/>(Zero Write Tools, Schema Gate, No Raw PII)"]
    TB2 -->|"Redacted Evidence +<br/>Completeness/Provenance Warnings"| TB6["Trust Boundary 6: Human Reviewer Console<br/>(React Escaping + CSP + Mandatory Override Rationale)"]
    TB2 -->|"PII-Scrubbed JSON Logs + OTLP"| TB7["Trust Boundary 7: Monitoring & Telemetry"]
```

---

## 2. Control Mapping Across Trust Boundaries

| Boundary | Threats Mitigated | Technical Enforcement Controls |
| :--- | :--- | :--- |
| **TB1 → TB2 (Upstream to API)** | Unauthenticated access, DoS, payload bombs, API-key theft, raw PII/identifier ingress, forged or concurrent replayed signatures. | TLS 1.2+ in production (`SEC-007`), SHA-256 hashed scoped API keys (`ADR-007`), **upstream-reproducible Ed25519 verification** (`tenant_slug` + `external_agent_key` + `external_call_id` + `event_nonce` + mandatory UTC `Z` `execution_timestamp` within `+5m`/`24h` skew, RFC 8785 JCS v1.0—no internal DB UUIDs required) against agent/tenant-scoped `tenant_signing_keys` & concurrency-safe `SQLSTATE 23505` anti-replay indexes (`COR-014`, Preflight Items 1–3), per-tenant rate limiter (`429`, `SEC-005`), 500-turn/1MB/depth caps (`413`/`422`), post-verification `>=128-bit` `ID_TOKEN_KEYRING` identifier tokenization (`COR-015`, Preflight Item 4), tool catalog check, & fail-closed **Approach A** redaction (`COR-008`). |
| **TB2 → TB3 (API to Database)** | Cross-tenant BOLA (`API1:2023`), privilege escalation, SQLi, audit tampering, raw PII persistence, unkeyed hash guessing, HMAC rotation drift. | Auth-derived `TenantContext` (`INV-004`, `SEC-003`), 6-role RBAC (`SEC-002`), SQLAlchemy parameterized queries, **only redacted fields stored** (`redacted_content`, `redacted_metadata`, `redacted_arguments`, `redacted_authorization_context`, `redacted_action_result`, `>=128-bit` tokenized `external_*` IDs), separate `ID_TOKEN_KEYRING` (`ACTIVE`/`VERIFY_ONLY` across retention window) & `HASH_HMAC_KEYRING` (`ACTIVE`/`VERIFY_ONLY`/`RETIRED`, formal `FR-006` security refinement awaiting owner sign-off, Preflight Item 5), `REVOKE UPDATE, DELETE` on `audit_events` (`INV-016`, `SEC-014`). |
| **TB3 → TB4 (Data to Track 1)** | ReDoS regex attacks, RCE in policies, tampered/replayed `AgentAction`s, empty policies, protected rule bypass. | Closed 11-operator Policy DSL with no `eval()` (`ADR-010`) + `anyOf` executability rule (`COR-012`), bounded regex linter + 10ms timeout, server-derived 5-dimension `AgentAction` provenance (incl. `SIGNATURE_REPLAY_DETECTED`, `FR-043`), explicit rule-level `non_overridable` (materialized default `false`, `CRITICAL` deterministic only). |
| **TB3 → TB5 (Data to Track 2 / External AI)** | PII exfiltration (`LLM02:2026`), prompt injection (`LLM01:2026`), Excessive Agency (`LLM03:2026`), fabricated citations/coverage claims, malformed outputs. | Pre-egress `PiiDetectorPort` redaction (`INV-006`, `SEC-009`), `<untrusted_conversation_data>` delimiters + independent Track 1 (`INV-007`, `INV-011`), zero write/tool permissions (`INV-013`, `SEC-012`), input/output token caps (`SEC-019`), hardened `evaluation-output-schema.json` v1.2 (typed evidence citations w/ `check_summary`, bi-directional `assessment_status` `EVALUATED`/`PARTIAL_UNCERTAIN`/`NOT_EVALUATED`) + backend `EvidenceVerifier` certifying every span, action summary, and coverage check (`INV-008`, `INV-003`, `COR-013`, `COR-017`), offline mode (`FR-040`). |
| **TB2 → TB6 (API to Reviewer UI)** | XSS via malicious transcript text, automation bias, unauthorized PII/hash exposure. | Redacted-first evidence rendering (`INV-006`), **pre-redaction digests omitted from ordinary API/UI responses (`COR-010`)**, React default escaping + strict CSP (`SEC-013`), explicit `UNCERTAIN` / `TRANSCRIPT_INCOMPLETE` / `UNCALIBRATED` badges (`NFR-019`). |
| **TB2 → TB7 (Services to Telemetry)** | Secret/PII leakage in logs, pre-redaction hash leakage, stack-trace leakage (`LLM08:2026`). | `structlog` scrubbing processor stripping tokens/secrets/raw transcripts/pre-redaction HMAC digests (`SEC-010`, `COR-010`), RFC 9457 error responses hiding internal stack traces/prompts (`SEC-020`). |
| **Supply Chain & Secrets** | Compromised packages (`LLM04:2026`), leaked credentials. | Frozen `uv.lock` & `package-lock.json` (`SEC-016a`), 0 unmitigated patched `HIGH`/`CRITICAL` CVEs (`SEC-016b`), `.env` excluded in `.gitignore` (`!.env.example` allowed), 0 hardcoded secrets (`SEC-006`). |
