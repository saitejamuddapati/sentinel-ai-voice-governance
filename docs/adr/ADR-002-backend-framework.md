# ADR-002: Backend Framework

- **1. Decision ID:** `ADR-002`
- **2. Title:** Python `3.12+` + FastAPI (`0.x`) + Pydantic `v2` + Uvicorn
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** SENTINEL needs a fast, strongly typed REST API supporting OpenAPI 3.1 contracts, strict schema validation (`FR-004`, `INV-008`), async LLM/DB I/O, and Python-native NLP/PII/AI tooling.
- **5. Problem:** Select a stable, well-maintained backend framework compatible with AI safety libraries and rapid reproducible builds.
- **6. Options Considered:** (A) Python `3.12+` + FastAPI (`0.x`) + Pydantic `v2` + Uvicorn; (B) Django LTS + Django REST Framework; (C) Node.js + Fastify/NestJS.
- **7. Advantages:** FastAPI provides native async I/O, automatic OpenAPI 3.1 generation matching Workstream I, Rust-accelerated `pydantic-core` validation for strict input/output schema gates (`INV-008`), and MIT licensing. Python `3.12+` avoids legacy EOL lines while preserving binary wheel compatibility with optional NLP adapters. Exact package minor/patch versions are resolved from official registries and locked via `uv.lock` in Phase 2.
- **8. Disadvantages:** FastAPI lacks Django's built-in admin panel; requires explicit dependency injection and SQLAlchemy/Alembic wiring.
- **9. Selected Approach:** **Option A — Python `3.12+` + FastAPI (`0.x`) + Pydantic `v2` + Uvicorn.**
- **10. Reasons:** Pydantic v2 directly enforces strict payload and LLM JSON output contracts (`FR-004`, `FR-022`), while Python `3.12+` aligns cleanly with async FastAPI (`v0.x`) and optional PII NLP adapters.
- **11. Security Implications:** Automatic type/size validation reduces injection and malformed-payload risks (`SEC-004`); RFC 9457 error handlers prevent stack-trace leaks (`SEC-020`).
- **12. Performance Implications:** Async endpoints + Rust-backed validation handle high ingestion concurrency (`>25 req/s`) with minimal CPU overhead.
- **13. Alternatives Rejected:** Option B (DRF is synchronous-first and heavier for thin microservice-style REST + OpenAPI 3.1); Option C (loses direct access to Python AI/NLP ecosystem).
- **14. Future Reconsideration Conditions:** Re-evaluate only if organization-wide platform standardization mandates Go/JVM or Django Admin.
