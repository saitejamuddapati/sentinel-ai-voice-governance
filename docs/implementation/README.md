# SENTINEL Implementation Architecture Guide

**Repository:** `sentinel-ai-voice-governance`  
**Branch Baseline:** `feat/mvp-implementation`

---

## 1. Implemented Modular Monolith Packages (`src/sentinel/`)

| Package | Responsibility |
| :--- | :--- |
| `shared/` | Fail-closed `Settings` (`production` placeholder rejection), RFC 9457 error hierarchy (`errors.py`), RFC 8785 JCS + Ed25519 + Argon2id + HKDF `HmacKeyring` / `>=128-bit` `IdTokenKeyring` / AES-256-GCM `RawHashAesGcmKeyring` (`crypto.py`), cursor pagination, enums, & `PrincipalContext`. |
| `infrastructure/db/` | SQLAlchemy 2.x 23-table ORM (`models.py`), connection/readiness probe (`session.py`), and Alembic migration `migrations/versions/0001_initial_schema.py` with `audit_events` `REVOKE UPDATE, DELETE` for `sentinel_app`. |
| `observability/` | PII/secret/digest-scrubbing `structlog` JSON logger, W3C `traceparent` propagation, Prometheus counters/histograms (`/metrics`). |
| `modules/identity_access/` | Tenant-scoped `loginUser` (`tenant_slug`, `email`, `password`), sliding-window `429` rate limiter, 6-role RBAC guards, API credential hash verification, Screen 13 `/api/v1/users` management w/ `403` self-demotion guard. |
| `modules/tenant_management/` & `voice_agent_registry/` | Organizations, voice agents w/ `allowed_tool_catalog`, direct `voice_agent_policies`, and Ed25519 `tenant_signing_keys` lifecycle (`ACTIVE`, `ROTATING_GRACE`, `REVOKED`). |
| `modules/audit_events/` | Append-only SHA-256 hash-chained `AuditEvent` persistence. |
| `modules/agent_action_provenance/` | Pre-redaction Ed25519 verification over upstream-reproducible JCS v1.0 envelope (`tenant_slug`, `external_agent_key`, `external_call_id`, UTC `Z` `execution_timestamp` within `+300s`/`24h`), pre-insert replay check, & auth-context trust classification. |
| `modules/sensitive_data_protection/` | `PiiDetectorPort` (Verhoeff Aadhaar, Luhn card, PAN, IFSC, UPI, OTP/CVV, phone, email, API tokens), JSON depth/key limits, `>=128-bit` ID tokenization, & fail-closed redaction across all 7 surfaces. |
| `modules/conversation_processing/` | Unicode NFC normalization preserving Indic `ZWJ`/`ZWNJ`, C0/C1/BiDi/spoofing flags, canonical turn ordering, & call coverage status. |
| `modules/conversation_ingestion/` | `1 MB`/`500-turn` caps, versioned `HMACKeyring` idempotency, AES-256-GCM `raw_content_sha256_enc` (`FR-006`), concurrency-safe `SQLSTATE 23505` savepoint replay catcher, atomic DB + `OutboxEvent` persistence. |
| `modules/background_processing/` | `JobQueuePort` + `PostgresSkipLockedQueue`, stale lock reaper, jittered retries, `QUARANTINED_DLQ`. |
| `modules/policy_management/` | Draft 2020-12 JSON Schema check, empty-policy & ReDoS guards, explicit `non_overridable` materialization, immutable `PolicyVersion` lifecycle, & `10` FSI starter policies (`policies/starter/*.yaml`). |
| `modules/deterministic_evaluation/` | Track 1 evaluator implementing all 11 declarative operators without `eval()`. |
| `modules/contextual_ai_evaluation/` | Read-only Track 2 evaluator (`OfflineFallbackAIProvider` + `OpenAICompatibleAIProvider`), delimiter prompt isolation, circuit breaker, & schema v1.1/v1.2 gate. |
| `modules/evidence_verification/` | Backend `EvidenceVerifier` grounding `UTTERANCE_SPAN`, canonical `ACTION_RECORD`, and backend-certified `COVERAGE_CHECK` citations. |
| `modules/policy_coverage_aggregation/` & `risk_classification/` | Policy-specific evidence/provenance evaluation, 4-axis verdict aggregation, & honest `UNCALIBRATED` ordinal banding. |
| `modules/incident_management/`, `human_review/`, & `analytics/` | Escalated triage queue, atomic optimistic-locking `POST /reviews` (`409` on stale version, `403` `non_overridable` protection), & SQL overview telemetry. |
| `api/` & `cli.py` | FastAPI OpenAPI 3.1 routers (27 endpoints + `/metrics`) and `sentinel` CLI (`bootstrap-demo`, `worker`, `eval-batch`). |
| `frontend/` | React 19 + TypeScript + Vite SPA covering all 13 enterprise governance screens wired to live backend endpoints. |
