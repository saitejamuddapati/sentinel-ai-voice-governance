**Submission Header:** Problem 4 – AI Voice Agent Safety & Invariant Verification  
**Candidate Name:** Muddapati Sai Teja  
**Institution & Roll Identifier:** VIT-AP | 23BCE9766  
**GitHub Repository Link:** https://github.com/saitejamuddapati/sentinel-ai-voice-governance  
**Target Commit Hash:** `172752242e920c069e237fd038bb20de69b1b8ab`

---

## 1. Problem Definition
Autonomous voice agents in financial services risk executing unauthorized tools, contradicting backend APIs verbally, omitting legal disclosures, leaking PII (PAN, Aadhaar, OTP), or falling for prompt injection. Problem 4 requires a rigorous, reproducible validation framework to continuously audit voice agents at **100,000 daily calls** (~1.16 calls/s 24h mean; ~2.78 calls/s 10h daytime mean; ~25 calls/s burst) with strict safety invariants and zero silent compliance assumptions.

## 2. Solution Approach with Usecase
SENTINEL operates as an independent post-call safety and compliance control plane complementary to voice platforms (YuVoice/YuCI) without proprietary coupling:
1. Voice platform submits call transcript, metadata, and optional `AgentAction` records via `POST /api/v1/calls/ingest` (`Idempotency-Key` protected).
2. SENTINEL verifies pre-redaction Ed25519 signatures (RFC 8785 JCS v1.0) in memory, strips PII across 7 surfaces fail-closed before persistence, tokenizes sensitive IDs (`>=128-bit`), encrypts raw SHA-256 digests (`AES-256-GCM`), and enqueues an outbox job atomically (`202 Accepted`).
3. Workers claim jobs via PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED`, classify coverage, run deterministic + contextual tracks, ground citations through `EvidenceVerifier`, and escalate incidents.
4. Reviewers triage evidence in the UI and submit audited verdicts (`409` optimistic locking; `non_overridable` CRITICAL protection).

*Decision Trade-off:* Post-call async auditing (`ADR-005`) keeps zero latency impact on live telephony while auditing every completed call deterministically.

## 3. User Interface Design
Built a 13-screen React 19 + TypeScript console (`frontend/`) wired live to FastAPI REST APIs: tenant login, safety overview, voice agents, redacted call explorer + Auditor Integrity Report, 4-axis evaluation matrix, typed findings, incidents, split-pane human review workspace, policy builder, immutable version lifecycle, performance/readiness telemetry, Ed25519/API-key settings, and 6-role RBAC users. React JSX escaping blocks XSS; UI displays `UNCERTAIN`/`UNCALIBRATED` cleanly without misleading `"SAFE"` labels.

## 4. System Architecture & Technical Approach
- **Arrival Math:** $100{,}000 / 86{,}400\text{s} \approx 1.16\text{ calls/s}$ (24h) and $100{,}000 / 36{,}000\text{s} \approx 2.78\text{ calls/s}$ (10h peak). By Little's Law ($L = \lambda \cdot \bar{W}$), fast deterministic checks ($\bar{W} \approx 26\text{ ms}$) require minimal concurrency, while live LLM calls need horizontal async workers.
- **Stack & Primitives:** Python 3.12 modular monolith (20 modules, FastAPI, Pydantic v2, SQLAlchemy 2.x, psycopg3, `uv.lock`) + PostgreSQL (23 tables, partial unique indexes, composite tenant FKs). Track 1 evaluates **11 safe DSL operators** (`TOOL_ALLOWLIST`, `TOOL_PARAMETER_CONSTRAINT`, `TOOL_RESULT_CONSISTENCY`, `ABSENCE_CHECK`, ReDoS-checked `REGEX_MATCH`, etc.) without `eval()`. Track 2 isolates redacted text inside untrusted delimiters with Draft 2020-12 schema gating (`evaluation-output-schema.json`) and a 5-failure circuit breaker; `offline_fallback` honestly outputs `UNCERTAIN`.

## 5. Invariants, Concurrency & Edge Conditions
Enforces all 18 invariants (`tests/invariants/`): tenant isolation (`404` BOLA), fail-closed PII abort, grounded `EvidenceReference` citations, version-pinned evaluations, idempotency retries (`HMACKeyring`), `SKIP LOCKED` + `QUARANTINED_DLQ`, `SQLSTATE 23505` savepoint replay conversion (`SIGNATURE_REPLAY_DETECTED`), `REVOKE UPDATE, DELETE ON audit_events` on `sentinel_app`, `409` review locks, and `non_overridable` CRITICAL protection. Verified across 20 adversarial cases (Telugu NFC preserving `ZWJ`/`ZWNJ`, BiDi/zero-width spoofing, ReDoS, depth-16 JSON cap, prompt injection, key rotation/tamper).

## 6. Empirical Benchmarks & Performance Metrics
Evaluated locally on Windows 11 (Python 3.12.10, 16 CPUs, PostgreSQL 16.15, `offline_fallback`):
- **1,000-Call Benchmark (`--seed 42 --workers 4`):** Ingestion **`65.77 calls/s`** (`P95 = 32.0 ms`, `15.204 s` wall); 4-worker evaluation **`38.10 calls/s`** (`1,000` drained in `26.25 s`, `0` DLQ errors, `150.46 MB` peak RSS; queued E2E `P50=22.78 s`, `P95=25.52 s`).
- **Held-Out 120-Call Accuracy (synthetic Track 2 double):** `TP=90, FP=0, TN=30, FN=0`, `Precision=1.0`, `Recall=1.0`, `CFNR=0.0`.
- **E2E & Docker Verification:** `scripts/run_eval.ps1` finished in **`36.05 s`** (ceiling `180 s`). Full `docker compose up -d --build` stack (`postgres:17-alpine`, `migrate`, `api`, `worker`, `frontend` Nginx) built cleanly and passed live `/readyz` (`200`), JWT login, PII redaction, & async worker evaluation (`565.82 ms`).

## 7. Trade-Off Analysis & Scalability Limits
Using PostgreSQL `SKIP LOCKED` over Kafka/Redis prevents dual-write inconsistency and infra bloat for MVP (`ADR-005`), abstracted via `JobQueuePort`. **10× bottlenecks (`1M calls/day`, ~27.8 calls/s mean, ~250 calls/s burst):** (1) single-process login rate limiter & single DB write primary; (2) unpartitioned `audit_events`/`ingestion_events` growth (`~365M rows/yr`); (3) external LLM HTTP latency (`~1.5s/call`). **Remediation:** swap `JobQueuePort` to Kafka, enable PostgreSQL monthly range partitioning + PgBouncer, move throttling to Redis/Valkey, and autoscale async LLM workers.

## 8. AI Assistance Audit Log (Mandatory)
- **Tools Used:** Antigravity Agentic AI Assistant (Google DeepMind / Gemini) for architecture, code/UI scaffolding, and tests under human validation.
- **Flaws Caught & Fixed:** Early AI-designed JCS signing payloads embedded server-only UUIDs (`tenant_id`, `voice_agent_id`) irreproducible by external callers—diagnosed in preflight and replaced with `tenant_slug`/`external_agent_key`. Later, `validate_and_materialize_policy` failed (`None is not of type 'object'`) on deterministic-only policies because `semantic_criteria=None` violated Draft 2020-12 schema—fixed by stripping null `semantic_criteria` before validation.
