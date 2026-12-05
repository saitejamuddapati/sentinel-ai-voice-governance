# 10 – Deployment Architecture

**Document Purpose:** Define SENTINEL's containerized local/challenge deployment (`ADR-012`) and horizontal production topology, ensuring the single-command ≤3-minute E2E constraint (`YUBI-008`) is reliably met.

---

## 1. Docker Compose Service Topology (Challenge & Local Dev)

| Service | Supported Line / Runtime Target (Pinned in Phase 2) | Ports | Responsibilities & Healthcheck |
| :--- | :--- | :--- | :--- |
| **`postgres`** | `PostgreSQL 17` (official image pinned in Phase 2 Compose/lock) | `5432` (internal) | Durable store; `pg_isready` healthcheck; initializes DB + restricted app DB role. |
| **`api`** | `Python 3.12+` slim (multi-stage `uv --frozen`) | `8000` | Runs Alembic migrations on startup (or init step), FastAPI (`0.x` + Pydantic v2) + Uvicorn, synchronous Approach A redaction; root `/readyz` healthcheck. |
| **`worker`** | Same image as `api` (`sentinel worker`) | Metrics `9090` | Polls `outbox_events` (`SKIP LOCKED`), runs turn ordering, coverage classification, 5-dimension `AgentAction` provenance, Track 1, Track 2 (v1.1 per-policy), incidents, audit. |
| **`frontend`** | `Node.js Active LTS` builder → `Nginx stable` | `3000` / `80` | Serves static React 19 + TypeScript + Vite SPA + proxies `/api/*` and `/healthz`/`/readyz` to `api:8000` with strict CSP headers. |

---

## 2. One-Command End-to-End Execution Design (`YUBI-008`, `TEST-003`)

To guarantee clean build + execution within **≤ 180 seconds**:
1. **Single Documented Command** (e.g., `./scripts/run-eval.sh` or `docker compose up --build --abort-on-container-exit eval-runner` / `make eval`):
   - Builds pinned containers using `uv sync --frozen --no-dev` (wheel-cached, ~15–25s).
   - Starts `postgres` + waits for `pg_isready` (~5s).
   - Applies Alembic migrations & seeds tenant, agents, and 10 illustrative starter policies (~5s).
   - Runs `sentinel eval-batch` on the **sample dataset + small representative adversarial subset** via the full ingestion → worker → evaluation → incident/audit pipeline in offline/deterministic mode (or live LLM if API key is explicitly provided) (~10–25s).
   - Executes `pytest` core invariant suite (`TEST-004`) (~10s).
   - Prints structured JSON/table summary (counts, verdicts, invariant pass/fail, latency percentiles) and exits `0` cleanly — total wall-clock target **~45–90 seconds** (well inside the 180s ceiling).

---

## 3. Environment Configuration (`.env.example` Contract)
`.gitignore` permits `.env.example` (`!.env.example`) while blocking `.env` and secrets:
- `DATABASE_URL` (restricted app role), `MIGRATION_DATABASE_URL` (admin role for `REVOKE UPDATE, DELETE` on `audit_events`)
- `JWT_SIGNING_KEY` (required non-default in production), `API_KEY_PEPPER`, `HASH_HMAC_ACTIVE_KEY_ID`, `HASH_HMAC_KEYRING` (versioned HMAC keyring), `ID_TOKEN_ACTIVE_KEY_ID`, `ID_TOKEN_KEYRING` (`>=128-bit` identifier tokenization keyring), `RAW_HASH_ENCRYPTION_KEY_ID`, `RAW_HASH_ENCRYPTION_KEYRING` (AES-256-GCM keyring for `raw_content_sha256_enc`, never in DB)
- `AI_PROVIDER_MODE` (`offline_fallback` | `openai_compatible` | `local_http`), `AI_PROVIDER_BASE_URL`, `AI_PROVIDER_API_KEY`, `AI_PROVIDER_TIMEOUT_SECONDS=10`
- `PII_DETECTOR_MODE` (`deterministic_core` | `presidio_spacy`)
- `OTEL_EXPORTER_OTLP_ENDPOINT` (optional; defaults to disabled/console)
