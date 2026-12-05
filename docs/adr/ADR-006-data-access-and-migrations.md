# ADR-006: Data Access and Migration Strategy

- **1. Decision ID:** `ADR-006`
- **2. Title:** SQLAlchemy (`2.0`) + `psycopg` (`3`) + Alembic
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** SENTINEL requires clean separation between domain entities, persistence ORM tables, and Pydantic API DTOs, plus deterministic database migrations and explicit transaction/locking control (`SKIP LOCKED`).
- **5. Problem:** Choose an ORM and migration strategy supporting Python 3.12, PostgreSQL 17, and strict architectural boundaries.
- **6. Options Considered:** (A) SQLAlchemy `2.0` Core/ORM + `psycopg` `3` (`binary`/`pool`) + Alembic; (B) SQLModel; (C) Raw SQL without ORM.
- **7. Advantages:** SQLAlchemy `2.0` offers mature async/sync unit-of-work control, explicit `with_for_update(skip_locked=True)`, full PostgreSQL `JSONB`/`UUID`/partial-index DDL support, and strict decoupling from Pydantic API models. Alembic (SQLAlchemy `2.0`-compatible line; exact versions pinned in `uv.lock` in Phase 2) provides versioned schema migrations.
- **8. Disadvantages:** Slightly more boilerplate mapping between SQLAlchemy ORM models and Pydantic domain/API schemas than SQLModel.
- **9. Selected Approach:** **Option A — SQLAlchemy `2.0` + `psycopg` `3` + Alembic.**
- **10. Reasons:** Keeping persistence models separate from API contracts prevents accidental PII field exposure (`INV-006`) or mass-assignment vulnerabilities and simplifies multi-tenant query scoping (`ADR-014`).
- **11. Security Implications:** Parameterized queries prevent SQL injection; tenant-scoped base repository enforces `WHERE tenant_id = :ctx_tenant` on every query (`SEC-003`).
- **12. Performance Implications:** `psycopg` 3 C-accelerated connection pooling + SQLAlchemy bulk inserts optimize multi-turn call ingestion (`40+` turns per call).
- **13. Alternatives Rejected:** Option B (SQLModel merges DB tables and API schemas, blurring security boundaries and lagging SQLAlchemy 2.0 features); Option C (raw SQL increases schema-drift risk across all 23 tables).
- **14. Future Reconsideration Conditions:** Use raw `COPY` / `psycopg` batching inside bulk ingestion hotspots if ORM object overhead limits throughput.
