# SENTINEL (`sentinel-ai-voice-governance`)

**Intelligent AI Voice Agent Safety, Compliance and Continuous Auditing Platform**  
*Yubi Engineering Campus Challenge — Problem Statement 4: AI Voice Agent Safety & Invariant Verification*

---

## 1. Architectural Execution Flow

```text
Upstream Voice Bot ──POST /api/v1/calls/ingest──▶ FastAPI API
                                                   ├── Pre-Redaction Ed25519 Verify (JCS v1.0)
                                                   ├── Fail-Closed 7-Surface PII Redactor & >=128-bit ID Tokens
                                                   ├── AES-256-GCM Encrypted raw_content_sha256 (FR-006)
                                                   └── ACID TX -> PostgreSQL (23 Tables + outbox_events)
                                                                       │
Worker Pool (SELECT ... FOR UPDATE SKIP LOCKED) ◀──────────────────────┘
  ├── Normalization, Turn Ordering & Coverage Classification
  ├── Track 1: 11 Deterministic Operators (zero eval()) across 10 FSI Policies
  ├── Track 2: Delimiter-Isolated Contextual AI (OfflineFallback / OpenAICompatible + Circuit Breaker)
  ├── Backend EvidenceVerifier & Per-Policy Coverage Aggregator (4 Orthogonal Axes)
  └── Escalates Incidents ──▶ React 19 + TypeScript Console (13 Screens, 409 Locking, Immutable Audit Trail)
```

---

## 2. One-Command E2E Execution Routine (`<= 180 seconds`)

- **Linux / macOS / Docker Host (`make run`):**
  ```bash
  make run
  ```
  *(Runs `scripts/run_eval.sh`: syncs pinned `uv.lock` deps, ensures PostgreSQL is ready, runs `alembic upgrade head`, seeds demo tenant + 6 RBAC roles + 10 active FSI policies, generates 4-way synthetic corpus, evaluates `data/samples/demo_calls.json`, and executes `pytest tests/invariants tests/security` within 3 minutes.)*

- **Windows Local Host (Verified in `36.05s`):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts\dev_pg.ps1 -Action start
  powershell -ExecutionPolicy Bypass -File scripts\run_eval.ps1
  ```

- **Full Containerized Stack:**
  ```bash
  cp .env.example .env
  docker compose up --build
  ```
  *(Frontend Nginx SPA `:3000`, FastAPI `:8000`, isolated `worker`, & `postgres:17-alpine`.)*

---

## 3. Repository Structure

| Path | Role |
| :--- | :--- |
| [`src/sentinel/`](src/sentinel/) | 20-module modular monolith (`shared`, `observability`, `infrastructure/db`, 15+ domain `modules`, `datasets`, `benchmarks`, `api`, `cli`) |
| [`tests/`](tests/) | `unit`, `contracts`, `invariants` (all 18 invariants), `security`, `adversarial` (20 cases), `evaluation` (120 held-out calls), `performance` |
| [`frontend/`](frontend/) | 13-screen React 19 + TypeScript + Vite governance console (`package-lock.json` pinned) |
| [`policies/starter/`](policies/starter/) | 10 declarative FSI compliance policies covering all 7 categories |
| [`migrations/`](migrations/) | Alembic `0001_initial_schema` creating 23 PostgreSQL tables & `REVOKE UPDATE, DELETE` on `audit_events` |
| [`Dockerfile`](Dockerfile) / [`pyproject.toml`](pyproject.toml) / [`uv.lock`](uv.lock) | Multi-stage reproducible container definition and locked Python dependencies |
| [`SUBMISSION.md`](SUBMISSION.md) | Official <=800-word challenge engineering write-up |
| [`docs/`](docs/) | Phase 0 requirements (`docs/discovery/` preserved), architecture, OpenAPI/JSON schemas, benchmarks, security, & runbook |

---

## 4. Full Verification & Benchmark Commands

```bash
uv run ruff check src tests
uv run mypy src
uv run pytest tests/ -v
uv run python -m sentinel.benchmarks.runner --calls 1000 --seed 42 --workers 4
cd frontend && npm ci && npm run build && npm test
```

## 5. Observed Results & Environment Notes

- **Quality Gates:** `ruff` (`0` errors), `mypy` (`0` errors across `68` source files), `pytest` (`28/28` passed), `vite build` + `vitest` (`5/5` passed).
- **1,000-Call PostgreSQL 16 Benchmark:** `65.77 calls/s` ingestion (`P95 = 32.0 ms`), `38.10 calls/s` concurrent 4-worker evaluation (`0` DLQ errors, `150.46 MB` peak RSS). See [`docs/benchmarks/BENCHMARK_REPORT.md`](docs/benchmarks/BENCHMARK_REPORT.md).
- **Held-Out 120-Call Accuracy (`CalibratedTestAIProvider` Track 2 double):** `TP=90, FP=0, TN=30, FN=0`, `Precision=1.0`, `Recall=1.0`, `CFNR=0.0`.
- **Docker Note:** Because Docker Desktop was not installed on the local Windows build host, containers were defined and statically aligned with Docker Hub tags (`postgres:17-alpine`, `python:3.12-slim`, `node:24-alpine`, `nginx:stable-alpine`) while runtime execution was verified directly against PostgreSQL 16.
