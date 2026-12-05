# SENTINEL Operations & Key Management Runbook

## 1. Local & Containerized Deployment

- **PostgreSQL Initialization & Migrations:**
  - Containerized (`docker-compose.yml`): `postgres:17-alpine` initializes `sentinel_admin` + restricted runtime role `sentinel_app` (`infra/postgres/init-roles.sql`), followed by `migrate` running `alembic upgrade head && sentinel bootstrap-demo`.
  - Windows Local Host (`scripts/dev_pg.ps1` / `scripts/run_eval.ps1`): Launches project-isolated PostgreSQL 16 (`127.0.0.1:55432`, `.local/pgdata`), applies `alembic upgrade head`, seeds 10 FSI policies (`POL-FSI-*`), runs sample batch, and executes core pytest gates in `~36s`.
- **Docker Note:** On environments without Docker daemon/CLI installed, `uv` + PostgreSQL 16+ + Node 24/Vite run natively via `scripts/run_eval.ps1` and standard `uvicorn` / `sentinel worker` processes.

## 2. Keyring Rotation Procedures

1. **HMAC Keyring (`HASH_HMAC_KEYRING`)**:
   - Add new key (`hmac-v2`) with `"status": "ACTIVE"`, mark `hmac-v1` as `"VERIFY_ONLY"`, and update `HASH_HMAC_ACTIVE_KEY_ID=hmac-v2`. Once replay/idempotency retention passes, transition `hmac-v1` to `"RETIRED"`.
2. **AES-256-GCM Raw Hash Keyring (`RAW_HASH_ENCRYPTION_KEYRING`)**:
   - Add new 32-byte key (`rawhash-v2`) as `"ACTIVE"`, demote `rawhash-v1` to `"DECRYPT_ONLY"`, update `RAW_HASH_ENCRYPTION_KEY_ID=rawhash-v2`.
3. **Identifier Tokenization Keyring (`ID_TOKEN_KEYRING`)**:
   - Keep historical keys as `"VERIFY_ONLY"` across the full retention horizon so duplicate/replay lookups continue matching across `candidate_tokens()`.
4. **Upstream Ed25519 Agent Keys (`POST /api/v1/integrations/signing-keys`)**:
   - Register new public key (`ACTIVE`) scoped to tenant + optional `voice_agent_id`, move previous key to `ROTATING_GRACE`, and set compromised keys to `REVOKED` immediately.

## 3. Outbox Worker & DLQ Recovery

- Run standalone worker: `uv run sentinel worker` (or one-shot drain `uv run sentinel worker --once`).
- Failed jobs retry with exponential jitter until `WORKER_MAX_ATTEMPTS` (`4`), after which `outbox_events.status` and `calls.processing_status` move to `QUARANTINED_DLQ` and emit `CALL_QUARANTINED_DLQ` audit events.
- Probe liveness/readiness: `GET /healthz` and `GET /readyz`. Prometheus metrics: `GET /metrics`.
