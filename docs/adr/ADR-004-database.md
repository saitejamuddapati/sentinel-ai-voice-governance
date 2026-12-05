# ADR-004: Primary Database

- **1. Decision ID:** `ADR-004`
- **2. Title:** PostgreSQL (`17.x`) as Durable Relational Source of Truth
- **3. Status:** Accepted (Phase 1)
- **4. Context:** SENTINEL requires strong ACID guarantees for `(tenant_id, idempotency_key)` deduplication (`INV-005`), immutable `policy_versions`, append-only `audit_events` (`INV-016`), complex relational joins across calls/turns/actions/findings/incidents, and transactional job outbox reliability.
- **5. Problem:** Choose a primary database capable of 100k+ daily calls with strict relational integrity and minimal operational footprint.
- **6. Options Considered:** (A) PostgreSQL `17.x`; (B) SQLite; (C) MySQL `8.x` / MongoDB.
- **7. Advantages:** PostgreSQL `17.x` (actively supported 5-year lifecycle) provides ACID transactions, partial/composite unique constraints, `JSONB` with GIN indexing for flexible `AgentAction.arguments`/`policy_coverage_outcomes`, native `SELECT ... FOR UPDATE SKIP LOCKED` for job queuing, Row-Level Security (RLS) defense-in-depth, and PostgreSQL permissive license.
- **8. Disadvantages:** Requires careful `VACUUM`/autovacuum tuning and indexing if high-churn queue tables share the primary instance.
- **9. Selected Approach:** **Option A — PostgreSQL `17.x`.**
- **10. Reasons:** Unifies durable relational compliance records, JSONB rule/action payloads, and transactional outbox queuing in a single proven engine.
- **11. Security Implications:** Supports role-level `REVOKE UPDATE, DELETE` on `audit_events` (`INV-016`), TLS connections, and optional tenant RLS policies (`ADR-014`).
- **12. Performance Implications:** Handles 100k daily calls (~2.8M–4M turn rows/day at 30–40 turns/call) effortlessly with proper B-tree `(tenant_id, ...)` composite indexes and partitioning readiness.
- **13. Alternatives Rejected:** Option B (SQLite locks on concurrent multi-worker writes); Option C (MongoDB lacks multi-table relational ACID guarantees for idempotency + audit + review consistency).
- **14. Future Reconsideration Conditions:** Add read replicas or time-based table partitioning (`calls`, `conversation_turns`, `audit_events`) if retention exceeds tens of millions of calls.
