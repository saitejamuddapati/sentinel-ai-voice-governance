# ADR-005: Background Task Processing

- **1. Decision ID:** `ADR-005`
- **2. Title:** PostgreSQL `SKIP LOCKED` + Transactional `outbox_events` Behind `JobQueuePort`
- **3. Status:** Accepted (Phase 1)
- **4. Context:** Asynchronous evaluation decouples fast HTTP ingestion (`202 Accepted`) from multi-second Track 1/2 auditing (`NFR-003`). The workload is 100,000 calls/day (~1.16 calls/s 24h mean, ~2.78 calls/s 10h distribution, 25/s short burst).
- **5. Problem:** Compare database-backed queuing, Redis/Valkey-backed queues, and distributed event streaming (Kafka) without over-engineering.
- **6. Options Considered:** (A) PostgreSQL `outbox_events` + `SELECT ... FOR UPDATE SKIP LOCKED` behind a `JobQueuePort` interface; (B) Valkey (BSD) + Dramatiq or Celery; (C) Apache Kafka.
- **7. Advantages:** Option A commits the `Call` + `IngestionEvent` + `outbox_events` job in **one atomic ACID transaction** (eliminating dual-write drift), removes Redis/Valkey/Kafka infrastructure entirely for the ≤3-min Docker Compose run, and isolates queue mechanics behind `JobQueuePort`.
- **8. Disadvantages:** Lower absolute peak ceiling than Kafka/Valkey (thousands/sec vs. millions/sec) and requires `available_at` polling/wake optimization and retention cleanup of completed `outbox_events`.
- **9. Selected Approach:** **Option A — PostgreSQL `outbox_events` + `SKIP LOCKED` worker pool behind `JobQueuePort`.**
- **10. Reasons:** At 1.16–2.78 calls/s (and 25/s bursts), Postgres `SKIP LOCKED` handles 500+ jobs/sec easily with zero extra broker services, zero AGPL/SSPL Redis license friction, and strict transactional outbox atomicity.
- **11. Security Implications:** Minimizes network attack surface (one fewer broker service to secure/authenticate); job payloads reference only `call_id` + `tenant_id` over already-redacted canonical storage (Approach A) rather than storing or duplicating raw PII in `outbox_events` or an external broker.
- **12. Performance Implications:** Batch-claiming (`LIMIT N FOR UPDATE SKIP LOCKED`) + `LISTEN/NOTIFY` wakeups deliver sub-50ms queue dispatch latency at target scale.
- **13. Alternatives Rejected:** Option B (Valkey + Dramatiq adds an extra container/failure domain unnecessary for 100k/day, though ideal as the first scale-out adapter behind `JobQueuePort`); Option C (Apache Kafka brings ZooKeeper/KRaft + topic ops overhead unwarranted for ~3 calls/s, and Kafka producer idempotence alone does not replace DB idempotency anyway per `REF-017`).
- **14. Future Reconsideration Conditions:** Swap `JobQueuePort` implementation to Valkey (`BSD 3-Clause`) + Dramatiq if sustained ingestion exceeds ~200 calls/sec or queue polling creates measurable DB CPU contention.
