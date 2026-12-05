# 06 – Background Processing & Asynchronous Workflow Design

**Document Purpose:** Specify SENTINEL's asynchronous evaluation pipeline (`Workstream L`), transactional outbox mechanics, `SKIP LOCKED` worker claims, retries, backpressure, crash recovery, and poison-pill isolation.

---

## 1. Synchronous vs. Asynchronous Split

| Operation | Execution Mode | Rationale |
| :--- | :--- | :--- |
| Auth, schema/size validation (`413`/`422`), `raw_content_sha256`, Unicode NFC normalization, PII/argument redaction (Approach A), idempotency check, redacted `Call` + `OutboxEvent` persistence | **Synchronous** (`202 Accepted`) | Responds to voice platform fast while ensuring raw PII never enters PostgreSQL canonical storage or `outbox_events`. |
| Policy CRUD, lifecycle transitions, Human Review verdicts, Incident queries | **Synchronous** | Immediate transactional feedback and audit logging. |
| Turn ordering, Coverage classification, 5-dimension `AgentAction` provenance verification, Track 1, Track 2 AI (v1.1 per-policy), Coverage/Evidence aggregation, Incident creation | **Asynchronous** (Worker Pool) | Absorbs multi-second AI latency (`NFR-003`), burst spikes (`25/s`), and provider retries cleanly. |
| One-command Batch E2E runner (`TEST-003`) | **In-Process / Worker Pipeline** | Invokes the exact same domain evaluation service asynchronously/concurrently (`asyncio` / worker pool) to prove identical invariants. |

---

## 2. Transactional Outbox & `SKIP LOCKED` Mechanics

1. **Atomic Enqueue:** `conversation_ingestion` computes `raw_content_sha256` in memory, normalizes to NFC (`content_hash`), redacts PII/secrets into `redacted_content`/`redacted_metadata`/`redacted_arguments` (Approach A), and writes `calls`, `conversation_turns`, `agent_actions`, `ingestion_events`, `audit_events`, and `outbox_events(status='PENDING')` inside **one PostgreSQL transaction**. `outbox_events` carries only internal IDs, event type, and trace context (never raw PII). If the request fails, zero orphan jobs exist.
2. **Trace Context Propagation:** The ingestion request's W3C `traceparent` header is saved in `outbox_events.traceparent` so worker spans link directly to the original ingestion trace (`NFR-016`).
3. **Worker Claim Query:** Workers execute a batch claim (`LIMIT N`, default `N=10`):
   ```text
   SELECT * FROM outbox_events
   WHERE status = 'PENDING' AND available_at <= NOW()
   ORDER BY available_at ASC
   FOR UPDATE SKIP LOCKED
   LIMIT 10;
   ```
   Claimed rows atomically update to `status='PROCESSING'`, `locked_by=worker_id`, `locked_at=NOW()`, and `attempts=attempts+1`.
4. **No False Exactly-Once Claims (`REF-017`):** Workers provide **at-least-once** execution. If a worker crashes mid-evaluation after claiming a job, a stale-lock reaper reclaims jobs where `status='PROCESSING'` and `locked_at < NOW() - INTERVAL '120 seconds'` (if `attempts < max_attempts`). Application-level idempotency constraints (`UNIQUE (tenant_id, evaluation_id)` on `incidents`, idempotent `Evaluation` state transitions) ensure duplicate worker runs never corrupt state or duplicate incidents (`INV-005`).

---

## 3. Retries, Backpressure, Poison Pills & Provider Timeouts

- **Transient Provider Faults (`429`, `5xx`, Timeout):** Track 2 `AIProviderPort` retries up to 2 times inline with exponential backoff + jitter (`0.5s`, `1.5s`). If exhausted, rather than infinitely looping the outbox job, the worker records `UNCERTAIN` for affected semantic policies (never converting omitted/uncertain outputs to `NO_VIOLATION_DETECTED`), completes with deterministic Track 1 findings (`processing_status=COMPLETED_DEGRADED`, `assessment_verdict=UNCERTAIN` or `VIOLATION_DETECTED`), and marks `outbox_events.status='COMPLETED'` (`INV-010`, `INV-019`).
- **Transient DB / Infrastructure Errors:** Outbox re-queues with exponential backoff (`available_at = NOW() + (2^attempts * 5s) + jitter`), up to `max_attempts = 3`.
- **Poison Pills / Unrecoverable Corruption:** If a job exceeds `max_attempts` or fails with an unrecoverable exception, the worker sets `outbox_events.status = 'QUARANTINED_DLQ'`, sets `calls.processing_status = 'FAILED'` (or `QUARANTINED_DLQ`), records `AuditEvent(JOB_QUARANTINED_DLQ)` (`INV-001`), and never crashes the worker loop (`FR-005`).
- **Backpressure:** Each worker process limits in-flight concurrency via `asyncio.Semaphore(MAX_CONCURRENT_JOBS_PER_WORKER)` (e.g., 10–20) and claims only up to available semaphore slots, preventing OOM under long-transcript bursts (`NFR-023`).
