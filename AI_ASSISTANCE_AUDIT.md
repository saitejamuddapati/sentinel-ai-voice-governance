# AI Assistance Transparency & Audit Log

**Project:** SENTINEL (`sentinel-ai-voice-governance`) — Yubi Engineering Campus Challenge (Problem Statement 4)

## 1. Role of AI Engineering Tools

Antigravity AI engineering assistants were used to accelerate requirements elicitation, multi-phase architectural alignment, backend/frontend scaffolding, test-suite generation, and documentation synthesis under continuous deterministic verification and human review.

## 2. Verification & Independent Validation Controls

Every artifact generated with AI assistance was independently subjected to deterministic automated verification before acceptance:
- **Schema & API Contracts:** Verified against JSON Schema Draft 2020-12 (`policy-schema.json`, `evaluation-output-schema.json`, `agent-action-schema.json`) and OpenAPI 3.1 runtime route parity (`tests/contracts/test_openapi_contracts.py`).
- **Static Quality Gates:** Enforced `ruff check src tests` (0 errors) and strict `mypy src` across all 68 Python modules plus `tsc --noEmit` across the TypeScript frontend.
- **Live Database & Security Verification:** Executed against PostgreSQL 16 verifying all 23 relational constraints, `sentinel_app` DB privilege restrictions (`audit_events` `REVOKE UPDATE, DELETE`), `SQLSTATE 23505` replay recovery, pre-redaction Ed25519 verification, AES-256-GCM raw hash encryption, RBAC/BOLA enforcement, and all 18 mandatory MVP invariants.
- **No Unverified Claims:** All latency, throughput, and held-out classification figures reported in `docs/benchmarks/BENCHMARK_REPORT.md`, `README.md`, and `SUBMISSION.md` come strictly from observed tool runs recorded in this repository. External Docker build execution is explicitly documented as unexecuted due to absent Docker daemon in the local build host.
