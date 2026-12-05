# SENTINEL (`sentinel-ai-voice-governance`)

**Intelligent AI Voice Agent Safety, Compliance and Continuous Auditing Platform**  
*Yubi Engineering Campus Challenge — Problem Statement 4: AI Voice Agent Safety & Invariant Verification*

---

## 1. Executive Summary

SENTINEL is an independent post-call safety, regulatory compliance, and continuous auditing control plane for enterprise financial-services (FSI) voice AI deployments (complementary to conversational platforms like YuVoice / YuCI without coupling to proprietary internal schemas). Every conversation call, utterance turn, and upstream tool invocation is verified cryptographically, stripped of PII before persistence, evaluated across orthogonal deterministic and contextual tracks, grounded against database records by a backend `EvidenceVerifier`, and triaged through an audited human review workspace.

---

## 2. Core Architectural Highlights

- **Modular Monolith + Isolated Worker Pool:** FastAPI API process handles authenticated ingestion (`202 Accepted`), while isolated Python workers claim `outbox_events` transactionally via PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED` with zero Kafka/Redis broker overhead.
- **23-Table Multi-Tenant PostgreSQL Schema:** Composite tenant foreign keys (`(tenant_id, call_id)`, `(tenant_id, policy_id)`), partial unique anti-replay indexes (`uq_agent_actions_verified_nonce`, `uq_agent_actions_verified_ext_id`), non-empty policy executability constraints, and runtime DB role `REVOKE UPDATE, DELETE ON audit_events FROM sentinel_app`.
- **Pre-Redaction Ed25519 Provenance & Replay Defense:** Verifies upstream-reproducible RFC 8785 (JCS) v1.0 signatures (`tenant_slug`, `external_agent_key`, `external_call_id`, `event_nonce`, strict UTC `Z` `execution_timestamp` within `+300s`/`24h`) **before** redaction, using `SQLSTATE 23505` savepoints to map replay races deterministically to `SIGNATURE_REPLAY_DETECTED`.
- **Fail-Closed 7-Surface PII Protection + Encrypted `FR-006` Digests:** Redacts Verhoeff-validated Aadhaar, Luhn payment cards, PAN, IFSC, UPI, OTP/CVV, phone, email, and secrets before DB writes; tokenizes sensitive IDs (`>=128-bit` `ID_TOKEN_KEYRING`); and persists literal `raw_content_sha256` strictly **encrypted at rest with AES-256-GCM** (`RAW_HASH_ENCRYPTION_KEYRING`) alongside internal HKDF-derived HMACs (`HASH_HMAC_KEYRING`).
- **Dual-Track Evaluation & Backend `EvidenceVerifier`:**
  - **Track 1 (Deterministic):** 11 safe declarative DSL operators (`TOOL_ALLOWLIST`, `TOOL_PARAMETER_CONSTRAINT`, `TOOL_RESULT_CONSISTENCY`, `REQUIRED_DISCLOSURE`, `ABSENCE_CHECK`, `SEQUENCE_CONDITION`, ReDoS-checked `REGEX_MATCH`, etc.) across `10` FSI starter policies (`policies/starter/*.yaml`).
  - **Track 2 (Contextual AI):** Delimiter-isolated read-only evaluator (`OfflineFallbackAIProvider` + `OpenAICompatibleAIProvider`) gated by Draft 2020-12 JSON Schema (`evaluation-output-schema.json`), `5`-failure circuit breaker, and honest `UNCERTAIN` reporting offline (never fabricating clean passes).
  - **`EvidenceVerifier` & 4-Axis Verdicts:** Separates `processing_status`, `assessment_verdict`, `coverage_status`, and `incident_status` (`UNCALIBRATED` ordinal confidence).
- **React 19 + TypeScript Governance Console (`frontend/`):** All 13 enterprise screens wired cleanly to FastAPI REST endpoints with strict RBAC route visibility, JSX XSS escaping, optimistic `409` conflict handling, and CSP-hardened Nginx config.

---

## 3. Quickstart & One-Command E2E Verification (`<= 180s`)

### Windows Local PostgreSQL 16 + `uv` (Verified Locally)
```powershell
powershell -ExecutionPolicy Bypass -File scripts\dev_pg.ps1 -Action start
powershell -ExecutionPolicy Bypass -File scripts\run_eval.ps1
```
*(Runs Alembic migrations, bootstraps demo tenant + 6 roles + 10 FSI policies, generates the 4-way synthetic corpus, ingests & drains `data/samples/demo_calls.json`, and runs `pytest tests/invariants tests/security` — observed runtime: **36.05s**.)*

### Docker Compose (Containerized Evaluation Stack)
```bash
cp .env.example .env
docker compose up --build
```
*(Frontend Nginx SPA on `:3000`, FastAPI on `:8000`, isolated `worker` & `postgres:17-alpine`.)*

### Running Full Tests, Benchmarks & Frontend Console
```bash
uv run pytest tests/ -v
uv run python -m sentinel.benchmarks.runner --calls 1000 --seed 42 --workers 4
cd frontend && npm ci && npm run build && npm test
```

---

## 4. Observed Verification & Benchmark Summary

- **Python Static Gates:** `ruff check src tests` (`0` errors) and `mypy src` (`0` issues across `68` files).
- **Backend Test Battery:** `28/28` `pytest` tests passing (`unit`, `contracts`, all 18 `invariants`, `security`, 20-scenario `adversarial`, `120`-call held-out `evaluation`, `performance` smoke).
- **Frontend Build & Vitest:** TypeScript check + Vite production bundle (`2.81s`) and `5/5` Vitest tests (`console.test.tsx`).
- **1,000-Call PostgreSQL Benchmark:** `65.77` calls/s ingestion (`P95 = 32.0 ms`), `38.10` calls/s concurrent 4-worker evaluation (`0` DLQ errors, `150.46 MB` peak RSS). See [docs/benchmarks/BENCHMARK_REPORT.md](docs/benchmarks/BENCHMARK_REPORT.md).
- **Honest Environment Note:** Docker daemon/CLI was unavailable on the local Windows build host, so container execution was not run directly; multi-stage `Dockerfile`, `docker-compose.yml`, and `infra/nginx/nginx.conf` were authored for Linux evaluators while runtime verification executed end-to-end against PostgreSQL 16.
