# SENTINEL — Final Challenge Submission Summary

**Project:** SENTINEL (`sentinel-ai-voice-governance`) — Intelligent AI Voice Agent Safety, Compliance and Continuous Auditing Platform  
**Challenge:** Yubi Engineering Campus Challenge — Problem Statement 4 (AI Voice Agent Safety & Invariant Verification)  
**Target Implementation Branch:** `feat/mvp-implementation` (Phase 0 Requirements Baseline preserved verbatim under `docs/discovery/`)

---

## 1. Problem & Challenge Alignment

Enterprise financial voice AI systems face high-stakes failure modes: unverified tool invocations, contradictions between spoken promises and backend ledger outcomes, missing regulatory disclosures, PII leakage, and prompt-injection hijacking. SENTINEL addresses Problem Statement 4 as an **independent post-call safety and compliance governance control plane** complementary to voice platforms such as YuVoice and call-monitoring workflows such as YuCI—making zero claims of proprietary upstream wire compatibility while exposing vendor-neutral OpenAPI 3.1 contracts and signed action provenance envelopes.

## 2. System Architecture & Data Layer

SENTINEL adopts a **20-module modular monolith** (`FastAPI`, `Pydantic v2`, `SQLAlchemy 2.x`, `psycopg3`, `Alembic`, `uv`) paired with an isolated worker process polling PostgreSQL `outbox_events` via **`SELECT ... FOR UPDATE SKIP LOCKED`**. Eliminating unnecessary message brokers (Kafka/Redis) keeps deployment lightweight behind explicit `JobQueuePort`, `AIProviderPort`, and `PiiDetectorPort` abstractions. The normalized PostgreSQL schema enforces **23 physical tables** with composite tenant foreign keys, non-empty policy executability constraints, partial unique anti-replay indexes, and `REVOKE UPDATE, DELETE ON audit_events` on the runtime `sentinel_app` DB role.

## 3. Dual-Track Policy Engine & Invariant Verification

- **Track 1 (Deterministic Engine):** Safely evaluates all **11 declarative operators** (`TOOL_ALLOWLIST`, `TOOL_PARAMETER_CONSTRAINT`, `TOOL_RESULT_CONSISTENCY`, `REQUIRED_DISCLOSURE`, `ABSENCE_CHECK`, `SEQUENCE_CONDITION`, `SPEAKER_ROLE_MATCH`, `PHRASE_MATCH`, `FORBIDDEN_PHRASE`, `REQUIRED_PHRASE`, and ReDoS-guarded `REGEX_MATCH`) with zero `eval()` execution across **10 FSI starter policies** (`policies/starter/`). Critical `non_overridable` deterministic findings cannot be dismissed in human review.
- **Track 2 (Contextual AI Evaluator):** Wraps redacted-only transcripts inside strict untrusted delimiters with zero tool bindings, validated against Draft 2020-12 JSON Schema `evaluation-output-schema.json`, guarded by a 5-failure circuit breaker. In `offline_fallback` mode, semantic policies honestly emit `UNCERTAIN` with `ModelRun` telemetry rather than fabricating clean compliance.
- **Backend `EvidenceVerifier` & 4-Axis Verdicts:** Ground-truth verifies `UTTERANCE_SPAN` transcript offsets, canonical `ACTION_RECORD` summaries, and backend-certified `COVERAGE_CHECK` `check_summary` attributions, rejecting AI hallucinations (`EVALUATION_INTEGRITY_ERROR`). Policy coverage records per-policy evidence/provenance satisfaction across orthogonal `processing_status`, `assessment_verdict`, `coverage_status`, and `incident_status` axes (`UNCALIBRATED` ordinal confidence).

## 4. Security, Privacy & Cryptographic Provenance

- **Upstream-Reproducible Ed25519 Verification:** Verifies RFC 8785 (JCS) v1.0 signatures (`tenant_slug`, `external_agent_key`, `external_call_id`, `event_nonce`, UTC `Z` `execution_timestamp` within `+300s`/`24h`) **in memory before redaction**, resolving `SQLSTATE 23505` concurrent replay races atomically into `SIGNATURE_REPLAY_DETECTED`.
- **Fail-Closed 7-Surface PII Protection:** Redacts Verhoeff Aadhaar, Luhn payment cards, PAN, IFSC, UPI, OTP/CVV, phone, email, and credentials; enforces Unicode NFC normalization preserving Indic glyphs; tokenizes sensitive IDs (`>=128-bit` `ID_TOKEN_KEYRING`); and persists literal `FR-006` `raw_content_sha256` encrypted at rest via **AES-256-GCM** (`RAW_HASH_ENCRYPTION_KEYRING`) plus versioned keyed HMACs (`HASH_HMAC_KEYRING`)—never exposing pre-redaction digests on ordinary APIs or logs.
- **RBAC & Audit Integrity:** 6-role tenant-scoped authentication (Argon2id + HS256 JWT + peppered API keys, `429` login throttling, `403` self-demotion guard, immutable hash-chained `AuditEvent`).

## 5. Enterprise Governance Console (`frontend/`)

Built all **13 React 19 + TypeScript screens** (`Vite` + `TanStack Query`) wired to live backend endpoints: tenant login, overview metrics, voice agent registry, redacted conversation explorer with Auditor Integrity Report, evaluation policy-coverage matrix, evidence-highlighted findings, incident queue, split-pane human review workspace with `409` optimistic locking, declarative policy builder, version diff/lifecycle history, readiness monitoring, Ed25519/API-key management, and RBAC user administration.

## 6. Empirical Benchmarks & Observed Test Results

- **One-Command E2E Runner (`scripts/run_eval.ps1`):** Executed Alembic migration, 10-policy bootstrap, sample evaluation (`6 VIOLATION_DETECTED`, `4 UNCERTAIN` offline), and invariant/security tests in **36.05 seconds** (under `180s` limit).
- **Bounded 1,000-Call PostgreSQL Benchmark:** `65.77` calls/s ingestion (`P95 = 32.0 ms`), `38.10` calls/s 4-worker evaluation (`0` DLQ errors, `150.46 MB` peak RSS).
- **Held-Out 120-Call Corpus (`CalibratedTestAIProvider` double for Track 2):** `TP = 90`, `FP = 0`, `TN = 30`, `FN = 0` (`Precision = 1.0`, `Recall = 1.0`, `CFNR = 0.0`).
- **Automated Verification:** `ruff check src tests` (`0` errors), `mypy src` (`0` errors, `68` files), `28/28` pytest suites passing, `vite build` + `5/5` Vitest frontend tests passing. *(Local host lacked Docker daemon, so `Dockerfile`/`docker-compose.yml` target evaluator Docker environments while all live execution tests ran natively on PostgreSQL 16 + Python 3.12.)*

## 7. Key Artifacts & Evaluation Commands

- **Runner:** `powershell -ExecutionPolicy Bypass -File scripts\run_eval.ps1` | `uv run pytest tests/ -v`
- **Benchmark:** `uv run python -m sentinel.benchmarks.runner --calls 1000 --seed 42 --workers 4`
- **Docs & Evidence:** `docs/implementation/README.md`, `docs/benchmarks/BENCHMARK_REPORT.md`, `docs/security/SECURITY_VERIFICATION_SUMMARY.md`, `docs/operations/RUNBOOK.md`, `AI_ASSISTANCE_AUDIT.md`, `BUILD_STATUS.md`.
